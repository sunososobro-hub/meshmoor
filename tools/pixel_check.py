#!/usr/bin/env python3
"""Opens the pictures and looks at the pixels: bakes that came out flat, tiling pictures with a visible seam (#516), pictures softer than their size (#584; docs/pbr-gate.md). Needs numpy and pillow.
  tools/pixel_check.py <file.glb or picture> ...      these files
  tools/pixel_check.py --report DIR                   the whole library, writes summary.md + images.csv
  BASE=<commit> tools/pixel_check.py --changed        only pictures that are new or different since that commit
--dry-run: same findings, exit 0. Otherwise exit 1 = something is bad, 2 = nothing bad but a picture could not be checked (that is not a pass).
The measuring is in tools/base/pixels.py; which pictures tile is in tools/pbr/tiling.json, which may be soft in tools/pbr/soft.json. Nothing here changes a file."""
import argparse, base64, collections, csv, fnmatch, hashlib, io, json, os, posixpath, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from urllib.parse import unquote
import budget
from base import glb, pixels

ROOT = budget.ROOT
PICTURES = ('.png', '.jpg', '.jpeg', '.webp', '.ktx2', '.avif', '.tga', '.bmp', '.tif', '.tiff', '.exr', '.hdr')
SLOTS = {'baseColorTexture': 'baseColor', 'diffuseTexture': 'baseColor', 'metallicRoughnessTexture': 'roughmetal', 'normalTexture': 'normal', 'clearcoatNormalTexture': 'normal', 'occlusionTexture': 'occlusion'}
ENDINGS = {'c': 'baseColor', 'base': 'baseColor', 'n': 'normal', 'normal': 'normal', 'orm': 'orm'}       # of a loose picture; anything else is 'data'
UNREAD = 'unread'
KINDS = (('flat', pixels.BAD, '全平'), ('flat', pixels.LOOK, '全平／固定，待看'), ('seam', pixels.BAD, '接縫'), ('seam', pixels.LOOK, '接縫，待看'), ('blur', pixels.BAD, '糊'), ('blur', pixels.LOOK, '糊，待看'), (UNREAD, UNREAD, '沒檢查'))

def sha(b): return hashlib.sha256(b).hexdigest()

def named(path):
    """the role a loose picture has by its name"""
    return ENDINGS.get(posixpath.splitext(posixpath.basename(path))[0].rsplit('_', 1)[-1], 'data')

def references(j):
    """{image number: roles} from everything in the materials that points at a texture, extensions too"""
    out = collections.defaultdict(set); T = j.get('textures', [])
    def walk(o):
        for k, v in o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else ():
            if isinstance(v, dict) and 'index' in v and str(k).endswith('Texture'):
                t = T[v['index']]
                for s in (t, *t.get('extensions', {}).values()):
                    if 'source' in s: out[s['source']].add(SLOTS.get(k, 'data'))
            walk(v)
    walk(j.get('materials', []))
    for roles in out.values():
        if {'roughmetal', 'occlusion'} <= roles: roles -= {'roughmetal', 'occlusion'}; roles.add('orm')
    return out

def inside(path, read):
    """[(where, bytes or None, role)] for every picture of a glb, its outside files too"""
    j, blob = glb.unpack(read(path)); roles = references(j); out = []
    for i, im in enumerate(j.get('images', [])):
        uri = im.get('uri'); where = f'{path}#{i}'
        if uri is None: v = j['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0); raw = blob[o:o + v['byteLength']]
        elif uri.startswith('data:'): raw = base64.b64decode(uri.split(',', 1)[1])
        else:
            where = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(uri))); raw = read(where)
            if raw is None and where.startswith('phone/'): where = where[6:]; raw = read(where)            # no small copy: phones load the full file (docs/r2-plan.md)
        out += [(where, raw, r) for r in sorted(roles.get(i, {'data'}))]
    return out

