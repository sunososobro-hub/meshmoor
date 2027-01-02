#!/usr/bin/env python3
"""Bake light into pictures: soft shadows and light thrown back by walls, for things that stand still. One picture per set of lights (day, night, ...); partmoor's `bakedlight` lays them on.
  python3 tools/light_bake.py <scene>.light.json              reads the scene, writes the GLB with a second UV and <out>_<set>.webp beside it
  python3 tools/light_bake.py <scene>.light.json --draft      few rays, to look at the lamps
How to write the JSON, what goes in and out, units and traps: docs/light-bake.md. Needs numpy, pillow; numba (`pip install numba`) or it takes hours."""
import argparse, fnmatch, io, json, math, os, sys, time
from urllib.parse import unquote
import numpy as np
from base import glb, lightmap as lm

KIND = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
DEFAULT = {'size': 512, 'gap': 1, 'angle': 45, 'samples': 256, 'sky_samples': 1024, 'soft': 64, 'bounces': 6, 'offset': .001, 'buried': .5, 'even': 2, 'edge': .8, 'quality': 98, 'skip': [], 'clear': [], 'share': {}}
DRAFT = {'samples': 48, 'sky_samples': 96, 'soft': 8, 'bounces': 3}

def read(j, b, i):
    """an accessor as it is stored: (count, width)"""
    a = j['accessors'][i]; k = np.dtype('<' + KIND[a['componentType']]); w = WIDE[a['type']]
    if 'sparse' in a or 'bufferView' not in a: raise SystemExit(f'accessor {i} is sparse or packed: unpack the file first')
    v = j['bufferViews'][a['bufferView']]; at = v.get('byteOffset', 0) + a.get('byteOffset', 0); step = v.get('byteStride') or k.itemsize * w
    return np.ndarray((a['count'], w), k, b, at, (step, k.itemsize)).copy()
def real(j, b, i):
    """the same as numbers: squeezed ones (normalized) opened up"""
    v = read(j, b, i); f = v.astype(float); return np.maximum(f / np.iinfo(v.dtype).max, -1) if j['accessors'][i].get('normalized') else f
def placed(n):
    """a node's own matrix"""
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    x, y, z, w = n.get('rotation', (0, 0, 0, 1)); M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * n.get('scale', (1, 1, 1))
    M[:3, 3] = n.get('translation', (0, 0, 0)); return M
def named(name, patterns): return any(fnmatch.fnmatchcase(name or '', p) for p in patterns)
def linear(c): c = np.asarray(c, float); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)

def picture(j, b, folder, tex, cache={}):
    """a small, linear copy of a texture: only its colour on the whole matters"""
    from PIL import Image
    key = (id(j), tex)
    if key not in cache:
        t = j['textures'][tex]; im = j['images'][t.get('extensions', {}).get('EXT_texture_webp', t).get('source', t.get('source'))]
        if 'bufferView' in im: v = j['bufferViews'][im['bufferView']]; src = io.BytesIO(b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])
        else: src = os.path.join(folder, unquote(im['uri']))
        p = Image.open(src).convert('RGB'); p.thumbnail((128, 128), Image.BOX); cache[key] = linear(np.asarray(p) / 255.)
    return cache[key]

def colour(j, b, folder, p, I):
    """(colour each triangle throws back, its own brightness). Looked up at seven places of the triangle"""
    m = j['materials'][p['material']] if 'material' in p else {}; r = m.get('pbrMetallicRoughness', {}); A = p['attributes']; n = len(I)
    spots = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4], [1, 2, 2], [2, 1, 2], [2, 2, 1]], float); spots /= spots.sum(1, keepdims=True)
    def look(slot):
        if slot is None: return np.ones((n, 3))
        k = f"TEXCOORD_{slot.get('texCoord', 0)}"
        t = picture(j, b, folder, slot['index'])
        if k not in A: return np.broadcast_to(t.mean((0, 1)), (n, 3))
        at = np.einsum('sk,tkc->stc', spots, real(j, b, A[k])[I]) % 1.; return t[np.minimum((at[..., 1] * t.shape[0]).astype(int), t.shape[0] - 1), np.minimum((at[..., 0] * t.shape[1]).astype(int), t.shape[1] - 1)].mean(0)
    c = look(r.get('baseColorTexture')) * r.get('baseColorFactor', (1, 1, 1, 1))[:3]
    if 'COLOR_0' in A: c = c * real(j, b, A['COLOR_0'])[I][..., :3].mean(1)
    glow = np.array(m.get('emissiveFactor', (0, 0, 0)), float) * m.get('extensions', {}).get('KHR_materials_emissive_strength', {}).get('emissiveStrength', 1)
    return np.clip(c, 0, .95), glow * look(m.get('emissiveTexture')) if glow.any() else np.zeros((n, 3))

