"""One picture for what grows on a farm: betel palm, rice, acacia, banana. Everything is drawn here from nothing.
  python3 tools/nature/plants/farm/atlas.py [folder]
Writes tex/farm_c.webp (colour, clear where there is no leaf) and tex/farm_n.webp (which way every leaf faces), read the same way as the two of `forest/`.
A great leaf has a picture of its own: one frond, one banana leaf. `STRIP` repeats up and down, `CELL` does not; both in pixels from the upper left corner."""
import math, os, sys
import cv2, numpy as np
from scipy.interpolate import PchipInterpolator as Pc

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../../../styles/modern/realistic/nature/farm')
import importlib.util as _u
_s = _u.spec_from_file_location('forest_atlas', os.path.join(HERE, '..', 'forest', 'atlas.py')); forest = _u.module_from_spec(_s); _s.loader.exec_module(forest); wave = forest.wave   # its file is called atlas too
S, K = 2048, 3                                        # picture, how much larger a cell is drawn before it is made smaller
STRIP = {'betel': (4, 156), 'acacia': (164, 348)}     # bark: x0, x1
CELL = {'pseudo': (352, 0, 160, 1024), 'shaft': (352, 1024, 160, 512), 'dry': (352, 1536, 160, 512),                # x, y, width, height
        'frond_a': (512, 0, 448, 1024), 'frond_b': (960, 0, 448, 1024), 'banana_a': (1408, 0, 320, 1024), 'banana_b': (1728, 0, 320, 1024),
        'acacia_a': (512, 1024, 512, 512), 'acacia_b': (1024, 1024, 512, 512), 'acacia_f': (1536, 1024, 512, 512),
        'rice_a': (512, 1536, 512, 512), 'rice_b': (1024, 1536, 512, 512), 'bunch': (1536, 1536, 256, 512), 'nuts': (1792, 1536, 256, 256), 'bud': (1792, 1792, 128, 256), 'ear': (1920, 1792, 128, 256)}
def uv(cell, u, v):
    """(0..1, 0..1 from the foot up) inside a cell -> place in the picture, glTF way up"""
    x, y, w, h = CELL[cell]; e = 3; return (x + e + (w - 2 * e) * u) / S, (y + h - e - (h - 2 * e) * v) / S

