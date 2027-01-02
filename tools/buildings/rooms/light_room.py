#!/usr/bin/env python3
"""A small furnished room, 4.8 x 4 x 2.7 m, with its light baked for day and night: the sample for tools/light_bake.py and partmoor's `bakedlight`.
  python3 tools/buildings/rooms/light_room.py [--draft]
Writes styles/modern/realistic/interiors/structure/light_room.glb and light_room_{day,night}.webp. The sofa is the one of the library; the rest is made here."""
import math, os, subprocess, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0, ROOT + '/tools')
import light_bake
from base import glb
from base.mesh import Mesh
DIR = ROOT + '/styles/modern/realistic/interiors/structure/'; SOFA = ROOT + '/styles/modern/realistic/furniture/home/sofa_mid.glb'
X, Z, H = 2.4, 2., 2.7                                  # half width, half depth, height
WIN = (-1.15, .75, .85, 2.25)                           # the window in the wall at -X: z from, z to, y from, y to
WHITE, CLAY, TRIM = (.80, .77, .71), (.60, .25, .15), (.86, .85, .82)
# material: colour, roughness, metalness, picture, metres of it, glow
TEX = '../../../../../base/textures/surface/wood_strips_1024_c.webp'
MATS = {'Floor': ((.85, .8, .75), .55, 0, TEX, 1.3, 0), 'Paint': ((1, 1, 1), .9, 0, None, 1, 0), 'Walnut': ((1, 1, 1), .5, 0, '../../tex/teak_c.jpg', .7, 0), 'Rug': ((.34, .43, .5), .97, 0, '../../tex/linen_c.jpg', .5, 0),
        'SofaCloth': None, 'SofaPillow': None, 'Iron': ((.05, .05, .055), .5, 0, None, 1, 0), 'Lamp': ((1, .95, .85), .6, 0, None, 1, 1)}
parts = {}

def of(mat, col=(1, 1, 1)): return parts.setdefault((mat, tuple(col)), Mesh())
def poly(mat, pts, col=(1, 1, 1)):
    """flat piece, counter-clockwise from the side it is seen; its picture in metres"""
    p = np.array(pts, float); n = np.cross(p[1] - p[0], p[2] - p[0]); a = int(np.argmax(abs(n))); u, v = {0: (2, 1), 1: (0, 2), 2: (0, 1)}[a]; m = (MATS[mat] or (0,) * 4 + (1,))[4]; of(mat, col).poly([tuple(q) for q in p], [(q[u] / m, q[v] / m) for q in p], 20)
def box(mat, lo, hi, col=(1, 1, 1), edge=0, leave=()):
    """leave: sides not to make, as (axis, sign); edge: metres cut off every corner"""
    lo, hi = np.array(lo, float), np.array(hi, float)
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            if (a, s) in leave: continue
            q = []
            for i, k in ((0, 0), (1, 0), (1, 1), (0, 1)): p = np.zeros(3); p[a] = hi[a] if s > 0 else lo[a]; p[b] = hi[b] - edge if i else lo[b] + edge; p[c] = hi[c] - edge if k else lo[c] + edge; q.append(p)
            poly(mat, q if s > 0 else q[::-1], col)
    if not edge: return
    mid = (lo + hi) / 2; half = (hi - lo) / 2; g = lambda s, a: mid + np.array(s) * (half - edge * (np.arange(3) != a))
    def put(q): n = np.cross(q[1] - q[0], q[2] - q[0]); poly(mat, q if n @ (sum(q) / len(q) - mid) > 0 else q[::-1], col)
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for i in (-1, 1):
            for k in (-1, 1): e = [np.zeros(3), np.zeros(3)]; e[0][[a, b, c]] = -1, i, k; e[1][[a, b, c]] = 1, i, k; put([g(e[0], b), g(e[1], b), g(e[1], c), g(e[0], c)])
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1): put([g((i, j, k), a) for a in range(3)])

