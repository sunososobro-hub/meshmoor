"""Bare rock for land that is too steep for grass: a patch about 14 m wide and 6 m deep that is laid on the slope like a cloth, so it never floats.
  python3 tools/nature/stones/bank_face.py && python3 tools/bake.py styles/modern/realistic/nature/bank/bank_face_*.glb          needs numpy, Pillow, meshoptimizer
It is the face of ../valley/slate_cliff (tools/nature/stones/valley_field.py), leaned back to a slope of LEAN and stored without that slope: y = height over the slope.
Whoever draws it adds the slope of the ground again (y += rise * way), as `createForestAround` of partmoor does with `lean`; at LEAN it is the cliff again,
between 0.9 and 2.2 it still looks like one. -z is uphill. The rim lies under the ground on all sides: overlap the patches.
The picture is a rock tile that repeats (#585; the old one was one unwrap of the whole face, 24 px/m): fine detail from base/textures/ground/rock_layered, the
beds and the moss of the old unwrap, which repeat nowhere, in COLOR_0: one stone colour, moss only in places.
`_b` is the same rock seen in a mirror. Three levels, one picture. NORMAL has 0.8 x the lean taken off along z, because that is what partmoor's shader adds"""
import ctypes, io, os, struct, sys, json
import numpy as np, meshoptimizer as mo
from PIL import Image
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from base.glb import save as save_glb, load as load_glb
from base import wrap
from scipy.ndimage import gaussian_filter
from scipy.sparse import coo_matrix, identity
from scipy.sparse.linalg import factorized
HERE = os.path.dirname(os.path.abspath(__file__)); NAT = os.path.join(HERE, '../../../styles/modern/realistic/nature'); OUT = os.path.join(NAT, 'bank')
LEAN, ZERO, MIDDLE = 1.4, .75, 4.0          # rise per metre; the part of the relief that lies on the ground; the height of the cliff that comes to 0, 0
LEVELS = {'': 2300, '_mid': 760, '_far': 140}
PX, SIZE = 292, 768                        # pixels per metre of rock, and the picture: one tile is 2.6 m (the game makes a patch up to 1.35 as large). 768 keeps the file small
UP = float(np.hypot(1, 1 / LEAN))          # metres along the laid slope for one metre of height of the cliff
LOOK = {'': 6, '_mid': 10, '_far': 24}     # how far the old picture is softened before a corner takes its colour from it: about half the way between two corners. Pixels
LIT, LARGE, CONTRAST = .72, 26, 1.1        # mean of the tile (the corners can only darken it); what is larger than this many pixels is taken out of it, or the repeats show
DEEPEN, STONE = .7, .49                     # of the corners: more light and dark around the grey of the old rock
TONE = np.array((1.07, 1., .80)) * .93      # the colour of the corners (linear): that of the rock wall the game draws beside them
MOSS = np.array((.84, .93, .70))             # times that where the old picture was greenest, and only there
GREENEST = (.088, .098)                      # how much more green than blue a pixel of the old picture has for moss to start and to be all there
DEEP = .14                                  # how much darker or lighter than its surroundings a pixel may be, softly: the few black cracks are what the eye finds again
linear = lambda c: ((c + .055) / 1.055) ** 2.4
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
A[w == 0] = A[ok].mean(0); g = A @ np.array((.3, .6, .1)); A = g[..., None] + (A - g[..., None]) * .55; OLD = ((A / 255).clip(0, 1) ** .72 * np.array((1.02, 1., .96))).clip(0, 1)      # the old picture: now only the colour of the corners

def tile():
    t = np.asarray(Image.open(os.path.join(HERE, '../../../base/textures/ground/rock_layered_1024_c.webp')).convert('RGB'), float)[:, ::-1] / 255      # mirrored: the beds fall the way they did
    g = t @ np.array((.3, .6, .1)); t = g[..., None] + (t - g[..., None]) * .35
    low = gaussian_filter(t, (LARGE, LARGE, 0), mode='wrap'); t = DEEP * np.tanh((t - low) * CONTRAST / DEEP) + t.mean((0, 1))
    return (t * (LIT / t.mean()) * np.array((1.01, 1., .98))).clip(0, 1)
T_ = tile(); Image.fromarray((T_ * 255).round().astype('u1')).resize((SIZE, SIZE), Image.LANCZOS).save(OUT + '/tex/bank_face_c.webp', quality=46, method=6)
MEAN = linear(T_).mean((0, 1))

def paint(uv, soft):
    """COLOR_0 of the corners: what the old picture had there, over what the tile has anyway"""
    a = gaussian_filter(OLD, (soft, soft, 0)); h, w = a.shape[:2]; i = (uv[:, 0].clip(0, 1) * (w - 1)).round().astype(int); k = (uv[:, 1].clip(0, 1) * (h - 1)).round().astype(int)
    moss = step(a[k, i, 1] - a[k, i, 2], *GREENEST)[:, None]; light = linear(a[k, i]).mean(1, keepdims=True)      # only its light and dark: its own yellow and olive do not go with the wall
    return (light * TONE * (1 + (MOSS - 1) * moss) / MEAN * (light / linear(STONE)) ** DEEPEN).clip(0, 1)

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
first_of = np.unique(key, return_index=True)[1]
def cut(want):
    out = np.zeros(I.size, np.uint32); at_, V, X, K = I.ravel().copy(), W.astype(np.float32), np.ascontiguousarray(np.c_[U * 6, n].astype(np.float32)), np.array([.5, .5, .25, .25, .25], np.float32); q = lambda a: _p(a.ctypes.data)
    c = simplify(q(out), q(at_), _n(at_.size), q(V), _n(len(V)), _n(12), q(X), _n(20), q(K), _n(5), _p(None), _n(want * 3), _f(1.), _u(mo.SIMPLIFY_PRUNE), _p(None)); F = out[:c].copy(); used, F = np.unique(F, return_inverse=True); return used, pair(F.reshape(-1, 3))