class Found:
    """pictures by content: the same bytes under ten names are measured once"""
    def __init__(self): self.raw = {}; self.roles = collections.defaultdict(set); self.at = collections.defaultdict(set); self.lost = []
    def add(self, where, raw, role):
        if raw is None: self.lost.append((where, '檔案不在')); return
        s = sha(raw); self.raw[s] = raw; self.roles[s].add(role); self.at[s].add(where)
    def file(self, path, read):
        raw = read(path)
        if raw is None: self.lost.append((path, '檔案不在'))
        elif path.lower().endswith('.glb'):
            try: got = inside(path, read)
            except Exception as e: self.lost.append((path, f'GLB 讀不出來（{type(e).__name__}: {e}）')); return
            for g in got: self.add(*g)
        elif path.lower().endswith(PICTURES): self.add(path, raw, named(path))
    def settle(self):
        """a role from a material beats the guess from a file name, and one look at all three channels is enough"""
        for roles in self.roles.values():
            if len(roles) > 1: roles.discard('data')
            if 'orm' in roles: roles -= {'roughmetal', 'occlusion'}
        return self

def tiling(rules, path):
    """'', 'x', 'y' or 'xy': the ways this picture is laid side by side"""
    here = path[6:] if path.startswith('phone/') else path
    if not path.startswith(tuple(rules['tiled'])) or any(here.startswith(k) for k in rules['not_tiled']): return ''
    return next((v[0] for k, v in rules['one_way'].items() if here.startswith(k)), 'xy')

def decode(raw):
    """(height, width, channels) in 0..255"""
    import numpy as np
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
        if im.mode.startswith('I;16'): return np.asarray(im).astype(np.float32) / 257
        if im.mode in ('I', 'F'): raise ValueError(f'mode {im.mode}')
        see = 'A' in im.mode or 'transparency' in im.info
        return np.asarray(im if im.mode in ('L', 'RGB', 'RGBA') and not (see and im.mode != 'RGBA') else im.convert('RGBA' if see else 'RGB'))

def judge(job):
    """(content, [(verdict, kind, role, why)], (width, height, real width, real height)) for one picture; a real size is None when nothing can be said"""
    s, raw, roles, wrap, sure = job
    try:
        a = decode(raw); out = []
        for r in roles: out += [(v, k, r, why) for v, k, why in pixels.check(a, r)]
        if wrap: out += [(v, k, '', why) for v, k, why in pixels.check(a, 'data', wrap) if k == 'seam']
        r = 'baseColor' if 'baseColor' in roles else roles[0]; size = pixels.sharpness(a, r); wh = a.shape[1], a.shape[0]
        out += [(v, 'blur', r, why) for v, why in pixels.blur(size, sure and r == 'baseColor')]
        return s, out, (*wh, *(None if k is None else round(n * k) for n, k in zip(wh, pixels.real(size))))
    except Exception as e: return s, [(UNREAD, UNREAD, '', f'{type(e).__name__}: {e}')], None

def measure(found, rules, soft=()):
    """(rows, how many pictures were asked about their seam, {where: sizes from judge}); a row is (kind, verdict, where, other places, role, why)"""
    jobs = []
    for s, raw in found.raw.items():
        ways = {w for p in found.at[s] if '#' not in p for w in tiling(rules, p)}
        jobs.append((s, raw, sorted(found.roles[s]), ''.join(sorted(ways)), not all(any(fnmatch.fnmatchcase(p, k) for k in soft) for p in found.at[s])))
    jobs.sort(key=lambda j: -len(j[1])); rows = []; real = {}
    if len(jobs) > 8:
        with ProcessPoolExecutor() as pool: done = list(pool.map(judge, jobs, chunksize=4))
    else: done = [judge(j) for j in jobs]
    for s, got, wh in done:
        at = sorted(found.at[s], key=lambda p: ('#' in p, p))
        if wh: real[at[0]] = (len(at) - 1, ' '.join(sorted(found.roles[s])), wh)
        rows += [(k, v, at[0], len(at) - 1, r, why) for v, k, r, why in got]
    rows += [(UNREAD, UNREAD, w, 0, '', why) for w, why in found.lost]
    order = {(k, v): i for i, (k, v, _) in enumerate(KINDS)}
    return sorted(set(rows), key=lambda r: (order[r[:2]], r[2:])), sum(bool(j[3]) for j in jobs), real

