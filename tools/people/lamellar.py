"""Pieces of the lamellar soldiers (siege/army_kit.py, spearman.py, armor.py; crossbowman.py through army_kit): rows of plates, helmet, belt, straps, and writing the .glb back.
As in lamellar_paint.py every function takes the script as `kit` and reads the old file, the box of the helmet and the lists of pieces there."""
import json
import numpy as np
from scipy.ndimage import gaussian_filter as gf
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from base import glb, shape
from base.shape import even, relax as smooth
FU, FV = np.array([0, .5, 1, 1, .82, .18, 0]), np.array([0, 0, 0, .90, 1, 1, .90]); FF = np.array([[0, 6, 1], [1, 6, 5], [1, 5, 4], [1, 4, 3], [1, 3, 2]])   # one plate: across, down, faces
XZ = np.array([[1., 0, 0], [0, 0, 1.]]); C0 = np.array([0, 1.15, -.005])      # the body's own two level axes and its middle
SPEC = dict(POSITION=(5126, 'VEC3', False, True), NORMAL=(5126, 'VEC3', False, False), TEXCOORD_0=(5123, 'VEC2', True, False), COLOR_0=(5123, 'VEC4', True, False), JOINTS_0=(5121, 'VEC4', False, False), WEIGHTS_0=(5121, 'VEC4', True, False))
def acc(kit, i):
    a = kit.J['accessors'][i]; v = kit.J['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5123: '<u2', 5121: 'u1', 5125: '<u4'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; return np.frombuffer(kit.BIN, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
def carry(kit, Q, tree=None, ids=None):                # bone weights and shading from the old armour
    tree, ids = (kit.near, kit.av) if tree is None else (tree, ids)
    D, i = tree.query(Q, 5); k = 1 / (D + .003) ** 2; k /= k.sum(1, keepdims=True); return (kit.W[ids][i] * k[..., None]).sum(1), (kit.C[ids][i].mean(-1) * k).sum(1)
def put(kit, V, N, U, F, col, w=None):
    """N picks the visible side; col = brightness (linear) per vertex or rgb"""
    V, N, U, F = np.asarray(V, float), np.asarray(N, float), np.asarray(U, float), np.asarray(F, int); N, F = shape.facing(V, N, F)
    if w is None: w = np.zeros((len(V), 15)); w[:, kit.HEAD] = 1
    col = np.asarray(col, float); col = np.broadcast_to(col, (len(V),)) if col.ndim < 1 else col; col = np.repeat(col[:, None], 3, 1) if col.ndim == 1 else col; kit.PARTS.append((V, N, U, F, np.clip(col, 0, 1), w, *kit.tag()))
def grid(kit, P_, U, out, col, w=None): V, N, F = shape.sheet(P_, out); kit.put(V, N, U.reshape(-1, 2), F, col, w)
def curve(kit, ids, c, ax): return shape.ring(kit.P[ids], c, ax)      # the old vertices of one edge, in order round c
def uv(kit, n, u, v, cell=(0, 0, 1, 1)): x, y, w, h = kit.CELL[n]; a, b, c, d = cell; u, v = np.asarray(u, float), np.asarray(v, float); return np.stack([(x + 1 + (a + u * c) * (w - 2)) / kit.SW, (y + 1 + (b + v * d) * (h - 2)) / kit.SH], -1)
def row(kit, name, sel, c, ax, pitch=None, flip=False, lift=1., gain=1.):
    side = kit.lipped(name); pitch = pitch or kit.PITCH; ids = np.unique(kit.BODY[sel]); top, sh = kit.curve(ids[kit.vv[ids] < .1], c, ax); bot, sh2 = kit.curve(ids[kit.vv[ids] > .9], c, ax); top, _ = even(top); bot, L = even(bot)
    if sh: k = np.argmin(np.linalg.norm(bot[:-1, [0, 2]] - top[0, [0, 2]], axis=1)); bot = np.concatenate([np.roll(bot[:-1], -k, 0), bot[k:k + 1]])
    top, bot = smooth(top, sh), smooth(bot, sh); kit.EDGE[name] = (top, bot); n = max(2, round(L / pitch)); s = np.linspace(0, 1, len(top)); mid = (top.mean(0) + bot.mean(0)) / 2; ctr = c if ax is not None else mid
    at = lambda Q, u: np.stack([np.interp(u % 1 if sh else np.clip(u, 0, 1), s, Q[:, k]) for k in range(3)], 1)
    for i in range(n):
        a, e = i / n, (i + 1 + kit.LAP) / n; e = e if sh else min(e, 1.); f = FU if not flip else 1 - FU; u = a + (e - a) * f if not flip else a - (0 if i == 0 and not sh else kit.LAP / n) + ((i + 1) / n - a + (0 if i == 0 and not sh else kit.LAP / n)) * f
        fv = FV * (1 + kit.rng.normal(0, .010)); T, B = at(top, u), at(bot, u); V = T + (B - T) * fv[:, None]; t = at(bot, u + .004) - at(bot, u - .004); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12; w = B - T; w /= np.linalg.norm(w, axis=1, keepdims=True); nn = np.cross(t, w); o = V - ctr; o -= np.outer(o @ np.cross(*ax), np.cross(*ax)); nn *= np.sign((nn * o).sum(1, keepdims=True)); tt = t if not flip else -t
        V = V + nn * (lift * (kit.LIFT * (1 - FU) + .0016 * (FU == .5) + kit.rng.normal(0, .0004)) + .0012 - .0055 * (1 - FV))[:, None]; tilt = kit.rng.normal(0, .045, 2); N = nn + tt * ((FU - .5) * .42 + tilt[0])[:, None] + w * (tilt[1] + .10 * (FV > .95))[:, None]; N /= np.linalg.norm(N, axis=1, keepdims=True)
        k = int(kit.rng.integers(0, 18)); cell = (k % 6 / 6 + .004, k // 6 / 3 + .003, 1 / 6 - .008, 1 / 3 - .006); wt, sh_ = kit.carry(V); col = np.clip(sh_ / .74, 0, 1) ** .8 * gain * np.clip(kit.rng.normal(*kit.JITTER[:2]), *kit.JITTER[2:])
        U = kit.uv('plate', FU, FV, cell); lipb = [5, 4]; lips = [0, 6]
        Vs = [V, V[lipb], V[lipb] - nn[lipb] * kit.THICK, V[lips], V[lips] - nn[lips] * kit.THICK]; Ns = [N, w[lipb] + nn[lipb] * .5, w[lipb], nn[lips] * .5 - tt[lips], -tt[lips]]; Us = [U, U[lipb], U[lipb], U[lips], U[lips]]
        kit.put(np.concatenate(Vs), np.concatenate(Ns), np.concatenate(Us), np.concatenate([FF, [[7, 9, 10], [7, 10, 8]] + ([[11, 13, 14], [11, 14, 12]] if side else [])]), np.r_[col, col[lipb] * 1.15, col[lipb] * .5, col[lips] * 1.15, col[lips] * .5], np.concatenate([wt, wt[lipb], wt[lipb], wt[lips], wt[lips]])); kit.NP[0] += 1
def strips(kit, lam, thigh_below):
    """the old strips are separate pieces of mesh: per face the lowest y of its piece, where its middle is, and whether it is on the arm, head or thigh"""
    lab = connected_components(coo_matrix((np.ones(len(kit.BODY) * 2), (np.r_[kit.BODY[:, 0], kit.BODY[:, 1]], np.r_[kit.BODY[:, 1], kit.BODY[:, 2]])), (len(kit.P), len(kit.P))), False)[1][kit.BODY[:, 0]]; lo = np.zeros(len(kit.BODY)); xc = np.zeros(len(kit.BODY)); arm = np.zeros(len(kit.BODY), bool); hd = np.zeros(len(kit.BODY), bool); zc = np.zeros(len(kit.BODY)); thigh = np.zeros(len(kit.BODY), bool)
    nm = [kit.J['nodes'][x]['name'] for x in kit.J['skins'][0]['joints']]; ua = [i for i, x in enumerate(nm) if x.startswith('UpperArm')]; th = [i for i, x in enumerate(nm) if x.startswith('Thigh')]
    for l in np.unique(lab[lam]):
        k = lab == l; v = np.unique(kit.BODY[k]); lo[k] = kit.P[v, 1].min(); xc[k] = kit.P[v, 0].mean(); zc[k] = kit.P[v, 2].mean(); arm[k] = kit.W[v][:, ua].sum() > .5; hd[k] = kit.W[v][:, kit.HEAD].mean() > .2; thigh[k] = lo[k].max() < thigh_below
    return lo, xc, zc, arm, hd, thigh
def arm_rows(kit, arm, xc, lo, s, bands):
    """rows of the upper arm guard on side s (1 or -1), round an axis that hangs a little outwards"""
    for i, (a, b) in enumerate(bands):
        k = kit.LAM & arm & (xc * s > 0) & (lo > a) & (lo < b); Q = kit.P[np.unique(kit.BODY[k])]; q = Q - Q.mean(0); down = np.array([s * .28, -.96, 0]); down /= np.linalg.norm(down); x = np.array([0, 0, 1.]); z = np.cross(x, down); kit.row(f'sh{s}{i}', k, Q.mean(0) - np.array([s * .022, 0, 0]), np.array([x, z]), flip=s < 0)
def tube(kit, ring_, prof, name, rep, col, w=None, c=None, cell=(0, 0, 1, 1), n=None):
    """sweep a profile [(up, out, v)...] along a closed level ring given as f(angle) -> point, outside direction"""
    n = n or 36; per = n // rep; a = np.linspace(0, 2 * np.pi, n + 1)
    for r in range(rep):
        k = a[r * per:(r + 1) * per + 1]; q, o = ring_(k); V = np.stack([q + o * f + np.array([0, u, 0]) for u, f, _ in prof]); U = kit.uv(name, np.broadcast_to(np.linspace(0, 1, per + 1), (len(prof), per + 1)), np.array([v for *_, v in prof])[:, None] * np.ones(per + 1), cell)
        m = np.array([0, q[:, 1].mean(), kit.CZ]) if w is None else np.array([0, q[:, 1].mean(), 0]); kit.grid(V, U, m, col, None if w is None else w(V.reshape(-1, 3)))
def shell(kit, a, t, off=0.):
    """a = angle, t = 0 rim .. 1 top; slightly pointed dome"""
    r = np.cos(t * np.pi / 2) ** 1.04; y = kit.Y0 + kit.H0 * np.sin(t * np.pi / 2); p = np.stack([kit.RX * r * np.sin(a), y, kit.CZ + kit.RZ * r * np.cos(a)], -1); o = np.stack([np.sin(a) * r / kit.RX, (y - kit.Y0) / kit.H0 ** 2 + 0 * a, np.cos(a) * r / kit.RZ], -1); o /= np.linalg.norm(o, axis=-1, keepdims=True); return p + o * np.asarray(off)[..., None], o
def helmet_plates(kit):
    n = 14; T = np.array([.10, .30, .52, .80]); vt = 1 - (T - T[0]) / (T[-1] - T[0]) 
    for i in range(n):                          # long plates, each over its right neighbour
        a0 = (i - .5) / n * 2 * np.pi; da = 2 * np.pi / n * 1.10; fu = np.array([0, .55, 1]); A, TT = np.meshgrid(a0 + da * fu, T); off = np.array([.0030, .0042, .0004])[None] * np.array([1, 1, 1, .8])[:, None]; V, O = kit.shell(A, TT, off); U = kit.uv('dome', np.broadcast_to(fu, A.shape), vt[:, None] * np.ones(3), (i % 4 / 4 + .004, 0, .242, 1)); g = np.clip(kit.rng.normal(.95, .07), .8, 1.05)
        side = np.stack([np.cos(A), 0 * A, -np.sin(A)], -1); N = O + side * ((fu - .55) * .5)[None, :, None]; j = np.arange(12).reshape(4, 3); q = [(j[r, c], j[r + 1, c], j[r + 1, c + 1], j[r, c + 1]) for r in range(3) for c in range(2)]; kit.put(V.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2), [f for a, b, c, e in q for f in ((a, b, c), (a, c, e))], g)
        L = np.concatenate([V[:, 0], V[:, 0] - O[:, 0] * .0032]); kit.put(L, np.concatenate([O[:, 0] * .5 - side[:, 0], -side[:, 0]]), np.concatenate([U[:, 0], U[:, 0]]), [f for r in range(3) for f in ((r, r + 1, r + 5), (r, r + 5, r + 4))], np.r_[np.full(4, 1.), np.full(4, .5)])
def helmet_rim(kit, n):
    """brow band and silk edging round the lower edge, n segments round"""
    el = lambda g: lambda k: (np.stack([(kit.RX + g) * np.sin(k), np.full(len(k), kit.Y0), kit.CZ + (kit.RZ + g) * np.cos(k)], 1), np.stack([np.sin(k), 0 * k, np.cos(k)], 1))
    kit.tube(el(.0), [(.0265, -.0045, 0), (.0275, .0035, .03), (.012, .0062, .5), (-.0045, .0070, .97), (-.0055, .001, 1)], 'band', 4, .95, n=n)
    kit.tube(el(.0), [(-.0035, .0068, .1), (-.0050, .0094, .35), (-.0095, .0088, .65), (-.0105, .001, .95)], 'tape', 4, .85, n=n)
def helmet(kit):
    """plates, rim and the bronze cap and knob of the plain soldiers' helmet"""
    helmet_plates(kit); helmet_rim(kit, 28)
    ap = np.array([0, kit.Y0 + kit.H0, kit.CZ]); prof = np.array([(-.0070, .0350), (-.0020, .0345), (.0020, .0260), (.0052, .0120), (.0058, .0058), (.0085, .0048), (.0120, .0078), (.0155, .0062), (.0175, .0004)]); a = np.linspace(0, 2 * np.pi, 13)       # bronze cap and knob
    V = ap + np.stack([prof[:, 1:] * np.sin(a), prof[:, :1] * np.ones(13), prof[:, 1:] * 1.23 * np.cos(a)], -1); kit.grid(V, kit.uv('bronze', np.linspace(0, 1, 13)[None] * np.ones((9, 1)), np.linspace(.02, .98, 9)[:, None] * np.ones(13)), ap - [0, .03, 0], 1.)
def disc(kit, c, n, r, w, name='bronze', k=8, hgt=.003):
    x = np.cross([0, 1., 0], n); x /= np.linalg.norm(x); y = np.cross(n, x); a = np.linspace(0, 2 * np.pi, k, endpoint=False); d_ = np.outer(np.cos(a), x) + np.outer(np.sin(a), y); V = np.concatenate([[c + n * hgt], c + d_ * r * .7 + n * hgt * .8, c + d_ * r]); N = np.concatenate([[n], n + d_ * .4, n * .2 + d_]); U = kit.uv(name, np.r_[.5, .5 + .3 * np.cos(a), .5 + .45 * np.cos(a)], np.r_[.5, .5 + .3 * np.sin(a), .5 + .45 * np.sin(a)]); j = np.arange(k); q = (j + 1) % k
    kit.put(V, N, U, np.concatenate([np.stack([0 * j, 1 + j, 1 + q], 1), np.stack([1 + j, 1 + k + j, 1 + k + q], 1), np.stack([1 + j, 1 + k + q, 1 + q], 1)]), 1., w(V))
def waist(kit, below):
    """the old belt (leather under `below`) -> its vertices, the ring round the waist through them, its lowest and highest y"""
    bi = np.unique(kit.BODY[kit.LEA & (kit.fp[:, 1] < below)]); Q = kit.P[bi]; a = np.arctan2(Q[:, 0], Q[:, 2] + .005); r = np.hypot(Q[:, 0], Q[:, 2] + .005); G = np.linspace(-np.pi, np.pi, 73); rr = np.array([r[np.abs((a - g + np.pi) % (2 * np.pi) - np.pi) < .11].max() for g in G]); rr[-1] = rr[0]; rr = gf(rr[:-1], 1.2, mode='wrap'); rr = np.r_[rr, rr[:1]]; y0, y1 = Q[:, 1].min(), Q[:, 1].max()
    def ring(k): g = (k + np.pi) % (2 * np.pi) - np.pi; o = np.stack([np.sin(k), 0 * k, np.cos(k)], 1); return o * np.interp(g, G, rr)[:, None] + [0, (y0 + y1) / 2, -.005], o
    return bi, ring, y0, y1
def buckle(kit, ring, wb, h, n):
    """the belt round the waist, half height h, n segments, and its hook (帶鉤)"""
    kit.tube(ring, [(h, -.007, 0), (h - .001, .0005, .04), (0, .0016, .5), (-h + .001, .0005, .96), (-h, -.007, 1)], 'belt', 4, .92, wb, n=n)
    c, o = ring(np.linspace(-.17, .15, 9)); s = np.linspace(0, 1, 9); wd = np.interp(s, [0, .12, .5, .85, 1], [.004, .0115, .0085, .0045, .0035]); th = np.interp(s, [0, .3, .6, .85, 1], [.004, .009, .010, .007, .012]); K = np.linspace(-np.pi / 2, np.pi / 2, 5); V = np.stack([c + o * (.001 + th * np.cos(k))[:, None] + np.array([0, 1, 0]) * (wd * np.sin(k))[:, None] for k in K]); kit.grid(V, kit.uv('bronze', s[None] * np.ones((5, 1)), np.linspace(.1, .5, 5)[:, None] * np.ones(9)), c.mean(0) - [0, 0, .03], 1., wb(V.reshape(-1, 3)))   # belt hook (帶鉤)
def straps(kit, cf, x0, lift, cy):
    """shoulder straps over the robe, front to back, with a bronze disc at each end. cf: the cloth faces they lie on; x0: how far from the middle"""
    ci = np.unique(kit.BODY[kit.CLOTH & (kit.fp[:, 1] > 1.15) & (np.abs(kit.fp[:, 0]) < .24)]); A_, B_, C_ = kit.P[cf].transpose(1, 0, 2)
    def height(x, z):
        d1, d2 = B_ - A_, C_ - A_; D = d1[:, 0] * d2[:, 2] - d2[:, 0] * d1[:, 2]; D = np.where(np.abs(D) < 1e-12, 1e-12, D); u = ((x - A_[:, 0]) * d2[:, 2] - d2[:, 0] * (z - A_[:, 2])) / D; v = (d1[:, 0] * (z - A_[:, 2]) - (x - A_[:, 0]) * d1[:, 2]) / D; k = (u >= -.01) & (v >= -.01) & (u + v <= 1.01); return (A_[:, 1] + u * d1[:, 1] + v * d2[:, 1])[k].max() if k.any() else -9
    tc = cKDTree(kit.P[ci]); ft, bt = kit.EDGE['fr1'][0], kit.EDGE['bk2'][0]
    for s in (1, -1):
        x = s * x0; near_ = lambda E: E[np.argmin(np.abs(E[:, 0] - x))]; f, b = near_(ft), near_(bt); Z = np.linspace(f[2] - .012, b[2] + .010, 11); yy = np.array([max(height(x + d, z) for d in (-.016, 0, .016)) for z in Z]); ok = yy > 0; yy = np.interp(np.arange(11), np.arange(11)[ok], yy[ok]); yy = np.maximum(gf(yy, .8, mode='nearest'), yy - .002) + lift
        M = np.concatenate([[f + [0, -.030, .0075]], [f + [0, .002, .006]], np.stack([np.full(11, x), yy, Z], 1), [b + [0, .002, -.006]], [b + [0, -.030, -.0085]]]); M[:, 0] = x; M[2:-2] = gf(M, (.9, 0), mode='nearest')[2:-2]; n = len(M); T_ = np.gradient(M, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); O = np.cross(T_, [1., 0, 0]); O *= np.sign((O * (M - [x, cy, 0])).sum(1, keepdims=True)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=1))] ; L = L / L[-1] * .98
        V = np.stack([M + np.array([e, 0, 0]) + O * q for e, q in ((-.0175, -.003), (-.0165, .0008), (.0165, .0008), (.0175, -.003))]); w1, w2 = kit.carry(V.reshape(-1, 3), tc, ci)[0], kit.carry(V.reshape(-1, 3))[0]; k = np.tile(np.clip((np.abs(np.arange(n) - (n - 1) / 2) - (n / 2 - 3)), 0, 1), 4)[:, None]
        U = kit.uv('strap', L[None] * np.ones((4, 1)), np.array([.0, .03, .97, 1])[:, None] * np.ones(n)); m = np.array([x, 1.2, 0]); kit.grid(V, U, m, .85, w1 * (1 - k) + w2 * k)
        for e, i in ((f, 0), (b, -1)): c = M[i] + O[i] * .001 + [0, .010, 0]; kit.disc(c, O[i], .0105, lambda V: kit.carry(V)[0])
