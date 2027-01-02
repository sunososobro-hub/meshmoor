#!/usr/bin/env python3
"""Pixels per metre of the colour pictures on the models, and how far they are pulled: finds what is blurred from close by (#583; docs/pbr-gate.md). Needs numpy and pillow.
  tools/density_check.py <file.glb> ...               these files, one line per piece of the picture
  tools/density_check.py --report DIR                 the whole library, writes summary.md + materials.csv + regions.csv
  BASE=<commit> tools/density_check.py --changed      only what is new or different since that commit
--px 256 --pull 2: where blurred and pulled start. --reach 3: metres above the ground a player gets close to. --view 10: square metres of one material that are seen at once from close by.
--scale FILE: {"path or file name": largest scale in the game}; without it every model counts at its own size, and the run says so.
--dry-run: same findings, exit 0. Otherwise exit 1 = something is blurred, pulled or has broken UVs, 2 = none of that but something could not be checked (that is not a pass).
The measuring is in tools/base/density.py, how much of its size a picture really uses in tools/base/pixels.py (#584). Nothing here changes a file."""
import argparse, base64, collections, csv, fnmatch, hashlib, json, math, os, posixpath, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from urllib.parse import unquote
import numpy as np
import budget, pixel_check
from base import density, glb, pixels

ROOT = budget.ROOT
with open(os.path.join(ROOT, 'tools/pbr/away.json'), encoding='utf-8') as f: AWAY = json.load(f)    # models nobody gets close to although their name does not say so
OK, BAD, UV, NA, UNREAD = 'ok', 'bad', 'uv', 'na', 'unread'
ZH = {BAD: '不合格', OK: '合格', UV: 'UV 壞掉', NA: '不適用', UNREAD: '沒檢查'}
KNOWN = {'EXT_texture_webp', 'KHR_mesh_quantization', 'KHR_texture_transform', 'KHR_materials_emissive_strength', 'KHR_materials_specular', 'KHR_materials_unlit', 'KHR_materials_clearcoat'}  # needed by a file and understood here
TYPES = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
PART = .05                          # a piece of the picture with less of the surface than this goes to "the rest", or a baked atlas would give hundreds of lines
MOST = .5                           # bad when more than half of it is
ANY = 1e4                           # see under()
FLOOR, DOWN = .6, -.7               # metres above the ground, height of the normal: what faces down this low (the belly of a car) is not seen by anybody who stands
CELLS = 128                         # a picture is remembered as this many tones each way: enough to see that there is nothing on a piece of it

# ---- pictures

