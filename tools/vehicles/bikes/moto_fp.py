"""The gloved hands that ride a motorcycle, seen from the saddle. The machine itself (moto_cockpit, sportbike) is sportbike.py.
  characters/hands_glove_ride.glb   nodes: hand_l, hand_r in leather gloves and jacket sleeves, on the grips; origins on the steering axis too
  python3 tools/vehicles/bikes/moto_fp.py     needs numpy
Metres, y up, nose to +z, origin on the ground, the rider's right is -x: the frame of vehicles/scooter.glb, grips at its grips."""
import math, os, sys, numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..')
sys.path.insert(0, os.path.join(ROOT, 'tools/people/hands')); sys.path.append(os.path.join(ROOT, 'tools'))
from base import glb
from base.mesh import Mesh
import hand_grips as hg

GRIP = np.array([.245, .945, .42]); PIVOT = np.array([0, .93, .50])
#        colour (sRGB), metal, rough, alpha
MATS = {'leather': ('141416', 0, .55, 1), 'armor': ('2b2d31', .3, .35, 1), 'jacket': ('202226', 0, .85, 1)}

class Node:
    def __init__(s, origin=(0, 0, 0)): s.o = np.array(origin, float); s.m = {}
    def __getitem__(s, k): return s.m.setdefault(k, Mesh())

def ellipsoid(M, c, r, n=10, m=6, R=None):
    R = np.eye(3) if R is None else R
    P = [[tuple(np.array(c) + R @ (np.array(r) * [math.cos(v) * math.sin(u), math.sin(v), math.cos(v) * math.cos(u)])) for u in np.linspace(0, 2 * math.pi, n + 1)] for v in np.linspace(-math.pi / 2, math.pi / 2, m + 1)]
    M.grid(P, None, 60)

def hand(side):
    """side +1: the rider's left (+x); the right one is hands_human_grip turned round, so that the thumb is inside"""
    j, buf, V, N, at = hg.read(hg.OUT + 'hands_human_grip.glb')
    a = j['accessors'][j['meshes'][0]['primitives'][0]['indices']]; v = j['bufferViews'][a['bufferView']]
    I = np.frombuffer(buf, {5123: '<u2', 5125: '<u4'}[a['componentType']], a['count'], v.get('byteOffset', 0)).astype(int).reshape(-1, 3)
    z = V[:, 2]
    fat = np.interp(z, [-.14, .000, .015, .045, .06, .20, .34], [.0028, .0030, .0075, .0065, .009, .014, .008])   # glove, cuff, sleeve
    fold = np.where(z > .07, .0028 * np.sin(z * 150 + V[:, 0] * 90) * np.sin(z * 61 + V[:, 1] * 70), 0)
    V = V + N * (fat + fold)[:, None]
    zc = V[I, 2].mean(1); node = Node(PIVOT)
    flip = np.array([-1., 1, -1]); wrist = GRIP * [-1, 1, 1] - np.array([0, -.038, .088]) - [0, 0, 0]
    swing = lambda P: P + np.stack([np.zeros(len(P)), np.clip(P[:, 2] - .02, 0, None) * .28, np.zeros(len(P))], 1)   # the forearm rises to the elbow
    W = swing(V) * flip + wrist
    out = np.clip(V[:, 2] - .02, 0, None) * .30; W[:, 0] -= out                                                    # and goes out from the body
    if side > 0: W = W * [-1, 1, 1]
    for tri, m in zip(I, zc):
        mat = 'leather' if m < .045 else 'jacket'
        p = [tuple(W[i]) for i in (tri if side < 0 else tri[::-1])]
        node[mat].poly(p, None, 55)
    def put(p):
        q = np.array(p) * flip + wrist
        return q * [-1, 1, 1] if side > 0 else q
    # knuckle guard and finger pads, cuff strap
    for name, (x, zz) in {n: hg.plan(*pts[0]) for n, pts in hg.FINGERS.items()}.items():
        near = V[np.hypot(V[:, 0] - x, V[:, 2] - zz) < .012]; top = near[:, 1].max()
        ellipsoid(node['armor'], put((x, top - .002, zz)), (.0105, .0085, .017), 10, 5)
    ring = V[np.abs(V[:, 2] - .022) < .008]; c = ring.mean(0); rx, ry = (ring.max(0) - ring.min(0))[:2] / 2 + .002
    for zz0, zz1, k in ((.014, .032, 1.03),):
        P = [[tuple(put((c[0] + rx * k * math.cos(t), c[1] + ry * k * math.sin(t), zz))) for t in np.linspace(0, 2 * math.pi, 25)] for zz in (zz0, zz1)]
        node['armor'].grid(P, None, 60)
    return node

def save(path, nodes):
    lin = lambda h: [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/vehicles/bikes/moto_fp.py'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': []}
    blob = bytearray(); mats = {}
    def view(b, target):
        j['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(b), 'target': target}); blob.extend(b + b'\0' * (-len(b) % 4)); return len(j['bufferViews']) - 1
    def acc(arr, ct, typ, target, **k):
        j['accessors'].append({'bufferView': view(arr.tobytes(), target), 'componentType': ct, 'count': len(arr), 'type': typ, **k}); return len(j['accessors']) - 1
    total = 0
    for name, node in nodes.items():
        prims = []
        for mat, mesh in node.m.items():
            if not mesh.tris: continue
            if mat not in mats:
                col, metal, rough, alpha = MATS[mat]; m = {'name': mat, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': lin(col) + [alpha], 'metallicFactor': metal, 'roughnessFactor': rough}}
                if alpha < 1: m['alphaMode'] = 'BLEND'
                mats[mat] = len(j['materials']); j['materials'].append(m)
            V, I = mesh.build(); P = (V[:, :3] - node.o).astype('<f4'); total += len(I) // 3
            prims.append({'attributes': {'POSITION': acc(P, 5126, 'VEC3', 34962, min=P.min(0).tolist(), max=P.max(0).tolist()), 'NORMAL': acc(V[:, 3:6].copy(), 5126, 'VEC3', 34962)},
                          'indices': acc(I, 5123 if I.dtype == np.uint16 else 5125, 'SCALAR', 34963), 'material': mats[mat]})
        j['scenes'][0]['nodes'].append(len(j['nodes'])); j['meshes'].append({'name': name, 'primitives': prims})
        j['nodes'].append({'name': name, 'mesh': len(j['meshes']) - 1, 'translation': node.o.tolist()})
    j['buffers'] = [{'byteLength': len(blob)}]
    glb.save(path, j, bytes(blob))
    print(os.path.basename(path), total, 'triangles', os.path.getsize(path) // 1024, 'KB')

if __name__ == '__main__':
    S = os.path.join(ROOT, 'styles/modern/realistic/')
    save(S + 'characters/hands_glove_ride.glb', {'hand_l': hand(1), 'hand_r': hand(-1)})