def edging(kit):
    """silk edging on the chest and back"""
    for nme in ('fr1', 'bk2'):
        E, _ = even(kit.EDGE[nme][0], 11); o = E - [0, 0, -.005]; o[:, 1] = 0; o /= np.linalg.norm(o, axis=1, keepdims=True); V = np.stack([E + o * a + [0, y, 0] for a, y in ((-.003, -.010), (-.002, .0035), (.0048, .0035), (.0068, -.0125))]); L = np.linspace(0, 1, 11) * .98; kit.grid(V, kit.uv('tape', L[None] * np.ones((4, 1)), np.array([.0, .1, .25, 1])[:, None] * np.ones(11)), lambda V: (V - [0, 1.3, -.005]) * [1, .3, 1], .9, kit.carry(V.reshape(-1, 3))[0])
def pieces(kit, sel): f = kit.BODY[sel]; l = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (len(kit.P), len(kit.P))), False)[1][f[:, 0]]; return [f[l == k] for k in np.unique(l)]
def keep(kit, f, name, v=(0, 1), fold=False, swap=False, whole=None, gain=1.):
    """whole = the old cell (x, y, w, h) when the picture was made for it, else the piece fills the new cell"""
    i, F = np.unique(f, return_inverse=True); u = kit.UV[i]; lo, hi = (u.min(0), u.max(0)) if whole is None else (np.array(whole[:2]) + 2., np.array(whole[:2]) + np.array(whole[2:]) - 2.); q = np.clip((u - lo) / (hi - lo), 0, 1); q = q[:, ::-1] if swap else q
    x = 1 - np.abs(1 - 2 * q[:, 0]) if fold else q[:, 0]; c = kit.C[i].max(1); c = np.clip(c / np.percentile(c, 92), 0, 1) * gain; N = kit.OLD['NORMAL'][i].astype(float); kit.PARTS.append((kit.P[i], N, kit.uv(name, x, v[0] + q[:, 1] * (v[1] - v[0])), F.reshape(-1, 3), np.repeat(c[:, None], 3, 1), kit.W[i], *kit.tag()))
