"""Bare rock for land that is too steep for grass: a patch about 14 m wide and 6 m deep that is laid on the slope like a cloth, so it never floats.
  python3 tools/nature/stones/bank_face.py && python3 tools/bake.py styles/modern/realistic/nature/bank/bank_face_*.glb          needs numpy, Pillow, meshoptimizer
It is the face of ../valley/slate_cliff (tools/nature/stones/valley_field.py), leaned back to a slope of LEAN and stored without that slope: y = height over the slope.
Whoever draws it adds the slope of the ground again (y += rise * way), as `createForestAround` of partmoor does with `lean`; at LEAN it is the cliff again,
between 0.9 and 2.2 it still looks like one. -z is uphill. The rim lies under the ground on all sides: overlap the patches.
`_b` is the same rock seen in a mirror. Three levels, one picture. NORMAL has 0.8 x the lean taken off along z, because that is what partmoor's shader adds"""
import ctypes, io, os, struct, sys, json
import numpy as np, meshoptimizer as mo
from PIL import Image
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from base.glb import save as save_glb
HERE = os.path.dirname(os.path.abspath(__file__)); NAT = os.path.join(HERE, '../../../styles/modern/realistic/nature'); OUT = os.path.join(NAT, 'bank')
LEAN, ZERO, MIDDLE = 1.4, .75, 4.0          # rise per metre; the part of the relief that lies on the ground; the height of the cliff that comes to 0, 0
LEVELS = {'': 2300, '_mid': 760, '_far': 140}
T = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1', 5122: '<i2', 5120: 'i1'}
step = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)