def study(job):
    """(content, ((width, height), sharpness per block, tone per cell, [contrast inside a cell: in all, along x, along y])) of one picture, or (content, why not); clear pixels take the tone around them"""
    s, raw, soft = job
    try: a = pixels.channels(pixel_check.decode(raw)).astype(np.float32)
    except Exception as e: return s, f'{type(e).__name__}: {e}'
    h, w = a.shape[:2]; size = None if soft else pixels.sharpness(a, 'baseColor')
    see = a[..., -1:] > 8 if a.shape[2] in (2, 4) else np.ones((h, w, 1), bool); c = a[..., :3] if a.shape[2] > 2 else a[..., :1]
    step = max(1, min(h, w) // CELLS); H, W = h // step, w // step; cut = lambda m: m[:H * step, :W * step].reshape(H, step, W, step, -1); c, see = cut(c), cut(see)
    tone = (c * see).sum((1, 3), keepdims=True) / np.maximum(see.sum((1, 3), keepdims=True), 1); c = np.where(see, c, tone); inside = [((c - m) ** 2).mean((1, 3, 4)) for m in (tone, c.mean(3, keepdims=True), c.mean(1, keepdims=True))]
    return s, ((w, h), size, tone[:, 0, :, 0].astype(np.float32), np.stack(inside, 2).astype(np.float32))

def under(info, uv):
    """(share of its size the picture really uses under these points [x, y], contrast there in levels). Stripes: along them there is nothing to blur, so that way counts as sharp (ANY)"""
    (w, h), size, tone, inside = info; uv = uv - np.floor(uv); H, W = tone.shape[:2]
    x, y = np.minimum((uv[:, 0] * W).astype(int), W - 1), np.minimum((uv[:, 1] * H).astype(int), H - 1)
    t, inner = tone[y, x], inside[y, x].mean(0); square = float(t.var(0).mean() + inner[0]); real = [1., 1.]
    if size is not None and min(size.shape[:2]):
        at = np.unique(np.minimum((uv[:, 1] * h // pixels.BLOCK).astype(int), size.shape[0] - 1) * size.shape[1] + np.minimum((uv[:, 0] * w // pixels.BLOCK).astype(int), size.shape[1] - 1)); got = size.reshape(-1, 2)[at]
        for d in (0, 1):
            v = got[:, d][np.isfinite(got[:, d])]
            if len(v) >= pixels.ENOUGH: real[d] = float(np.median(v))
    for d, line in ((0, y), (1, x)):                                   # what is left of the contrast along x (y) when every row (column) is put at the same tone
        mean = np.stack([np.bincount(line, c) for c in t.T], 1) / np.maximum(np.bincount(line), 1)[:, None]
        if float(((t - mean[line]) ** 2).mean() + inner[1 + d]) < pixels.SEEN <= square: real[d] = ANY
    return real, math.sqrt(square)

# ---- models

def accessor(j, blob, i, raw=False):
    a = j['accessors'][i]; n, k, t = a['count'], WIDE[a['type']], np.dtype(TYPES[a['componentType']])
    def take(view, at, count, wide, t):
        v = j['bufferViews'][view]; o = v.get('byteOffset', 0) + at; step = v.get('byteStride') or wide * t.itemsize
        if v.get('extensions'): raise ValueError('compressed data')
        return np.ndarray((count, wide), t, blob, o, (step, t.itemsize)) if count else np.zeros((0, wide), t)
    out = np.array(take(a['bufferView'], a.get('byteOffset', 0), n, k, t)) if 'bufferView' in a else np.zeros((n, k), t)
    if 'sparse' in a:
        s = a['sparse']; at = take(s['indices']['bufferView'], s['indices'].get('byteOffset', 0), s['count'], 1, np.dtype(TYPES[s['indices']['componentType']]))[:, 0]
        out[at] = take(s['values']['bufferView'], s['values'].get('byteOffset', 0), s['count'], k, t)
    if raw: return out
    return np.maximum(out / np.iinfo(t).max, -1) if a.get('normalized') and t.kind in 'iu' else out.astype(np.float64)

def local(n):
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    x, y, z, w = n.get('rotation', (0, 0, 0, 1)); m = np.eye(4)
    m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * n.get('scale', (1, 1, 1))
    m[:3, 3] = n.get('translation', (0, 0, 0)); return m

def placed(j):
    """{node: its matrix in the scene}"""
    N = j.get('nodes', []); child = {c for n in N for c in n.get('children', [])}; out = {}
    go = [(i, np.eye(4)) for i in (j['scenes'][j.get('scene', 0)].get('nodes', []) if j.get('scenes') else [i for i in range(len(N)) if i not in child])]
    while go:
        i, m = go.pop(); out[i] = m @ local(N[i]); go += [(c, out[i]) for c in N[i].get('children', [])]
    return out

def corners(j, blob, prim, node, at):
    """the corners of a primitive in metres, where they stand when nothing moves"""
    A = prim['attributes']; P = accessor(j, blob, A['POSITION']); M = at[node]; n = j['nodes'][node]
    if 'skin' not in n or 'JOINTS_0' not in A: return P @ M[:3, :3].T + M[:3, 3]
    s = j['skins'][n['skin']]; inv = accessor(j, blob, s['inverseBindMatrices']).reshape(-1, 4, 4).swapaxes(1, 2) if 'inverseBindMatrices' in s else np.eye(4)[None].repeat(len(s['joints']), 0)
    B = np.stack([at.get(b, np.eye(4)) for b in s['joints']]) @ inv; out = np.zeros_like(P)
    for k in ('0', '1'):
        if 'JOINTS_' + k in A:
            J, W = accessor(j, blob, A['JOINTS_' + k], raw=True).astype(int), accessor(j, blob, A['WEIGHTS_' + k])
            for c in range(4): b = B[J[:, c]]; out += W[:, c:c + 1] * ((b[:, :3, :3] @ P[..., None])[..., 0] + b[:, :3, 3])
    return out

def faces(prim, j, blob, n):
    F = accessor(j, blob, prim['indices'], raw=True)[:, 0].astype(np.int64) if 'indices' in prim else np.arange(n); mode = prim.get('mode', 4)
    if mode == 4: return F[:len(F) // 3 * 3].reshape(-1, 3)
    if mode == 5: return np.stack([F[:-2], F[1:-1], F[2:]], 1)
    if mode == 6: return np.stack([np.full(len(F) - 2, F[0]), F[1:-1], F[2:]], 1)
    return np.zeros((0, 3), np.int64)                                   # points and lines have no surface

def shift(ref):
    """(UV set, 2 x 2, offset) of a texture reference, KHR_texture_transform included"""
    x = ref.get('extensions', {}).get('KHR_texture_transform', {}); c, s = math.cos(x.get('rotation', 0)), math.sin(x.get('rotation', 0))
    return x.get('texCoord', ref.get('texCoord', 0)), np.array([[c, s], [-s, c]]) * x.get('scale', (1, 1)), np.array(x.get('offset', (0, 0)), float)

def image(j, tex):
    t = j['textures'][tex]; return next((e['source'] for e in t.get('extensions', {}).values() if 'source' in e), t.get('source'))

def colour(path, j, blob, tex, read):
    """(where, bytes) of a picture of a model; a file in phone/ without its own small copy uses the full one"""
    i = image(j, tex); im = j['images'][i]; uri = im.get('uri')
    if uri is None: v = j['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0); return f'{path}#{i}', blob[o:o + v['byteLength']]
    if uri.startswith('data:'): return f'{path}#{i}', base64.b64decode(uri.split(',', 1)[1])
    p = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(uri))); raw = read(p)
    return (p[6:], read(p[6:])) if raw is None and p.startswith('phone/') else (p, raw)

def why_not(path, m):
    """why nobody looks at this material from close by, or None"""
    for k, why in AWAY.items():
        if fnmatch.fnmatchcase(path, k): return why
    name = posixpath.basename(path).rsplit('.', 1)[0]
    if name.endswith('_far') or '/billboards/' in path: return '遠景檔'
    if any(w in m.get('name', '').lower() for w in ('billboard', 'impostor')): return '遠景檔'
    p = m.get('pbrMetallicRoughness', {}); base = p.get('baseColorTexture')
    if base is None: return '發光' if max(m.get('emissiveFactor', (0,))) > 0 else '純色' if not any(k.endswith('Texture') for k in (*m, *p)) else '沒有顏色貼圖'
    shine = m.get('emissiveTexture')
    if 'KHR_materials_unlit' in m.get('extensions', {}) or max(m.get('emissiveFactor', (0,))) > 0 and (shine is None or shine['index'] == base['index']): return '發光'

def digest(b): return hashlib.sha256(b).hexdigest()

def needs(path, read):
    """{content: (where, bytes)} of the colour pictures a model will be measured with"""
    j, blob = glb.unpack(read(path)); out = {}
    for m in j.get('materials', []):
        if why_not(path, m): continue
        where, raw = colour(path, j, blob, m['pbrMetallicRoughness']['baseColorTexture']['index'], read)
        if raw: out[digest(raw)] = where, raw
    return out

def small(where, read):
    """(width, height) of the copy phones get of an outside picture, if there is one"""
    raw = read('phone/' + where) if '#' not in where and not where.startswith('phone/') else None; return raw and pixel_check.decode(raw).shape[1::-1]

def row(path, k, m, state, why='', part='', **v):
    return dict(file=path, material=f'{k} {m.get("name", "")}'.strip(), part=part, state=state, why=why, **v)

def look(path, read, pictures, o):
    """(rows per material, rows per piece of its picture) for one model; pictures: {content: study()}"""
    try:
        raw = read(path)
        if raw is None: return [row(path, '', {}, UNREAD, '檔案不在')], []
        j, blob = glb.unpack(raw); odd = set(j.get('extensionsRequired', [])) - KNOWN
        if odd: return [row(path, '', {}, UNREAD, '看不懂的擴充：' + '、'.join(sorted(odd)))], []
        return measure(path, j, blob, read, pictures, o)
    except Exception as e: return [row(path, '', {}, UNREAD, f'{type(e).__name__}: {e}')], []

def measure(path, j, blob, read, pictures, o):
    M = j.get('materials', []); at = placed(j); parts = collections.defaultdict(list); rows, pieces = [], []; k = o['scale'].get(path, o['scale'].get(posixpath.basename(path), 1))
    for i, n in enumerate(j.get('nodes', [])):
        if i not in at or 'mesh' not in n: continue
        if 'EXT_mesh_gpu_instancing' in n.get('extensions', {}): raise ValueError('EXT_mesh_gpu_instancing')
        for p in j['meshes'][n['mesh']]['primitives']: parts[p.get('material')].append((corners(j, blob, p, i, at) * k, p, 'skin' not in n and np.linalg.det(at[i][:3, :3]) < 0))
    if not parts: return [row(path, '', {}, NA, '沒有表面')], []
    low = min(P[:, 1].min() for v in parts.values() for P, *_ in v if len(P)); ground = max(low, 0)     # the ground is y = 0, or the foot of what hangs above it
    for i, prims in sorted(parts.items(), key=lambda t: -1 if t[0] is None else t[0]):
        m = {} if i is None else M[i]; no = why_not(path, m) if i is not None else '純色'
        if no: rows.append(row(path, '-' if i is None else i, m, NA, no)); continue
        ref = m['pbrMetallicRoughness']['baseColorTexture']; where, raw = colour(path, j, blob, ref['index'], read); info = raw and pictures.get(digest(raw))
        if not info or isinstance(info, str): rows.append(row(path, i, m, UNREAD, f'{where}：{info or "檔案不在"}')); continue
        uvset, T, move = shift(ref); name = f'TEXCOORD_{uvset}'
        if any(name not in p['attributes'] for _, p, _ in prims): rows.append(row(path, i, m, UV, f'沒有 {name}')); continue
        F, n = [], 0
        for P, p, flip in prims: f = faces(p, j, blob, len(P)); f = f[:, ::-1] if flip else f; F.append(f + n); n += len(P)
        F = np.concatenate(F); P = np.concatenate([P for P, *_ in prims]); uv = np.concatenate([accessor(j, blob, p['attributes'][name]) for _, p, _ in prims]) @ T.T + move
        if not len(F): rows.append(row(path, i, m, NA, '沒有表面')); continue
        r, pp = surface(P, uv, F, info, ground, o); phone = small(where, read); add = {'picture': where, 'content': digest(raw), 'width': info[0][0], 'height': info[0][1], 'scale': k}
        for q in (r, *pp):
            if phone and q.get('low') is not None: q['phone_low'] = q['low'] * min(phone[0] / info[0][0], phone[1] / info[0][1])
        rows.append(row(path, i, m, **r, **add)); pieces += [row(path, i, m, **q, **add) for q in pp]
    return rows, pieces

def surface(P, uv, F, info, ground, o):
    """(what the whole material is like, the same per piece of its picture)"""
    wh = np.array(info[0], float); area, low, high = density.triangles(P, uv, F, wh); solid = np.isfinite(high); F, area, low, high = F[solid], area[solid], low[solid], high[solid]
    if not len(F): return {'state': NA, 'why': '沒有表面'}, []
    near = area * density.within(P[:, 1], F, ground + o['reach']); belly = (density.normals(P, F)[:, 1] < DOWN) & (P[F][:, :, 1].max(1) < ground + FLOOR); near[belly] = 0
    label = density.islands(uv, F); B = density.boxes(uv, F, label); dead = density.broken(low, high, label, B, wh); place = density.regions(uv, F, label)
    pull = high / np.maximum(low, 1e-6); real = low.copy(); plain = np.zeros(len(F), bool); rng = np.random.default_rng(1)
    for g in range(int(place.max()) + 1):                               # the pull is the one of the UVs; the blur counts what the picture really holds there
        T = np.flatnonzero((place == g) & ~dead)
        if not len(T): continue
        c = np.cumsum(area[T]); q = uv[F[T[np.searchsorted(c, rng.random(3000) * c[-1]).clip(0, len(T) - 1)]]]; a, b = rng.random((2, 3000, 1)); f = a + b > 1; a, b = np.where(f, 1 - a, a), np.where(f, 1 - b, b)
        use, see = under(info, q[:, 0] + (q[:, 1] - q[:, 0]) * a + (q[:, 2] - q[:, 0]) * b)
        if see * see < pixels.SEEN: plain[T] = True
        elif use != [1., 1.]:
            real[T] = density.triangles(P, uv, F[T], wh * use)[1]
            if ANY in use: pull[T] = 1.
    def judge(T, part=''):
        out = {'part': part, 'area': float(area[T].sum()), 'near': float(near[T].sum())}; out['uv_broken'] = float(area[T & dead].sum() / out['area'])
        if out['uv_broken'] > MOST: return {**out, 'state': UV, 'why': 'UV 塌成一點或一條線'}
        w = near if near[T & ~dead].sum() > 0 else area; live = T & ~dead & ~plain                       # what hangs out of reach is still measured, it only does not count in the order
        if w[live].sum() < (1 - MOST) * w[T & ~dead].sum(): return {**out, 'state': NA, 'why': '圖上這一塊是素的'}
        t = density.tell(real[live], pull[live], w[live], o['px'], o['pull'])
        return {**out, 'state': BAD if t['bad'] > MOST else OK, **t, 'nominal': density.share(low[live], w[live], 50), 'score': t['octaves'] * min(out['near'], o['view'])}
    size, close = np.bincount(place, area), np.bincount(place, near); big = [g for g in np.argsort(-size, kind='stable') if size[g] >= PART * size.sum() or close[g] > PART * close.sum()]; H = density.home(density.boxes(uv, F, place)); pieces = []
    for g in big: u0, v0, u1, v1 = H[g]; pieces.append(judge(place == g, f'u {u0:.2f}–{u1:.2f} v {v0:.2f}–{v1:.2f}'))
    if len(big) < len(size): pieces.append(judge(~np.isin(place, big), f'其餘 {len(size) - len(big)} 塊'))
    whole = judge(np.ones(len(F), bool)); worst = max((q for q in pieces if q['state'] == BAD), key=lambda q: q['score'], default=None)
    if worst and whole['state'] in (OK, BAD): whole['state'] = BAD; whole['worst_part'] = worst['part']      # sharp leaves do not excuse the bark
    return whole, pieces

# ---- the run

def measure_all(paths, read, soft, o):
    """(rows per material, rows per piece) of these models; read must be a budget.disk, the workers open the files themselves"""
    work = ProcessPoolExecutor if len(paths) > 8 else None; found, where = {}, collections.defaultdict(set)
    for p in paths:
        try: got = needs(p, read)
        except Exception: continue                                       # look() says why
        for s, (w, raw) in got.items(): found.setdefault(s, raw); where[s].add(w)
    jobs = [(s, raw, all(any(fnmatch.fnmatchcase(w, k) for k in soft) for w in where[s])) for s, raw in found.items()]
    if work:
        with work() as pool: P = dict(pool.map(study, sorted(jobs, key=lambda t: -len(t[1])), chunksize=2))
        with work(initializer=start, initargs=(read, P, o)) as pool: done = list(pool.map(one, paths, chunksize=8))
    else: P = dict(map(study, jobs)); done = [look(p, read, P, o) for p in paths]
    return [r for a, _ in done for r in a], [r for _, b in done for r in b]

HERE = ()
def start(*a): global HERE; HERE = a
def one(path): return look(path, *HERE)

class Disk:
    """reads from a folder, or from a commit of it; can be handed to another process"""
    def __init__(self, root, ref=None): self.root, self.ref = root, ref
    def __call__(self, p): return (budget.commit(self.root, self.ref) if self.ref else budget.disk(self.root))(p)

def touched(root, base):
    """models that changed since base, or that use a picture that did"""
    run = lambda *a: subprocess.run(['git', '-C', root, *a], capture_output=True, check=True).stdout.decode(); run('cat-file', '-e', base + '^{commit}')
    P = {p for p in (run('diff', '--no-renames', '--name-only', '-z', base) + run('ls-files', '--others', '--exclude-standard', '-z')).split('\0') if p.startswith(tuple(d + '/' for d in budget.DIRS))}
    pictures = {os.path.realpath(os.path.join(root, p)) for p in P if p.lower().endswith(pixel_check.PICTURES)}; out = set()
    for p in budget.assets(root):
        if not p.endswith('.glb'): continue
        if p in P: out.add(p); continue
        if not pictures: continue
        try: j = glb.load(os.path.join(root, p))[0]
        except Exception: out.add(p); continue
        if any(os.path.realpath(os.path.join(root, posixpath.dirname(p), unquote(im['uri']))) in pictures for im in j.get('images', []) if not im.get('uri', 'data:').startswith('data:')): out.add(p)
    return sorted(out)

def same(r): return tuple((k, round(v, 3) if isinstance(v, float) else v) for k, v in sorted(r.items()))

def main_file(path):
    """the model itself for its _mid copy: one thing, one line in the order"""
    return path[:-8] + '.glb' if path.endswith('_mid.glb') else path

def order(rows):
    """worst first: blurred over the largest area a player sees from close by. A _mid copy is left out when the model itself is there, and so are the small copies for phones"""
    have = {r['file'] for r in rows}
    return sorted((r for r in rows if r['state'] == BAD and r['score'] > 0 and not r['file'].startswith('phone/') and (main_file(r['file']) == r['file'] or main_file(r['file']) not in have)), key=lambda r: (-r['score'], r['file'], r['material']))

def line(r):
    s = f'`{r["file"]}` {r["material"]}' + (f'〔{r["part"]}〕' if r['part'] else '') + f'：{ZH[r["state"]]}'
    if 'low' in r:
        s += f'，最糊方向 {r["low"]:.0f} px/m（最差一成 {r["worst"]:.0f}' + (f'，照圖檔尺寸算 {r["nominal"]:.0f}' if r['nominal'] > r['low'] * 1.05 else '') + f'），拉長 {r["pull"]:.1f} 倍，不合格面積 {r["bad"]:.0%}，近看面積 {r["near"]:.2f} m²'
        if r.get('phone_low'): s += f'，手機小圖 {r["phone_low"]:.0f} px/m'
        if r.get('worst_part'): s += f'，最差在 {r["worst_part"]}'
    return s + (f'（{r["why"]}）' if r['why'] else '')

def tell(rows, o, first=30):
    n = collections.Counter(r['state'] for r in rows); files = collections.defaultdict(set)
    for r in rows: files[r['file']].add(r['state'])
    worst = collections.Counter(next(s for s in (BAD, UV, UNREAD, OK, NA) if s in v) for v in files.values())
    lines = [f'- 門檻：最糊方向 {o["px"]:g} px/m、拉長 {o["pull"]:g} 倍；近看＝離地 {o["reach"]:g} m 內，一種材質最多算 {o["view"]:g} m²', f'- 遊戲裡的縮放：{"有給表，" + str(len(o["scale"])) + " 件" if o["scale"] else "沒給，一律當 1"}', f'- 掃了 {len(files)} 個模型、{len(rows)} 個材質']
    lines += [f'- {ZH[s]}：{worst[s]} 個模型、{n[s]} 個材質' for s in (BAD, UV, OK, NA, UNREAD)]
    why = collections.Counter(r['why'] for r in rows if r['state'] == NA); lines += ['  - 不適用的材質：' + '、'.join(f'{k} {v}' for k, v in why.most_common())] if why else []
    top = order(rows)[:first]
    if top:
        lines += ['', f'## 最糊前 {len(top)} 名（近看面積 × 糊的程度）', '', '| # | 檔案 | 材質 | 最糊方向 px/m | 最差一成 | 拉長 | 不合格面積 | 近看 m² | 分數 | 最差在 |', '|---:|---|---|---:|---:|---:|---:|---:|---:|---|']
        lines += [f'| {i} | `{r["file"]}` | {r["material"]} | {r["low"]:.0f} | {r["worst"]:.0f} | {r["pull"]:.1f} | {r["bad"]:.0%} | {r["near"]:.1f} | {r["score"]:.1f} | {r.get("worst_part", "")} |' for i, r in enumerate(top, 1)]
    for s in (UV, UNREAD):
        if n[s]: lines += ['', f'## {ZH[s]}'] + ['- ' + line(r) for r in rows if r['state'] == s]
    return '\n'.join(lines)

FIELDS = ('file', 'material', 'part', 'state', 'why', 'picture', 'width', 'height', 'scale', 'low', 'worst', 'nominal', 'pull', 'pull_worst', 'bad', 'area', 'near', 'octaves', 'score', 'uv_broken', 'phone_low', 'worst_part')
def table(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(FIELDS); w.writerows([f'{v:.4g}' if isinstance(v := r.get(k, ''), float) else v for k in FIELDS] for r in rows)

def main(argv=None):
    ap = argparse.ArgumentParser(prog='density_check.py'); ap.add_argument('files', nargs='*'); ap.add_argument('--report'); ap.add_argument('--changed', action='store_true'); ap.add_argument('--root', default=ROOT); ap.add_argument('--base', default=os.environ.get('BASE', ''))
    ap.add_argument('--px', type=float, default=density.PX); ap.add_argument('--pull', type=float, default=density.PULL); ap.add_argument('--reach', type=float, default=3.); ap.add_argument('--view', type=float, default=10.); ap.add_argument('--scale'); ap.add_argument('--dry-run', action='store_true'); a = ap.parse_args(argv)
    if bool(a.files) + bool(a.report) + a.changed != 1: ap.error('files, --report DIR or --changed')
    o = {'px': a.px, 'pull': a.pull, 'reach': a.reach, 'view': a.view, 'scale': {}}
    if a.scale:
        with open(a.scale, encoding='utf-8') as f: o['scale'] = json.load(f)
    with open(os.path.join(ROOT, 'tools/pbr/soft.json'), encoding='utf-8') as f: soft = json.load(f)
    read = Disk(a.root)
    if a.changed:
        if not a.base.strip('0'): ap.error('--changed needs BASE')
        paths = touched(a.root, a.base); old = Disk(a.root, a.base); was = measure_all([p for p in paths if old(p) is not None], old, soft, o); now = measure_all(paths, read, soft, o)
        rows, pieces = ([r for r in new if same(r) not in {same(q) for q in before}] for new, before in zip(now, was))
    else:
        paths = sorted(p for p in budget.assets(a.root) if p.endswith('.glb')) if a.report else [os.path.relpath(os.path.abspath(p), os.path.abspath(a.root)).replace(os.sep, '/') for p in a.files]
        rows, pieces = measure_all(paths, read, soft, o)
    if a.report:
        text = tell(rows, o); print(text); os.makedirs(a.report, exist_ok=True); table(os.path.join(a.report, 'materials.csv'), rows); table(os.path.join(a.report, 'regions.csv'), pieces)
        with open(os.path.join(a.report, 'summary.md'), 'w', encoding='utf-8') as f: f.write('# 每公尺像素\n\n' + text + '\n')
    else:
        for r in rows:
            print('- ' + line(r)); mine = [q for q in pieces if (q['file'], q['material']) == (r['file'], r['material'])]
            if len(mine) > 1: print('\n'.join('  - ' + line({**q, 'file': ''}).replace('`` ', '', 1) for q in mine))
        print(f'{len(paths)} 個模型、{len(rows)} 個材質' + ('' if o['scale'] else '；沒給縮放表，一律當 1'))
    S = {r['state'] for r in rows}
    return 0 if a.dry_run else 1 if S & {BAD, UV} else 2 if UNREAD in S else 0

if __name__ == '__main__': sys.exit(main())