def room():
    a, b, lo, hi = WIN; t = .2; zs = [-Z, a, b, Z]; ys = [0, lo, hi, H]
    # everything is cut where the window is: a corner in the middle of somebody else's edge lets light points through
    for z0, z1 in zip(zs, zs[1:]): poly('Floor', [(-X, 0, z1), (X, 0, z1), (X, 0, z0), (-X, 0, z0)]); poly('Paint', [(-X, H, z0), (X, H, z0), (X, H, z1), (-X, H, z1)], TRIM)
    for y0, y1 in zip(ys, ys[1:]):
        poly('Paint', [(-X, y0, -Z), (X, y0, -Z), (X, y1, -Z), (-X, y1, -Z)], CLAY); poly('Paint', [(X, y0, Z), (-X, y0, Z), (-X, y1, Z), (X, y1, Z)], WHITE)
        for z0, z1 in zip(zs, zs[1:]):
            poly('Paint', [(X, y0, z0), (X, y0, z1), (X, y1, z1), (X, y1, z0)], WHITE)
            if (z0, y0) != (a, lo): poly('Paint', [(-X, y0, z1), (-X, y0, z0), (-X, y1, z0), (-X, y1, z1)], WHITE)
    for q in ([(-X, lo, b), (-X, lo, a), (-X - t, lo, a), (-X - t, lo, b)][::-1], [(-X, hi, a), (-X, hi, b), (-X - t, hi, b), (-X - t, hi, a)][::-1], [(-X, lo, a), (-X, hi, a), (-X - t, hi, a), (-X - t, lo, a)][::-1], [(-X, hi, b), (-X, lo, b), (-X - t, lo, b), (-X - t, hi, b)][::-1]): poly('Paint', q, TRIM)
    f = .05; x0, x1 = -X - .15, -X - .1
    for z0, z1, y0, y1 in ((a, b, lo, lo + f), (a, b, hi - f, hi), (a, a + f, lo + f, hi - f), (b - f, b, lo + f, hi - f), ((a + b - f) / 2, (a + b + f) / 2, lo + f, hi - f)): box('Paint', (x0, y0, z0), (x1, y1, z1), TRIM)
    box('Paint', (-X, lo - .05, a - .06), (-X + .12, lo, b + .06), TRIM, .006, leave=((0, -1),))
    for lo_, hi_, off in (((-X, 0, -Z), (X, .09, -Z + .015), (2, -1)), ((X - .015, 0, -Z), (X, .09, Z), (0, 1)), ((-X, 0, -Z), (-X + .015, .09, Z), (0, -1)), ((-X, 0, Z - .015), (X, .09, Z), (2, 1))): box('Paint', lo_, hi_, TRIM, leave=(off, (1, -1)))
    box('Rug', (-1.35, 0, -.75), (1.05, .012, .95), leave=((1, -1),))

def table(x, z):
    box('Walnut', (x - .55, .38, z - .3), (x + .55, .42, z + .3), edge=.006); box('Walnut', (x - .45, .15, z - .22), (x + .45, .17, z + .22), edge=.004)
    for i in (-1, 1):
        for k in (-1, 1): box('Walnut', (x + i * .48 - .025, 0, z + k * .24 - .025), (x + i * .48 + .025, .38, z + k * .24 + .025), leave=((1, 1), (1, -1)))
    box('Paint', (x - .3, .42, z - .1), (x - .06, .45, z + .08), (.12, .3, .36), .003, leave=((1, -1),)); box('Paint', (x - .28, .45, z - .09), (x - .08, .475, z + .07), (.75, .68, .5), .003, leave=((1, -1),))
    of('Paint', (.75, .74, .7)).lathe([(0, .424), (.06, .424), (.085, .46), (.1, .5), (.094, .5), (.075, .462), (.05, .435), (0, .435)], 20, caps=False); move(('Paint', (.75, .74, .7)), x + .28, 0, z)

def move(key, x, y, z): parts[key].tris = [([(p[0] + x, p[1] + y, p[2] + z) for p in t[0]], *t[1:]) for t in parts[key].tris]

def shelf():
    x0, x1, z0, z1, h = X - .33, X - .004, -1.5, -.3, 1.9
    for z in (z0, z1 - .03): box('Walnut', (x0, 0, z), (x1, h, z + .03), edge=.003)
    box('Walnut', (X - .02, .1, z0 + .03), (X - .004, h - .03, z1 - .03)); ys = [.08, .5, .9, 1.28, 1.64, h - .03]; rng = np.random.default_rng(4)
    for y in ys: box('Walnut', (x0 + .01, y, z0 + .03), (X - .02, y + .03, z1 - .03), edge=.003)
    tones = [(.55, .14, .1), (.1, .2, .3), (.7, .62, .45), (.16, .27, .18), (.5, .33, .12), (.3, .3, .32)]
    for n, y in enumerate(ys[:-1]):
        z = z0 + .06
        while z < z1 - .5 + .09 * n: w = rng.uniform(.025, .05); t = rng.uniform(.2, .29); box('Paint', (x0 + .05 + rng.uniform(0, .03), y + .03, z), (x0 + .24, y + .03 + t, z + w), tones[rng.integers(len(tones))], leave=((1, -1),)); z += w + .002

def lamps():
    shade = [(.03, 0), (.06, .0), (.19, -.17), (.184, -.17), (.055, -.008), (.0, -.008)]
    for x, y, z, name in ((0, 1.85, .15, 'pendant'), (-1.75, 1.55, -1.5, 'standing')):
        m = Mesh(); m.lathe(shade[::-1], 24, caps=False, crease=60); g = Mesh(); g.lathe([(0, -.13), (.03, -.12), (.045, -.09), (.03, -.055), (0, -.045)], 12, caps=False)
        for mat, k in (('Iron', m), ('Lamp', g)): of(mat).tris += [([(p[0] + x, p[1] + y, p[2] + z) for p in t[0]], *t[1:]) for t in k.tris]
    of('Iron').rod((0, 1.85, .15), (0, H, .15), .006, .006, 6); of('Iron').rod((-1.75, .03, -1.5), (-1.75, 1.55, -1.5), .011, .011, 8); m = Mesh(); m.lathe([(0, .0), (.14, .0), (.14, .02), (0, .03)], 24, caps=False); of('Iron').tris += [([(p[0] - 1.75, p[1], p[2] - 1.5) for p in t[0]], *t[1:]) for t in m.tris]

