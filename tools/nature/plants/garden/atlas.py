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

# ---------- bark ----------
def bark(kind):
    x0, x1 = STRIP[kind]; w = x1 - x0 + 8; h = S; i = list(STRIP).index(kind) * 10 + 300; mix = lambda c, k, o: c * (1 - k[..., None]) + C(*o) * k[..., None]
    if kind == 'smooth':                                # grey, with small cracks and warts and pale lichen
        a, b, l = wave(h, w, .9, i, 4, 60), wave(h, w, .25, i + 1, 2, 14), wave(h, w, .15, i + 2, 1, 14); hgt = .5 + .30 * (a - .5) + .25 * (b - .5); col = C(122, 114, 98) * (.62 + .76 * hgt)[..., None]; col = mix(col, np.clip((l - .62) * 5, 0, 1) * .5, (164, 168, 150)); hgt = hgt * .7
    else: return x0 - 4, np.full((h, w, 3), 110.), np.dstack([np.zeros((h, w)), np.zeros((h, w)), np.ones((h, w))])
    gx, gy = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 5, (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 5; return x0 - 4, col, np.dstack([-gx, gy, np.ones_like(gx)])

SOLID = ()
def draw(): return {'shrub_mat': shrub_mat, 'shrub_tip': shrub_tip}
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