def sun_or_lamp(l, name):
    """a row for lightmap.lamps()"""
    way = lambda v: (lambda a: a / np.linalg.norm(a))(np.array(v, float)); c = np.array(l.get('color', (1, 1, 1)), float) * l.get('intensity', 1); row = np.zeros(19); row[13:16] = c; row[17:] = -1; k = l['kind']
    if k == 'sun': row[0] = lm.SUN; row[4:7] = way(l['to']); row[16] = math.radians(l.get('degrees', .53) / 2)
    elif k in ('point', 'spot'):
        row[0] = lm.POINT if k == 'point' else lm.SPOT; row[1:4] = l['at']; row[16] = l.get('radius', .03)
        if k == 'spot': a = l.get('angle', 40); row[4:7] = way(l.get('way', (0, -1, 0))); row[17] = math.cos(math.radians(a)); row[18] = math.cos(math.radians(a * (1 - l.get('soft', .3))))
    elif k == 'panel': w = way(l.get('way', (0, -1, 0))); u = np.array(l['half_u'], float); v = np.array(l['half_v'], float); row[0] = lm.PANEL; row[1:4] = l['at']; row[4:7] = w; row[7:10] = u; row[10:13] = v
    else: raise SystemExit(f'{name}: no light of kind {k}')
    return row

