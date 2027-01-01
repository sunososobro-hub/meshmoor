"""Generate static GLB siblings in a fresh tree. Entry point: tools/lod.py --out."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import struct
import subprocess

import numpy as np

import bake
from mesh_optimizer import primitives, skip_reason, stats

DIRECTIONS = np.array([d for d in product((-1, 0, 1), repeat=3) if any(d)])
# (target face fraction, maximum relative error, minimum mask IoU)
LEVELS = ((.50, .0035, .975), (.25, .009, .95))
WEIGHTS = {'NORMAL': .04, 'COLOR': .15, 'TEXCOORD': .25}


def job(g, arrays, p):
    attrs = p['attributes']
    pos = arrays[attrs['POSITION']]
    ids = arrays[p['indices']][:, 0]
    if not len(ids) or len(ids) % 3 or ids.min() < 0 or ids.max() >= len(pos):
        raise ValueError('invalid triangle indices')
    # Keep support points in the six axial and twenty diagonal directions.
    used = np.unique(ids)
    lock = np.zeros(len(pos), dtype=np.uint8)
    faces = ids.reshape(-1, 3)
    a, b, c = pos[faces].transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b-a, c-a), axis=1)
    for d in DIRECTIONS:
        score = pos @ d
        # An isolated locked vertex can disappear when all neighboring
        # triangles collapse. Pin one complete face at each support point.
        candidates = np.flatnonzero((score[faces] == score[used].max()).any(axis=1))
        lock[faces[candidates[areas[candidates].argmax()]]] = 1
    channels, weights = [], []
    for name, ai in attrs.items():
        if len(arrays[ai]) != len(pos):
            raise ValueError('attribute count mismatch')
        kind = name.split('_')[0]
        if kind not in WEIGHTS:
            continue
        data = arrays[ai].astype(float)
        acc = g['accessors'][ai]
        if acc.get('normalized'):
            data = np.maximum(data / np.iinfo(arrays[ai].dtype).max, -1.)
        weights.extend([WEIGHTS[kind]] * data.shape[1])
        channels.append(data)
    if len(weights) > 32:
        raise ValueError('too many simplification channels')
    values = np.column_stack(channels).tolist() if channels else []
    return dict(positions=pos.tolist(), indices=ids.tolist(), locks=lock.tolist(),
                attributes=values, weights=weights)


def repack(g, binary, arrays, changes):
    """Preserve component types, primitive order, embedded images and all node metadata."""
    data = bytearray()
    views = []

    def append(raw, target=None):
        data.extend(b'\0' * (-len(data) % 4))
        view = dict(buffer=0, byteOffset=len(data), byteLength=len(raw))
        if target:
            view['target'] = target
        views.append(view)
        data.extend(raw)
        return len(views)-1

    for im in g.get('images', []):
        if 'uri' in im:  # A4 resolves local image references before simplification
            continue
        view = g['bufferViews'][im['bufferView']]
        start = view.get('byteOffset', 0)
        im['bufferView'] = append(binary[start:start+view['byteLength']])
    # A shared stream needs the union of all its primitives' retained vertices.
    used = {}
    for p, ids in zip(primitives(g), changes, strict=True):
        pos = p['attributes']['POSITION']
        used.setdefault(pos, set()).update(ids)
    live = {ai: sorted(ids) for ai, ids in used.items()}
    dense = {ai: {old: new for new, old in enumerate(ids)} for ai, ids in live.items()}
    accessors, shared = [], {}

    def add(ai, values, target):
        a = g['accessors'][ai].copy()
        a.pop('byteOffset', None)
        a.update(bufferView=append(values.tobytes(), target), count=len(values))
        for k, op in [('min', np.min), ('max', np.max)]:
            if k in a:
                a[k] = op(values, axis=0).tolist()
        accessors.append(a)
        return len(accessors)-1

    for p, ids in zip(primitives(g), changes, strict=True):
        attrs = p['attributes']
        pos = attrs['POSITION']
        for name, ai in attrs.items():
            key = (pos, ai)
            if key not in shared:
                shared[key] = add(ai, arrays[ai][live[pos]], 34962)
            attrs[name] = shared[key]
        ai = p['indices']
        new = np.array([dense[pos][i] for i in ids], dtype=arrays[ai].dtype)
        p['indices'] = add(ai, new.reshape(-1, 1), 34963)
    g.update(accessors=accessors, bufferViews=views)
    g['buffers'][0]['byteLength'] = len(data)
    return bake.encode(g, data)


def options_for(g, binary, module, levels):
    arrays = {}
    for p in primitives(g):
        for ai in [*p['attributes'].values(), p['indices']]:
            if ai not in arrays:
                values, acc = bake.read_acc(g, binary, ai)
                arrays[ai] = np.array(values, dtype='<'+bake.CT[acc['componentType']])
    jobs = [job(g, arrays, p) for p in primitives(g)]
    payload = json.dumps(dict(groups=jobs, levels=levels), allow_nan=False)
    run = subprocess.run(['node', Path(__file__).with_name('reduce.mjs'), module],
                         input=payload, text=True, capture_output=True, check=True)
    reduced = json.loads(run.stdout)
    for level, (_, limit, _) in enumerate(levels):
        changes = []
        for source, result in zip(jobs, reduced, strict=True):
            item = result[level]
            ids = item['indices']
            # Refuse dropped primitives, lost extrema or an error over the cap.
            locks = {i for i, v in enumerate(source['locks']) if v}
            if (not ids or len(ids) % 3 or not set(ids) <= set(source['indices'])
                    or item['error'] > limit
                    or not {tuple(source['positions'][i]) for i in locks}
                    <= {tuple(source['positions'][i]) for i in ids}):
                ids = source['indices']
            changes.append(ids)
        candidate = deepcopy(g)
        blob = repack(candidate, binary, arrays, changes)
        yield blob, stats(candidate, len(blob))


def generate(src, out, module, levels):
    with src.open('rb') as f:
        if struct.unpack('<4sII', f.read(12)) != (b'glTF', 2, src.stat().st_size):
            raise ValueError('invalid GLB header')
    g, binary = bake.parse(src)
    reason = skip_reason(g)
    if reason or any('indices' not in p for p in primitives(g)):
        return dict(status='original', reason=reason or 'non-indexed')
    if len(binary) < g['buffers'][0]['byteLength'] or any(
            v.get('byteOffset', 0) + v['byteLength'] > len(binary) for v in g['bufferViews']):
        raise ValueError('truncated GLB buffer')
    original = src.read_bytes()
    previous = stats(g, len(original))
    row = dict(status='generated', near=previous)
    dest = out / src.resolve().relative_to(Path.cwd())
    outputs = {dest: original}
    selected = original
    for name, (blob, metrics) in zip(('mid', 'far'), options_for(g, binary, module, levels), strict=True):
        if (metrics['triangles'] < previous['triangles']
                and all(metrics[k] <= previous[k] for k in previous)):
            selected, previous = blob, metrics
        else:
            row.setdefault('fallback', []).append(name)
        row[name] = previous
        outputs[dest.with_name(f'{dest.stem}_{name}.glb')] = selected
    dest.parent.mkdir(parents=True, exist_ok=True)
    for path, blob in outputs.items():
        with path.open('xb') as f:
            f.write(blob)
    return row


def batch(out, paths, module):
    if not module.is_file() or out.exists():
        raise SystemExit('provide a local simplifier module and a fresh --out directory')
    sources = set()
    for path in paths:
        files = path.rglob('*.glb') if path.is_dir() else [path]
        for f in files:
            if not f.is_file() or f.suffix != '.glb' or not f.resolve().is_relative_to(Path.cwd()):
                raise SystemExit(f'invalid input: {f}')
            if not f.stem.endswith(('_mid', '_far')):
                sources.add(f.resolve().relative_to(Path.cwd()))
    if not sources:
        raise SystemExit('no source GLBs')
    out.mkdir(parents=True)
    report = {}
    for src in sorted(sources):
        try:
            row = generate(src, out, module, LEVELS)
        except (ValueError, KeyError, IndexError, OSError, TypeError, struct.error,
                subprocess.CalledProcessError) as exc:
            row = dict(status='error', reason=getattr(exc, 'stderr', None) or str(exc))
        report[src.as_posix()] = row
        print(src, [row[k]['triangles'] for k in ('near', 'mid', 'far')]
              if row['status'] == 'generated' else row, flush=True)
    (out / 'lod.json').write_text(json.dumps(report, indent=2)+'\n')
    return int(any(r['status'] == 'error' for r in report.values()))