def vertices(V, N, U, c, w):
    """one piece as the arrays of the file; the four strongest bones, weights adding up to 255"""
    o = np.argsort(-w, 1)[:, :4]; q = np.take_along_axis(w, o, 1); q = np.round(q / q.sum(1, keepdims=True) * 255).astype(int); q[:, 0] += 255 - q.sum(1); o = np.where(q > 0, o, 0)
    return (('POSITION', V.astype('<f4')), ('NORMAL', N.astype('<f4')), ('TEXCOORD_0', (np.clip(U, 0, 1) * 65535 + .5).astype('<u2')), ('COLOR_0', (np.c_[c, np.ones(len(c))] * 65535 + .5).astype('<u2')), ('JOINTS_0', o.astype('u1')), ('WEIGHTS_0', q.astype('u1')))
def rewrite(kit, path, new, last=None):
    """write kit.J back with a fresh buffer. new(mesh, primitive) -> ({name: array}, indices) replaces a primitive, None copies it as it is.
    An attribute that is an int is the old accessor of that number. last(view) may add what has to come after the animations."""
    J, BIN = kit.J, kit.BIN; used, buf, av, ab, seen = {}, bytearray(), [], [], {}
    def view(data, target=None):
        buf.extend(b'\0' * (-len(buf) % 4)); v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(data)}; v.update({'target': target} if target else {}); buf.extend(data); ab.append(v); return len(ab) - 1
    def old(i):
        if i in used: return used[i]
        a = json.loads(json.dumps(J['accessors'][i]))
        def mv(o):
            if 'bufferView' in o:
                b = o['bufferView']
                if b not in seen: v = J['bufferViews'][b]; assert 'byteStride' not in v; seen[b] = view(BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']], v.get('target'))
                o['bufferView'] = seen[b]
        mv(a); [mv(a['sparse'][k]) for k in ('indices', 'values') if 'sparse' in a]; av.append(a); used[i] = len(av) - 1; return used[i]
    def fresh(X, ct, ty, tg, norm=False, mm=False): a = {'bufferView': view(np.ascontiguousarray(X).tobytes(), tg), 'componentType': ct, 'count': len(X), 'type': ty}; a.update({'normalized': True} if norm else {}); a.update({'min': X.min(0).tolist(), 'max': X.max(0).tolist()} if mm else {}); av.append(a); return len(av) - 1
    def build(k, x): return old(x) if isinstance(x, int) else fresh(x, *SPEC[k][:2], 34962, *SPEC[k][2:])
    for m in J['meshes']:
        for p in m['primitives']:
            got = new(m, p)
            if got: p['attributes'] = {k: build(k, x) for k, x in got[0].items()}; p['indices'] = old(got[1]) if isinstance(got[1], int) else fresh(got[1].astype('<u2'), 5123, 'SCALAR', 34963); continue
            p['attributes'] = {k: old(i) for k, i in p['attributes'].items()}; p['indices'] = old(p['indices'])
            if 'targets' in p: p['targets'] = [{k: old(i) for k, i in t.items()} for t in p['targets']]
    for s in J['skins']: s['inverseBindMatrices'] = old(s['inverseBindMatrices'])
    for a in J.get('animations', []):
        for s in a['samplers']: s['input'], s['output'] = old(s['input']), old(s['output'])
    if last: last(view)
    buf.extend(b'\0' * (-len(buf) % 4)); J['accessors'], J['bufferViews'], J['buffers'] = av, ab, [{'byteLength': len(buf)}]
    glb.save(path, J, bytes(buf))
def use_sheet(kit, material, uri='tex/army_kit'):
    """point `Cloth` and a copy of the `Soldier` material at the army_kit sheet; material: {mesh name: primitive}"""
    J = kit.J; n = len(J['images']); J['images'] += [{'uri': f'tex/army_kit_{k}.jpg'} for k in ('base', 'normal', 'orm')]; t = len(J['textures']); J['textures'] += [{'source': n + i, 'sampler': 0, 'name': f'tex/army_kit_{k}.jpg'} for i, k in enumerate(('base', 'normal', 'orm'))]
    def dress(m): m['pbrMetallicRoughness']['baseColorTexture']['index'] = t; m['normalTexture']['index'] = t + 1; m['pbrMetallicRoughness']['metallicRoughnessTexture']['index'] = m['occlusionTexture']['index'] = t + 2; return m
    M = J['materials']; dress(M[material['Cloth']['material']]); M.append(dress(json.loads(json.dumps(M[material['Soldier']['material']])))); material['Soldier']['material'] = len(M) - 1