def bake(job, folder, say=print, draft=False):
    unknown = set(job) - set(DEFAULT) - {'in', 'out', 'sets'}
    if unknown: raise SystemExit(f'not a setting: {", ".join(sorted(unknown))}')
    o = {**DEFAULT, **job, **(DRAFT if draft else {})}; src = os.path.join(folder, o['in']); out = os.path.join(folder, o['out']); j, b = glb.load(src); files = os.path.dirname(src)
    if os.path.realpath(src) == os.path.realpath(out): raise SystemExit('"out" would write over "in"')
    nodes = j.get('nodes', []); mats = j.get('materials', []); world = {}; todo = [(i, np.eye(4)) for i in j['scenes'][j.get('scene', 0)]['nodes']]
    while todo: i, M = todo.pop(); world[i] = M @ placed(nodes[i]); todo += [(c, world[i]) for c in nodes[i].get('children', [])]
    # what takes part: still things. A mesh used once lies in the picture piece by piece, one used by several nodes as a block of its own, one block per node
    users = {}
    for i in sorted(world):
        n = nodes[i]
        if 'mesh' not in n: continue
        prims = j['meshes'][n['mesh']]['primitives']
        if named(n.get('name'), o['skip']) or 'skin' in n or any('targets' in p or p.get('mode', 4) != 4 for p in prims): n.setdefault('extras', {})['baked'] = 0
        else: users.setdefault(n['mesh'], []).append(i)
    if not users: raise SystemExit('nothing in the scene to bake')
    shape = {}
    for m in users:
        V, I, N, part = [], [], [], []; base = 0
        for q, p in enumerate(j['meshes'][m]['primitives']):
            v = real(j, b, p['attributes']['POSITION']); f = (read(j, b, p['indices'])[:, 0].astype(int) if 'indices' in p else np.arange(len(v))).reshape(-1, 3); V.append(v); I.append(f + base); part += [q] * len(f); base += len(v)
            N.append(real(j, b, p['attributes']['NORMAL']) if 'NORMAL' in p['attributes'] else np.zeros_like(v))
        shape[m] = V, I, N, part = np.concatenate(V), np.concatenate(I), np.concatenate(N), np.array(part)
    say('second UV'); pieces = {}
    for m, who in users.items():
        V, I, _, _ = shape[m]; big = max(who, key=lambda i: abs(np.linalg.det(world[i][:3, :3]))); share = max([v for k, v in o['share'].items() if any(named(nodes[i].get('name'), [k]) for i in who)] or [1]) if any(named(nodes[i].get('name'), o['share']) for i in who) else 1
        P = (V @ world[big][:3, :3].T)[I]; of, k = lm.charts(P, o['angle']); F = np.zeros((len(I), 3, 2)); sizes = np.zeros((k, 2)); by = np.argsort(of, kind='stable'); cut = np.searchsorted(of[by], np.arange(k + 1))
        for c in range(k): t = by[cut[c]:cut[c + 1]]; F[t] = lm.flatten(P[t]) * share; sizes[c] = F[t].reshape(-1, 2).max(0)
        pieces[m] = of, F, sizes
    L, gap = o['size'], o['gap']
    def lay(dense):
        """everything at so many texels to a metre: (corner of every item, blocks) or None when it does not fit"""
        items, what, block = [], [], {}
        for m, who in users.items():
            s = np.ceil(pieces[m][2] * dense - 1e-6).astype(int) + 1 + 2 * gap
            if len(who) == 1: items += list(s); what += [(m, None, c) for c in range(len(s))]; continue
            w = max(int(s[:, 0].max()), int(math.sqrt(s.prod(1).sum() * 1.1)) + 1); at, h = lm.pack(s, w); block[m] = at, w, h; items += [(w, h)] * len(who); what += [(m, i, None) for i in who]
        at, h = lm.pack(items, L); return (at, what, block) if at is not None and h <= L else None
    lo, hi = 0., 1.
    while lay(hi): lo, hi = hi, hi * 2
    for _ in range(12): mid = (lo + hi) / 2; lo, hi = (mid, hi) if lay(mid) else (lo, mid)
    if not lo: raise SystemExit(f'{sum(len(p[2]) for p in pieces.values())} pieces do not fit into {L} x {L}: a larger "size" or a smaller "gap"')
    at, what, block = lay(lo); corner = {w: a for w, a in zip(what, at)}; say(f'{lo:.1f} texels to a metre, {sum(len(p[2]) for p in pieces.values())} pieces')
    # the second UV of a mesh: in the whole picture, or in its block and each node says where that is
    uv, rect = {}, {}
    for m, who in users.items():
        of, F, _ = pieces[m]
        if len(who) == 1: uv[m] = (F * lo + (np.array([corner[m, None, c] for c in range(len(pieces[m][2]))])[of] + gap + .5)[:, None]) / L; rect[who[0]] = [1, 1, 0, 0]
        else:
            a, w, h = block[m]; uv[m] = (F * lo + (a[of] + gap + .5)[:, None]) / [w, h]
            for i in who: x, y = corner[m, i, None]; rect[i] = [w / L, h / L, x / L, y / L]
    # the scene as loose triangles
    P, N, W, alb, glow, both, clear, mat = [], [], [], [], [], [], [], []
    for m, who in users.items():
        V, I, Nm, part = shape[m]; prims = j['meshes'][m]['primitives']; base = np.cumsum([0] + [len(read(j, b, p['attributes']['POSITION'])) for p in prims]); a = np.zeros((len(I), 3)); g = np.zeros((len(I), 3)); M = [mats[p['material']] if 'material' in p else {} for p in prims]
        for q, p in enumerate(prims): a[part == q], g[part == q] = colour(j, b, files, p, I[part == q] - base[q])
        for i in who:
            X = world[i]; w = (V @ X[:3, :3].T + X[:3, 3])[I]; n = (Nm @ np.linalg.inv(X[:3, :3]))[I]; u = uv[m] * rect[i][:2] + rect[i][2:]
            if np.linalg.det(X[:3, :3]) < 0: w, n, u = w[:, [0, 2, 1]], n[:, [0, 2, 1]], u[:, [0, 2, 1]]
            P.append(w); N.append(n); W.append(u * L); alb.append(a); glow.append(g); both.append(np.array([M[q].get('doubleSided', False) for q in part])); clear.append(np.array([M[q].get('alphaMode') == 'BLEND' or named(M[q].get('name'), o['clear']) for q in part])); mat += [M[q].get('name', '') for q in part]
    P, N, W, alb, glow, both, clear = (np.concatenate(x) for x in (P, N, W, alb, glow, both, clear)); mat = np.array(mat); sets, emits = {}, {}
    for name, s in o['sets'].items():
        bad = set(s) - {'sky', 'lights', 'glow', 'top'}
        if bad: raise SystemExit(f'{name}: not a setting: {", ".join(sorted(bad))}')
        sky = s.get('sky', {}); sets[name] = np.concatenate([np.array(sky.get(k, (0, 0, 0)), float) for k in ('top', 'horizon', 'below')]), np.array([sun_or_lamp(l, name) for l in s.get('lights', [])]).reshape(-1, 19)
        e = glow.copy()
        for k, c in s.get('glow', {}).items(): e[[named(x, [k]) for x in mat]] = c
        emits[name] = e
    E, tell = lm.light(P, N, W, (L, L), alb, emits, both, clear, sets, o['samples'], o['sky_samples'], o['soft'], o['bounces'], o['offset'], o['buried'], o['even'], o['edge'], say)
    if tell['twice']: say(f"warning: {tell['twice']} texels show two places at once (a surface that folds over itself): a smaller \"angle\"")
    from PIL import Image
    stem = os.path.splitext(out)[0]; about = {'size': L, 'perMetre': round(lo, 2), 'sets': {}}; grain = np.random.default_rng(1).random((L, L, 1))
    for name, e in E.items():
        top = o['sets'][name].get('top') or max(1e-4, float(np.percentile(e.max(-1)[e.max(-1) > 0], 99.95)) if e.any() else 1e-4); f = f'{stem}_{name}.webp'
        px = np.clip(np.floor(srgb(e / np.maximum(top, e.max(-1, keepdims=True))) * 255 + grain), 0, 255).astype(np.uint8); Image.fromarray(px).save(f, lossless=o['quality'] >= 100, quality=min(100, o['quality']), method=6)
        about['sets'][name] = {'file': os.path.basename(f), 'scale': round(top, 5)}; over = float((e.max(-1) > top).mean()); say(f'{os.path.basename(f)}: {os.path.getsize(f):,} bytes, holds up to {top:.3g} (brightest {e.max():.3g}, {over:.1%} cut off), mean {e.mean():.3g}')
    write(j, b, out, users, shape, pieces, uv, rect, about); say(f'{os.path.basename(out)}: {os.path.getsize(out):,} bytes ({os.path.getsize(src):,} before)'); return tell, E

