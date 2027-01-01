"""A4: incremental static LOD candidates. Nothing writes to source directories."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

import bake
import budget
from mesh_optimizer import primitives
from optimizer import accept
from optimizer.compare import render
from optimizer.levels import LEVELS, options_for

NAMES = ('mid', 'far')


def sibling(src, name):
    return src.with_name(f'{src.stem}_{name}.glb')


def inventory():
    files = {p for root in ('base', 'styles') for p in Path(root).rglob('*.glb')}
    tracked = subprocess.check_output(['git', 'ls-files', '-z', 'base/*.glb', 'styles/*.glb'], text=True)
    if not files or any(Path(p) not in files for p in tracked.split('\0') if p):
        raise SystemExit('incomplete checkout: fetch base/ and styles/ before auditing')
    return sorted(p for p in files if not p.stem.endswith(('_mid', '_far')))


def read_glb(path):
    with path.open('rb') as stream:
        if struct.unpack('<4sII', stream.read(12)) != (b'glTF', 2, path.stat().st_size):
            raise ValueError('invalid GLB header')
    g, data = bake.parse(path)
    for view in g.get('bufferViews', []):
        if view.get('byteOffset', 0) + view['byteLength'] > len(data):
            raise ValueError('truncated buffer view')
    return g, data


def inspect(src, work, module, book):
    missing = [n for n in NAMES if not sibling(src, n).exists()]
    row = {n: {'status': 'existing'} for n in NAMES if n not in missing}
    if not missing:
        return row
    original = read_glb(src)
    g, binary = original
    reasons = accept.flags(g)
    if src.stem.endswith('_near'):
        reasons.append('custom naming')
    if reasons:
        return dict(row, **{n: dict(status='skip', reasons=reasons) for n in missing})
    accept.textures(g, src)
    near = row['near'] = accept.metrics(src, g)
    for name in row.keys() - {'near'}:
        existing = sibling(src, name)
        row[name]['metrics'] = accept.metrics(existing, read_glb(existing)[0])

    target = work / src
    target.parent.mkdir(parents=True, exist_ok=True)
    if any('indices' not in p for p in primitives(g)):
        # Weld on a scratch copy only. Compare the result against the real source.
        bake.bake(src, target)
        g, binary = bake.parse(target)
    levels = [LEVELS[NAMES.index(n)] for n in missing]
    for name, (blob, _) in zip(missing, options_for(g, binary, module, levels), strict=True):
        file = sibling(target, name)
        file.write_bytes(blob)
        bake.bake_in_place(str(file))
        candidate = read_glb(file)
        measured = accept.measure(file, src)
        metrics = accept.metrics(file, candidate[0], measured)
        item = row[name] = dict(status='reject', metrics=metrics)
        if not accept.gain(near, metrics):
            item['reason'] = 'no saving'
            continue
        caps = next((book[k] for k in budget.category(src.as_posix()) if k in book), None)
        if not caps or any(v > cap for v, cap in zip(measured, caps, strict=True)):
            item['reason'] = 'category budget'
            continue
        try:
            accept.check(original, candidate)
            item['status'] = 'pending'
        except accept.Reject as exc:
            item['reason'] = str(exc)
    return row


def prepare(args):
    src, work, module, caps = args
    try:
        row = inspect(src, work, module, caps)
    except (accept.Reject, ValueError, KeyError, TypeError, IndexError, OSError, struct.error,
            subprocess.CalledProcessError, AssertionError) as exc:
        status = 'skip' if isinstance(exc, accept.Reject) else 'error'
        row = {n: (dict(status='existing') if sibling(src, n).exists()
                   else dict(status=status, reasons=[str(exc)])) for n in NAMES}
    return src, row


def decide(row, rendered):
    previous = row.get('near')
    for n in NAMES:
        item = row[n]
        if item['status'] == 'existing':
            previous = item.get('metrics')
            continue
        if item['status'] != 'pending':
            continue
        if 'error' in rendered or n not in rendered:
            item.update(status='error', reason=rendered.get('error', 'missing render'))
            continue
        views = item['views'] = rendered[n]
        reason = accept.visual_reason(n, views)
        if not reason and not accept.gain(previous, item['metrics']):
            reason = 'not lighter than previous level'
        far = row['far']
        if (not reason and n == 'mid' and far['status'] == 'existing'
                and not accept.gain(item['metrics'], far['metrics'])):
            reason = 'conflict with existing far'
        if reason:
            item.update(status='reject', reason=reason)
        else:
            item.update(status='accepted')
            previous = item['metrics']


def review(group, work, out, three, chrome):
    sources, models = {}, []
    for src, row in group:
        pending = [n for n in NAMES if row[n]['status'] == 'pending']
        if not pending:
            continue
        urls = {'near': '/'+src.as_posix()}
        sources[urls['near']] = src
        for name in pending:
            dest = sibling(src, name)
            urls[name] = '/'+dest.as_posix()
            sources[urls[name]] = work / dest
        for url, file in accept.textures(bake.parse(src)[0], src).items():
            sources['/'+url] = file
        models.append(dict(path=str(src), urls=urls))
    js = Path(__file__).parent / 'optimizer/accept.js'
    results = render(three, chrome, sources, js, models) if models else {}
    for src, row in group:
        decide(row, results.get(str(src), {}))
        for name in NAMES:
            if row[name]['status'] != 'accepted':
                continue
            dest = sibling(src, name)
            if dest.exists():
                raise FileExistsError(dest)
            path = out / 'accepted' / dest
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream, (work / dest).open('rb') as f:
                shutil.copyfileobj(f, stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('out', 'three', 'simplifier', 'chrome'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if not args.simplifier.is_file() or not args.chrome.is_file() or not (args.three/'build/three.module.js').is_file():
        parser.error('missing simplifier, Chromium or Three.js')
    if args.out.exists() or any(args.out.resolve().is_relative_to(Path(p).resolve()) for p in ('base', 'styles')):
        parser.error('use a fresh output directory outside the source trees')
    sources = inventory()
    args.out.mkdir(parents=True)
    caps = json.loads(Path('tools/budget.json').read_text())['caps']
    report = {}
    with tempfile.TemporaryDirectory() as tmp, ProcessPoolExecutor(args.jobs) as pool:
        work = Path(tmp)
        rows = pool.map(prepare, ((src, work, args.simplifier, caps) for src in sources))
        while group := list(islice(rows, 32)):
            review(group, work, args.out, args.three, args.chrome.resolve())
            report.update((src.as_posix(), row) for src, row in group)
            counts = Counter(row[n]['status'] for row in report.values() for n in NAMES)
            (args.out/'audit.json').write_text(json.dumps(report, indent=2)+'\n')
            print(f'{len(report)}/{len(sources)}', dict(counts), flush=True)
    return int(counts['error'] > 0)


if __name__ == '__main__':
    raise SystemExit(main())
