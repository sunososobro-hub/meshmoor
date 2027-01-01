"""Parts of a suspension bridge for people or a single lane, as they stand all over Taiwan: a concrete tower, and the rod its cables are laid out of.
  python3 tools/props/street/suspension_bridge.py          needs numpy; then tools/bake.py on the two files. All shapes are written here, nothing is imported
Tower: metres, +y up, the foot of its columns at y 0 and 1 m of footing below, for uneven ground. The way over the bridge runs along z between the columns.
  The game stretches it: x until the columns stand beside its deck, y until the saddles are high enough. The cables lie on the points `cable` in extras.sockets.
Rod: stands from y 0 to 1 with radius 1, open at both ends: one stretch of a cable, laid from place to place (partmoor `cables`, rodMatrix)."""
import json, math, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.append(os.path.join(ROOT, 'tools'))
from base import glb
from base.mesh import Mesh
STYLE = os.path.join(ROOT, 'styles/modern/realistic'); PICTURES = '../../../../base/textures/surface/'
TILE = 3.0                       # metres that one picture covers
HEIGHT, APART = 20.0, 4.0        # of the saddles over the foot; between the middles of the columns
lin = lambda h: [(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))]

class Parts(Mesh):
    """Mesh with a colour for every shape"""
    def __init__(s): super().__init__(); s.colours = []
    def paint(s, colour): s.colours += [lin(colour)] * (len(s.tris) - len(s.colours))
    def save(s, path, name, material, pictures, sockets=None):
        cols = {}                # build() welds by place, normal and uv: the colour goes by the triangle, so one mesh per colour
        for t, c in zip(s.tris, s.colours): cols.setdefault(tuple(c), []).append(t)
        V, I, C, at = [], [], [], 0
        for c, tris in cols.items():
            m = Mesh(); m.tris = tris; v, i = m.build(); V.append(v); I.append(i.astype(np.uint32) + at); C.append(np.tile(np.float32(c), (len(v), 1))); at += len(v)
        V, I, C = np.vstack(V), np.concatenate(I).astype(np.uint16), np.vstack(C)
        blobs = [V[:, :3], V[:, 3:6], V[:, 6:], C.astype(np.float32), I]; views, buf = [], b''
        for k, b in enumerate(blobs): views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': b.nbytes, 'target': 34963 if k == 4 else 34962}); buf += b.tobytes(); buf += b'\0' * (-len(buf) % 4)
        acc = [{'bufferView': k, 'componentType': 5126, 'count': len(V), 'type': t} for k, t in enumerate(('VEC3', 'VEC3', 'VEC2', 'VEC3'))] + [{'bufferView': 4, 'componentType': 5123, 'count': len(I), 'type': 'SCALAR'}]
        lo, hi = V[:, :3].min(0), V[:, :3].max(0); acc[0].update(min=lo.tolist(), max=hi.tolist())
        look = {'name': name, 'pbrMetallicRoughness': {**({'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 2}} if pictures else {}), **material}}
        if pictures: look['normalTexture'] = {'index': 1}
        node = {'mesh': 0, 'name': name, **({'extras': {'sockets': sockets}} if sockets else {})}
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/props/street/suspension_bridge.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [node],
             'materials': [look], **({'images': [{'uri': PICTURES + f} for f in pictures], 'textures': [{'source': k, 'sampler': 0} for k in range(3)],
             'samplers': [{'wrapS': 10497, 'wrapT': 10497, 'magFilter': 9729, 'minFilter': 9987}]} if pictures else {}),
             'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2, 'COLOR_0': 3}, 'indices': 4, 'material': 0}]}],
             'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
        glb.save(path, j, buf); print(f'{name}: {len(I) // 3} triangles, {len(V)} vertices, box {lo.round(2)} {hi.round(2)}')
        return {'tris': len(I) // 3, 'size': [round(float(v), 2) for v in hi - lo]}

def shaft(m, x, z, rings, cut=.12, seed=0.):
    """A square post with its edges cut off. rings: [(y, half across x, half along z)] from below"""
    def ring(y, a, b):
        c = min(cut, a * .4, b * .4); P = [(-a + c, b), (a - c, b), (a, b - c), (a, -b + c), (a - c, -b), (-a + c, -b), (-a, -b + c), (-a, b - c)]
        return [(x + p, y, z + q) for p, q in P + P[:1]]
    P = [ring(*r) for r in rings]; around = [0.]
    for k in range(8): around.append(around[-1] + math.dist(P[0][k], P[0][k + 1]))
    up = [rings[0][0]]
    for (y0, a0, b0), (y1, a1, b1) in zip(rings, rings[1:]): up.append(up[-1] + math.hypot(y1 - y0, a1 - a0))
    m.grid(P, [[(u / TILE + seed, v / TILE) for u in around] for v in up], 25, True)
    top = P[-1][:8]; m.poly(top, [(p[0] / TILE, p[2] / TILE) for p in top], 25)

def beam(m, half, top, deep, rise, z, n=10):
    """Between the columns: flat above, an arch below. rise: how much higher its underside is in the middle than at the columns"""
    X = [half * (2 * i / n - 1) for i in range(n + 1)]; low = [top - deep - rise * (abs(x) / half) ** 2.6 for x in X]; uv = lambda x, y: (x / TILE, y / TILE)
    for i in range(n):
        a, b, la, lb = X[i], X[i + 1], low[i], low[i + 1]
        m.poly([(a, la, z), (b, lb, z), (b, top, z), (a, top, z)], [uv(a, la), uv(b, lb), uv(b, top), uv(a, top)], 25)
        m.poly([(b, lb, -z), (a, la, -z), (a, top, -z), (b, top, -z)], [uv(b, lb), uv(a, la), uv(a, top), uv(b, top)], 25)
        m.poly([(a, la, -z), (b, lb, -z), (b, lb, z), (a, la, z)], [uv(a, -z), uv(b, -z), uv(b, z), uv(a, z)], 35)
    m.poly([(-half, top, z), (half, top, z), (half, top, -z), (-half, top, -z)], [uv(-half, z), uv(half, z), uv(half, -z), uv(-half, -z)], 25)

def tower():
    m = Parts(); h = HEIGHT; wide = lambda y: .62 - .2 * y / h; long = lambda y: .78 - .26 * y / h
    for s in (-1, 1):
        x = s * APART / 2
        shaft(m, x, 0, [(-1, 1.0, 1.15), (.55, 1.0, 1.15), (.7, .85, 1.0), (.95, .85, 1.0), (1.1, .7, .86)], .1, .13 * s); m.paint('#dedcd6')
        rings = [(1.1, wide(0), long(0))]
        for y in (h * .3, h * .715, h * .935):                                  # bands around the shaft
            a, b = wide(y), long(y); rings += [(y - .22, a, b), (y - .14, a + .07, b + .07), (y + .14, a + .07, b + .07), (y + .22, a, b)]
        shaft(m, x, 0, rings + [(h - .75, wide(h), long(h))], .12, .37 * s); m.paint('#ffffff')
        shaft(m, x, 0, [(h - .75, .44, .54), (h - .66, .54, .64), (h - .42, .54, .64)], .08); m.paint('#ecebe6')
        # the saddle the cable lies in: a low steel block, hollow along the way of the bridge
        for side in (-1, 1): shaft(m, x + side * .17, 0, [(h - .42, .06, .42), (h - .2, .06, .4), (h + .12, .05, .16)], .02)
        shaft(m, x, 0, [(h - .42, .12, .44), (h - .24, .12, .36), (h - .08, .12, .08)], .02); m.paint('#6d7478')
    inner = APART / 2 - .3
    beam(m, inner, h * .952, .75, .7, .34); beam(m, inner, h * .74, .6, .9, .38); m.paint('#f6f5f1')
    return m

def cable():
    m = Parts(); k = 6; P = [[(math.sin(2 * math.pi * i / k), y, math.cos(2 * math.pi * i / k)) for i in range(k + 1)] for y in (0, 1)]
    m.grid(P, [[(i / k, y) for i in range(k + 1)] for y in (0, 1)], 80, True); m.paint('#aeb4b6'); return m

PIECES = {
    'suspension_tower': ('吊橋橋塔', tower, {'metallicFactor': 1, 'roughnessFactor': 1}, ('concrete_c.jpg', 'concrete_n.jpg', 'concrete_orm.jpg'),
                         {'cable': [[-APART / 2, HEIGHT, 0], [APART / 2, HEIGHT, 0]]}, '混凝土門形塔，兩柱中心相距 4 m、鞍座高 20 m，橋沿 z 穿過；遊戲可以拉寬拉高，纜繩放在 sockets 的 cable'),
    'steel_cable': ('鋼纜（一段）', cable, {'metallicFactor': .6, 'roughnessFactor': .5}, None,   # galvanized steel a few centimetres thick: nothing to see on it that a picture could show
                   
                    None, '直立、半徑 1、高 1，兩端不封；照粗細和長度拉成主纜、吊索、斜纜（partmoor cables 的 rodMatrix）'),
}
if __name__ == '__main__':
    index = os.path.join(STYLE, 'index.json'); data = json.load(open(index, encoding='utf8'))
    for name, (zh, make, material, pictures, sockets, note) in PIECES.items():
        info = make().save(os.path.join(STYLE, 'street', name + '.glb'), name, material, pictures, sockets)
        data['categories']['street']['items'][name] = {'zh': zh, 'file': f'street/{name}.glb', **info, 'parts': [], 'note': note}
    with open(index, 'w', encoding='utf8') as f: json.dump(data, f, ensure_ascii=False, indent=1); f.write('\n')
