"""One picture for the trees the hill woods of Taiwan are made of: Taiwan red pine, cypress, hemlock, fir (alive and dead), casuarina, mangrove (Kandelia). Everything is drawn here from nothing.
  python3 tools/nature/plants/forest_trees/atlas.py [folder]
Writes tex/forest_trees_c.webp (colour, clear where there is no leaf) and tex/forest_trees_n.webp (which way every leaf faces), read the same way as the two of `forest/`.
`STRIP` repeats up and down, `CELL` does not; both in pixels from the upper left corner."""
import importlib.util, math, os, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../../../styles/modern/realistic/nature/forest_trees')
def load(name, *p): s = importlib.util.spec_from_file_location(name, os.path.join(HERE, *p)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
F = load('forest_trees_tools', '..', 'forest', 'atlas.py'); way, wave = F.way, F.wave
S = 2048
STRIP = {'pine': (4, 120), 'cypress': (128, 260), 'grey': (268, 356), 'dead': (364, 420), 'casuarina': (428, 508)}
CELL = {'pine_a': (512, 0, 512, 512), 'pine_b': (1024, 0, 512, 512), 'cypress_a': (1536, 0, 512, 512),
        'cypress_b': (512, 512, 512, 512), 'hemlock_a': (1024, 512, 512, 512), 'hemlock_b': (1536, 512, 512, 512),
        'fir_a': (512, 1024, 512, 512), 'fir_b': (1024, 1024, 512, 512), 'twigs': (1536, 1024, 384, 512), 'pod': (1920, 1024, 128, 512),
        'casuarina_a': (512, 1536, 512, 512), 'casuarina_b': (1024, 1536, 512, 512), 'mangrove': (1536, 1536, 512, 512)}
def uv(cell, u, v):
    """(0..1, 0..1 from the foot up) inside a cell -> place in the picture, glTF way up"""
    x, y, w, h = CELL[cell]; e = 3; return (x + e + (w - 2 * e) * u) / S, (y + h - e - (h - 2 * e) * v) / S
C = lambda *a: np.array(a, float)
Page = F.Page
def at(P, t): k = min(len(P) - 2, int(t * (len(P) - 1))); f = t * (len(P) - 1) - k; d = P[k + 1] - P[k]; return P[k] + d * f, math.atan2(d[0], d[1])
def needle(g, p, a, L, w, col, bend=0.):
    """one thin needle: two slivers, a light and a dark one"""
    q = p + C(math.sin(a), math.cos(a)) * L * .55; e = q + C(math.sin(a + bend), math.cos(a + bend)) * L * .45
    if not (.006 < e[0] < .994 and .006 < e[1] < .994): return
    n = C(math.cos(a), -math.sin(a)); g.poly([p - n * w * .5, q - n * w, e, q, p], col * 1.14, (-n[0] * .6, -n[1] * .6, 1)); g.poly([p + n * w * .5, q + n * w, e, q, p], col * .84, (n[0] * .6, n[1] * .6, 1))
def inside(q, e=.02): return ((q > e) & (q < 1 - e)).all()

# ---------- pine ----------
def pine(seed, shoots):
    """a branch end of Taiwan red pine: bare rough twigs, and at the end of each a loose brush of long thin needles, two by two; sky between the brushes, so that it still reads as pine when it is small"""
    g = Page(seed); r = g.r
    def brush(P, L, w, dark, n=34):
        for i in range(n):
            t = .42 + .58 * (i / n) ** .75; p, a = at(P, min(.999, t)); sp = r.uniform(.15, 1.25) * (1.30 - .70 * t); k = r.random(); c = C(76, 100, 52) if k < .62 else C(100, 122, 64) if k < .94 else C(128, 106, 62); c = c * r.uniform(.78, 1.2) * dark
            for sg in (-1, 1): b = a + sg * sp + r.normal(0, .06); l = L * r.uniform(.70, 1.12); needle(g, p, b, l, w, c, r.normal(-.12 * sg, .12)); needle(g, p, b + r.uniform(.03, .09), l * .97, w, c * .9, r.normal(-.12 * sg, .12))
        p, a = at(P, .999)
        for i in range(9): needle(g, p, a + r.normal(0, .25), L * r.uniform(.6, .95), w, C(110, 132, 72) * r.uniform(.85, 1.1) * dark, 0)
    for z in range(2):
        dark = (.58, 1.)[z]; main, _ = way((.5, 0), r.uniform(-.1, .1), .70, 10, r, .07); T = [(main, .009)]
        for i in range(shoots):
            t = .16 + .74 * (i + r.uniform(.1, .9)) / shoots; p, a = at(main, t); sg = 1 if (i + z) % 2 else -1; q, _ = way(p, a + sg * r.uniform(.80, 1.25) * (1.15 - .45 * t), .44 * (1.15 - .60 * t) * r.uniform(.85, 1.1), 7, r, .08, .40)
            if inside(q, .06): T.append((q, .0062))
        for q, w in T: g.stick(q, w, w * .5, C(118, 92, 68) * dark)
        for q, w in T: brush(q if w < .008 else q[4:], .155, .0021, dark)
        for i in range(2 * z):
            q = T[int(r.integers(1, len(T)))][0]; p = q[2]; a = r.uniform(-2, 2)           # an old cone
            for j in range(7):
                for sg in (-1, 1): g.leaf(p + C(math.sin(a), math.cos(a)) * j * .0052, a + sg * .8, .017 * (1 - .07 * j), .0058, C(112, 84, 60) * dark, .7, 0)
    return g.done()

# ---------- cypress ----------
def cypress(seed, wide, fingers):
    """a hanging spray of cypress: a few long fingers with sky between them, each a flat lace of branchlets with scale leaves pressed on them; widest near the foot, yellow-green at the tips"""
    g = Page(seed); r = g.r
    def lace(P, w, dark):
        n = len(P) - 1
        for i in range(n):
            t = i / n; c = (C(60, 82, 52) * (1 - .6 * t) + C(104, 122, 70) * .6 * t) * dark * r.uniform(.86, 1.14); ww = w * (1 - .45 * t); d = P[i + 1] - P[i]; l = np.linalg.norm(d) + 1e-9; q = C(d[1], -d[0]) / l
            g.poly([P[i] - q * ww, P[i] - q * ww * 1.25 + d * .5, P[i + 1] - q * ww * .8, P[i + 1], P[i]], c * 1.12, (-q[0] * .6, -q[1] * .6, 1)); g.poly([P[i] + q * ww, P[i] + q * ww * 1.25 + d * .5, P[i + 1] + q * ww * .8, P[i + 1], P[i]], c * .82, (q[0] * .6, q[1] * .6, 1))
    def grow(p, a, L, lv, dark):
        n = max(4, int(L / .020)); q, _ = way(p, a, L, n, r, .035, (0, .9, .4, 0)[lv]); q = q[[inside(x, .012) for x in q]]
        if len(q) < 3: return
        if lv < 3:
            m = (fingers, int(L / .034), int(L / .0165))[lv]
            for i in range(m):
                t = .08 + .92 * (i + r.uniform(.25, .75)) / m; x, b = at(q, min(.99, t)); sg = 1 if i % 2 else -1; l = (wide * (1.12 - .72 * t), .105 * (1.1 - .6 * t), .034 * (1.1 - .5 * t))[lv] * r.uniform(.78, 1.12); grow(x, b + sg * r.uniform(*((.55, .80), (.6, .9), (.6, .9))[lv]), l, lv + 1, dark)
        if lv < 2: g.stick(q, (.0062, .0030)[lv], (.0022, .0014)[lv], C(106, 88, 58) * dark)
        lace(q if lv else q[len(q) * 2 // 3:], (.0052, .0050, .0046, .0042)[lv], dark)
    for z in range(2): grow((.5 + r.uniform(-.02, .02) * (z < 1), 0), r.uniform(-.06, .06), .76 + .05 * z, 0, (.56, 1.)[z])
    return g.done()

# ---------- hemlock, fir ----------
def flat(seed, kind):
    """a flat bough. hemlock: fine forking twigs with short blunt needles lying left and right, air between them. fir: stiff twigs in pairs, each a thick brush"""
    g = Page(seed); r = g.r; fir = kind == 'fir'; base, tip = (C(46, 64, 48), C(86, 106, 76)) if fir else (C(64, 80, 48), C(110, 126, 72)); nl, nw, gap = (.034, .0031, .0062) if fir else (.0235, .0030, .0078)
    def brush(P, dark, t0=0.):
        D = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); n = max(3, int(D / gap))
        for i in range(n):
            t = (i + .5) / n
            if t < t0: continue
            p, a = at(P, t); c = base + (tip - base) * (t ** 2.5) * .75; c = C(122, 98, 58) if r.random() < .010 else c
            for sg in (-1, 1): l = nl * r.uniform(.8, 1.15) * (1.05 - .35 * t); needle(g, p, a + sg * r.uniform(.75, 1.2) * (1 - .35 * t), l, nw, c * dark * r.uniform(.78, 1.2), -sg * .3)
            if fir or i % 2: needle(g, p, a + r.uniform(-.5, .5), nl * .72, nw, c * 1.14 * dark * r.uniform(.85, 1.15))
    for z in range(2):
        dark = (.56, 1.)[z]; main, _ = way((.5 + r.uniform(-.03, .03) * (z < 1), 0), r.uniform(-.1, .1), .91, 14, r, .018 if fir else .045); T = [(main, .0075, .06)]; n = (8 if fir else 11)
        for i in range(n):
            t = .09 + .86 * (i + (.5 if fir else r.uniform(.2, .8))) / n
            for sg in ((-1, 1) if fir else ((1,) if (i + z) % 2 else (-1,))):
                p, a = at(main, t); L = (.52 if fir else .54) * (min(1, .62 + 2.2 * t) * (1.06 - .84 * t)) * r.uniform(.80, 1.08); q, _ = way(p, a + sg * (r.uniform(.78, .98) if fir else r.uniform(.72, 1.12)), L, 8, r, .03 if fir else .06, .25); T.append((q, .0045, 0))
                m = int(L / (.070 if fir else .050))
                for j in range(m):
                    u = .16 + .78 * (j + .5) / m; x, b = at(q, u); l = min(.12, L * .40) * (1.08 - .66 * u) * r.uniform(.75, 1.15)
                    if l < .025 or r.random() < .08: continue
                    for s2 in ((-1, 1) if fir and j % 2 == 0 else ((1,) if j % 2 else (-1,))): q2, _ = way(x, b + s2 * r.uniform(.65, 1.0), l, 4, r, .05, .2); T.append((q2, .0026, 0))
        T = [(q[[inside(x, .012) for x in q]], w, t0) for q, w, t0 in T]; T = [x for x in T if len(x[0]) > 2]
        for q, w, t0 in T: g.stick(q, w, w * .45, C(116, 94, 66) * dark)
        for q, w, t0 in T[::-1]: brush(q, dark, t0)
    return g.done()
def squeeze(im, w): return cv2.resize(im.astype(np.float32), (w, 512), interpolation=cv2.INTER_AREA)
def twigs(seed):
    """dead twigs of a fir: bleached, bare, broken"""
    g = Page(seed); r = g.r
    def grow(p, a, L, w, lv, dark):
        q, _ = way(p, a, L, 8, r, .10, .1); q = q[[inside(x, .01) for x in q]]
        if len(q) < 3: return
        g.stick(q, w, w * .45, C(168, 160, 146) * dark * r.uniform(.85, 1.1))
        if lv < 3:
            m = (10, 5, 3)[lv]
            for i in range(m):
                t = .12 + .85 * (i + r.random()) / m; x, b = at(q, min(.99, t)); sg = 1 if i % 2 else -1; grow(x, b + sg * r.uniform(.6, 1.25), L * r.uniform(.28, .52) * (1.1 - .5 * t), w * .52, lv + 1, dark)
    for z in range(2): grow((.5, 0), r.uniform(-.06, .06), .9, .0125, 0, (.62, 1.)[z])
    return g.done()

# ---------- casuarina ----------
def horsetail(seed, tails, spread):
    """casuarina: a thin twig, and from it a few horsetails of long grey-green strands as fine as string; each tail keeps together, and there is sky between them"""
    g = Page(seed); r = g.r
    for z in range(2):
        dark = (.56, 1.)[z]; main, _ = way((.5, 0), r.uniform(-.06, .06), .50, 10, r, .05); g.stick(main, .0062, .002, C(100, 86, 68) * dark)
        for i in range(tails):
            t = .06 + .93 * (i + r.uniform(.2, .8)) / tails; p, a = at(main, min(.99, t)); sg = 1 if (i + z) % 2 else -1; a1 = a + sg * r.uniform(.45, .85) * spread * (1.1 - .7 * t); L = r.uniform(.46, .62) * (1.05 - .25 * t); q, _ = way(p, a1, L * .55, 7, r, .05, .5); g.stick(q, .0034, .0012, C(100, 88, 68) * dark)
            for j in range(25):
                u = r.uniform(0, .98) ** 1.1; x, b = at(q, u); b = b + r.normal(0, .15); l = L * r.uniform(.42, .78); k = r.random(); c = (C(82, 96, 66) if k < .62 else C(106, 118, 82) if k < .94 else C(128, 114, 80)) * dark * r.uniform(.8, 1.18); y, _ = way(x, b, l, 7, r, .045, .6 + r.normal(0, .3)); y = y[[inside(v, .01) for v in y]]
                if len(y) < 3: continue
                n = len(y) - 1
                for e in range(n):
                    d = y[e + 1] - y[e]; o = C(d[1], -d[0]) / (np.linalg.norm(d) + 1e-9); w0, w1 = .0028 * (1 - .6 * e / n), .0028 * (1 - .6 * (e + 1) / n); kk = 1.1 if e % 2 else .92; g.poly([y[e] - o * w0, y[e + 1] - o * w1, y[e + 1], y[e]], c * 1.14 * kk, (-o[0], -o[1], 1)); g.poly([y[e] + o * w0, y[e + 1] + o * w1, y[e + 1], y[e]], c * .82 * kk, (o[0], o[1], 1))
    return g.done()

# ---------- mangrove ----------
def kandelia(seed):
    """Kandelia: thick blunt glossy leaves, two by two and crowded at the ends of stout twigs"""
    g = Page(seed); r = g.r
    for z in range(3):
        dark = (.44, .72, 1.)[z]; main, _ = way((.5, 0), r.uniform(-.1, .1), .74, 9, r, .06); T = [main]
        for i in range(8): t = .16 + .80 * (i + r.uniform(.1, .9)) / 8; p, a = at(main, t); sg = 1 if (i + z) % 2 else -1; q, _ = way(p, a + sg * r.uniform(.6, 1.15) * (1.15 - .5 * t), .40 * (1.15 - .62 * t) * r.uniform(.8, 1.1), 6, r, .08, .5); T.append(q)
        for q in T: g.stick(q, .0075, .0040, C(122, 96, 70) * dark)
        for q in T:
            for t in (.42, .62, .78, .90, .99):
                p, a = at(q, t)
                for sg in (-1, 1):
                    b = a + sg * (r.uniform(.65, 1.15) * (1.3 - .75 * t)); l = r.uniform(.090, .125); e = p + C(math.sin(b), math.cos(b)) * l
                    if not inside(e, .012): continue
                    k = r.random(); c = C(66, 92, 46) if k < .74 else C(94, 118, 56) if k < .978 else C(150, 136, 62); c = c * dark * r.uniform(.85, 1.15); g.leaf(p, b, l, l * .215, c, 1.06, r.uniform(-.25, .25)); g.stick([p + (e - p) * .08, p + (e - p) * .85], l * .016, l * .006, c * 1.5)
    return g.done()
def pod(seed=5):
    """the long green seedlings that hang from Kandelia like pencils, drawn foot up"""
    g = Page(seed); r = g.r
    for i, (x, L) in enumerate(((.20, .62), (.50, .92), (.80, .76))):
        M = np.array([[x + .05 * math.sin(t * 2 + i) * t, .004 + L * t] for t in np.linspace(0, 1, 15)]); T = np.linspace(0, 1, 15); g.leaf(M[0], .5, .10, .07, C(120, 104, 56), .8); g.leaf(M[0], -.5, .10, .07, C(138, 120, 62), .8)
        W = np.interp(T, [0, .10, .16, .7, .93, 1], [.022, .03, .050, .070, .050, .004])
        for j in range(14):
            c = C(122, 146, 72) * (1 - .25 * T[j]) + C(96, 62, 44) * .30 * max(0, T[j] - .75) * 4 * .5
            for a, b, k, nx in ((-1, -.4, .98, -.8), (-.4, .2, 1.22, -.2), (.2, .65, .92, .4), (.65, 1, .64, .9)): g.poly([M[j] + C(W[j] * a, 0), M[j] + C(W[j] * b, 0), M[j + 1] + C(W[j + 1] * b, 0), M[j + 1] + C(W[j + 1] * a, 0)], c * k, (nx, 0, .8))
    return g.done()

# ---------- bark ----------
def plates(h, w, nx, ny, seed, j=.42):
    """a wall of cells that repeats up and down and has mirror edges: (distance to the nearest edge 0.., a number per cell)"""
    r = np.random.default_rng(seed); gx, gy = w / nx, h / ny; P = [((i + .5 * (k % 2) + r.uniform(-j, j)) * gx, (k + .5 + r.uniform(-j, j)) * gy, r.random()) for k in range(ny) for i in range(-1, nx + 1)]; P = np.array([(x, y + d * h, v) for x, y, v in P for d in (-1, 0, 1) if -3 * gy < y + d * h < h + 3 * gy])
    wx, wy = (wave(h, w, w / h * 2, seed + 1, 2, 9) - .5) * gx * .55, (wave(h, w, w / h * 1.5, seed + 2, 2, 9) - .5) * gy * .6; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); X = X + wx; Y = Y + wy; a = np.full((h, w), 1e9); b = a.copy(); v = np.zeros((h, w))
    for x, y, q in P: d = ((X - x) / gx) ** 2 + ((Y - y) / gy) ** 2; n = d < a; b = np.where(n, a, np.minimum(b, d)); v = np.where(n, q, v); a = np.where(n, d, a)
    return np.sqrt(b) - np.sqrt(a), v
def bark(kind):
    x0, x1 = STRIP[kind]; w = x1 - x0 + 8; h = S; k = len(kind); gr = lambda st, seed, lo, hi=1e9: wave(h, w, st * w / h, seed, lo, hi); fine, hair, big = gr(1.5, 31 + k, 14), gr(14, 32 + k, 5), gr(1.5, 33 + k, 1, 4); t = lambda *a: C(*a)
    if kind == 'pine':                                # long scaly plates, grey outside, rust-brown where they have flaked, deep dark cracks
        e, v = plates(h, w, 3, 26, 7); e2, v2 = plates(h, w, 6, 84, 8); crack = .25 + .75 * np.clip(e / .20, 0, 1) ** .6; flake = .5 + .5 * np.clip(e2 / .12, 0, 1); hgt = crack * (.50 + .22 * v + .16 * flake) + .30 * (fine - .5) + .16 * (hair - .5); old = np.clip((v * .5 + v2 * .5 + big * .5 - .52) * 2.4, 0, 1)[..., None]
        col = (t(132, 98, 76) * (1 - old) + t(126, 114, 100) * old) * (.16 + 1.02 * np.clip(hgt, 0, 1)[..., None]) * (.90 + .20 * v2[..., None])
    elif kind == 'cypress':                            # red-brown, in long strips that fray; furrows run up the whole trunk
        x = np.arange(w)[None, :]; sway = (gr(9, 41, 1, 5) - .5) * 30; f = np.abs(np.sin((x + sway) / w * np.pi * 3.5)) ** .7; f2 = gr(11, 42, 5); hgt = np.clip(.42 * f + .50 * f2 + .24 * hair + .30 * (fine - .5) - .08, 0, 1); col = (t(134, 100, 78) * (1 - .6 * big[..., None]) + t(134, 120, 106) * .6 * big[..., None]) * (.20 + 1.0 * hgt[..., None] ** 1.1)
        m = np.clip((gr(2, 44, 1, 8) - .58) * 4, 0, 1)[..., None] * .45; col = col * (1 - m) + t(92, 102, 60) * m * (.4 + .8 * hgt[..., None])
    elif kind == 'grey':                               # hemlock and fir: grey-brown, small flat scales, pale lichen
        e, v = plates(h, w, 6, 30, 9, .46); crack = .2 + .8 * np.clip(e / .22, 0, 1) ** .6; hgt = np.clip(crack * (.52 + .26 * v) + .34 * (fine - .5) + .24 * (hair - .5) + .05, 0, 1); col = (t(112, 98, 84) * (1 - .6 * v[..., None]) + t(126, 118, 108) * .6 * v[..., None]) * (.24 + .98 * hgt[..., None]); l = np.clip((gr(1.2, 45, 2, 14) - .60) * 5, 0, 1)[..., None]; col = col * (1 - .5 * l) + t(154, 160, 142) * .5 * l * (.5 + .7 * hgt[..., None])
    elif kind == 'dead':                               # bare wood in the weather: silver, long cracks
        f = gr(18, 51, 2, 40); hgt = np.clip(.72 * f + .34 * hair, 0, 1); col = t(160, 154, 142) * (.56 + .56 * hgt[..., None]) * (1 - .30 * (big[..., None] - .3)); cr = np.clip((.27 - f) * 8, 0, 1)[..., None]; col = col * (1 - .7 * cr) + t(78, 70, 60) * .7 * cr
    else:                                              # casuarina: grey-brown, splitting into short upright flakes
        e, v = plates(h, w, 5, 22, 12, .46); crack = np.clip(e / .28, 0, 1) ** .7; f = gr(10, 52, 3, 50); hgt = np.clip(crack * (.34 + .2 * v) + .55 * f + .2 * (fine - .5), 0, 1); col = (t(118, 100, 84) * (1 - .5 * v[..., None]) + t(134, 124, 112) * .5 * v[..., None]) * (.24 + .98 * hgt[..., None])
    gx, gy = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 5, (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 5; gx[:, 0] = gx[:, -1] = 0; n = np.dstack([-gx, gy, np.ones_like(gx)]); return x0 - 4, col, n / np.linalg.norm(n, axis=2, keepdims=True)

def draw(): return {'pine_a': lambda: pine(11, 6), 'pine_b': lambda: pine(14, 7), 'cypress_a': lambda: cypress(21, .46, 11), 'cypress_b': lambda: cypress(22, .38, 9), 'hemlock_a': lambda: flat(31, 'hemlock'), 'hemlock_b': lambda: flat(32, 'hemlock'), 'fir_a': lambda: flat(41, 'fir'), 'fir_b': lambda: flat(42, 'fir'), 'twigs': lambda: twigs(45), 'pod': pod, 'casuarina_a': lambda: horsetail(51, 6, 1.), 'casuarina_b': lambda: horsetail(52, 5, .8), 'mangrove': lambda: kandelia(61)}
def one(k): return draw()[k]()
def main(out):
    from multiprocessing import Pool
    c = np.zeros((S, S, 3), np.float32); c[:] = (72, 88, 48); a = np.zeros((S, S), np.float32); n = np.zeros((S, S, 3), np.float32); n[..., 2] = 1; a[:, :512] = 1; c[:, :512] = (110, 96, 82)
    for k in STRIP: x, col, nor = bark(k); c[:, x:x + col.shape[1]] = col; n[:, x:x + col.shape[1]] = nor
    with Pool() as p: P = dict(zip(CELL, p.map(one, CELL)))
    for k, (col, al, nor) in P.items():
        x, y, w, h = CELL[k]
        if w != 512: col, al, nor = squeeze(col, w), squeeze(al, w), squeeze(nor, w)
        al = al.copy(); al[:2] = al[-2:] = 0; al[:, :2] = al[:, -2:] = 0; c[y:y + h, x:x + w], a[y:y + h, x:x + w], n[y:y + h, x:x + w] = col, al, nor; print(k, 'covers', round(float(al.mean()), 2))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6); os.makedirs(out + '/tex', exist_ok=True)
    cv2.imwrite(out + '/tex/forest_trees_c.webp', np.dstack([c[..., ::-1], a * 255]).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88]); cv2.imwrite(out + '/tex/forest_trees_n.webp', ((n * .5 + .5) * 255)[..., ::-1].clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 86])
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else OUT)