def changed(root, base):
    """pictures in the files touched since base, minus those the touched files already held then (same bytes, same role)"""
    run = lambda *a: subprocess.run(['git', '-C', root, *a], capture_output=True, check=True).stdout.decode()
    run('cat-file', '-e', base + '^{commit}')
    P = {p for p in (run('diff', '--no-renames', '--name-only', '-z', base) + run('ls-files', '--others', '--exclude-standard', '-z')).split('\0')
         if p.lower().endswith(('.glb', *PICTURES)) and p.startswith(tuple(d + '/' for d in budget.DIRS))}
    now, was = budget.disk(root), budget.commit(root, base); new, old = Found(), Found()
    for p in sorted(P):
        if os.path.exists(os.path.join(root, p)): new.file(p, now)
        if was(p) is not None: old.file(p, was)
    for s in list(new.raw):
        new.roles[s] -= old.roles.get(s, set())
        if not new.roles[s]: del new.raw[s], new.roles[s]
    return new

def tell(rows, pictures, seams, real):
    """the text of a run"""
    n = collections.Counter(r[:2] for r in rows); lines = [f'- 貼圖（內容不同的）：{pictures}', f'- 其中查了接縫的：{seams}']
    use = [max(r / n for n, r in zip(wh, wh[2:])) for _, _, wh in real.values() if None not in wh]
    lines += [f'- 量得出實際解析度的：{len(use)}（只有三分之一以下 {sum(u <= pixels.SOFT for u in use)}、一半以下 {sum(u <= .5 for u in use)}）；其他太小、太素或只有一個方向有東西']
    for k, v, zh in KINDS: lines.append(f'- {zh}：{len({r[2] for r in rows if r[:2] == (k, v)})}')
    for k, v, zh in KINDS:
        if n[k, v]: lines += ['', f'## {zh}'] + [f'- `{w}`{f"（另 {more} 處）" if more else ""}{" " + role if role else ""}：{why}' for a, b, w, more, role, why in rows if (a, b) == (k, v)]
    return '\n'.join(lines)

def main(argv=None):
    ap = argparse.ArgumentParser(prog='pixel_check.py'); ap.add_argument('files', nargs='*'); ap.add_argument('--report'); ap.add_argument('--changed', action='store_true')
    ap.add_argument('--root', default=ROOT); ap.add_argument('--base', default=os.environ.get('BASE', '')); ap.add_argument('--dry-run', action='store_true'); a = ap.parse_args(argv)
    if bool(a.files) + bool(a.report) + a.changed != 1: ap.error('files, --report DIR or --changed')
    with open(os.path.join(ROOT, 'tools/pbr/tiling.json'), encoding='utf-8') as f: rules = json.load(f)
    with open(os.path.join(ROOT, 'tools/pbr/soft.json'), encoding='utf-8') as f: soft = json.load(f)
    read = budget.disk(a.root); found = Found()
    if a.changed:
        if not a.base.strip('0'): ap.error('--changed needs BASE')
        found = changed(a.root, a.base)
    elif a.report:
        for p in sorted(budget.assets(a.root)): found.file(p, read)
    else:
        for p in a.files:
            p = os.path.relpath(os.path.abspath(p), os.path.abspath(a.root)).replace(os.sep, '/')
            if not p.lower().endswith(('.glb', *PICTURES)): found.lost.append((p, '不是 GLB 也不是圖'))
            else: found.file(p, read)
    rows, seams, real = measure(found.settle(), rules, soft); text = tell(rows, len(found.raw), seams, real); print(text)
    if a.report:
        os.makedirs(a.report, exist_ok=True)
        with open(os.path.join(a.report, 'summary.md'), 'w', encoding='utf-8') as f: f.write('# 貼圖像素檢查\n\n' + text + '\n')
        with open(os.path.join(a.report, 'images.csv'), 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f, lineterminator='\n'); w.writerow(['kind', 'verdict', 'picture', 'other_places', 'role', 'why', 'width', 'height', 'real_width', 'real_height'])
            w.writerows((*r, *real.get(r[2], (0, '', ('',) * 4))[2]) for r in rows); had = {r[2] for r in rows}
            w.writerows(('ok', 'ok', p, more, role, '', *wh) for p, (more, role, wh) in sorted(real.items()) if p not in had)
    V = {r[1] for r in rows}
    return 0 if a.dry_run else 1 if pixels.BAD in V else 2 if UNREAD in V else 0

if __name__ == '__main__': sys.exit(main())