C = lambda *a: np.array(a, float)
class Page:
    """a drawing of one cell, in its own pixels, y up; what is drawn later lies in front"""
    def __init__(s, cell, seed): _, _, s.w, s.h = CELL[cell]; n = (s.h * K, s.w * K); s.c = np.zeros((*n, 3), np.float32); s.a = np.zeros(n, np.float32); s.nm = np.zeros((*n, 3), np.float32); s.nm[..., 2] = 1; s.r = np.random.default_rng(seed)
    def poly(s, P, col, nor):
        P = np.asarray(P, float); q = np.round(np.c_[P[:, 0], s.h - P[:, 1]] * K * 16).astype(np.int32); x0, y0 = np.maximum(q.min(0) // 16 - 2, 0); x1, y1 = min(q[:, 0].max() // 16 + 3, s.w * K), min(q[:, 1].max() // 16 + 3, s.h * K)
        if x1 <= x0 or y1 <= y0: return
        m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(m, [(q - [x0 * 16, y0 * 16]).astype(np.int32)], 1, shift=4); m = m > 0; n = np.array(nor, float); s.c[y0:y1, x0:x1][m] = col; s.a[y0:y1, x0:x1][m] = 1; s.nm[y0:y1, x0:x1][m] = n / np.linalg.norm(n)
    def blade(s, M, W, col, tip=None, light=(1.14, .86), rib=1.35, ribw=.10, root=.72, cup=.55):
        """a leaf along the points M, W = half its width at each: two halves that face apart, each of an inner and an outer band, darker at the foot, and a pale rib"""
        M, W = np.asarray(M, float), np.asarray(W, float); n = len(M); D = np.gradient(M, axis=0); D /= np.linalg.norm(D, axis=1)[:, None] + 1e-9; Q = np.c_[D[:, 1], -D[:, 0]]; col = np.array(col, float); tip = col if tip is None else np.array(tip, float)
        for sg, k in ((-1, light[0]), (1, light[1])):
            for a, b, f, cu in ((0, .52, .93, .6), (.52, 1, 1.07, 1.3)):
                for i in range(n - 1):
                    t = (i + .5) / (n - 1); c = (col + (tip - col) * t ** 2.2) * (root + (1 - root) * min(1, t * 3.2)); q = Q[i]
                    s.poly([M[i] + Q[i] * sg * W[i] * a, M[i] + Q[i] * sg * W[i] * b, M[i + 1] + Q[i + 1] * sg * W[i + 1] * b, M[i + 1] + Q[i + 1] * sg * W[i + 1] * a], c * k * f, (q[0] * sg * cup * cu, q[1] * sg * cup * cu, 1))
        if rib:
            for i in range(n - 2): t = i / (n - 1); w, v = W.max() * ribw * (1 - .7 * t), W.max() * ribw * (1 - .7 * (t + 1 / n)); s.poly([M[i] - Q[i] * w, M[i] + Q[i] * w, M[i + 1] + Q[i + 1] * v, M[i + 1] - Q[i + 1] * v], col * rib * (root + (1 - root) * min(1, t * 3.2)), (0, 0, 1))
    def stick(s, M, w0, w1, col):
        """a round stalk, lit from the left"""
        M = np.asarray(M, float); n = len(M); D = np.gradient(M, axis=0); D /= np.linalg.norm(D, axis=1)[:, None] + 1e-9; Q = np.c_[D[:, 1], -D[:, 0]]; W = np.linspace(w0, w1, n); col = np.array(col, float)
        for a, b, k in ((-1, -.45, 1.0), (-.45, .1, 1.2), (.1, .6, .92), (.6, 1, .68)):
            for i in range(n - 1): x = (a + b) * .5; s.poly([M[i] + Q[i] * W[i] * a, M[i] + Q[i] * W[i] * b, M[i + 1] + Q[i + 1] * W[i + 1] * b, M[i + 1] + Q[i + 1] * W[i + 1] * a], col * k, (Q[i][0] * x, Q[i][1] * x, .8))
    def ball(s, p, r, col, squash=1., ang=0.):
        x, y = p[0] * K, (s.h - p[1]) * K; R = r * K; x0, x1, y0, y1 = max(0, int(x - R * 1.6)), min(s.w * K, int(x + R * 1.6) + 2), max(0, int(y - R * 1.6)), min(s.h * K, int(y + R * 1.6) + 2)
        if x1 <= x0 or y1 <= y0: return
        Y, X = np.mgrid[y0:y1, x0:x1]; u, v = (X - x) / R, -(Y - y) / R; c, t = math.cos(ang), math.sin(ang); u, v = u * c - v * t, (u * t + v * c) / squash; d = u * u + v * v; m = d < 1; z = np.sqrt(np.clip(1 - d, 0, 1)); k = .52 + .62 * np.clip(-.45 * u + .45 * v + .77 * z, 0, 1) ** 1.3
        s.c[y0:y1, x0:x1][m] = (np.array(col, float) * k[..., None])[m]; s.a[y0:y1, x0:x1][m] = 1; s.nm[y0:y1, x0:x1][m] = np.dstack([u * .8, v * .8, z + .3])[m]
    def done(s):
        size = (s.w, s.h); a = cv2.resize(s.a, size, interpolation=cv2.INTER_AREA); out = []
        for x in (s.c, s.nm):
            v = cv2.resize(x * s.a[..., None], size, interpolation=cv2.INTER_AREA); w = a.copy()
            for i in range(12):                        # spread the colour under the edge, or a small copy of the picture gets a dark rim
                f = w < .02
                if not f.any(): break
                k = 5 + 4 * i; v2, w2 = cv2.blur(v, (k, k)), cv2.blur(w, (k, k)); v = np.where(f[..., None], v2, v); w = np.where(f, w2, w)
            m = (x * s.a[..., None]).sum((0, 1)) / s.a.sum(); out.append(np.where(w[..., None] > 1e-4, v / np.maximum(w, 1e-4)[..., None], m))
        return out[0], a, out[1]

def arc(p, a, L, n, bend=0., r=None, wob=0.):
    """points from p, first towards a (0 = up, + = right), turning by bend over the length"""
    P = [np.array(p, float)]
    for i in range(n): P.append(P[-1] + C(math.sin(a), math.cos(a)) * L / n); a += bend / n * (.5 + i / max(1, n - 1)) + (r.normal(0, wob) if wob else 0)
    return np.array(P)
def line(n, seed, lo, hi):
    """smooth noise over 0..1, for stripes: value about 0, spread about 1"""
    r = np.random.default_rng(seed); z = np.fft.rfft(r.normal(size=n)); f = np.arange(len(z)); z *= (f >= lo) & (f <= hi); v = np.fft.irfft(z, n); return v / v.std()
def cloud(h, w, seed, fy, fx):
    """smooth noise over a picture, 0..1, spots of about h/fy by w/fx"""
    r = np.random.default_rng(seed); v = sum(cv2.resize(r.normal(size=(max(2, int(fy * k)) + 2, max(2, int(fx * k)) + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) / k ** .8 for k in (1, 2, 4)); return np.clip(v / v.std() * .28 + .5, 0, 1)

# ---------- betel palm ----------
def frond(cell, seed):
    """one long feather: a pale yellow-green rib, leaflets on both sides as wide as two fingers with air between them, bowed forward and their ends hanging; the last ones grown together and cut off ragged"""
    g = Page(cell, seed); r = g.r; W, H = g.w, g.h; cx = W / 2; base = C(78, 108, 50); rib = lambda t: C(cx + 5 * math.sin(t * 2.4 + seed), H * t); n = 23
    for z in (0, 1):                                   # a few behind, darker, where the leaflets do not lie in one plane
        for i in range(n):
            t = .150 + .785 * ((i + .5 * (1 - z) + r.uniform(-.14, .14)) / n); env = min(1, (.50 + 3.0 * (t - .150))) * (1 if t < .52 else 1 - .66 * ((t - .52) / .42) ** 1.5)
            for sg in (-1, 1):
                if (z and r.random() < .03) or (not z and r.random() < .62): continue
                a = sg * (1.16 - .74 * max(0, (t - .15) / .8) ** 1.2 + r.normal(0, .05)); L = W * .56 * env * r.uniform(.88, 1.06) / max(.74, abs(math.sin(a)) ** .6); M = arc(rib(t + .012 * (sg > 0)), a, L, 10, -sg * r.uniform(.05, .30) + sg * r.uniform(0, .25) * (r.random() < .3)); M[:, 0] = np.clip(M[:, 0], 4, W - 4); M[:, 1] = np.minimum(M[:, 1], H - 5)
                T = np.linspace(0, 1, 11); w = 12.6 * (.62 + .38 * env) * np.clip(T * 5 + .22, 0, 1) * np.clip((1.03 - T) * 1.75, 0, 1) ** .78 * r.uniform(.88, 1.1)
                c = base * r.uniform(.86, 1.16) * (1 if z else .52); c = c * (1 + C(.14, .09, 0) * r.random()); tip = c * C(1.16, 1.08, .8) if r.random() < .82 else C(142, 116, 64) * (1 if z else .5); g.blade(M, w, c, tip, (1.16, .82) if sg < 0 else (1.08, .88), 1.42, .085, .64, .75)
                for k in (-.5, .5):                    # the folds along a leaflet
                    D = np.gradient(M, axis=0); D /= np.linalg.norm(D, axis=1)[:, None] + 1e-9; Q = np.c_[D[:, 1], -D[:, 0]]; X = M + Q * (w * k)[:, None]; g.poly(np.r_[X[1:9] - Q[1:9] * .55, (X[1:9] + Q[1:9] * .55)[::-1]], c * (.84 if k < 0 else 1.16), (Q[4][0] * k, Q[4][1] * k, 1))
                if z and r.random() < .55:             # a split end
                    e = M[-1]; d = M[-1] - M[-3]; d /= np.linalg.norm(d) + 1e-9; q = C(d[1], -d[0]); g.poly([M[-3] + q * 4, np.clip(e + d * 9 + q * 8, 4, (W - 4, H - 4)), M[-3] - q * 1], c * 1.05, (0, .2, 1))
        g.stick([rib(t) for t in np.linspace(0, .94, 40)], (9, 11.5)[z], (1.4, 2.0)[z], C(132, 142, 70) * (.6, 1)[z])
    return g.done()
def nuts(seed=5):
    """one fruit cluster, drawn foot up: it hangs from its foot. A few strings close together, the nuts along them green, yellow and orange"""
    g = Page('nuts', seed); r = g.r; g.stick([(128, 0), (128, 20), (127, 46)], 6.5, 4.5, C(138, 146, 76))
    for z in range(3):
        for i in range(6):
            a = (i - 2.5) * .24 + r.normal(0, .06); M = arc((128, 22), a, r.uniform(150, 222) * (1 - .12 * abs(i - 2.5) / 2.5), 12, -a * .85, r, .03); M[:, 0] = np.clip(M[:, 0], 14, 242); M[:, 1] = np.clip(M[:, 1], 1, 244); d = (.5, .76, 1.)[z]; g.stick(M, 3.0, 1.2, C(150, 152, 80) * d)
            for j in range(3, 13):
                for sg in (-1, 1):
                    if r.random() < .26: continue
                    p = M[j] + C(sg * r.uniform(7, 12), r.uniform(-5, 5)); k = r.random(); c = C(206, 122, 40) if k < .34 else C(112, 134, 50) if k < .76 else C(178, 152, 56); g.ball(np.clip(p, 12, 243), r.uniform(8.6, 10.4), c * d * r.uniform(.88, 1.1), 1.30, r.uniform(-.4, .4))
    return g.done()
def shaft():
    """the green sleeve under the leaves: smooth, waxy, its leaf bases wrapped round one another"""
    w, h = 160, 512; y, x = np.mgrid[0:h, 0:w]; v = 1 - y / h; u = x / w; fine = line(w, 3, 8, 50)[None, :] * .5 + cloud(h, w, 4, 3, 30) * 2 - 1; c = C(104, 130, 62) * (1 + .05 * fine[..., None]); wax = np.clip(cloud(h, w, 5, 5, 3) * 1.6 - .5, 0, 1)[..., None]; c = c * (1 - .30 * wax) + C(150, 164, 122) * .30 * wax
    nx = .10 * fine
    for s0, sl, top in ((.30, .22, 1.), (.72, -.18, .95), (.52, .10, .6)):   # edges of the sleeves
        d = (u - s0 - sl * (v - .5)) * w; e = np.exp(-(d / 2.2) ** 2) * (v < top); sh = np.exp(-np.clip(d, 0, None) / 9) * (d > 0) * (v < top); c = c * (1 - .42 * e - .22 * sh)[..., None]; nx = nx + e * .8
    c = c * (1 - .55 * np.exp(-((v - .015) / .018) ** 2) - .15 * np.clip(.2 - v, 0, 1) * 3)[..., None]; br = np.clip((cloud(h, w, 6, 9, 5) - .68) * 6, 0, 1)[..., None] * np.clip(1.1 - v, 0, 1)[..., None]; c = c * (1 - .6 * br) + C(112, 92, 56) * .6 * br
    return c, np.ones((h, w)), np.dstack([nx, 0 * nx, 1 + 0 * nx])

# ---------- rice ----------
def rice(cell, seed, ears):
    """a tuft: narrow blades from one foot, the tall ones bowed, some tips broken over; ears of grain hang between them"""
    g = Page(cell, seed); r = g.r; W, H = g.w, g.h
    for z in range(3):
        d = (.46, .74, 1.)[z]; n = (12, 11, 9)[z]
        for i in range(n):
            s = (i + r.uniform(.1, .9)) / n * 2 - 1; L = H * r.uniform(.70, 1.0) * (1.06 - .12 * abs(s)); a = s * .34 + r.normal(0, .05); b = s * r.uniform(.3, 1.0) + r.normal(0, .18); M = arc((W / 2 + s * 62 + r.normal(0, 6), 1), a, L, 16, b * 1.25, r, .012)
            if r.random() < .22: k = int(r.integers(9, 13)); q = arc(M[k], math.copysign(2.3, b), L * (1 - k / 16) * .8, 16 - k, math.copysign(.5, b)); M[k:] = q
            M[:, 0] = np.clip(M[:, 0], 5, W - 5); M[:, 1] = np.clip(M[:, 1], 0, H - 5); T = np.linspace(0, 1, 17); w = r.uniform(5.2, 7.4) * np.clip(.55 + T * 2, 0, 1) * np.clip((1.0 - T) * 2.4, 0, 1) ** .8 + .35
            k = r.random(); c = C(86, 124, 50) * r.uniform(.82, 1.18); c = C(146, 148, 68) * r.uniform(.9, 1.05) if k < .07 else c; g.blade(M, w, c * d, C(160, 154, 84) * d if r.random() < .28 else c * d * C(1.15, 1.1, .9), (1.16, .84), 1.38, .16, .46, .7)
        if z: 
            for i in range(ears): s = r.uniform(-.8, .8); ear(g, (W / 2 + s * 46, H * .30), s * .34, H * r.uniform(.44, .56), math.copysign(r.uniform(1.5, 2.3), s), d)
    return g.done()
def ear(g, p, a, L, bend, d=1., size=1.):
    """a stalk, and on its bowed end grains in short side strings"""
    r = g.r; M = arc(p, a, L, 20, bend); M[:, 0] = np.clip(M[:, 0], 14, g.w - 14); M[:, 1] = np.clip(M[:, 1], 0, g.h - 12); g.stick(M, 2.0 * size, 1.0 * size, C(140, 146, 70) * d)
    for j in range(8, 21):
        for sg in (-1, 1):
            m = 3 if 9 < j < 18 else 2
            for k in range(m): D = M[j] - M[j - 1]; D /= np.linalg.norm(D) + 1e-9; q = C(D[1], -D[0]) * sg; p = M[j] + D * (3 + 6.5 * k) * size + q * (3.2 + 2.4 * k + r.uniform(-1, 1)) * size + C(0, -1.6 * k); ang = math.atan2(D[0] + q[0] * .35, D[1] + q[1] * .35); g.ball(np.clip(p, 8, (g.w - 8, g.h - 8)), 2.9 * size, C(198, 166, 82) * d * r.uniform(.82, 1.12), 2.0, ang)
def ear_page(seed=9): g = Page('ear', seed); [ear(g, (54 + 9 * i, 2), (-.06, .1)[i], 250, (.9, .4)[i], (.7, 1)[i], 1.35) for i in range(2)]; return g.done()

# ---------- acacia ----------
def sprig(cell, seed, flowers, twigs=7):
    """the end of a branch: thin twigs, and on them sickle leaves one by one, left and right, hanging a little; the twigs behind are darker"""
    g = Page(cell, seed); r = g.r; W = g.w
    for z in range(3):
        d = (.46, .74, 1.)[z]; main = arc((W / 2 + r.uniform(-8, 8), 0), r.uniform(-.08, .08), W * .80, 12, r.uniform(-.3, .3), r, .04); T = [(main, 3.2)]
        for i in range(twigs):
            t = .10 + .84 * (i + r.uniform(.1, .9)) / twigs; k = min(11, int(t * 12)); sg = 1 if (i + z) % 2 else -1; L = W * .46 * math.sin(math.pi * min(1, .26 + .66 * t)) ** .8 * r.uniform(.72, 1.06); T.append((arc(main[k], sg * r.uniform(.65, 1.2) * (1.1 - .45 * t), L, 8, sg * r.uniform(-.2, .8), r, .05), 2.0))
        for M, w in T:
            g.stick(M, w, w * .4, C(112, 92, 62) * d); D = np.linalg.norm(np.diff(M, axis=0), axis=1).sum(); n = max(3, int(D / 23))
            for i in range(n + 1):
                t = i / n; k = min(len(M) - 2, int(t * (len(M) - 1))); p = M[k] + (M[k + 1] - M[k]) * (t * (len(M) - 1) - k); q = M[k + 1] - M[k]; a = math.atan2(q[0], q[1]); sg = 1 if i % 2 else -1
                if w > 3 and t < .10: continue
                for s2 in ((sg,) if i < n else (0, .6)):
                    aa = a + s2 * r.uniform(.45, 1.0); aa += .30 * math.sin(aa) * r.random(); L = r.uniform(88, 128); B = arc(p, aa, L, 9, (s2 or 1) * r.uniform(-1.05, -.35) if r.random() < .75 else r.uniform(.2, .8)); 
                    if B[:, 0].min() < 5 or B[:, 0].max() > W - 5 or B[:, 1].max() > W - 5 or B[:, 1].min() < 2: continue
                    X = np.linspace(0, 1, 10); ww = r.uniform(6.4, 8.6) * np.sin(np.pi * X ** .82) ** .75 + .5; k2 = r.random(); c = C(74, 106, 50) * r.uniform(.84, 1.18); c = C(132, 146, 62) * r.uniform(.9, 1.05) if k2 < .12 else C(134, 108, 56) if k2 < .13 else c; g.blade(B, ww, c * d, None, (1.15, .86), 1.28, .12, .78)
                if flowers and z and r.random() < .34: 
                    for _ in range(int(r.integers(1, 4))): e = p + r.normal(0, 12, 2); g.ball(np.clip(e, 10, W - 10), r.uniform(7.0, 9.4), C(222, 176, 40) * d * r.uniform(.9, 1.08))
    return g.done()

# ---------- banana ----------
SHAPE = Pc([0, .05, .085, .12, .18, .30, .50, .70, .85, .94, .98, 1.], [.045, .038, .06, .34, .66, .88, .96, .90, .70, .42, .20, .02])
def banana(cell, seed, tears):
    """one leaf: a thick pale rib, side veins nearly square to it, the blade pleated along them. Wind has slit it from the edge in to the rib, each strip lies a little differently"""
    _, _, W, H = CELL[cell]; w, h = W * K, H * K; r = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype(np.float32); Y = 1 - (y + .5) / h; X = ((x + .5) / w * 2 - 1) * 1.02; X = X - .035 * np.sin(Y * 3.1 + seed); U = np.abs(X); edge = SHAPE(Y); right = X > 0; q = Y - .055 * U ** 1.25 * (1 + 1.2 * Y)
    n = 6000; I = np.clip((q + .1) / 1.2 * n, 0, n - 1).astype(int) ; B, F, G = np.zeros((2, n)), np.zeros((2, n)), np.zeros((2, n))
    a = np.ones((h, w), bool); tone, tilt = np.ones((h, w), np.float32), np.zeros((h, w), np.float32)
    for s in (0, 1):
        m = right == bool(s); cut = np.sort(r.uniform(.14, .95, tears[s])) if tears[s] else np.array([]); cut = cut[np.r_[True, np.diff(cut) > .018]] if len(cut) else cut; strip = np.searchsorted(cut, q); k = len(cut) + 1; sh, ti, le = r.uniform(.84, 1.13, k), r.uniform(-.55, .55, k), r.uniform(.90, 1.0, k); out = np.clip((U / np.maximum(edge, .05) - .15) * 1.6, 0, 1); far = np.clip(U / .9, 0, 1)
        tone[m] = (1 + (sh[strip] - 1) * out)[m]; tilt[m] = (ti[strip] * out)[m]; a &= ~m | (U < np.maximum(edge * (le[strip] if k > 1 else 1), .03))
        for c in cut: deep = r.uniform(.07, .55) * (1 if r.random() < .8 else 1.3); wide = r.uniform(.004, .017); a &= ~(m & (np.abs(q - c - .004 * np.sin(U * 9 + c * 50)) < wide * np.clip(U - deep, 0, 1) ** .8 / .9) & (U > deep))
        big, fine = line(n, seed * 7 + s, 14, 60), line(n, seed * 7 + s + 3, 110, 330); B[s], F[s], G[s] = big, fine, np.gradient(big * .7 + fine * .25) * 60
    j = right.astype(int); big, fine, slope = B[j, I], F[j, I], G[j, I]; col = C(94, 124, 48) * np.ones((h, w, 1)); blot = cv2.resize(cloud(h // 4, w // 4, seed + 9, 9, 3), (w, h)); col = col * (1 + .09 * big + .075 * fine)[..., None] * tone[..., None] * np.where(right, .90, 1.08)[..., None] * (.90 + .22 * blot)[..., None]
    rel = U / np.maximum(edge, .02); col = col * (1 - .30 * np.exp(-((U - .05) / .05) ** 2))[..., None]; yel = (np.clip((rel - .80) * 4, 0, 1) * np.clip(blot * 1.7 - .45, 0, 1))[..., None]; col = col * (1 - .55 * yel) + C(164, 158, 72) * .55 * yel; brown = (np.clip((rel - .945) * 14, 0, 1) * np.clip((cv2.resize(cloud(h // 4, w // 4, seed + 19, 40, 3), (w, h)) - .36) * 4, 0, 1))[..., None]; col = col * (1 - .8 * brown) + C(112, 82, 44) * .8 * brown
    nor = np.dstack([np.where(right, 1, -1) * (.22 + .5 * (U < .12)), np.clip(slope, -.9, .9) * .55 + tilt, np.ones((h, w))]); R = .050 * (1 - Y) ** .8 + .010; t = X / R; on = np.abs(t) < 1; rc = C(166, 180, 98) * (1.10 - .20 * t - .30 * np.clip(np.abs(t) - .55, 0, 1))[..., None] * (.80 + .2 * np.clip(Y * 6, 0, 1))[..., None]; col[on] = rc[on]; nor[on] = np.dstack([t * .8, 0 * t, np.ones_like(t)])[on]; a |= on & (Y < .985)
    g = Page(cell, 0); g.c, g.a, g.nm = col.astype(np.float32), a.astype(np.float32), nor.astype(np.float32); g.nm /= np.linalg.norm(g.nm, axis=2, keepdims=True); return g.done()
def dry(seed=31):
    """a dead leaf hanging: brown, folded together lengthwise, in rags at the edge"""
    g = Page('dry', seed); r = g.r; W, H = g.w, g.h
    for z in range(3):
        for i in range(13):
            s = (i + r.random()) / 13 * 2 - 1; M = arc((W / 2 + s * 8, 2), s * .16, H * r.uniform(.62, .97) * (1 - .15 * abs(s)), 12, s * r.uniform(-.1, .5), r, .035); M[:, 0] = np.clip(M[:, 0], 4, W - 4); M[:, 1] = np.minimum(M[:, 1], H - 4); T = np.linspace(0, 1, 13); c = (C(134, 104, 62), C(108, 80, 48), C(154, 128, 82))[int(r.integers(3))] * r.uniform(.8, 1.1) * (.5, .78, 1)[z]; g.blade(M, r.uniform(7, 13) * np.clip(.25 + 2 * T, 0, 1) * np.clip((1.02 - T) * 3, 0, 1) ** .6, c, c * .8, (1.18, .78), 1.2, .08, .7, .9)
    g.stick(arc((W / 2, 0), .0, H * .7, 10, .05), 6, 2, (150, 122, 78)); return g.done()
def pseudo():
    """the false stem: leaf sheaths wrapped round one another, green above, below brown and papery where the old ones died"""
    w, h = 160, 1024; y, x = np.mgrid[0:h, 0:w]; v = 1 - y / h; u = x / w; fib = line(w, 13, 10, 70)[None, :] * .6 + (cloud(h, w, 14, 5, 40) * 2 - 1) * 1.2; green = C(118, 136, 66) * (1 + .07 * fib)[..., None] * (.80 + .25 * v)[..., None]; bl = np.clip((cloud(h, w, 15, 26, 7) - .60) * 5, 0, 1)[..., None]; green = green * (1 - .55 * bl) + C(66, 46, 36) * .55 * bl; c = green; nx = .22 * fib; r = np.random.default_rng(16)
    brown = C(126, 96, 60) * (1 + .20 * fib + .30 * (cloud(h, w, 17, 9, 14) - .5))[..., None]
    for i in range(9):                                 # sheath after sheath: an oblique edge, in its shadow the next one
        s0, sl, top = r.uniform(.05, .95), r.uniform(-.5, .5), r.uniform(.35, 1.05); d = (u - s0 - sl * (v - .5)) * w; on = v < top; e = np.exp(-(d / 1.8) ** 2) * on; sh = np.exp(-np.clip(d, 0, None) / 12) * (d > 0) * on; c = c * (1 - .35 * sh - .30 * e)[..., None]; nx = nx + e * .9
    for i in range(7):                                 # dead sheaths, torn off above
        s0, wd, top = r.uniform(0, 1), r.uniform(.10, .26), r.uniform(.16, .72); tp = top + .05 * line(w, 40 + i, 2, 14)[None, :] * .6; m = (np.abs(u - s0 - .12 * (v - .3)) < wd * (1.05 - .5 * v / top)) & (v < tp); rim = m & ((v > tp - .012) | (np.abs(np.abs(u - s0 - .12 * (v - .3)) - wd * (1.05 - .5 * v / top)) < .012)); k = r.uniform(.62, 1.12); c = np.where(m[..., None], brown * k, c); c = np.where(rim[..., None], C(70, 50, 32), c)
    c = c * (.62 + .38 * np.clip(v * 9, 0, 1))[..., None]; return c, np.ones((h, w)), np.dstack([nx, 0 * nx, 1 + 0 * nx])
def bunch(seed=51):
    """hands of green fruit in tiers, each finger bent upwards; goes round a barrel"""
    g = Page('bunch', seed); r = g.r; g.poly([(0, 16), (256, 16), (256, 496), (0, 496)], C(46, 56, 22), (0, 0, 1)); tiers = 7
    for j in range(tiers - 1, -1, -1):                 # j = 0 hangs lowest
        y = 6 + j * 66; n = 7; wide = 120 - 16 * abs(j - 3) ** 1.2 * .4
        for i in list(range(0, n, 2)) + list(range(1, n, 2)):
            s = (i + .5 * (j % 2) * .6) / (n - 1) * 2 - 1; x = 128 + s * (wide - 14); M = arc((x - s * 5, y + r.uniform(-3, 3)), s * .30, 92 * r.uniform(.9, 1.06), 9, -s * .5 + r.normal(0, .08)); M[:, 0] = np.clip(M[:, 0], 9, 247); M[:, 1] = np.minimum(M[:, 1], 507); X = np.linspace(0, 1, 10); w = 13.5 * np.clip(.45 + 2.4 * X, 0, 1) * np.clip((1.06 - X) * 3.2, 0, 1) ** .6; c = C(126, 146, 54) * r.uniform(.86, 1.12); g.blade(M, w, c, c * C(1.05, 1., .8), (1.12, .74), 1.18, .16, .50, 1.1); g.ball(M[-1], 3.6, (58, 44, 26))
    return g.done()
def bud():
    """the purple flower bud, drawn foot up"""
    g = Page('bud', 61); g.poly([(64 + 50 * math.sin(a) * (1 if a < math.pi else 1), 128 - 122 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 50)], (78, 30, 44), (0, 0, 1))
    for i, s in enumerate((-.75, .75, -.35, .4, 0)): M = arc((64 + s * 26, 2), s * .55, 246, 12, -s * 1.15); X = np.linspace(0, 1, 13); g.blade(M, 27 * np.sin(np.pi * X ** .9) ** .6 + .5, C(112, 42, 58) * (.72 + .09 * i), C(82, 34, 50), (1.2, .78), 0, 0, .8, .7)
    return g.done()

# ---------- bark ----------
def bark(kind):
    """betel: rings as far apart as on the palm, laid there and back, 6.4 m a turn. acacia: joins up with itself half a picture further up (base/wrap.py), laid as often as the trunk asks for"""
    x0, x1 = STRIP[kind]; w = x1 - x0 + 8; h = S
    if kind == 'betel':                                # ring after ring, where leaves have been; grey-green between, pale lichen
        r = np.random.default_rng(71); y, H = 0., np.full(h, .5); ring, below = np.zeros(h), np.zeros(h); Y = np.arange(h); cuts = []
        while y < h - 22: cuts.append(y); y += r.uniform(26, 46)
        for c in cuts: d = (Y - c + h / 2) % h - h / 2; ring += np.exp(-(d / 2.6) ** 2); below += np.exp(-((d - 6) / 3.4) ** 2)
        wob = (wave(h, w, 1., 72, 1, 2.5) - .5) * 7 + (wave(h, w, 1., 76, 2, 12) - .5) * 2; J = (Y[:, None] + wob).astype(int) % h; ring, below = ring[J], below[J]; a, b, l = .35 * wave(h, w, .8, 73, 3, 60) + .65 * wave(h, w, .10, 77, 3, 40), wave(h, w, .07, 74, 1, 9), wave(h, w, .12, 75, 2, 30); hgt = .45 + .22 * (a - .5) + .26 * ring - .20 * below
        col = C(116, 114, 92) * (.72 + .55 * a)[..., None]; gr = np.clip((b - .42) * 3, 0, 1)[..., None] * .6; col = col * (1 - gr) + C(94, 108, 66) * (.8 + .4 * a)[..., None] * gr; col = col * (1 - .34 * below)[..., None]; k = np.clip(ring, 0, 1)[..., None] * .42; col = col * (1 - k) + C(156, 150, 126) * k; li = np.clip((l - .64) * 7, 0, 1)[..., None] * .62; col = col * (1 - li) + C(182, 186, 170) * li
        return x0 - 4, col, np.dstack([-(np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 5, (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 5, np.ones_like(hgt)])
    w -= 8; N = lambda seed, lo, hi=1e9, stretch=1., fall=1.: forest.wrap.noise(h, w, seed, lo, hi, stretch, fall)      # smooth and grey when young, fine cracks up and down and a few across, knots
    t, b, c, l = N(85, 8, 52, 3., .7), N(82, 3, 16, 1.5), N(83, 1, 8), N(84, 1, 14, 1.4); up = np.clip(np.abs(N(81, 2, 16, 8., .9) - .5 + .12 * (t - .5)) / .075, 0, 1) ** .7; over = np.clip(np.abs(N(86, 3, 30, .2, 1.) - .5) / .025, 0, 1) ** .7
    hgt = np.clip((.30 + .70 * up) * (.74 + .26 * over) * (.62 + .30 * b) + .34 * (t - .5) + .08, 0, 1); col = C(126, 112, 94) * (.38 + .98 * hgt + .28 * (c - .5))[..., None]; li = np.clip((l + .15 * (t - .5) - .60) * 6, 0, 1)[..., None] * .45; col = col * (1 - li) + C(156, 156, 138) * li * (.5 + .6 * hgt)[..., None]
    return forest.strip(x0, col, hgt, (118.3, 106.7, 90.3), 5)        # mean colour: the far picture was taken of it

def draw():
    return {'pseudo': pseudo, 'shaft': shaft, 'dry': dry, 'frond_a': lambda: frond('frond_a', 1), 'frond_b': lambda: frond('frond_b', 2), 'banana_a': lambda: banana('banana_a', 3, (3, 5)), 'banana_b': lambda: banana('banana_b', 8, (15, 12)),
            'acacia_a': lambda: sprig('acacia_a', 41, False), 'acacia_b': lambda: sprig('acacia_b', 42, False, 8), 'acacia_f': lambda: sprig('acacia_f', 43, True), 'rice_a': lambda: rice('rice_a', 21, 0), 'rice_b': lambda: rice('rice_b', 22, 3), 'bunch': bunch, 'nuts': nuts, 'bud': bud, 'ear': ear_page}
def main(out):
    c = np.zeros((S, S, 3), np.float32); c[:] = (84, 104, 48); a = np.zeros((S, S), np.float32); n = np.zeros((S, S, 3), np.float32); n[..., 2] = 1
    for k in STRIP: x, col, nor = bark(k); c[:, x:x + col.shape[1]] = col; n[:, x:x + col.shape[1]] = nor; a[:, x:x + col.shape[1]] = 1
    for k, f in draw().items():
        x, y, w, h = CELL[k]; col, al, nor = f(); al = np.array(al, np.float32)
        if k not in ('pseudo', 'shaft'): al[:2] = al[-2:] = 0; al[:, :2] = al[:, -2:] = 0
        c[y:y + h, x:x + w], a[y:y + h, x:x + w], n[y:y + h, x:x + w] = col, al, nor; print(k, 'covers', round(float(al.mean()), 2))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6); os.makedirs(out + '/tex', exist_ok=True)
    forest.write(out + '/tex/farm', c, a, n)
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else OUT)