def unwrap(G, F, rounds=60):
    """metres in the picture for every corner, so that each triangle keeps its shape and size as well as a sheet can (as rigid as possible). G: metres, F: triangles"""
    e = np.stack([F[:, [1, 2]], F[:, [2, 0]], F[:, [0, 1]]], 1); c = G[F]
    cot = np.stack([((c[:, (k + 1) % 3] - c[:, k]) * (c[:, (k + 2) % 3] - c[:, k])).sum(1) / np.maximum(np.linalg.norm(np.cross(c[:, (k + 1) % 3] - c[:, k], c[:, (k + 2) % 3] - c[:, k]), axis=1), 1e-9) for k in range(3)], 1).clip(.05, 30)
    a = c[:, 1] - c[:, 0]; b = c[:, 2] - c[:, 0]; l = np.linalg.norm(a, axis=1); x = (a * b).sum(1) / np.maximum(l, 1e-9); y = np.linalg.norm(np.cross(a, b), axis=1) / np.maximum(l, 1e-9)
    flat = np.stack([np.zeros((len(F), 2)), np.stack([l, 0 * l], 1), np.stack([x, y], 1)], 1)      # every triangle laid flat by itself
    i, k = e[..., 0].ravel(), e[..., 1].ravel(); w = cot.ravel(); ref = (flat[:, [1, 2, 0]] - flat[:, [2, 0, 1]]).reshape(-1, 2); n = len(G)
    L = coo_matrix((np.r_[w, w, -w, -w], (np.r_[i, k, i, k], np.r_[i, k, k, i])), (n, n)).tocsr() + identity(n) * 1e-7; solve = factorized(L.tocsc())
    up = np.array((0, 1, -1 / LEAN)) / UP; start = np.stack([G[:, 0], -(G @ up)], 1); U = start.copy()
    for _ in range(rounds):
        now = U[i] - U[k]; S = np.zeros((len(F), 2, 2)); np.add.at(S, np.repeat(np.arange(len(F)), 3), (w[:, None, None] * now[:, :, None] * ref[:, None, :]))
        u, _s, vt = np.linalg.svd(S); flip = np.linalg.det(u @ vt) < 0; u[flip, :, 1] *= -1; R = u @ vt
        d = w[:, None] * np.einsum('tij,tj->ti', np.repeat(R, 3, 0), ref); rhs = np.zeros((n, 2)); np.add.at(rhs, i, d); np.add.at(rhs, k, -d)
        U = np.stack([solve(rhs[:, q] + 1e-7 * start[:, q]) for q in (0, 1)], 1)
    M_ = U - U.mean(0); N_ = start - start.mean(0); u, _s, vt = np.linalg.svd(M_.T @ N_); return M_ @ (u @ vt) + start.mean(0)      # turned back, so the beds lie as before

G = np.stack([x, y - MIDDLE, r - (y - MIDDLE) / LEAN], 1)       # the rock as it lies on a slope of LEAN
one = np.unique(key[I], return_inverse=True)
flat = unwrap(G[first_of[one[0]]], one[1].reshape(-1, 3)); at_metres = flat[np.searchsorted(one[0], key).clip(0, len(one[0]) - 1)]
for end, want in LEVELS.items():
    used, F = cut(want)
    UV = wrap.times(at_metres[used], SIZE, PX); shade = hollow[used, None] * paint(U[used], LOOK[end])
    for name, side in (('a', 1), ('b', -1)):
        s = np.array((side, 1, 1)); ns['write'](f'{OUT}/bank_face_{name}{end}.glb', dict(POSITION=Q[used] * s, NORMAL=M[used] * s, TEXCOORD_0=UV, TEXCOORD_1=np.zeros((len(used), 2)), COLOR_0=shade), F if side > 0 else F[:, ::-1], 'tex/bank_face_c.webp', 10497)
        j_, data = load_glb(f'{OUT}/bank_face_{name}{end}.glb'); del j_['asset']['generator'], j_['meshes'][0]['name']; save_glb(f'{OUT}/bank_face_{name}{end}.glb', j_, data)      # UVs that repeat are floats: these few bytes keep the file within its 1.1
E=np.sort(np.r_[I[:, :2], I[:, 1:], I[:, [2, 0]]], 1); K = key[E.astype(int)]; K = np.sort(K, 1); uq, ct = np.unique(K, axis=0, return_counts=True); rim = np.unique(uq[ct == 1]); first = np.unique(key, return_index=True)[1]; print('rim, metres over the slope:', Q[first[rim], 1].max().round(2), ' box', Q.min(0).round(2), Q.max(0).round(2))
