"""The undead hands on the grips of a motorcycle: styles/modern/realistic/characters/hands_zombie_ride.glb
  python3 tools/cars/ride_zombie.py && python3 tools/bake.py styles/modern/realistic/characters/hands_zombie_ride.glb          needs numpy
hands_zombie closed around a handle (hands_human_grip of tools/people/hands/hand_grips.py) and hung where hands_glove_ride has its hands: nodes hand_l and hand_r,
origins on the steering axis, the frame of moto_cockpit.glb. The skin is the picture of hands_zombie, so the two always look alike."""
import json, os, struct, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from moto_fp import GRIP, PIVOT, hg

NAME = 'hands_zombie_ride'


def closed():
    """both hands are the same mesh, point for point. The fingers of the undead one are bent already, and bending them again tears them:
    from the wrist on it takes the closed living hand, and keeps its own arm, torn cuff and skin"""
    j, body, V, _, at = hg.read(hg.OUT + 'hands_zombie.glb'); _, _, P, _, _ = hg.read(hg.OUT + 'hands_human_grip.glb')
    k = np.clip((V[:, 2] + .012) / .024, 0, 1)[:, None]; P = P * (1 - k) + V * k
    def acc(i, t):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
        return np.frombuffer(body, t, a['count'] * dict(SCALAR=1, VEC2=2)[a['type']], v.get('byteOffset', 0) + a.get('byteOffset', 0))
    p = j['meshes'][0]['primitives'][0]
    F = acc(p['indices'], {5123: '<u2', 5125: '<u4'}[j['accessors'][p['indices']]['componentType']]).reshape(-1, 3)
    return j, P, normals(P, V, F), acc(at['TEXCOORD_0'], '<f4').reshape(-1, 2), F


def normals(P, V, F):
    """the files keep theirs in single bytes, so they are made anew; points that lie together in the open hand share one, or the seams of the picture show"""
    _, one = np.unique(np.round(V, 5), axis=0, return_inverse=True); one = one.ravel(); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); S = np.zeros((one.max() + 1, 3))
    for i in range(3): np.add.at(S, one[F[:, i]], n)
    l = np.linalg.norm(S, axis=1, keepdims=True); return np.where(l > 0, S / np.maximum(l, 1e-12), [0, 1, 0])[one]


def hang(P, M, F, side):
    """as `hand` in moto_fp.py: turned round, the forearm rising and going out to the elbow. side +1 is the rider's left (+x)"""
    far = np.clip(P[:, 2] - .02, 0, None)
    W = (P + np.stack([0 * far, far * .28, 0 * far], 1)) * [-1, 1, -1] + GRIP * [-1, 1, 1] - [0, -.038, .088]
    W[:, 0] -= far * .30; D = M * [-1, 1, -1]
    if side > 0: W, D, F = W * [-1, 1, 1], D * [-1, 1, 1], F[:, ::-1]
    return (W - PIVOT).astype('<f4'), D.astype('<f4'), F.astype('<u2')


def save():
    src, P, M, UV, F = closed(); blob = bytearray(); views, accs, meshes, nodes = [], [], [], []
    def put(a, ctype, kind, target, **more):
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=target)); blob.extend(a.tobytes()); blob.extend(b'\0' * (-len(blob) % 4))
        accs.append(dict(bufferView=len(views) - 1, componentType=ctype, count=a.size if kind == 'SCALAR' else len(a), type=kind, **more)); return len(accs) - 1
    uv = put(UV.astype('<f4'), 5126, 'VEC2', 34962)
    for name, side in (('hand_l', 1), ('hand_r', -1)):
        W, D, I = hang(P, M, F, side)
        meshes.append(dict(name=name, primitives=[dict(attributes=dict(POSITION=put(W, 5126, 'VEC3', 34962, min=W.min(0).tolist(), max=W.max(0).tolist()), NORMAL=put(D, 5126, 'VEC3', 34962), TEXCOORD_0=uv), indices=put(I, 5123, 'SCALAR', 34963), material=0)]))
        nodes.append(dict(name=name, mesh=len(meshes) - 1, translation=PIVOT.tolist()))
    j = dict(asset=dict(version='2.0', generator='meshmoor tools/cars/ride_zombie.py'), scene=0, scenes=[dict(nodes=[0, 1])], nodes=nodes, meshes=meshes, materials=src['materials'],
             textures=src['textures'], images=src['images'], accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(blob))])
    if 'samplers' in src: j['samplers'] = src['samplers']
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    open(f'{hg.OUT}{NAME}.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(blob)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(blob), b'BIN\0') + bytes(blob))
    print(NAME, 2 * len(F), 'triangles', len(blob) // 1024, 'KB')


if __name__ == '__main__': save()