b = open(f'{NAT}/valley/slate_cliff_mid.glb', 'rb').read(); l = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + l]); at = 28 + l
def read(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; t = np.dtype(T[a['componentType']]); o = at + v.get('byteOffset', 0) + a.get('byteOffset', 0); return np.ndarray((a['count'], n), t, b, o, (v.get('byteStride', t.itemsize * n), t.itemsize)).astype(float)
p = j['meshes'][0]['primitives'][0]; P, N, U, I = (read(q) for q in (p['attributes']['POSITION'], p['attributes']['NORMAL'], p['attributes']['TEXCOORD_0'], p['indices'])); I = I.astype(np.uint32).reshape(-1, 3)
I = I[(U[I][:, :, 1] < .955).all(1)]        # without the tufts of grass, whose colours lie along the lower edge of the picture
v = j['bufferViews'][j['images'][0]['bufferView']]; o = at + v.get('byteOffset', 0); A = np.asarray(Image.open(io.BytesIO(b[o:o + v['byteLength']])).convert('RGB'), float)
# colour for the empty parts, from what is beside them; then lighter and greyer: dry and dusty, not the wet rock of a river
ok = A.sum(2) > 24; w = ok.astype(float); A = A * w[..., None]
for _ in range(24):
    s, n = np.zeros_like(A), np.zeros_like(w)
    for d in ((0, 1), (0, -1), (1, 0), (-1, 0)): s += np.roll(A * w[..., None], d, (0, 1)); n += np.roll(w, d, (0, 1))
    new = (w == 0) & (n > 0); A[new] = s[new] / n[new][:, None]; w[new] = 1
A[w == 0] = A[ok].mean(0); g = A @ np.array((.3, .6, .1)); A = g[..., None] + (A - g[..., None]) * .55; A = (A / 255).clip(0, 1) ** .72 * np.array((1.02, 1., .96)); Image.fromarray((A * 255).clip(0, 255).astype('u1')).save(OUT + '/tex/bank_face_c.webp', quality=84, method=6)

x, y, z = P.T; r = z - ZERO; r = r - 4.2 * (1 - step(y, -.62, 1.5)) - 2.5 * step(np.abs(x), 5.2, 6.8) - 1.5 * step(y, 6.6, 8.2)      # every rim goes down into the ground
r = np.where(r < -.6, -.6 - 1.4 * np.tanh((-.6 - r) / 1.4), r); I = I[(r[I] > -.95).any(1)]      # and what lies deeper is left out
Q = np.stack([x, LEAN * r, r - (y - MIDDLE) / LEAN], 1);
# the normals of the leaned rock, made from its faces
W = np.stack([x, y, Q[:, 2]], 1); f = np.cross(W[I[:, 1]] - W[I[:, 0]], W[I[:, 2]] - W[I[:, 0]]); key = np.unique(np.round(P, 4), axis=0, return_inverse=True)[1].ravel(); n = np.zeros((key.max() + 1, 3)); [np.add.at(n, key[I[:, k]], f) for k in range(3)]; n = unit(n[key])
M = (n - (0, 0, .8 * LEAN)).clip(-1, 1); hollow = .80 + .20 * step(r, -1.2, 1.0)

src = open(HERE + '/../plants/bank.py').read(); ns = dict(json=json, os=os, np=np, save_glb=save_glb); exec(src[src.index('def write('):src.index('# ---------- grass')], ns)       # the same file layout as the others of this folder
def pair(F):
    """the same triangles, but two that share an edge follow each other: partmoor draws such a pair as one four-cornered face, a lonely one costs as much as two"""
    edge = {}; [edge.setdefault(tuple(sorted((int(t[k]), int(t[(k + 1) % 3])))), []).append(i) for i, t in enumerate(F) for k in range(3)]; near = [set() for _ in F]
    for q in edge.values():
        if len(q) == 2: near[q[0]].add(q[1]); near[q[1]].add(q[0])
    left, out, lonely = set(range(len(F))), [], []
    while left:         # the one with the fewest neighbours first, or it stays alone
        i = min(left, key=lambda i: (len(near[i]), i)); left.discard(i); mates = near[i]; m = min(mates, key=lambda m: (len(near[m]), m), default=None)
        if m is None: lonely.append(i)
        else: out += [i, m]; left.discard(m)
        for g in (i, m):
            if g is not None: [near[h].discard(g) for h in near[g]]
    return F[out + lonely]
# the package leaves the kinds of its arguments open, and numbers of 8 bytes arrive broken
_p, _n, _f, _u = ctypes.c_void_p, ctypes.c_size_t, ctypes.c_float, ctypes.c_uint; simplify = mo.simplifier.lib.meshopt_simplifyWithAttributes; simplify.argtypes = None; simplify.restype = _n
def cut(want):
    out = np.zeros(I.size, np.uint32); at_, V, X, K = I.ravel().copy(), W.astype(np.float32), np.ascontiguousarray(np.c_[U * 6, n].astype(np.float32)), np.array([.5, .5, .25, .25, .25], np.float32); q = lambda a: _p(a.ctypes.data)
    c = simplify(q(out), q(at_), _n(at_.size), q(V), _n(len(V)), _n(12), q(X), _n(20), q(K), _n(5), _p(None), _n(want * 3), _f(1.), _u(mo.SIMPLIFY_PRUNE), _p(None)); F = out[:c].copy(); used, F = np.unique(F, return_inverse=True); return used, pair(F.reshape(-1, 3))
for end, want in LEVELS.items():
    used, F = cut(want)
    for name, side in (('a', 1), ('b', -1)):
        s = np.array((side, 1, 1)); ns['write'](f'{OUT}/bank_face_{name}{end}.glb', dict(POSITION=Q[used] * s, NORMAL=M[used] * s, TEXCOORD_0=U[used].clip(0, 1), TEXCOORD_1=np.zeros((len(used), 2)), COLOR_0=np.repeat(hollow[used, None], 3, 1)), F if side > 0 else F[:, ::-1], 'tex/bank_face_c.webp')
E=np.sort(np.r_[I[:, :2], I[:, 1:], I[:, [2, 0]]], 1); K = key[E.astype(int)]; K = np.sort(K, 1); uq, ct = np.unique(K, axis=0, return_counts=True); rim = np.unique(uq[ct == 1]); first = np.unique(key, return_index=True)[1]; print('rim, metres over the slope:', Q[first[rim], 1].max().round(2), ' box', Q.min(0).round(2), Q.max(0).round(2))
