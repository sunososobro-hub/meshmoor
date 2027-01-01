"""One picture for what grows in gardens, temple yards and by the street: clipped shrubs, cherry, pine, cypress, a round tree, shell ginger, hibiscus. Everything is drawn here from nothing.
  python3 tools/nature/plants/garden/atlas.py [folder]
Writes tex/garden_c.webp (colour, clear where there is no leaf) and tex/garden_n.webp (which way every leaf faces), read the same way as the two of `forest/` and `farm/`.
The drawing tools are those of ../farm/atlas.py; `STRIP` repeats up and down, `CELL` does not, both in pixels from the upper left corner."""
import importlib.util, math, os, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../../../styles/modern/realistic/nature/garden')
def load(name, *p): s = importlib.util.spec_from_file_location(name, os.path.join(HERE, *p)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
B = load('garden_tools', '..', 'farm', 'atlas.py')     # a copy of our own, with our own places in the picture
S, C, arc, wave, cloud, line = B.S, B.C, B.arc, B.wave, B.cloud, B.line
STRIP = {'cherry': (4, 100), 'pine': (108, 236), 'cypress': (244, 316), 'smooth': (324, 380)}
CELL = {'ginger_a': (384, 0, 128, 768), 'ginger_b': (384, 768, 128, 768), 'petal': (384, 1536, 128, 256), 'stamen': (384, 1792, 64, 256), 'calyx': (448, 1792, 64, 256),
        'shrub_mat': (512, 0, 512, 512), 'shrub_tip': (1024, 0, 512, 512), 'round_a': (1536, 0, 512, 512), 'cherry_a': (512, 512, 512, 512), 'cherry_b': (1024, 512, 512, 512), 'round_b': (1536, 512, 512, 512),
        'pine_a': (512, 1024, 512, 512), 'pine_b': (1024, 1024, 512, 512), 'court_a': (1536, 1024, 512, 512), 'raceme': (512, 1536, 256, 512), 'hib_flower': (768, 1536, 256, 256), 'pine_top': (768, 1792, 256, 256), 'hib': (1024, 1536, 512, 512), 'court_b': (1536, 1536, 512, 512)}
B.STRIP.clear(); B.STRIP.update(STRIP); B.CELL.clear(); B.CELL.update(CELL); uv = B.uv; K = B.K

class Page(B.Page):
    def shade(s, p, r, k, squash=1.):
        """a soft shadow on what is already there, so that what is drawn next lies above it"""
        x, y = p[0] * K, (s.h - p[1]) * K; R = r * K; x0, x1, y0, y1 = max(0, int(x - R * 2)), min(s.w * K, int(x + R * 2)), max(0, int(y - R * 2)), min(s.h * K, int(y + R * 2))
        if x1 <= x0 or y1 <= y0: return
        Y, X = np.mgrid[y0:y1, x0:x1]; s.c[y0:y1, x0:x1] *= (1 - k * np.exp(-(((X - x) / R) ** 2 + ((Y - y) / R / squash) ** 2) * 1.4))[..., None]
    def leaf(s, p, a, L, W, col, bend=0., f=(1., 1.), fat=.9, gloss=.25, veins=4, tip=1.08, foot=.72, rib=1.38, teeth=0., cup=.55, n=9, clip=True):
        """a broad leaf from p towards a (0 = up): W = half its width, f = how much of each half is seen, fat < 1 = widest below the middle, > 1 = above it. One half shines"""
        M = arc(p, a, L, n, bend)
        if clip and (M.min() < 4 or M[:, 0].max() > s.w - 4 or M[:, 1].max() > s.h - 4): return False
        T = np.linspace(0, 1, n + 1); w = W * np.sin(np.pi * np.clip(T, 0, 1) ** fat) ** .80; w[0] = max(.5, W * .06); w[-1] = .2; D = np.gradient(M, axis=0); D /= np.linalg.norm(D, axis=1)[:, None] + 1e-9; Q = np.c_[D[:, 1], -D[:, 0]]; col = np.array(col, float); hi = C(206, 220, 196); gl = 0 if Q[n // 2] @ C(-.6, .8) > 0 else 1
        for h, sg in enumerate((1, -1)):
            lit = .5 + .5 * (Q[n // 2] * sg) @ C(-.55, .83); k0 = .80 + .36 * lit; W2 = w * f[h]
            if teeth: W2 = W2 * (1 + teeth * np.where(np.arange(n + 1) % 2, .5, -.5) * (T > .2) * (T < .97))
            for b0, b1, kb, cu in ((0, .34, .92, .5), (.34, .72, 1.02, .9), (.72, 1, 1.06, 1.4)):
                for i in range(n):
                    t = (i + .5) / n; c = col * k0 * kb * (foot + (1 - foot) * min(1, t * 2.6)) * (1 + (tip - 1) * t)
                    if gloss and h == gl and b0 == .34 and .18 < t < .80: c = c * (1 - gloss) + hi * gloss * (.75 + .5 * lit)
                    s.poly([M[i] + Q[i] * sg * W2[i] * b0, M[i] + Q[i] * sg * W2[i] * b1, M[i + 1] + Q[i + 1] * sg * W2[i + 1] * b1, M[i + 1] + Q[i + 1] * sg * W2[i + 1] * b0], c, (Q[i][0] * sg * cup * cu, Q[i][1] * sg * cup * cu, 1))
            for j in range(veins):
                i = 1 + int((n - 3) * (j + .5) / veins); e = M[i + 1] + (M[min(n, i + 2)] - M[i + 1]) * .4 + Q[i + 1] * sg * W2[i + 1] * .84; d = e - M[i]; q = C(d[1], -d[0]) / (np.linalg.norm(d) + 1e-9) * max(.30, W * .022); s.poly([M[i] - q, M[i] + q, e], col * k0 * 1.20, (0, 0, 1))
        if rib: r0 = max(.55, W * .075); s.poly(np.r_[M[:-1] - Q[:-1] * np.linspace(r0, .25, n)[:, None], (M[:-1] + Q[:-1] * np.linspace(r0, .25, n)[:, None])[::-1]], col * rib, (0, 0, 1))
        return True

# ---------- clipped shrub ----------
def rosette(g, p, a, tilt, L, col, d, new=0., n=7):
    """the end of a shoot seen from outside: thick leaves round a bud, the outer ones larger. a, tilt = where the shoot points and how far it leans away"""
    r = g.r; c0, s0 = math.cos(a), math.sin(a); g.shade(p, L * .85, .55)
    for ring, (m, l, k) in enumerate(((n, 1., .86), (4, .66, 1.02), (2, .36, 1.2))):
        o = r.uniform(0, 6.28)
        for i in range(m):
            b = o + 2 * math.pi * i / m + r.normal(0, .14); v = C(math.sin(b), math.cos(b)); al, ac = v[0] * s0 + v[1] * c0, v[0] * c0 - v[1] * s0; al = al * (1 - tilt) + tilt * .42; w = C(al * s0 + ac * c0, al * c0 - ac * s0); q = float(np.linalg.norm(w)); ll = L * l * max(.34, q) * r.uniform(.86, 1.1); f = (1., r.uniform(.55, 1.)) if r.random() < .5 else (r.uniform(.55, 1.), 1.)
            fresh = C(150, 176, 74) * r.uniform(.88, 1.08); c = col * r.uniform(.88, 1.12); mix = np.clip(new * (.35 + .5 * ring), 0, 1); c = c * (1 - mix) + fresh * mix
            g.leaf(p + w / max(q, .1) * L * .04, math.atan2(w[0], w[1]), ll, L * l * .225 * (1.12 - .12 * ring), c * d * k, r.uniform(-.3, .3), f, 1.18, .20, 3 if l > .6 else 0)
def shrub_mat(seed=101):
    """a piece of the face of a clipped bush: one shoot end beside the other, dark between them, its edge made of leaves"""
    g = Page('shrub_mat', seed); r = g.r; base = C(78, 106, 46); g.poly([(256 + 196 * math.cos(a) * (1 + .06 * math.sin(5 * a)), 256 + 196 * math.sin(a) * (1 + .06 * math.cos(4 * a))) for a in np.linspace(0, 6.283, 60)], (22, 30, 16), (0, 0, 1))
    for z, (q, L) in enumerate(((7, 64), (7, 66), (6, 66))):
        d = (.42, .72, 1.)[z]; spots = [((i + .5 * (j % 2) + r.uniform(.15, .85)) / q * 540 - 25, (j + r.uniform(.15, .85)) / q * 540 - 14) for i in range(q) for j in range(q)]; r.shuffle(spots)
        for p in spots:
            o = C(*p) - 256; l = np.linalg.norm(o)
            if l < 196: rosette2(g, p, math.atan2(o[0], o[1]) + r.normal(0, .5), .05 + .55 * (l / 196) ** 2 * r.uniform(.6, 1.1), L * r.uniform(.85, 1.12), base * r.uniform(.86, 1.14), d, r.uniform(0, .9) if r.random() < .40 and z else 0)
    return g.done()
def rosette2(g, p, *a):
    """the same, and it may hang over the edge of the picture"""
    old = g.leaf; g.leaf = lambda *q, **k: old(*q, clip=False, **k)
    try: rosette(g, C(*p), *a)
    finally: del g.leaf
def shrub_tip(seed=102):
    """a shoot or two standing out of the clipped face: twigs with leaves in pairs, pale new ones at the ends"""
    g = Page('shrub_tip', seed); r = g.r; base = C(80, 108, 46); W = 512
    for z in range(3):
        d = (.48, .76, 1.)[z]; main = arc((W / 2 + r.uniform(-14, 14), 0), r.uniform(-.12, .12), W * (.66, .72, .74)[z], 10, r.uniform(-.25, .25), r, .03); T = [(main, 1.)]
        for i in range(6): k = 1 + int(i * 1.35); sg = 1 if (i + z) % 2 else -1; T.append((arc(main[k], sg * r.uniform(.65, 1.15), W * r.uniform(.24, .36) * (1.1 - .05 * k), 6, -sg * r.uniform(.1, .6), r, .05), .6))
        for M, w in T:
            g.stick(M, 3.4 * w, 1.6 * w, C(112, 104, 66) * d); n = len(M) - 1
            for i in range(1 if w < 1 else 2, n):
                D = M[i + 1] - M[i]; a = math.atan2(D[0], D[1])
                for sg in (-1, 1):
                    c = base * r.uniform(.84, 1.16); t = i / n; c = c * (1 - .45 * t) + C(138, 164, 68) * .45 * t; g.leaf(M[i], a + sg * r.uniform(.65, 1.15), r.uniform(58, 76) * (1.05 - .25 * t), r.uniform(13, 17), c * d, -sg * r.uniform(.1, .6), (1., r.uniform(.5, 1.)) if r.random() < .5 else (r.uniform(.5, 1.), 1.), 1.15, .20, 3)
            D = M[-1] - M[-2]; e = np.clip(M[-1], 74, W - 74); rosette(g, e, math.atan2(D[0], D[1]), r.uniform(.35, .7), 62 * r.uniform(.85, 1.05), base * 1.05, d, r.uniform(.5, 1.), 6)
    return g.done()

# ---------- cherry ----------
def blossom(g, p, R, a, q, d, warm, half=False):
    """one flower: five notched petals, pale at the edge and deeper to the heart, stamens with yellow ends. a, q = the way it is turned and how much of it is seen from the front"""
    r = g.r; c, s = math.cos(a), math.sin(a); o = r.uniform(0, 6.28); T = lambda x, y: C(p[0] + x * c + y * q * s, p[1] - x * s + y * q * c); rim, mid, deep = C(248, 222, 228) * (1 - warm) + C(240, 190, 206) * warm, C(240, 190, 206) * (1 - warm) + C(226, 150, 178) * warm, C(196, 92, 126)
    for i in r.permutation(5):
        b = o + i * 2 * math.pi / 5 + r.normal(0, .06); u, v = C(math.sin(b), math.cos(b)), C(math.cos(b), -math.sin(b)); k = d * (.90 + .14 * (u[0] * -.5 + u[1] * .8)) * r.uniform(.95, 1.05); nrm = (u[0] * .45, u[1] * .45, 1)
        for sg in (-1, 1):
            out = [(.06, .02), (.30, .22), (.62, .41), (.86, .36), (1.0, .17), (.90, 0)]; f = lambda sc: [T(*((u * x + v * sg * y) * R * sc)) for x, y in out]; kk = k * (1.04 if sg < 0 else .95); g.poly(f(1.) + [T(0, 0)], rim * kk, nrm); g.poly([T(*((u * x + v * sg * y * .74) * R)) for x, y in ((.05, .02), (.30, .2), (.58, .34), (.74, .2), (.70, 0))] + [T(0, 0)], mid * kk, nrm)
        g.poly([T(*(u * R * .05 + v * R * .03)), T(*(u * R * .44)), T(*(u * R * .05 - v * R * .03))], deep * k, (0, 0, 1))
    g.poly([T(R * .13 * math.cos(t), R * .13 * math.sin(t)) for t in np.linspace(0, 6.28, 10)], deep * d * .8, (0, 0, 1))
    for i in range(9):
        b = o + i * .7 + r.normal(0, .1); l = R * r.uniform(.26, .42); e = T(math.sin(b) * l, math.cos(b) * l); w = C(.5, .5); g.poly([T(0, 0) - w * .6, T(0, 0) + w * .6, e + w * .5, e - w * .5], C(246, 214, 222) * d, (0, 0, 1)); g.ball(e, max(1.1, R * .05), C(226, 176, 62) * d)
def cherry(cell, seed, twigs):
    """a branch in full flower: on every spur a bunch of three to six flowers on thin stalks, some buds, the bark to be seen between the bunches, here and there a young bronze leaf"""
    g = Page(cell, seed); r = g.r; W = 512
    for z in range(3):
        d = C(*((.74, .60, .64), (.90, .82, .84), (1, 1, 1))[z]); main = arc((W / 2 + r.uniform(-16, 16), 0), r.uniform(-.14, .14), W * (.80, .84, .82)[z], 12, r.uniform(-.35, .35), r, .06); T = [(main, 1.)]
        for i in range(twigs): k = 1 + int(i * 9 / twigs); sg = 1 if (i + z) % 2 else -1; T.append((arc(main[k], sg * r.uniform(.7, 1.3), W * r.uniform(.28, .48) * (1.05 - .05 * k), 7, -sg * r.uniform(-.1, .8), r, .07), .6))
        spots = []
        for M, w in T:
            g.stick(M, 4.6 * w, 1.7 * w, C(96, 70, 62) * d); n = len(M) - 1; D = np.linalg.norm(np.diff(M, axis=0), axis=1).sum(); m = max(2, int(D / 62))
            for j in range(m + 1):
                t = min(.999, (.10 if w == 1 else .22) + (1 - (.10 if w == 1 else .22)) * j / m); k = int(t * n); q = M[k + 1] - M[k]; spots.append((M[k] + q * (t * n - k), math.atan2(q[0], q[1]), t))
        r.shuffle(spots)
        for p, a, t in spots:
            if r.random() < .12: continue
            g.shade(p, 40, .30)
            if r.random() < .30: b = a + r.normal(0, .8); g.leaf(p, b, r.uniform(38, 54), r.uniform(8, 11), C(142, 120, 66) * r.uniform(.85, 1.1) * d, r.uniform(-.5, .5), (1., r.uniform(.5, 1.)), .9, .12, 3)
            for _ in range(int(r.integers(0, 3))):       # buds
                b = a + r.normal(0, 1.1); e = p + C(math.sin(b), math.cos(b) * .9 - .25) * r.uniform(26, 44)
                if 10 < e[0] < W - 10 and 10 < e[1] < W - 10: g.stick([p, (p + e) / 2 + C(0, 2), e], 1.1, .9, C(132, 128, 74) * d); g.ball(e, r.uniform(4.6, 6), C(214, 104, 142) * d, 1.35, b)
            for i in range(int(r.integers(3, 6))):
                b = a + i * 2.3 + r.normal(0, .5); l = r.uniform(10, 27); e = p + C(math.sin(b), math.cos(b)) * l; R = r.uniform(18.5, 23.5)
                if not (R + 3 < e[0] < W - R - 3 and R + 3 < e[1] < W - R - 3): continue
                g.stick([p, (p + e) / 2, e], 1.1, .9, C(128, 122, 70) * d); g.shade(e - C(0, 3), R * .9, .22); blossom(g, e, R, r.uniform(0, 6.28), r.uniform(.55, 1.), d * r.uniform(.94, 1.04), r.uniform(.1, .9))
    return g.done()

# ---------- pine ----------
def tuft(g, p, a, L, d, n=30, open=1.15, young=.3):
    """the end of a shoot: needles in pairs, all from the last piece of the twig, pointing forward; a pale candle in the middle"""
    r = g.r; u = C(math.sin(a), math.cos(a)); g.shade(p + u * L * .35, L * .55, .34); K = sorted((r.normal(0, .48) * open for _ in range(n)), key=lambda x: -abs(x))
    for b in K:
        aa = a + b; l = L * r.uniform(.82, 1.08) * (1.02 - .14 * abs(b)); q = p - u * r.uniform(0, L * .38) * (1 if abs(b) > .3 else .3); lit = .5 + .5 * (math.sin(aa) * -.45 + math.cos(aa) * .8); c = (C(70, 94, 54) * (1 - young * r.random()) + C(124, 146, 66) * young * r.random()) * (.74 + .46 * lit) * r.uniform(.86, 1.14) * d; M = arc(q, aa, l, 4, r.uniform(-.22, .22) - .12 * math.sin(aa)); M[:, 0] = np.clip(M[:, 0], 3, g.w - 3); M[:, 1] = np.clip(M[:, 1], 2, g.h - 3); D = C(math.cos(aa), -math.sin(aa)); w = np.array([1.15, 1.35, 1.25, .95, .25])[:, None]; side = .7 if r.random() < .5 else -.7; g.poly(np.r_[M - D * w, (M + D * w)[::-1]], c, (D[0] * side, D[1] * side, 1)); g.poly(np.r_[M - D * w, M[::-1]], c * 1.22, (-D[0] * .5, -D[1] * .5, 1))
    g.stick([p - u * 4, p + u * L * .22], 2.1, 1.0, C(170, 142, 92) * d)
def pine(cell, seed, shoots):
    """a flat branch of pine: a rough twig, its side shoots turned up, a brush of needles at the end of each"""
    g = Page(cell, seed); r = g.r; W = 512
    for z in range(3):
        d = (.46, .74, 1.)[z]; main = arc((W / 2 + r.uniform(-10, 10), 0), r.uniform(-.10, .10), W * .70, 10, r.uniform(-.3, .3), r, .06); ends = [(main[-1], math.atan2(*(main[-1] - main[-2])))]; g.stick(main, 4.6, 2.2, C(112, 84, 62) * d)
        for i in range(shoots):
            k = 2 + int(i * 8 / shoots); sg = 1 if (i + z) % 2 else -1; M = arc(main[k], sg * r.uniform(.7, 1.15), W * r.uniform(.16, .36) * (1.08 - .05 * k), 6, -sg * r.uniform(.2, .9), r, .06); g.stick(M, 2.8, 1.7, C(112, 84, 62) * d); ends.append((M[-1], math.atan2(*(M[-1] - M[-2]))))
            if r.random() < .6: q = arc(M[3], math.atan2(*(M[3] - M[2])) + sg * r.uniform(-1.1, -.5), W * r.uniform(.07, .13), 4, 0, r, .05); g.stick(q, 2.2, 1.6, C(112, 84, 62) * d); ends.append((q[-1], math.atan2(*(q[-1] - q[-2]))))
        ends.sort(key=lambda e: -e[0][1])
        for p, a in ends: tuft(g, np.clip(p, 50, W - 50), a, r.uniform(66, 84), d * r.uniform(.92, 1.06))
    return g.done()
def pine_top(seed=133):
    """a brush seen from its end: needles all round"""
    g = Page('pine_top', seed); r = g.r
    for z, n in enumerate((34, 34, 26)):
        for i in range(n): a = 2 * math.pi * (i + r.random()) / n; l = (118, 108, 78)[z] * r.uniform(.78, 1.); d = (.5, .78, 1.)[z]; lit = .5 + .5 * (math.sin(a) * -.45 + math.cos(a) * .8); M = arc((128, 128), a, l, 4, r.uniform(-.25, .25)); D = C(math.cos(a), -math.sin(a)); w = np.array([1.3, 1.5, 1.4, 1.0, .3])[:, None]; c = C(72, 102, 52) * (.76 + .42 * lit) * r.uniform(.85, 1.15) * d; g.poly(np.r_[M - D * w, (M + D * w)[::-1]], c, (D[0] * .6, D[1] * .6, 1)); g.poly(np.r_[M - D * w, M[::-1]], c * 1.2, (-D[0] * .5, -D[1] * .5, 1))
    g.ball((128, 128), 7, C(172, 146, 96)); return g.done()

# ---------- cypress ----------
def cord(g, M, w, col, tip):
    """a green twig: small scales pressed to it, left and right in turn, paler towards the end"""
    M = np.asarray(M, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=1))]; n = max(3, int(s[-1] / 5.2)); X = np.c_[np.interp(np.linspace(0, s[-1], n + 1), s, M[:, 0]), np.interp(np.linspace(0, s[-1], n + 1), s, M[:, 1])]
    for i in range(n):
        t = i / n; d = X[i + 1] - X[i]; d /= np.linalg.norm(d) + 1e-9; q = C(d[1], -d[0]); ww = w * (1.05 - .45 * t); c = col * (1 - t) + tip * t
        for sg in (-1, 1): k = (1.12 if (q * sg) @ C(-.6, .8) > 0 else .80) * g.r.uniform(.92, 1.08); e = X[i] + d * 7.4 + q * sg * ww * 1.15; g.poly([X[i] - q * sg * ww * .2, X[i] + q * sg * ww * .95, e, X[i] + d * 6], c * k, (q[0] * sg * .7, q[1] * sg * .7, 1)); g.poly([X[i] + d * 4 + q * sg * ww * .5, e, X[i] + d * 5.4], c * k * 1.3, (q[0] * sg * .7, q[1] * sg * .7, 1))
def cypress(cell, seed, n):
    """a flat fan of scale-leaved twigs, branch on branch on branch, all reaching up"""
    g = Page(cell, seed); r = g.r; W = 512; base = C(66, 92, 52); fresh = C(132, 150, 78)
    for z in range(3):
        d = (.42, .70, 1.)[z]; main = arc((W / 2 + r.uniform(-14, 14), 0), r.uniform(-.08, .08), W * (.78, .82, .84)[z], 14, r.uniform(-.2, .2), r, .03); B = []
        for i in range(n):
            t = .05 + .86 * (i + r.uniform(.1, .9)) / n; sg = 1 if (i + z) % 2 else -1; p = main[0] + 0; x = t * 14; k = min(13, int(x)); p = main[k] + (main[k + 1] - main[k]) * (x - k); l = W * .44 * math.sin(math.pi * min(1, .32 + .62 * t)) ** 1.1 * r.uniform(.78, 1.10); B.append((arc(p, sg * r.uniform(.72, 1.0) * (1.05 - .35 * t), l, 8, -sg * r.uniform(.25, .65), r, .03), sg, l))
        r.shuffle(B)
        for M, sg, l in B + [(main[6:], 0, W * .45)]:
            for q in M[2:]: g.shade(q - C(0, 7), l * .17 + 9, .34)
            lush = r.uniform(.80, 1.20)
            g.stick(M[:5], 2.6, 1.6, C(104, 88, 58) * d); m = max(4, int(l / 15)); tw = []
            for j in range(m):
                t = .12 + .84 * j / m; x = t * (len(M) - 1); k = min(len(M) - 2, int(x)); p = M[k] + (M[k + 1] - M[k]) * (x - k); q = M[k + 1] - M[k]; a = math.atan2(q[0], q[1]); s2 = 1 if j % 2 else -1; l2 = l * .36 * math.sin(math.pi * min(1, .34 + .60 * t)) * r.uniform(.8, 1.15) + 8; N = arc(p, a + s2 * r.uniform(.45, .72), l2, 5, -s2 * r.uniform(.1, .5)); tw.append(N)
                if l2 > 30: tw += [arc(N[1], math.atan2(*(N[2] - N[1])) - s3 * .6, l2 * r.uniform(.40, .58), 3, s3 * .2) for s3 in (-1, 1)] + [arc(N[3], math.atan2(*(N[3] - N[2])) + s2 * .5, l2 * r.uniform(.25, .38), 3, -s2 * .2)]
            for N in tw + [M]:
                if N[:, 0].min() < 6 or N[:, 0].max() > W - 6 or N[:, 1].max() > W - 8: continue
                k = r.uniform(.88, 1.12) * d * lush; cord(g, N, 3.3, base * k * .86, (base * .38 + fresh * .62) * k * 1.06)
    return g.done()

# ---------- round tree ----------
def glossy(cell, seed, twigs):
    """a branch end with thick, dark, shining leaves, each on its own stalk, left and right in turn; the youngest pale and upright at the tips"""
    g = Page(cell, seed); r = g.r; W = 512; base = C(62, 92, 42)
    for z in range(3):
        d = (.42, .72, 1.)[z]; main = arc((W / 2 + r.uniform(-12, 12), 0), r.uniform(-.12, .12), W * (.70, .74, .76)[z], 10, r.uniform(-.3, .3), r, .04); T = [(main, 1.)]
        for i in range(twigs): k = 1 + int(i * 8 / twigs); sg = 1 if (i + z) % 2 else -1; T.append((arc(main[k], sg * r.uniform(.7, 1.25), W * r.uniform(.24, .40) * (1.08 - .05 * k), 6, -sg * r.uniform(0, .7), r, .06), .6))
        L = []
        for M, w in T:
            g.stick(M, 4.0 * w, 1.6 * w, C(110, 102, 78) * d); D = np.linalg.norm(np.diff(M, axis=0), axis=1).sum(); n = max(4, int(D / 21))
            for i in range(1, n + 1): t = i / n; x = t * (len(M) - 1); k = min(len(M) - 2, int(x)); q = M[k + 1] - M[k]; L.append((M[k] + q * (x - k), math.atan2(q[0], q[1]), 1 if i % 2 else -1, t))
        L.sort(key=lambda q: q[3] + r.uniform(-.3, .3))
        for p, a, sg, t in L:
            new = r.random() < (.10 + .45 * (t > .8)); aa = a + sg * r.uniform(.5, 1.25) * (1.1 - .5 * t); aa += .25 * math.sin(aa); l = r.uniform(70, 94) * (.72 if new else 1); c = base * r.uniform(.84, 1.18); c = c * .35 + C(146, 168, 74) * .65 if new else c; s = p + C(math.sin(aa), math.cos(aa)) * 9; g.stick([p, (p + s) / 2, s], 1.3, 1.1, C(122, 130, 70) * d); g.shade(s + C(math.sin(aa), math.cos(aa)) * l * .5 - C(0, 5), l * .36, .26)
            g.leaf(s, aa, l, l * r.uniform(.215, .255), c * d, -sg * r.uniform(-.2, .6), (1., r.uniform(.45, 1.)) if r.random() < .5 else (r.uniform(.45, 1.), 1.), .98, .20 if not new else .10, 5, 1.05, .80, 1.45)
    return g.done()

# ---------- shell ginger ----------
SHAPE = B.Pc([0, .035, .07, .13, .28, .48, .68, .85, .95, 1.], [.07, .07, .16, .52, .88, .98, .88, .56, .22, .01])
def ginger(cell, seed):
    """one leaf like a blade: a pale rib sunk in the middle, fine veins that leave it at a narrow angle, the face a little pleated along them and shining, the edge paler"""
    _, _, W, H = CELL[cell]; w, h = W * K, H * K; y, x = np.mgrid[0:h, 0:w].astype(np.float32); Y = 1 - (y + .5) / h; X = ((x + .5) / w * 2 - 1) * 1.02 - .05 * np.sin(Y * 2.6 + seed) * Y; U = np.abs(X); edge = SHAPE(Y) * (1 + .018 * np.sin(Y * 46 + seed * X)); right = X > 0; q = Y - .115 * U; n = 6000; I = np.clip((q + .2) / 1.3 * n, 0, n - 1).astype(int)
    big, fine = [np.array([line(n, seed * 7 + i + s, lo, hi) for s in (0, 1)])[right.astype(int), I] for i, lo, hi in ((0, 12, 40), (4, 120, 300))]; blot = cv2.resize(cloud(h // 4, w // 4, seed + 9, 10, 2), (w, h)); rel = U / np.maximum(edge, .02); col = C(74, 112, 50) * np.ones((h, w, 1)) * ((1 + .10 * big + .07 * fine) * np.where(right, .86, 1.12) * (.86 + .28 * blot))[..., None]
    col *= (1 - .28 * np.exp(-((U - .07) / .07) ** 2))[..., None]; sh = np.exp(-((rel - (.52 if seed % 2 else .46)) / .16) ** 2) * ~right * np.clip(np.sin(Y * 3.4), 0, 1) * (.6 + .4 * blot) * (1 + .5 * big); col = col * (1 - .24 * np.clip(sh, 0, 1)[..., None]) + C(206, 224, 192) * .24 * np.clip(sh, 0, 1)[..., None]; e = np.clip((rel - .93) * 12, 0, 1)[..., None]; col = col * (1 - .45 * e) + C(160, 170, 96) * .45 * e
    br = (np.clip((Y - .90) * 9, 0, 1) * np.clip(blot * 2 - .7, 0, 1))[..., None]; col = col * (1 - .7 * br) + C(140, 108, 62) * .7 * br; col *= (.72 + .28 * np.clip(Y * 5, 0, 1))[..., None]; nor = np.dstack([np.where(right, 1, -1) * (.30 + .4 * (U < .14)), np.clip(big * .22 + fine * .12, -.6, .6), np.ones((h, w))]); R = .070 * (1 - Y) ** .7 + .014; t = X / R; on = np.abs(t) < 1; rc = C(150, 176, 92) * (1.12 - .22 * t)[..., None] * (.8 + .2 * np.clip(Y * 6, 0, 1))[..., None]; col[on] = rc[on]; nor[on] = np.dstack([t * .8, 0 * t, np.ones_like(t)])[on]
    g = Page(cell, 0); g.c, g.a, g.nm = col.astype(np.float32), ((U < edge) & (Y < .995)).astype(np.float32), (nor / np.linalg.norm(nor, axis=2, keepdims=True)).astype(np.float32); return g.done()
def raceme(seed=161):
    """the flowers, drawn foot up: they hang from their foot. Waxy white shells with pink ends on a downy stalk, the oldest open: a yellow lip with red lines"""
    g = Page('raceme', seed); r = g.r; M = arc((128, 2), 0, 470, 24, .22); M[:, 0] = np.clip(M[:, 0], 40, 216); g.stick(M, 4.6, 2.0, C(150, 120, 84))
    def shell(p, a, l, d): 
        u = C(math.sin(a), math.cos(a)); g.shade(p + u * l * .5 - C(0, 4), l * .5, .24)
        for s, c, w in ((.34, C(232, 228, 216), .27), (.58, C(238, 222, 216), .235), (.80, C(232, 158, 170), .165), (.94, C(214, 96, 122), .085)): g.ball(p + u * l * s, l * w, c * d * 1.22, 1.5, a)
        g.blade(arc(p + u * l * .12, a + .05, l * .7, 6), np.array([.3, 1.4, 2.0, 2.0, 1.5, .9, .2]) * l / 60, C(250, 246, 238) * d, None, (1., .97), 0, 0, 1)
    def bloom(p, a, l, d):
        u = C(math.sin(a), math.cos(a)); v = C(u[1], -u[0]); shell(p, a - .55, l * .74, d * .96); shell(p, a + .55, l * .72, d * .9); T = np.linspace(0, 1, 9); w = l * np.array([.05, .16, .27, .34, .37, .36, .33, .26, .08]); L = arc(p + u * l * .12, a, l * 1.02, 8, -.25); D = np.c_[np.full(9, v[0]), np.full(9, v[1])]
        g.poly(np.r_[L + D * w[:, None] * 1.0, (L - D * w[:, None] * 1.0)[::-1]], C(238, 196, 66) * d, (0, .2, 1)); g.poly(np.r_[L[2:] + D[2:] * w[2:, None] * .8, (L[2:] - D[2:] * w[2:, None] * .8)[::-1]], C(246, 212, 92) * d, (0, 0, 1))
        for s in np.linspace(-.72, .72, 7):                # red lines fan out from the throat
            P = np.array([L[i] + D[i] * w[i] * s * (.5 + .5 * i / 8) for i in range(1, 8 - int(abs(s) * 2))]); g.stick(P, l * .030, l * .012, C(196, 44, 46) * d)
        g.poly([p + u * l * .05 - v * l * .09, p + u * l * .42, p + u * l * .05 + v * l * .09], C(206, 58, 52) * d, (0, 0, 1))
    for z in (0, 1):
        for i in range(13):
            t = .10 + .84 * i / 12; x = t * 24; k = min(23, int(x)); p = M[k] + (M[k + 1] - M[k]) * (x - k); l = 74 * (1 - .52 * t) * r.uniform(.92, 1.08); sg = 1 if (i + z) % 2 else -1; d = (.84, 1.)[z]; a = sg * r.uniform(.75, 1.05) * (1.1 - .5 * t) * (1 if z else .7); (bloom if z and i in (1, 2, 4, 5) else shell)(p, a, l * (1.06 if i < 6 else 1), d)
    shell(M[-3], .1, 34, 1.); return g.done()

# ---------- hibiscus ----------
def petal(seed=171):
    """one petal, foot down: red, darker at the foot, lines that fan out, the edge in folds"""
    _, _, W, H = CELL['petal']; w, h = W * K, H * K; y, x = np.mgrid[0:h, 0:w].astype(np.float32); Y = 1 - (y + .5) / h; X = ((x + .5) / w * 2 - 1) * 1.03; prof = B.Pc([0, .08, .25, .45, .65, .80, .92, .985, 1.], [.16, .20, .42, .72, .95, .97, .78, .36, .02]); edge = prof(Y) * (1 + .03 * np.sin(Y * 31 + X * 2)); top = .965 + .025 * np.sin(X * 11 + 1) - .05 * X ** 2; rel = X / np.maximum(prof(Y), .05); n = 3000; I = np.clip((rel + 1.1) / 2.2 * n, 0, n - 1).astype(int); vein, fold = line(n, seed, 12, 30)[I], line(n, seed + 1, 2, 7)[I]
    k = np.clip(Y * 1.15, 0, 1); col = (C(122, 10, 26) * (1 - k[..., None]) + C(214, 34, 40) * k[..., None]) * (1 + (.06 * vein + .13 * fold * k))[..., None]; lip = np.clip((Y - .80) * 4, 0, 1)[..., None] * .30; col = col * (1 - lip) + C(238, 88, 74) * lip; g = Page('petal', 0); nor = np.dstack([fold * .35 * k + rel * .25, .2 * k, np.ones((h, w))]); g.c, g.a, g.nm = col.astype(np.float32), ((np.abs(X) < edge) & (Y < top)).astype(np.float32), (nor / np.linalg.norm(nor, axis=2, keepdims=True)).astype(np.float32); return g.done()
def stamen(seed=172):
    """the column that stands out of the flower: red, its upper half a brush of yellow anthers, five velvet knobs at the end"""
    g = Page('stamen', seed); r = g.r; M = arc((32, 1), -.06, 226, 14, .12); g.stick(M, 4.6, 2.4, C(214, 62, 58))
    for z in (0, 1):
        for i in range(34): t = r.uniform(.46, .93); x = t * 14; k = min(13, int(x)); p = M[k] + (M[k + 1] - M[k]) * (x - k); sg = -1 if i % 2 else 1; e = np.clip(p + C(sg * r.uniform(5, 19), r.uniform(1, 11)), 5, (59, 250)); d = (.72, 1.)[z]; g.stick([p, (p + e) / 2, e], 1.0, .8, C(226, 104, 84) * d); g.ball(e, r.uniform(3.0, 4.0), C(240, 196, 62) * d * r.uniform(.9, 1.05))
    for a in (-1.1, -.5, 0, .5, 1.1): e = M[-1] + C(math.sin(a) * 15, math.cos(a) * 17); g.stick([M[-1], (M[-1] + e) / 2, e], 1.3, 1.1, C(214, 62, 58)); g.ball(np.clip(e, 6, (58, 249)), 4.6, C(176, 18, 38))
    return g.done()
def hib_bud(seed=173):
    """a bud: the red petals still rolled, in their green cup"""
    g = Page('calyx', seed); g.stick([(32, 0), (32, 40), (32, 80)], 2.6, 3.2, C(92, 118, 56)); X = np.linspace(0, 1, 12)
    for i, (s, b) in enumerate(((-.16, .30), (.16, -.30), (0, .06))): g.blade(arc((32 + s * 30, 104), s, 142, 11, b), 16 * np.sin(np.pi * np.clip(.12 + .88 * X, 0, 1)) ** .7 + .4, C(196, 30, 40) * (.78 + .12 * i), C(226, 66, 62), (1.14, .80), 1.2, .05, .8, .8)
    for i, s in enumerate((-.34, .34, 0)): g.blade(arc((32, 76), s, 84, 9, -s * .9), 12 * np.sin(np.pi * np.linspace(.22, 1, 10)) ** .8 + .3, C(96, 128, 58) * (.84 + .1 * i), C(128, 152, 74), (1.12, .84), 1.25, .10, .9, .8)
    return g.done()
def hib_flower(seed=174):
    """the whole flower from the front, for the copies further away"""
    g = Page('hib_flower', seed); col, al, nor = petal(); P = (np.dstack([col, al * 255]).clip(0, 255)).astype(np.float32); out, nn = np.zeros((256 * K, 256 * K, 4), np.float32), np.dstack([np.zeros((256 * K, 256 * K, 2)), np.ones((256 * K, 256 * K))]).astype(np.float32)
    for i in (0, 2, 4, 1, 3):
        a = math.radians(i * 72 + 8); s = K * 122 / 250; c0, s0 = math.cos(a), math.sin(a); f = 128 * K; e = s * 1.62; M = np.array([[c0 * e, -s0 * s, f - c0 * 64 * e + s0 * 250 * s], [s0 * e, c0 * s, f - s0 * 64 * e - c0 * 250 * s]], np.float32); q = cv2.warpAffine(P, M, (256 * K, 256 * K), flags=cv2.INTER_LINEAR); m = q[..., 3] > 128; out[m] = q[m] * np.array([1, 1, 1, 1], np.float32) * (.92 + .05 * (i % 3)); nn[m] = (s0 * .5, c0 * .5, 1)
    g.c, g.a, g.nm = out[..., :3], (out[..., 3] > 100).astype(np.float32), nn / np.linalg.norm(nn, axis=2, keepdims=True); g.shade((128, 128), 30, .45); g.stick([(128, 128), (122, 108), (118, 74)], 5, 3, C(214, 62, 58))
    for i in range(26): t = g.r.uniform(.4, 1); g.ball((127 - 9 * t + g.r.normal(0, 7), 126 - 52 * t + g.r.normal(0, 4)), 4.2, C(240, 196, 62))
    return g.done()
def hib_leaves(seed=175):
    """a shoot of hibiscus: egg-shaped leaves with a long point and a toothed edge, shining, on stalks that hold them out flat; small pale ones at the end"""
    g = Page('hib', seed); r = g.r; W = 512; base = C(66, 104, 42)
    for z in range(3):
        d = (.42, .72, 1.)[z]; main = arc((W / 2 + r.uniform(-12, 12), 0), r.uniform(-.12, .12), W * (.74, .76, .80)[z], 10, r.uniform(-.3, .3), r, .04); T = [(main, 1.)] + [(arc(main[1 + int(i * 1.5)], (1 if (i + z) % 2 else -1) * r.uniform(.7, 1.1), W * r.uniform(.26, .40) * (1.05 - .07 * i), 6, -(1 if (i + z) % 2 else -1) * r.uniform(.1, .6), r, .05), .6) for i in range(5)]; L = []
        for M, w in T:
            g.stick(M, 3.8 * w, 1.6 * w, C(112, 108, 72) * d); D = np.linalg.norm(np.diff(M, axis=0), axis=1).sum(); n = max(3, int(D / 31))
            for i in range(1, n + 1): t = i / n; x = t * (len(M) - 1); k = min(len(M) - 2, int(x)); q = M[k + 1] - M[k]; L.append((M[k] + q * (x - k), math.atan2(q[0], q[1]), 1 if i % 2 else -1, t))
        L.sort(key=lambda q: q[3] + r.uniform(-.3, .3))
        for p, a, sg, t in L:
            aa = a + sg * r.uniform(.5, 1.2) * (1.1 - .6 * t); aa += .30 * math.sin(aa); l = r.uniform(80, 104) * (1 - .40 * (t > .85)); c = base * r.uniform(.84, 1.18); new = .5 if t > .85 else r.random() * .25; c = c * (1 - new) + C(140, 168, 70) * new; s = p + C(math.sin(aa), math.cos(aa)) * 16; g.stick([p, (p + s) / 2, s], 1.4, 1.1, C(128, 132, 74) * d); g.shade(s + C(math.sin(aa), math.cos(aa)) * l * .45 - C(0, 5), l * .38, .28)
            g.leaf(s, aa, l, l * r.uniform(.29, .34), c * d, -sg * r.uniform(-.2, .5), (1., r.uniform(.45, 1.)) if r.random() < .5 else (r.uniform(.45, 1.), 1.), .66, .17, 5, 1.08, .78, 1.45, .26, n=15)
    return g.done()

# ---------- bark ----------
def bark(kind):
    x0, x1 = STRIP[kind]; w = x1 - x0 + 8; h = S; i = list(STRIP).index(kind) * 10 + 300; mix = lambda c, k, o: c * (1 - k[..., None]) + C(*o) * k[..., None]
    if kind == 'smooth':                                # grey, with small cracks and warts and pale lichen
        a, b, l = wave(h, w, .9, i, 4, 60), wave(h, w, .25, i + 1, 2, 14), wave(h, w, .15, i + 2, 1, 14); hgt = .5 + .30 * (a - .5) + .25 * (b - .5); col = C(122, 114, 98) * (.62 + .76 * hgt)[..., None]; col = mix(col, np.clip((l - .62) * 5, 0, 1) * .5, (164, 168, 150)); hgt = hgt * .7
    elif kind == 'cherry':                              # red-brown and smooth like silk, girdled with pale warty lines; older plates peel
        a, b, l = wave(h, w, 1.4, i, 3, 60), wave(h, w, .5, i + 1, 2, 10), wave(h, w, .12, i + 2, 1, 12); r = np.random.default_rng(i); band = np.zeros((h, w)); x = np.arange(w)
        for _ in range(330): y, c0, ln, t = r.integers(h), r.uniform(0, w), r.uniform(7, 26), r.uniform(1.0, 2.6); q = np.exp(-(np.clip(np.abs(x - c0) - ln, 0, None) / 2.) ** 2); Y = (np.arange(h) - y + h / 2) % h - h / 2; s = np.abs(Y) < 9; band[s] = np.maximum(band[s], np.exp(-(Y[s, None] / t) ** 2) * q[None])
        hgt = .45 + .22 * (a - .5) + .15 * (b - .5) + .40 * band; col = C(98, 72, 62) * (.66 + .70 * a)[..., None]; col = mix(col, np.clip((b - .55) * 3, 0, 1) * .5, (126, 108, 98)); col = mix(col, band * .62, (168, 142, 118)); col = mix(col, np.clip((l - .66) * 6, 0, 1) * .5, (150, 156, 138))
    elif kind == 'pine':                                # thick plates with deep dark cracks between, red-brown where they have flaked
        r = np.random.default_rng(i); n = 300; P = np.c_[r.uniform(0, w, n), r.uniform(0, h, n)]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); wx, wy = (wave(h, w, 1., i + 3, 2, 20) - .5) * 9, (wave(h, w, 1., i + 4, 2, 20) - .5) * 14; d1, d2, who = np.full((h, w), 1e9, np.float32), np.full((h, w), 1e9, np.float32), np.zeros((h, w), int)
        for j, (px, py) in enumerate(P):
            for ox in (-w, 0, w):
                X = xx + wx - px - ox
                if np.abs(X).min() > 60: continue
                Y = (yy + wy - py + h / 2) % h - h / 2; d = np.hypot(X, Y * .60); new = d < d1; d2 = np.where(new, d1, np.minimum(d2, d)); who = np.where(new, j, who); d1 = np.where(new, d, d1)
        crack = np.clip((d2 - d1) / 6.5, 0, 1) ** .7; tone = r.uniform(.78, 1.16, n)[who]; fl = (r.random(n)[who] < .30) * 1.; a = wave(h, w, .8, i + 5, 4, 70); hgt = .15 + .62 * crack + .24 * (a - .5) + .12 * (tone - 1); col = C(128, 104, 86) * (tone * (.72 + .50 * a))[..., None]; col = mix(col, fl * .45 * crack, (142, 100, 76)); col = col * (.34 + .66 * crack)[..., None]
    elif kind == 'cypress':                             # long shreds, grey outside, red-brown between
        a, b, l = wave(h, w, .95, i, 3, 40), wave(h, w, .55, i + 1, 4, 40), wave(h, w, .3, i + 2, 1, 10); hgt = np.clip(.62 * a + .48 * b - .05, 0, 1) ** 1.15; col = C(132, 108, 88) * (.36 + .92 * hgt)[..., None]; col = mix(col, np.clip((hgt - .5) * 2.4, 0, 1) * .55, (150, 138, 122)); col = mix(col, np.clip((l - .66) * 5, 0, 1) * .35, (120, 126, 92)); hgt = hgt * 1.1
    else: return x0 - 4, np.full((h, w, 3), 110.), np.dstack([np.zeros((h, w)), np.zeros((h, w)), np.ones((h, w))])
    gx, gy = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 5, (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 5; return x0 - 4, col, np.dstack([-gx, gy, np.ones_like(gx)])

SOLID = ()
def draw(): return {'shrub_mat': shrub_mat, 'shrub_tip': shrub_tip, 'cherry_a': lambda: cherry('cherry_a', 111, 5), 'cherry_b': lambda: cherry('cherry_b', 112, 7), 'pine_a': lambda: pine('pine_a', 131, 7), 'pine_b': lambda: pine('pine_b', 132, 9), 'pine_top': pine_top, 'court_a': lambda: cypress('court_a', 141, 8), 'court_b': lambda: cypress('court_b', 142, 10), 'round_a': lambda: glossy('round_a', 151, 6), 'round_b': lambda: glossy('round_b', 152, 8),
                     'ginger_a': lambda: ginger('ginger_a', 161), 'ginger_b': lambda: ginger('ginger_b', 166), 'raceme': raceme, 'petal': petal, 'stamen': stamen, 'calyx': hib_bud, 'hib_flower': hib_flower, 'hib': hib_leaves}
def main(out):
    c = np.zeros((S, S, 3), np.float32); c[:] = (84, 104, 48); a = np.zeros((S, S), np.float32); n = np.zeros((S, S, 3), np.float32); n[..., 2] = 1
    for k in STRIP: x, col, nor = bark(k); c[:, x:x + col.shape[1]] = col; n[:, x:x + col.shape[1]] = nor; a[:, x:x + col.shape[1]] = 1
    for k, f in draw().items():
        x, y, w, h = CELL[k]; col, al, nor = f(); al = np.array(al, np.float32)
        if k not in SOLID: al[:2] = al[-2:] = 0; al[:, :2] = al[:, -2:] = 0
        c[y:y + h, x:x + w], a[y:y + h, x:x + w], n[y:y + h, x:x + w] = col, al, nor; print(k, 'covers', round(float(al.mean()), 2))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6); os.makedirs(out + '/tex', exist_ok=True)
    cv2.imwrite(out + '/tex/garden_c.webp', np.dstack([c[..., ::-1], a * 255]).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88]); cv2.imwrite(out + '/tex/garden_n.webp', ((n * .5 + .5) * 255)[..., ::-1].clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 86])
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else OUT)