def write(j, b, out, users, shape, pieces, uv, rect, about):
    """the same file with TEXCOORD_1. A corner that belongs to two pieces becomes two; nothing else changes"""
    data, views, made = bytearray(), [], {}; acc = j['accessors']; new = []
    def put(raw, **more): data.extend(b'\0' * (-len(data) % 4)); views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': len(raw), **more}); data.extend(raw); return len(views) - 1
    def add(v, a, target=None):
        """as stored before, corners on multiples of four"""
        w = v.dtype.itemsize * v.shape[1]; step = (w + 3) // 4 * 4 if target == 34962 else w; raw = np.zeros((len(v), step), np.uint8); raw[:, :w] = np.ascontiguousarray(v).view(np.uint8).reshape(len(v), w)
        new.append({**{k: x for k, x in a.items() if k not in ('bufferView', 'byteOffset', 'count')}, 'count': len(v), 'bufferView': put(raw.tobytes(), **({'byteStride': step} if target == 34962 else {}), **({'target': target} if target else {}))}); return len(new) - 1
    def same(i):
        if i not in made: made[i] = add(read(j, b, i), acc[i])
        return made[i]
    for im in j.get('images', []):
        if 'bufferView' in im: v = j['bufferViews'][im['bufferView']]; im['bufferView'] = put(b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])
    for m, mesh in enumerate(j.get('meshes', [])):
        base = 0
        for q, p in enumerate(mesh['primitives']):
            if m not in users:
                p['attributes'] = {k: same(i) for k, i in p['attributes'].items()}; p.update({'indices': same(p['indices'])} if 'indices' in p else {})
                for t in p.get('targets', []): t.update({k: same(i) for k, i in t.items()})
                continue
            V, I, _, part = shape[m]; mine = part == q; of = pieces[m][0][mine]; f = I[mine] - base; n = acc[p['attributes']['POSITION']]['count']; base += n
            _, first, back = np.unique(f.reshape(-1) + np.repeat(of, 3).astype(np.int64) * n, return_index=True, return_inverse=True); order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); pick = first[order]; old = f.reshape(-1)[pick]
            p['attributes'] = {k: add(read(j, b, i)[old], acc[i], 34962) for k, i in p['attributes'].items() if k != 'TEXCOORD_1'}
            p['attributes']['TEXCOORD_1'] = add(np.round(np.clip(uv[m][mine].reshape(-1, 2)[pick], 0, 1) * 65535).astype('<u2'), {'componentType': 5123, 'normalized': True, 'type': 'VEC2'}, 34962)
            p['indices'] = add(rank[back.reshape(-1)].astype('<u2' if len(old) < 65536 else '<u4')[:, None], {'componentType': 5123 if len(old) < 65536 else 5125, 'type': 'SCALAR'}, 34963)
    for a in j.get('animations', []):
        for s in a['samplers']: s['input'], s['output'] = same(s['input']), same(s['output'])
    for s in j.get('skins', []):
        if 'inverseBindMatrices' in s: s['inverseBindMatrices'] = same(s['inverseBindMatrices'])
    for i, r in rect.items(): j['nodes'][i].setdefault('extras', {})['baked'] = [round(float(x), 7) for x in r]
    j['scenes'][j.get('scene', 0)].setdefault('extras', {})['bakedLight'] = about; j['accessors'], j['bufferViews'] = new, views; j['buffers'] = [{'byteLength': len(data) + -len(data) % 4}]; glb.save(out, j, bytes(data))

if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('job'); a.add_argument('--draft', action='store_true'); a = a.parse_args(); began = time.time()
    if isinstance(lm.prange, type): print('no numba: this will take very long', file=sys.stderr)
    bake(json.load(open(a.job, encoding='utf8')), os.path.dirname(os.path.abspath(a.job)), draft=a.draft); print(f'{time.time() - began:.0f} s')
