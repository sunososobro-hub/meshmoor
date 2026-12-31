"""Work gloves (cotton knit, rubber-dipped palm) over the living first person hands (tiecuo #498): hands_human*.glb -> hands_glove_work*.glb.
  python3 tools/people/hands/hand_gloves.py      needs numpy, pillow
The hand is puffed out along its normals (finger details are lost under the knit), the forearm stays bare skin. Which point is palm, finger or
wrist is read from the open hand: every shape has the same points in the same order."""
import io, json, os, struct, numpy as np
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../styles/modern/realistic/characters/')
NAMES = ['', '_grip', '_trigger', '_support']
COTTON, RUBBER, CUFF = (205, 199, 184), (150, 52, 38), (188, 182, 168)

def read(path):
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); body = b[28 + n:]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = dict(SCALAR=1, VEC2=2, VEC3=3)[a['type']]
        t = {5120: np.int8, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a['componentType']]
        x = np.frombuffer(body, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k).astype(float)
        return x / 127 if a.get('normalized') and t == np.int8 else x / 65535 if a.get('normalized') and t == np.uint16 else x
    p = j['meshes'][0]['primitives'][0]; at = p['attributes']
    return acc(at['POSITION']), acc(at['NORMAL']), acc(at['TEXCOORD_0']), acc(p['indices']).astype(int).reshape(-1, 3)

def knit(colour, rows, seed):
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:256, 0:256]
    rib = 1 + rows * np.sin(y * 2 * np.pi / 4) * np.cos(x * 2 * np.pi / 6)
    dirt = np.array(Image.fromarray((rng.random((9, 9)) * 255).astype(np.uint8)).resize((256, 256), Image.BICUBIC)) / 255
    I = np.array(colour) * (rib * (1 + .06 * (rng.random((256, 256)) - .5)) * (.86 + .18 * dirt))[..., None]
    out = io.BytesIO(); Image.fromarray(I.clip(0, 255).astype(np.uint8)).save(out, 'PNG', optimize=True); return out.getvalue()

def write(path, prims, pictures):
    j = dict(asset=dict(version='2.0', generator='meshmoor tools/people/hands/hand_gloves.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name='hand', mesh=0)],
             meshes=[dict(name='person', primitives=[])], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987)], accessors=[], bufferViews=[])
    body = bytearray()
    def view(raw):
        j['bufferViews'].append(dict(buffer=0, byteOffset=len(body), byteLength=len(raw))); body.extend(raw); body.extend(b'\0' * (-len(body) % 4)); return len(j['bufferViews']) - 1
    def acc(a, ct, ty, **more):
        j['accessors'].append(dict(bufferView=view(a.tobytes()), componentType=ct, count=len(a), type=ty, **more)); return len(j['accessors']) - 1
    for name, rough, picture in pictures:
        i = len(j['images']); j['images'].append(picture if isinstance(picture, dict) else dict(mimeType='image/png', bufferView=view(picture))); j['textures'].append(dict(source=i, sampler=0))
        j['materials'].append(dict(name=name, doubleSided=True, pbrMetallicRoughness=dict(baseColorTexture=dict(index=i), metallicFactor=0, roughnessFactor=rough)))
    for m, (P, N, U, T) in enumerate(prims):
        P = P.astype('<f4')
        j['meshes'][0]['primitives'].append(dict(material=m, attributes=dict(POSITION=acc(P, 5126, 'VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()),
            NORMAL=acc(N.astype('<f4'), 5126, 'VEC3'), TEXCOORD_0=acc(U.astype('<f4'), 5126, 'VEC2')), indices=acc(T.astype('<u2').reshape(-1), 5123, 'SCALAR')))
    j['buffers'] = [dict(byteLength=len(body))]
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(body)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(body), b'BIN\0') + bytes(body))

P0, N0, _, T0 = read(OUT + 'hands_human.glb')
def cut(T, f, A):
    """triangles T split where f (one number a point) crosses zero, so that a border is a clean line. A: list of per-point arrays, grown in place. -> below, above"""
    mids, low, high = {}, [], []
    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in mids:
            a, b = k; t = f[a] / (f[a] - f[b]); mids[k] = len(A[0])
            for x in A: x.append(x[a] * (1 - t) + x[b] * t)
        return mids[k]
    for tri in T:
        poly = [[], []]
        for i in range(3):
            a, b = tri[i], tri[(i + 1) % 3]; poly[int(f[a] > 0)].append(a)
            if (f[a] > 0) != (f[b] > 0): m = mid(a, b); poly[0].append(m); poly[1].append(m)
        for q, out in zip(poly, (low, high)):
            for i in range(1, len(q) - 1): out.append((q[0], q[i], q[i + 1]))
    return np.array(low, int).reshape(-1, 3), np.array(high, int).reshape(-1, 3)

shapes = [read(OUT + f'hands_human{n}.glb') for n in NAMES]
def way_out(P, N):
    """one way out per place, so that no seam opens"""
    _, where = np.unique(P.round(4), axis=0, return_inverse=True); where = where.reshape(-1); M = np.zeros((where.max() + 1, 3)); np.add.at(M, where, N); return (M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-9))[where]
# per point: what every shape has, and the open hand's place and way out, which say what the point is
n = len(P0); A = [list(x) for P, N, U, T in shapes for x in (P, N, U, way_out(P, N))] + [list(P0), list(way_out(P0, N0))]
assert all((T == T0).all() for *_, T in shapes)
P_, M_ = (lambda: np.array(A[-2])), (lambda: np.array(A[-1]))
glove, rest = cut(T0, P_()[:, 2] - .002, A)
cuff, skin_a = cut(rest, P_()[:, 2] - .06, A)
_, skin_b = cut(cuff, P_()[:, 2] - .046, A)                       # skin goes on a little under the cuff
skin = np.concatenate([skin_a, skin_b])
# palm side and finger tips are dipped
f = np.minimum(M_()[:, 1] + .3, (P_()[:, 2] + .16) * 12)
rubber, cotton = cut(glove, f, A)
for s, name in enumerate(NAMES):
    P, N, U, M = (np.array(A[s * 4 + i]) for i in range(4)); Q = P_()
    prims = []
    for T, puff in ((cotton, .0032), (rubber, .0036), (cuff, .0045), (skin, 0.)):
        ids, inv = np.unique(T, return_inverse=True)
        d = np.full(len(ids), puff)
        if puff == .0045: d += .0007 * np.cos(np.arctan2(Q[ids, 1], Q[ids, 0]) * 22)     # the ribs of the cuff
        m = M[ids] / (np.linalg.norm(M[ids], axis=1, keepdims=True) + 1e-9); nn = N[ids] / (np.linalg.norm(N[ids], axis=1, keepdims=True) + 1e-9)
        prims.append((P[ids] + m * d[:, None], nn, U[ids], inv.reshape(-1, 3)))
    write(OUT + f'hands_glove_work{name}.glb', prims, [('cotton', .95, knit(COTTON, .10, 1)), ('rubber', .7, knit(RUBBER, .05, 2)), ('cuff', .95, knit(CUFF, .22, 3)),
        ('Person', .74, dict(uri='../tex/hands_human_c.jpg'))])
    print('hands_glove_work' + name, sum(len(p[3]) for p in prims), 'triangles', os.path.getsize(OUT + f'hands_glove_work{name}.glb'), 'bytes')