def sofa(x, z):
    """the library's own, as it is: {material: positions, normals, uv, colours, corners}"""
    j, b = glb.load(SOFA); out = {}
    for p in j['meshes'][0]['primitives']: A = p['attributes']; r = lambda k: light_bake.real(j, b, A[k]); out[j['materials'][p['material']]['name']] = r('POSITION') + [x, 0, z], r('NORMAL'), r('TEXCOORD_0'), r('COLOR_0')[:, :3], light_bake.read(j, b, p['indices'])[:, 0]
    return out, {m['name']: m for m in j['materials']}

def save(path):
    room(); table(0, .15); shelf(); lamps(); have, mats = sofa(0, -1.45); images, prims, listed, data, views, acc = [], [], [], bytearray(), [], []
    def put(v, kind, **more): data.extend(b'\0' * (-len(data) % 4)); views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': v.nbytes}); data.extend(v.tobytes()); acc.append({'bufferView': len(views) - 1, 'componentType': 5125 if v.dtype == np.uint32 else 5126, 'count': len(v), 'type': kind, **more}); return len(acc) - 1
    def picture(uri):
        if uri not in images: images.append(uri)
        return {'index': images.index(uri)}
    for name, m in MATS.items():
        rows, I, n = [], [], 0
        if name in have: p, nr, uv, c, i = have[name]; rows.append(np.c_[p, nr, uv, c]); I.append(i.astype(np.uint32)); n = len(p)
        for (k, col), q in parts.items():
            if k != name: continue
            v, i = q.build(); rows.append(np.c_[v, np.tile(col, (len(v), 1))]); I.append(i.astype(np.uint32) + n); n += len(v)
        V = np.concatenate(rows); V[:, :3] = V[:, :3].round(5); V = V.astype('<f4'); I = np.concatenate(I)
        prims.append({'attributes': {'POSITION': put(V[:, :3], 'VEC3', min=V[:, :3].min(0).tolist(), max=V[:, :3].max(0).tolist()), 'NORMAL': put(V[:, 3:6], 'VEC3'), 'TEXCOORD_0': put(V[:, 6:8], 'VEC2'), 'COLOR_0': put(V[:, 8:], 'VEC3')}, 'indices': put(I, 'SCALAR'), 'material': len(listed)})
        if m is None: w = {**mats[name], 'pbrMetallicRoughness': {**mats[name]['pbrMetallicRoughness'], 'baseColorTexture': picture('../../tex/linen_c.jpg')}}
        else:
            r = {'baseColorFactor': [*m[0], 1], 'roughnessFactor': m[1], 'metallicFactor': m[2]}; w = {'name': name, 'pbrMetallicRoughness': r}
            if m[3]: r['baseColorTexture'] = picture(m[3])
            if m[5]: w['emissiveFactor'] = [1, .8, .5]
        listed.append(w)
    webp = [u.endswith('.webp') for u in images]; tex = [{'sampler': 0, **({'extensions': {'EXT_texture_webp': {'source': i}}} if w else {'source': i})} for i, w in enumerate(webp)]
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/buildings/rooms/light_room.py'}, 'extensionsUsed': ['EXT_texture_webp'], 'extensionsRequired': ['EXT_texture_webp'], 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'light_room', 'mesh': 0}], 'meshes': [{'name': 'light_room', 'primitives': prims}], 'materials': listed,
         'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}], 'images': [{'uri': u} for u in images], 'textures': tex, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(data)}]}
    glb.save(path, j, bytes(data)); print(sum(acc[p['indices']]['count'] for p in prims) // 3, 'triangles')

WARM = (1, .72, .42)
JOB = {'in': 'light_room_raw.glb', 'out': 'light_room.glb', 'size': 512, 'samples': 384, 'sky_samples': 1536, 'clear': ['Lamp'], 'sets': {
    'day': {'top': 4, 'sky': {'top': (1.9, 2.5, 3.5), 'horizon': (3.4, 3.6, 3.8), 'below': (1.1, 1.05, .9)}, 'lights': [{'kind': 'sun', 'to': (-1, .78, .22), 'color': (1, .9, .74), 'intensity': 9, 'degrees': 1.5}], 'glow': {'Lamp': (0, 0, 0)}},
    'night': {'top': 4, 'sky': {'top': (.012, .018, .04), 'horizon': (.03, .035, .05), 'below': (.01, .01, .012)}, 'lights': [{'kind': 'point', 'at': (0, 1.76, .15), 'radius': .07, 'color': WARM, 'intensity': 2.6}, {'kind': 'point', 'at': (-1.75, 1.46, -1.5), 'radius': .07, 'color': WARM, 'intensity': 1.5}], 'glow': {'Lamp': (0, 0, 0)}}}}

if __name__ == '__main__':
    raw = DIR + JOB['in']; save(raw)
    try: light_bake.bake(JOB, DIR, draft='--draft' in sys.argv)
    finally: os.remove(raw)
    subprocess.run([sys.executable, ROOT + '/tools/bake.py', DIR + JOB['out']], check=True)
