#!/usr/bin/env python3
"""Door sills that stand still under the swinging leaves of styles/taiwan/lowpoly/doors/ (#442): worn stone step, painted steel sill.
  python3 tools/buildings/townhouse/door_sills.py      needs numpy; writes, bakes and lists them in index.json
Made for an opening 1.4 m wide (scale x by 1.2 / 1.4 for the narrow door). Origin on the floor in the middle of the opening, +z is the street.
The back 5.5 cm is a rebate 1.6 cm high: the leaves start 2 cm above the floor, so a shut leaf stands on it, against the step, and opens inwards.
30 triangles: no underside. Vertex colours are linear RGBA8 (wear, rust, damp), not lighting."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..'); sys.path.append(os.path.join(ROOT, 'tools'))
from base import glb
import bake

OUT = os.path.join(ROOT, 'styles/taiwan/lowpoly'); W, D, STEP, REBATE = .7, .1, -.045, .016     # half width, half depth, where the rebate starts, its height
WEAR = (-W, -.3, .34, W)                                                                          # columns of the tread; feet wear the part between the middle two

def linear(c):
    c = np.clip(np.array(c, float) / 255, 0, 1); return [int(v) for v in np.rint(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) * 255)] + [255]

class Sill:
    def __init__(self): self.P, self.N, self.C = [], [], []
    def fan(self, *corners):
        """convex polygon of (point, colour), counter-clockwise seen from outside"""
        for i in range(1, len(corners) - 1):
            t = [corners[0], corners[i], corners[i + 1]]; n = np.cross(np.subtract(t[1][0], t[0][0]), np.subtract(t[2][0], t[0][0])); n = n / np.linalg.norm(n)
            for p, c in t: self.P.append(p); self.N.append(n); self.C.append(linear(c))
    def save(self, name, material, rough):
        P, N, C = np.array(self.P, '<f4'), np.array(self.N, '<f4'), np.array(self.C, 'u1'); I = np.arange(len(P), dtype='<u2'); views, off, raw = [], 0, b''
        for i, b in enumerate((P.tobytes(), N.tobytes(), C.tobytes(), I.tobytes())):
            views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), 'target': 34963 if i == 3 else 34962}); raw += glb.pad(b); off = len(raw)
        A = lambda v, k, t, **more: {'bufferView': v, 'componentType': k, 'count': len(P), 'type': t, **more}
        glb.save(f'{OUT}/doors/{name}.glb', {'asset': {'version': '2.0', 'generator': 'meshmoor tools/buildings/townhouse/door_sills.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
            'nodes': [{'mesh': 0, 'name': name}], 'materials': [{'name': material, 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': rough}}],
            'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2}, 'indices': 3, 'material': 0}]}],
            'accessors': [A(0, 5126, 'VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()), A(1, 5126, 'VEC3'), A(2, 5121, 'VEC4', normalized=True), A(3, 5123, 'SCALAR')],
            'bufferViews': views, 'buffers': [{'byteLength': off}]}, raw)
        return {'tris': len(P) // 3, 'size': [round(float(v), 2) for v in np.ptp(P, 0)]}

def sill(top, lip, nose, hollow, c):
    """top: height of the tread; lip: height of the front face; nose: z where the slope reaches the tread; hollow: how deep the tread is worn
    c: colours by place. Two-item ones are (by the jamb, where feet go)"""
    m = Sill(); y = (top, top - hollow, top - hollow * .8, top); s = (0, 1, 1, 0); shade = lambda k, i, d=0: tuple(v + d for v in c[k][s[i]])
    front = [((x, y[i], nose), shade('nose', i, (0, 0, -6, -9)[i])) for i, x in enumerate(WEAR)]; back = [((x, y[i], STEP), shade('tread', i, (-5, 0, 3, 0)[i])) for i, x in enumerate(WEAR)]
    a, b = ((-W, lip, D), c['lip'][0]), ((W, lip, D), c['lip'][1]); g0, g1 = ((-W, 0, D), c['ground']), ((W, 0, D), c['ground'])
    r0, r1 = ((-W, REBATE, STEP), c['corner']), ((W, REBATE, STEP), c['corner']); e0, e1 = ((-W, REBATE, -D), c['rebate']), ((W, REBATE, -D), c['rebate']); f0, f1 = ((-W, 0, -D), c['ground']), ((W, 0, -D), c['ground'])
    m.fan(g0, g1, b, a)                                                     # front
    m.fan(a, b, front[2], front[1]); m.fan(a, front[1], front[0]); m.fan(b, front[3], front[2])      # slope
    for i in range(3): m.fan(front[i], front[i + 1], back[i + 1], back[i])  # tread
    m.fan(r1, r0, back[1], back[2]); m.fan(r0, back[0], back[1]); m.fan(r1, back[2], back[3])        # step down to the rebate
    m.fan(r0, r1, e1, e0); m.fan(f1, f0, e0, e1)
    for q in ((g1, f1, e1, r1, back[3], front[3], b), (f0, g0, a, front[0], back[0], r0, e0)): m.fan(*ends(q))
    return m

def ends(q):
    """start the fan of an end at the corner under the step: from there every other corner can be seen"""
    i = next(i for i, (p, _) in enumerate(q) if p[1] == REBATE and p[2] == STEP); return q[i:] + q[:i]

STONE = {'ground': (74, 73, 64), 'lip': ((122, 118, 106), (114, 112, 99)), 'nose': ((120, 116, 103), (192, 187, 174)), 'tread': ((98, 95, 84), (168, 163, 151)),
         'corner': (62, 60, 54), 'rebate': (104, 100, 91)}
STEEL = {'ground': (84, 58, 40), 'lip': ((92, 84, 72), (104, 74, 52)), 'nose': ((86, 98, 95), (176, 178, 170)), 'tread': ((80, 91, 88), (132, 138, 132)),
         'corner': (50, 47, 42), 'rebate': (82, 84, 78)}

if __name__ == '__main__':
    f = f'{OUT}/index.json'; raw = open(f, encoding='utf8').read(); ix = json.loads(raw); items = ix['categories']['doors']['items']
    for n, zh, mat, rough, m in (('door_sill_stone', '大門門檻（石階）', 'stone', .9, sill(.045, .03, .082, .005, STONE)),
                                 ('door_sill_steel', '大門門檻（鐵檻）', 'painted_steel', .6, sill(.032, .006, .05, .0015, STEEL))):
        items[n] = {'zh': zh, 'file': f'doors/{n}.glb', **m.save(n, mat, rough)}; p = f'{OUT}/doors/{n}.glb'; bake.bake(p, p); print(n, items[n], os.path.getsize(p), 'bytes')
    open(f, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
