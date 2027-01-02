"""The trees the hill woods of Taiwan are made of, each able to be a wood of its own or to stand among the others.
  python3 tools/nature/plants/forest_trees/atlas.py && python3 tools/nature/plants/forest_trees/trees.py && THREE_DIR=<three@0.128> node tools/nature/plants/forest/bake.mjs forest_trees && python3 tools/nature/plants/forest_trees/trees.py far
Same rules as `forest/` (one mesh, one material, the same vertex fields, _mid, _far), so partmoor's `loadForestPlants` and `createForestAround` read them as they are; all kinds here share one picture.
The crown decides which tree it is: pine = bare trunk and flat pads of needles on level limbs; cypress = a tall red trunk with a foot like a fan and short hanging boughs; hemlock = an umbrella of level floors with sky between;
fir = a tight spire down to the ground (and the silver dead one); casuarina = hanging grey-green horsetails; mangrove = low, round, many stems on props."""
import importlib.util, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../../../..'); sys.path.insert(0, os.path.join(HERE, '../../..'))
def load(name, *p): s = importlib.util.spec_from_file_location(name, os.path.join(HERE, *p)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
A = load('forest_trees_atlas', 'atlas.py'); F = load('forest_trees_maker', '..', 'forest', 'trees.py'); OUT, S, STRIP, uv = A.OUT, A.S, A.STRIP, A.uv
import bake
Mesh, nz, UP, V, path = F.Mesh, F.nz, F.UP, F.V, F.path; TAU = 2 * math.pi
_save = F.save_glb
def _named(p, j, b):                                   # the maker writes the names of `forest/`, and turns every triangle by itself: the two halves of a card must go round the same way, or a game cannot take them as one piece
    for i in j['images']: i['uri'] = i['uri'].replace('forest_', 'forest_trees_', 1)
    for m in j['materials']: m['name'] = m['name'].replace('Forest', 'ForestTrees')
    a = j['accessors'][j['meshes'][0]['primitives'][0]['indices']]; o = j['bufferViews'][a['bufferView']]['byteOffset']; I = np.frombuffer(b, '<u2', a['count'], o).reshape(-1, 3).copy(); k = 0
    while k < len(I) - 1:
        edges = lambda t: {(t[0], t[1]), (t[1], t[2]), (t[2], t[0])}; A0, B0 = edges(I[k].tolist()), edges(I[k + 1].tolist())
        if A0 & B0: I[k + 1] = I[k + 1][::-1]; k += 2
        elif {(y, x) for x, y in A0} & B0: k += 2
        else: k += 1
    return _save(p, j, b[:o] + I.tobytes() + b[o + I.nbytes:])
F.save_glb = _named

def limb(m, P, R, sides, bark, dark=.8, turns=1, flare=None, v0=0.):
    """a tube with bark. The strip goes there and back `turns` times round it, so there is no seam and a thick trunk is not smeared. flare(y, angle) widens it"""
    x0, x1 = (q / S for q in STRIP[bark]); P = np.asarray(P, float); n = len(P); R = np.broadcast_to(R, n); f = None; L = v0; X, N, U, D, I = [], [], [], [], []
    for i in range(n):
        d = nz(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]); f = nz(np.cross(d, V(.3, .1, 1))) if f is None else nz(f - d * (f @ d)); s = np.cross(d, f); L += np.linalg.norm(P[i] - P[i - 1]) if i else 0
        for k in range(sides + 1): a = TAU * (k % sides) / sides; q = f * math.cos(a) + s * math.sin(a); z = k / sides * turns % 1; X.append(P[i] + q * R[i] * (flare(P[i][1], a) if flare else 1)); N.append(q); U.append((x0 + (x1 - x0) * (1 - abs(1 - 2 * z)), L / 6.4)); D.append(dark if np.isscalar(dark) else dark[i])
    q = sides + 1; I = [t for i in range(n - 1) for k in range(sides) for a in [i * q + k] for t in ((a, a + 1, a + q), (a + 1, a + q + 1, a + q))]
    m.add(X, N, U, [(0, 0)] * len(X), np.array(D), I)
def along(T, y): return V(np.interp(y, T[:, 1], T[:, 0]), y, np.interp(y, T[:, 1], T[:, 2]))
def leafy(m, p, d, side, w, h, cell, ball, light, phase, sag=0., fold=0., flip=False, span=(0, 1), stiff=.35):
    """a branch end growing from p along d: flat (2 triangles), sagging at the tip (4) or folded like a roof (4)"""
    side = nz(side - d * (side @ d)); up = np.cross(side, d); up = up if up[1] >= 0 else -up; vs = (0, .5, 1) if sag else (0, 1); us = (0, .5, 1) if fold else (0, 1); X, N, U, W, D = [], [], [], [], []
    for v in vs:
        for u in us: o = p + d * h * v * (1 - .25 * sag * v) + side * w * (u - .5) - UP * h * sag * v * v - up * w * fold * abs(u - .5) * 2; X.append(o); N.append(ball(o)); U.append(uv(cell, span[0] + (span[1] - span[0]) * (1 - u if flip else u), v)); W.append((stiff + (1 - stiff) * v, phase)); D.append(light(o))
    c = len(us); m.add(X, N, U, W, np.array(D), [t for j in range(len(vs) - 1) for i in range(c - 1) for q in [j * c + i] for t in ((q, q + 1, q + c + 1), (q, q + c + 1, q + c))])

def boughs(m, near, seed, T, H, base, n, reach, slope, curve, trunk, bark, cells, size, every, roll, sag, keepmid, grow=1.5, order=lambda i, n: (i + .5) / n, wide=.9, hang=0., splay=.75, inner=.22, shade=(.30, .70), dips=.15, spin=2.39996, skip=lambda t, a: False, tuft=True, stick=6, limbs=1., top=True, span=(.06, .94), last=1.):
    """boughs all round a trunk T from height base*H up. reach(t, a) = length, slope(t) = how steeply it leaves, curve = how much it bends up (+) or down (-) further out; on it sprays left, right and at the end, rolled about themselves so that they are not seen on edge"""
    r = np.random.default_rng(seed); W = max(reach(t, 0) for t in np.linspace(0, 1, 12)); cen = V(along(T, H * (base + 1) / 2)[0], H * (base + 1) / 2, along(T, H * (base + 1) / 2)[2]); ext = V(W, H * (1 - base) / 2 + .4, W); z = 0
    for i in range(n):
        t = min(.985, max(0, order(i, n) + r.uniform(-.35, .35) / n)); y = H * (base + (1 - base) * t); a = i * spin + r.uniform(-.35, .35); L = reach(t, a) * r.uniform(1 - dips, 1 + dips * .6); gone = skip(t, a); p = along(T, y); o = V(math.cos(a), 0, math.sin(a)); k0 = slope(t) + r.normal(0, .05); sd = np.cross(o, UP); wob = r.normal(0, .07)
        if gone or L < .15: continue
        q = lambda s: p + o * L * s + sd * L * wob * math.sin(s * 3) + UP * L * (k0 * s + curve * s * s); w = (.014 + trunk * .17 * (1 - t) ** .8 * (L / W) ** .5) * limbs
        if near: limb(m, [q(s) for s in ((0, .45, .9) if stick > 6 else (0, .8))], np.linspace(w, w * .35, 3 if stick > 6 else 2), 3, bark, .55)
        elif L > W * .6 and i % 3 == 0: limb(m, [q(0), q(.55)], np.array([w, w * .4]) * 1.3, 3, bark, .5)
        k = max(2, round(every * L)) if not callable(every) else every(t, L)
        for j in range(k + 1):
            z += 1; g = np.random.default_rng((seed, z)); end = j == k; s = last if end else inner + (1 - inner) * (j + .4 * g.random()) / k; c = q(s * .96 if end else s); tan = nz(o + UP * (k0 + 2 * curve * s)); sg = 1 if (j + i) % 2 else -1; d = nz(tan * (1 if end else 1 - .55 * splay) + sd * sg * (0 if end else splay) * g.uniform(.75, 1.2) - UP * hang * g.uniform(.6, 1.4) + g.normal(0, .07, 3)); h = size * g.uniform(.82, 1.15) * (.60 + .40 * (1 - t) ** .6) * (1 if end else 1.12 - .25 * s); keep, flip, ph, tint = g.random(), g.random() < .5, g.random(), g.uniform(.86, 1.12)
            if not near and keep > keepmid: continue
            sq = nz(np.cross(d, UP)) + UP * math.tan(np.clip(g.normal(0, roll), -1.25, 1.25)); g2 = 1. if near else grow
            def light(x): e = np.hypot(x[0] - p[0], x[2] - p[2]) / max(L, .4); return np.clip((shade[0] + shade[1] * min(1.1, e) ** 1.1) * (.82 + .2 * t) * 1.06 * tint, .12, 1)
            ball = lambda x: nz(nz((x - cen) / ext) * V(1, .55, 1) * .8 + o * .22 + UP * .42)
            leafy(m, c - d * h * .14 * g2, d, sq, h * g2 * wide, h * g2, cells[g.integers(len(cells))], ball, light, ph, sag=sag if near and not end else 0, flip=flip, span=span)
    if top:
        for j in range(3 if near else 2): a = j * 2.1; leafy(m, T[-1] - UP * size * .55, nz(UP + V(math.cos(a), 0, math.sin(a)) * .12), V(-math.sin(a), 0, math.cos(a)), size * .62, size * .95, cells[0], lambda x: nz(UP * .8 + (x - T[-1]) * V(1, 0, 1)), lambda x: 1., .5, span=(.1, .9))
    return m
def stem(m, near, T, R, bark, sides=(8, 4), pick=(0, 3, 6, 9), **k):
    i = list(range(len(T))) if near else [x for x in pick if x < len(T)]
    if i[-1] != len(T) - 1: i.append(len(T) - 1)
    turns = k.pop('turns', 1); limb(m, T[i], R[i], sides[0] if near else sides[1], bark, turns=turns if near else max(1, sides[1] // 2), **k)   # every strip needs two sides, there and back

# ---------- pine ----------
def pine(kind, seed, H, bare, wide, limbs, trunk, bend, pads, size, lean=.05, young=False):
    """level limbs in loose storeys; every limb forks into a flat hand of twigs with brushes of needles standing on it, so the crown is made of floating pads with sky under them"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); a0 = r.uniform(0, TAU); n = 11; T = [V(0, -.35, 0)]; d = nz(V(math.cos(a0) * lean, 1, math.sin(a0) * lean))
    for i in range(n - 1): d = nz(d + V(r.normal(0, bend), 0, r.normal(0, bend)) + UP * .10); T.append(T[-1] + d * (H * .93 + .35) / (n - 1))
    T = np.array(T); R = trunk * (1 - .82 * np.linspace(0, 1, n) ** 1.1); R[0] *= 1.35; stem(m, near, T, R, 'pine', turns=2, dark=.9); top = T[-1]; B = []
    for i in range(limbs):
        t = bare + (.97 - bare) * ((i + r.uniform(.2, .8)) / limbs) ** .9; u = (t - bare) / (1 - bare); a = a0 + i * 2.39996 + r.uniform(-.4, .4); L = wide * ((1 - u) ** .55 * .9 + .18 if young else (.62 + .46 * math.sin(math.pi * min(1, u * .9 + .12))) * (1 - .45 * u ** 3)) * r.uniform(.72, 1.12); y = t * T[-1][1]; p = along(T, y); o = V(math.cos(a), 0, math.sin(a)); w = trunk * (.36 - .18 * u); q = [p]; e = nz(o + UP * ((.10 if not young else .28) + .35 * u))
        for k in range(4): e = nz(e + V(*r.normal(0, .17, 3)) * V(1, .7, 1) + UP * (-.10 if k == 0 else .10)); q.append(q[-1] + e * L / 4)
        q = np.array(q)
        if near or i % 3 != 2: limb(m, q if near else q[[0, 2, 4]], np.linspace(w, .022, 5 if near else 3), 4 if near else 3, 'pine', .68)
        B.append((q[-1] + UP * .12, pads * r.uniform(.85, 1.15) * (1 - .25 * u)))
        for j in (2, 3) if L > wide * .55 else (3,):
            s = 1 if (i + j) % 2 else -1; c = q[j] + nz(np.cross(o, UP) * s + o * .55 + UP * r.uniform(.05, .35)) * L * r.uniform(.30, .44)
            if near: limb(m, [q[j], c], np.array([w * .42, .014]), 3, 'pine', .6)
            B.append((c + UP * .08, pads * r.uniform(.62, .92)))
    B.append((top + UP * .25, pads * .95)); M = np.array([b for b, _ in B]); lo, hi = M.min(0) - pads, M.max(0) + pads * V(1, .4, 1); cen = (lo + hi) / 2; ext = (hi - lo) / 2; z = 0
    for c, k in B:
        for j in range(max(5, round(11 * (k / pads) ** 1.6))):
            z += 1; g = np.random.default_rng((seed, z)); a = j * 2.39996 + g.uniform(-.4, .4); u = math.sqrt((j + .4) / max(5, round(11 * (k / pads) ** 1.6))); o = V(math.cos(a), 0, math.sin(a)); p = c + o * k * .74 * u + UP * k * (.16 * (1 - u * u) + g.uniform(-.10, .08)); d = nz(o * (.25 + .95 * u) + UP * g.uniform(.45, .95) + g.normal(0, .12, 3)); h = size * g.uniform(.8, 1.18); keep, flip, ph, tint = g.random(), g.random() < .5, g.random(), g.uniform(.86, 1.12); sd = np.cross(d, UP) + V(*g.normal(0, .55, 3))
            if not near and keep > .30: continue
            g2 = 1. if near else 1.62
            light = lambda x: np.clip((.52 + .34 * np.clip((x[1] - c[1]) / (k * .5) + .5, 0, 1) + .22 * min(1, np.hypot(x[0] - c[0], x[2] - c[2]) / k)) * (.72 + .30 * min(1.1, np.linalg.norm((x - cen) / ext))) * tint, .14, 1)
            ball = lambda x: nz(nz((x - c) / k * V(1, .7, 1)) * .5 + nz((x - cen) / ext) * .35 + UP * .55)
            leafy(m, p - d * h * g2 * .38, d, sd, h * g2 * .95, h * g2, ('pine_a', 'pine_b')[g.integers(2)], ball, light, ph, flip=flip, span=(.02, .98))
    return m

# ---------- cypress ----------
def flute(n, amount, high, ph=0.): return lambda y, a: 1 + amount * max(0, 1 - max(0, y) / high) ** 2.2 * (.55 + .75 * max(0, math.cos(n * a + ph)) + .5 * max(0, math.cos(2 * a + ph * 1.7)))
def cypress(kind, seed, H, base, wide, n, trunk, size, old=False):
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); ys = np.array([-.4, .25, 1.0, 2.2, 4.6, 8., 12., 17., 22.]) ; ys = np.r_[ys[ys < H * .8], H * .9, H]; T = np.c_[np.cumsum(r.normal(0, .05, len(ys))) * (ys > 1), ys, np.cumsum(r.normal(0, .05, len(ys))) * (ys > 1)]; R = trunk * np.clip(1 - ys / H, 0, 1) ** .78 + .03; fl = flute(3, .85 if old else .55, 3.4 if old else 2.4, .6)
    stem(m, near, T, R, 'cypress', (12, 6), (0, 2, 4, 7), turns=3, dark=.92, flare=fl); prof = lambda t: (.42 + .58 * min(1, t * 3.2 + .2)) * (1 - t) ** .62
    if not old: return boughs(m, near, seed, T, H, base, n, lambda t, a: wide * prof(t) * (1 + .16 * math.sin(a * 2 + t * 9)) + .25, lambda t: .18 + .5 * t, -.34, trunk, 'cypress', ('cypress_a', 'cypress_b'), size, lambda t, L: max(2, round(L * 1.9)), .62, .30, .31, 1.60, hang=.55, splay=.80, shade=(.30, .72), dips=.3, wide=.90)
    tops = [(.52, 2.1, .30, .55), (.60, 4.4, .24, .48)]              # an old one: its leader broke long ago, side stems took over, one of them dead at the tip
    boughs(m, near, seed, T, H, base, n, lambda t, a: wide * prof(t) * (1 + .30 * math.sin(a * 3 + t * 14)) + .2, lambda t: .10 + .5 * t, -.30, trunk * .8, 'cypress', ('cypress_a', 'cypress_b'), size, lambda t, L: max(2, round(L * 1.7)), .62, .30, .31, 1.60, hang=.55, splay=.80, dips=.4, wide=.90, skip=lambda t, a: math.sin(a * 2 + t * 21) > .80)
    for i, (t, a, lean, tall) in enumerate(tops):
        p = along(T, H * t); o = V(math.cos(a), 0, math.sin(a)); h = H * tall; Q = np.array([p, p + o * 1.15 + UP * .8, p + o * 1.55 + UP * h * .35, p + o * 1.75 + UP * h * .7, p + o * 1.9 + UP * h]); limb(m, Q if near else Q[[0, 1, 3, 4]], (trunk * .46 * np.array([1, .9, .62, .34, .06]))[slice(None) if near else [0, 1, 3, 4]], 6 if near else 4, 'cypress', .8)
        q = Q.copy(); hh = Q[-1][1]; boughs(m, near, seed + 50 + i, q[1:], hh, (p[1] + h * .22) / hh, round(n * .30), lambda t, a: wide * .52 * (1 - t) ** .6 + .2, lambda t: .1 + .5 * t, -.30, trunk * .4, 'cypress', ('cypress_b', 'cypress_a'), size * .9, lambda t, L: max(2, round(L * 1.9)), .62, .30, .31, 1.60, hang=.55, splay=.80, dips=.35, wide=.90)
    a = 5.6; p = along(T, H * .70); o = V(math.cos(a), 0, math.sin(a)); limb(m, [p, p + o * 1.0 + UP * .9, p + o * 1.35 + UP * 3.4, p + o * 1.25 + UP * 6.2][:: 1 if near else 3], [.17, .15, .09, .015][:: 1 if near else 3], 4 if near else 3, 'dead', .95)
    return m

# ---------- hemlock ----------
def hemlock(kind, seed, H, base, wide, floors, per, trunk, size, flat):
    """floors: each a whorl of long level boughs in one plane, a clear gap to the next. flat = 1: the top is as wide as the middle, an umbrella; 0: still a cone"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); n = 10; ts = np.linspace(0, 1, n); T = np.c_[np.cumsum(r.normal(0, .10, n)) * (ts > .1), ts * (H * .97 + .4) - .4, np.cumsum(r.normal(0, .10, n)) * (ts > .1)]; R = trunk * (1 - .86 * ts ** 1.15); stem(m, near, T, R, 'grey', (12, 6), turns=3, dark=.9, flare=flute(4, .45, 1.6)); C0 = [(i + .2) / floors for i in range(floors)]; off = r.uniform(-.25, .25, floors) / floors; total = floors * per
    def at_floor(i, k): f = i // per; return C0[f] + off[f]
    def reach(t, a): return wide * ((1 - flat) * (1 - t) ** .75 + flat * (.52 + .50 * math.sin(math.pi * min(1, .18 + .62 * t))) * (1 - .35 * t ** 6)) * (1 + .24 * math.sin(a * 1.0 + t * 17)) + .3
    return boughs(m, near, seed, T, H, base, total, reach, lambda t: .12 + .42 * t ** 2 * (.6 if flat > .5 else 1), -.16, trunk, 'grey', ('hemlock_a', 'hemlock_b'), size, lambda t, L: max(2, round(L * 1.55)), .30, 0, .34, 1.55, order=at_floor, splay=.95, hang=.05, shade=(.38, .66), dips=.34, inner=.30, wide=1.0, stick=7, limbs=1.25, span=(.02, .98), top=True)

# ---------- fir ----------
def fir(kind, seed, H, base, wide, n, trunk, size):
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); k = 9; ts = np.linspace(0, 1, k); T = np.c_[np.cumsum(r.normal(0, .018, k)), ts * (H + .35) - .35, np.cumsum(r.normal(0, .018, k))]; stem(m, near, T, trunk * (1 - .95 * ts) ** .9 + .012, 'grey', (8, 4), (0, 3, 6), turns=2, dark=.85, flare=flute(4, .3, .9))
    return boughs(m, near, seed, T, H, base, n, lambda t, a: wide * (1 - t) ** .88 * (.80 + .20 * min(1, t * 8)) + .22, lambda t: -.10 + .62 * t, .06, trunk, 'grey', ('fir_a', 'fir_b'), size, lambda t, L: max(2, round(L * 2.2)), .45, 0, .33, 1.62, order=lambda i, n: 1 - (1 - (i + .5) / n) ** .76, splay=.80, hang=.05, shade=(.24, .78), dips=.13, inner=.34, wide=.92, span=(.04, .96), limbs=.9)
def fir_dead(kind, seed, H, n, trunk):
    """a silver one: bark gone, boughs broken short, the top snapped off"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); k = 9; ts = np.linspace(0, 1, k); T = np.c_[np.cumsum(r.normal(0, .035, k)), ts * (H + .35) - .35, np.cumsum(r.normal(0, .035, k))]; R = trunk * (1 - .80 * ts) ** .9; R[-1] *= .5; stem(m, near, T, R, 'dead', (8, 4), (0, 3, 6), turns=2, dark=.98, flare=flute(4, .35, 1.)); z = 0
    for i in range(n):
        t = .14 + .82 * (i + r.uniform(.1, .9)) / n; a = i * 2.39996 + r.uniform(-.5, .5); o = V(math.cos(a), 0, math.sin(a)); L = (1.9 * (1 - t) ** .7 + .35) * r.uniform(.35, 1.1); p = along(T, H * t); s = r.uniform(-.28, .06) + .3 * t; q = [p, p + (o + UP * s) * L * .55 + V(*r.normal(0, .05, 3)), p + (o + UP * (s - .05)) * L]; w = .020 + trunk * .13 * (1 - t); tw = r.random() < .62
        if near: limb(m, q, [w, w * .7, .008], 3, 'dead', .9)
        elif i % 2 == 0: limb(m, [q[0], q[2]], [w * 1.4, .012], 3, 'dead', .9)
        if tw and (near or i % 2 == 0):
            for j in range(2 if near else 1): z += 1; g = np.random.default_rng((seed, z)); d = nz(o + UP * (s + g.uniform(-.2, .25)) + np.cross(o, UP) * g.uniform(-.7, .7)); h = L * g.uniform(.7, 1.0) * (1 if near else 1.25); leafy(m, q[1] if j == 0 else q[0] + (q[1] - q[0]) * .5, d, V(*g.normal(0, 1, 3)), h * .75, h, 'twigs', lambda x: nz(o + UP * .6), lambda x: .95, .3, flip=g.random() < .5, stiff=.06)
    return m

# ---------- casuarina ----------
def casuarina(kind, seed, H, base, wide, limbs, trunk, size, lean=0., combed=0.):
    """rising limbs, and from all of them horsetails that hang; the crown is narrow, ragged and lets light through. combed = pushed over by the wind from the sea (+x)"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); n = 11; ts = np.linspace(0, 1, n); T = np.c_[lean * H * ts ** 1.6 + np.cumsum(r.normal(0, .06, n)) * (ts > .1), ts * (H * .96 + .35) - .35, np.cumsum(r.normal(0, .06, n)) * (ts > .1)]; stem(m, near, T, trunk * (1 - .90 * ts) ** .95 + .01, 'casuarina', turns=2, dark=.9, flare=flute(4, .35, .9)); cen = along(T, H * (base + 1) / 2); ext = V(wide, H * (1 - base) / 2, wide); z = 0
    for i in range(limbs):
        t = base + (.98 - base) * ((i + r.uniform(.2, .8)) / limbs) ** .92; u = (t - base) / (1 - base); a = i * 2.39996 + r.uniform(-.4, .4); o = V(math.cos(a), 0, math.sin(a)); L = wide * (.50 + .62 * math.sin(math.pi * min(1, .22 + .70 * u))) * (1 - .55 * u ** 2) * r.uniform(.65, 1.15) * (1 + combed * o[0]); p = along(T, H * t); rise = r.uniform(.55, 1.05); q = np.array([p, p + (o + UP * rise) * L * .5, p + (o * 1.0 + UP * (rise * .92) + V(combed * .35, 0, 0)) * L]); w = .014 + trunk * .22 * (1 - u)
        if near or i % 3 == 0: limb(m, q if near else q[[0, 2]], np.linspace(w, .012, 3 if near else 2), 3, 'casuarina', .65)
        k = max(4, round(5.6 * L))
        for j in range(k + 1):
            z += 1; g = np.random.default_rng((seed, z)); s = .18 + .84 * (j + g.random() * .6) / k; c = q[0] + (q[1] - q[0]) * s * 2 if s < .5 else q[1] + (q[2] - q[1]) * (s * 2 - 1); b = g.uniform(0, TAU); plume = j >= k - 1 or j % 4 == 0; d = nz(o * .55 + V(math.cos(b), 0, math.sin(b)) * .6 + UP * (g.uniform(.1, .7) if plume else g.uniform(-1.3, -.35)) + V(combed * .7, 0, 0)); h = size * g.uniform(.78, 1.2) * (1.08 - .25 * u); keep, flip, ph, tint = g.random(), g.random() < .5, g.random(), g.uniform(.86, 1.12)
            if not near and keep > .34: continue
            g2 = 1. if near else 1.45
            light = lambda x: np.clip((.46 + .56 * min(1.1, np.hypot(*((x - along(T, x[1])) / wide)[[0, 2]]))) * (.84 + .2 * u) * 1.05 * tint, .16, 1); ball = lambda x: nz(nz((x - cen) / ext) * V(1, .6, 1) * .8 + UP * .45 + o * .2)
            leafy(m, c - d * h * .10, d, np.cross(d, UP) + V(*g.normal(0, .6, 3)), h * g2 * .80, h * g2, ('casuarina_a', 'casuarina_b')[g.integers(2)], ball, light, ph, sag=.42 if plume and near else 0, flip=flip, stiff=.25)
    for j in range(3 if near else 2): a = j * 2.1; leafy(m, T[-1] - UP * size * .55, nz(UP + V(math.cos(a), 0, math.sin(a)) * .12), V(-math.sin(a), 0, math.cos(a)), size * .62, size * .95, cells[0], lambda x: nz(UP * .8 + (x - T[-1]) * V(1, 0, 1)), lambda x: 1., .5, span=(.1, .9))
    return m
def stem(m, near, T, R, bark, sides=(8, 4), pick=(0, 3, 6, 9), **k):
    i = list(range(len(T))) if near else [x for x in pick if x < len(T)]
    if i[-1] != len(T) - 1: i.append(len(T) - 1)
    turns = k.pop('turns', 1); limb(m, T[i], R[i], sides[0] if near else sides[1], bark, turns=turns if near else max(1, sides[1] // 2), **k)   # every strip needs two sides, there and back

# ---------- pine ----------
def pine(kind, seed, H, bare, wide, limbs, trunk, bend, pads, size, lean=.05, young=False):
    """level limbs in loose storeys; every limb forks into a flat hand of twigs with brushes of needles standing on it, so the crown is made of floating pads with sky under them"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); a0 = r.uniform(0, TAU); n = 11; T = [V(0, -.35, 0)]; d = nz(V(math.cos(a0) * lean, 1, math.sin(a0) * lean))
    for i in range(n - 1): d = nz(d + V(r.normal(0, bend), 0, r.normal(0, bend)) + UP * .10); T.append(T[-1] + d * (H * .93 + .35) / (n - 1))
    T = np.array(T); R = trunk * (1 - .82 * np.linspace(0, 1, n) ** 1.1); R[0] *= 1.35; stem(m, near, T, R, 'pine', turns=2, dark=.9); top = T[-1]; B = []
    for i in range(limbs):
        t = bare + (.97 - bare) * ((i + r.uniform(.2, .8)) / limbs) ** .9; u = (t - bare) / (1 - bare); a = a0 + i * 2.39996 + r.uniform(-.4, .4); L = wide * ((1 - u) ** .55 * .9 + .18 if young else (.62 + .46 * math.sin(math.pi * min(1, u * .9 + .12))) * (1 - .45 * u ** 3)) * r.uniform(.72, 1.12); y = t * T[-1][1]; p = along(T, y); o = V(math.cos(a), 0, math.sin(a)); w = trunk * (.36 - .18 * u); q = [p]; e = nz(o + UP * ((.10 if not young else .28) + .35 * u))
        for k in range(4): e = nz(e + V(*r.normal(0, .17, 3)) * V(1, .7, 1) + UP * (-.10 if k == 0 else .10)); q.append(q[-1] + e * L / 4)
        q = np.array(q)
        if near or i % 3 != 2: limb(m, q if near else q[[0, 2, 4]], np.linspace(w, .022, 5 if near else 3), 4 if near else 3, 'pine', .68)
        B.append((q[-1] + UP * .12, pads * r.uniform(.85, 1.15) * (1 - .25 * u)))
        for j in (2, 3) if L > wide * .55 else (3,):
            s = 1 if (i + j) % 2 else -1; c = q[j] + nz(np.cross(o, UP) * s + o * .55 + UP * r.uniform(.05, .35)) * L * r.uniform(.30, .44)
            if near: limb(m, [q[j], c], np.array([w * .42, .014]), 3, 'pine', .6)
            B.append((c + UP * .08, pads * r.uniform(.62, .92)))
    B.append((top + UP * .25, pads * .95)); M = np.array([b for b, _ in B]); lo, hi = M.min(0) - pads, M.max(0) + pads * V(1, .4, 1); cen = (lo + hi) / 2; ext = (hi - lo) / 2; z = 0
    for c, k in B:
        for j in range(max(5, round(11 * (k / pads) ** 1.6))):
            z += 1; g = np.random.default_rng((seed, z)); a = j * 2.39996 + g.uniform(-.4, .4); u = math.sqrt((j + .4) / max(5, round(11 * (k / pads) ** 1.6))); o = V(math.cos(a), 0, math.sin(a)); p = c + o * k * .74 * u + UP * k * (.16 * (1 - u * u) + g.uniform(-.10, .08)); d = nz(o * (.25 + .95 * u) + UP * g.uniform(.45, .95) + g.normal(0, .12, 3)); h = size * g.uniform(.8, 1.18); keep, flip, ph, tint = g.random(), g.random() < .5, g.random(), g.uniform(.86, 1.12); sd = np.cross(d, UP) + V(*g.normal(0, .55, 3))
            if not near and keep > .30: continue
            g2 = 1. if near else 1.62
            light = lambda x: np.clip((.52 + .34 * np.clip((x[1] - c[1]) / (k * .5) + .5, 0, 1) + .22 * min(1, np.hypot(x[0] - c[0], x[2] - c[2]) / k)) * (.72 + .30 * min(1.1, np.linalg.norm((x - cen) / ext))) * tint, .14, 1)
            ball = lambda x: nz(nz((x - c) / k * V(1, .7, 1)) * .5 + nz((x - cen) / ext) * .35 + UP * .55)
            leafy(m, p - d * h * g2 * .38, d, sd, h * g2 * .95, h * g2, ('pine_a', 'pine_b')[g.integers(2)], ball, light, ph, flip=flip, span=(.02, .98))
    return m

# ---------- cypress ----------
def flute(n, amount, high, ph=0.): return lambda y, a: 1 + amount * max(0, 1 - max(0, y) / high) ** 2.2 * (.55 + .75 * max(0, math.cos(n * a + ph)) + .5 * max(0, math.cos(2 * a + ph * 1.7)))
def cypress(kind, seed, H, base, wide, n, trunk, size, old=False):
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); ys = np.array([-.4, .25, 1.0, 2.2, 4.6, 8., 12., 17., 22.]) ; ys = np.r_[ys[ys < H * .8], H * .9, H]; T = np.c_[np.cumsum(r.normal(0, .05, len(ys))) * (ys > 1), ys, np.cumsum(r.normal(0, .05, len(ys))) * (ys > 1)]; R = trunk * np.clip(1 - ys / H, 0, 1) ** .78 + .03; fl = flute(3, .85 if old else .55, 3.4 if old else 2.4, .6)
    stem(m, near, T, R, 'cypress', (12, 6), (0, 2, 4, 7), turns=3, dark=.92, flare=fl); prof = lambda t: (.42 + .58 * min(1, t * 3.2 + .2)) * (1 - t) ** .62
    if not old: return boughs(m, near, seed, T, H, base, n, lambda t, a: wide * prof(t) * (1 + .16 * math.sin(a * 2 + t * 9)) + .25, lambda t: .18 + .5 * t, -.34, trunk, 'cypress', ('cypress_a', 'cypress_b'), size, lambda t, L: max(2, round(L * 1.9)), .62, .30, .31, 1.60, hang=.55, splay=.80, shade=(.30, .72), dips=.3, wide=.90)
    tops = [(.52, 2.1, .30, .55), (.60, 4.4, .24, .48)]              # an old one: its leader broke long ago, side stems took over, one of them dead at the tip
    boughs(m, near, seed, T, H, base, n, lambda t, a: wide * prof(t) * (1 + .30 * math.sin(a * 3 + t * 14)) + .2, lambda t: .10 + .5 * t, -.30, trunk * .8, 'cypress', ('cypress_a', 'cypress_b'), size, lambda t, L: max(2, round(L * 1.7)), .62, .30, .31, 1.60, hang=.55, splay=.80, dips=.4, wide=.90, skip=lambda t, a: math.sin(a * 2 + t * 21) > .80)
    for i, (t, a, lean, tall) in enumerate(tops):
        p = along(T, H * t); o = V(math.cos(a), 0, math.sin(a)); h = H * tall; Q = np.array([p, p + o * 1.15 + UP * .8, p + o * 1.55 + UP * h * .35, p + o * 1.75 + UP * h * .7, p + o * 1.9 + UP * h]); limb(m, Q if near else Q[[0, 1, 3, 4]], (trunk * .46 * np.array([1, .9, .62, .34, .06]))[slice(None) if near else [0, 1, 3, 4]], 6 if near else 4, 'cypress', .8)
        q = Q.copy(); hh = Q[-1][1]; boughs(m, near, seed + 50 + i, q[1:], hh, (p[1] + h * .22) / hh, round(n * .30), lambda t, a: wide * .52 * (1 - t) ** .6 + .2, lambda t: .1 + .5 * t, -.30, trunk * .4, 'cypress', ('cypress_b', 'cypress_a'), size * .9, lambda t, L: max(2, round(L * 1.9)), .62, .30, .31, 1.60, hang=.55, splay=.80, dips=.35, wide=.90)
    a = 5.6; p = along(T, H * .70); o = V(math.cos(a), 0, math.sin(a)); limb(m, [p, p + o * 1.0 + UP * .9, p + o * 1.35 + UP * 3.4, p + o * 1.25 + UP * 6.2][:: 1 if near else 3], [.17, .15, .09, .015][:: 1 if near else 3], 4 if near else 3, 'dead', .95)
    return m

# ---------- hemlock ----------
def hemlock(kind, seed, H, base, wide, floors, per, trunk, size, flat):
    """floors: each a whorl of long level boughs in one plane, a clear gap to the next. flat = 1: the top is as wide as the middle, an umbrella; 0: still a cone"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); n = 10; ts = np.linspace(0, 1, n); T = np.c_[np.cumsum(r.normal(0, .10, n)) * (ts > .1), ts * (H * .97 + .4) - .4, np.cumsum(r.normal(0, .10, n)) * (ts > .1)]; R = trunk * (1 - .86 * ts ** 1.15); stem(m, near, T, R, 'grey', (12, 6), turns=3, dark=.9, flare=flute(4, .45, 1.6)); C0 = [(i + .2) / floors for i in range(floors)]; off = r.uniform(-.25, .25, floors) / floors; total = floors * per
    def at_floor(i, k): f = i // per; return C0[f] + off[f]
    def reach(t, a): return wide * ((1 - flat) * (1 - t) ** .75 + flat * (.52 + .50 * math.sin(math.pi * min(1, .18 + .62 * t))) * (1 - .35 * t ** 6)) * (1 + .24 * math.sin(a * 1.0 + t * 17)) + .3
    return boughs(m, near, seed, T, H, base, total, reach, lambda t: .12 + .42 * t ** 2 * (.6 if flat > .5 else 1), -.16, trunk, 'grey', ('hemlock_a', 'hemlock_b'), size, lambda t, L: max(2, round(L * 1.55)), .30, 0, .34, 1.55, order=at_floor, splay=.95, hang=.05, shade=(.38, .66), dips=.34, inner=.30, wide=1.0, stick=7, limbs=1.25, span=(.02, .98), top=True)

# ---------- fir ----------
def fir(kind, seed, H, base, wide, n, trunk, size):
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); k = 9; ts = np.linspace(0, 1, k); T = np.c_[np.cumsum(r.normal(0, .018, k)), ts * (H + .35) - .35, np.cumsum(r.normal(0, .018, k))]; stem(m, near, T, trunk * (1 - .95 * ts) ** .9 + .012, 'grey', (8, 4), (0, 3, 6), turns=2, dark=.85, flare=flute(4, .3, .9))
    return boughs(m, near, seed, T, H, base, n, lambda t, a: wide * (1 - t) ** .88 * (.80 + .20 * min(1, t * 8)) + .22, lambda t: -.10 + .62 * t, .06, trunk, 'grey', ('fir_a', 'fir_b'), size, lambda t, L: max(2, round(L * 2.2)), .45, 0, .33, 1.62, order=lambda i, n: 1 - (1 - (i + .5) / n) ** .76, splay=.80, hang=.05, shade=(.24, .78), dips=.13, inner=.34, wide=.92, span=(.04, .96), limbs=.9)
def fir_dead(kind, seed, H, n, trunk):
    """a silver one: bark gone, boughs broken short, the top snapped off"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); k = 9; ts = np.linspace(0, 1, k); T = np.c_[np.cumsum(r.normal(0, .035, k)), ts * (H + .35) - .35, np.cumsum(r.normal(0, .035, k))]; R = trunk * (1 - .80 * ts) ** .9; R[-1] *= .5; stem(m, near, T, R, 'dead', (8, 4), (0, 3, 6), turns=2, dark=.98, flare=flute(4, .35, 1.)); z = 0
    for i in range(n):
        t = .14 + .82 * (i + r.uniform(.1, .9)) / n; a = i * 2.39996 + r.uniform(-.5, .5); o = V(math.cos(a), 0, math.sin(a)); L = (1.9 * (1 - t) ** .7 + .35) * r.uniform(.35, 1.1); p = along(T, H * t); s = r.uniform(-.28, .06) + .3 * t; q = [p, p + (o + UP * s) * L * .55 + V(*r.normal(0, .05, 3)), p + (o + UP * (s - .05)) * L]; w = .020 + trunk * .13 * (1 - t); tw = r.random() < .62
        if near: limb(m, q, [w, w * .7, .008], 3, 'dead', .9)
        elif i % 2 == 0: limb(m, [q[0], q[2]], [w * 1.4, .012], 3, 'dead', .9)
        if tw and (near or i % 2 == 0):
            for j in range(2 if near else 1): z += 1; g = np.random.default_rng((seed, z)); d = nz(o + UP * (s + g.uniform(-.2, .25)) + np.cross(o, UP) * g.uniform(-.7, .7)); h = L * g.uniform(.7, 1.0) * (1 if near else 1.25); leafy(m, q[1] if j == 0 else q[0] + (q[1] - q[0]) * .5, d, V(*g.normal(0, 1, 3)), h * .75, h, 'twigs', lambda x: nz(o + UP * .6), lambda x: .95, .3, flip=g.random() < .5, stiff=.06)
    return m

# ---------- casuarina ----------
def casuarina(kind, seed, H, base, wide, limbs, trunk, size, lean=0., combed=0.):
    """rising limbs, and from all of them horsetails that hang; the crown is narrow, ragged and lets light through. combed = pushed over by the wind from the sea (+x)"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); n = 11; ts = np.linspace(0, 1, n); T = np.c_[lean * H * ts ** 1.6 + np.cumsum(r.normal(0, .06, n)) * (ts > .1), ts * (H * .96 + .35) - .35, np.cumsum(r.normal(0, .06, n)) * (ts > .1)]; stem(m, near, T, trunk * (1 - .90 * ts) ** .95 + .01, 'casuarina', turns=2, dark=.9, flare=flute(4, .35, .9)); cen = along(T, H * (base + 1) / 2); ext = V(wide, H * (1 - base) / 2, wide); z = 0
    for i in range(limbs):
        t = base + (.98 - base) * ((i + r.uniform(.2, .8)) / limbs) ** .92; u = (t - base) / (1 - base); a = i * 2.39996 + r.uniform(-.4, .4); o = V(math.cos(a), 0, math.sin(a)); L = wide * (.50 + .62 * math.sin(math.pi * min(1, .22 + .70 * u))) * (1 - .55 * u ** 2) * r.uniform(.65, 1.15) * (1 + combed * o[0]); p = along(T, H * t); rise = r.uniform(.55, 1.05); q = np.array([p, p + (o + UP * rise) * L * .5, p + (o * 1.0 + UP * (rise * .92) + V(combed * .35, 0, 0)) * L]); w = .014 + trunk * .22 * (1 - u)
        if near or i % 3 == 0: limb(m, q if near else q[[0, 2]], np.linspace(w, .012, 3 if near else 2), 3, 'casuarina', .65)
        k = max(4, round(4.2 * L))
        for j in range(k + 1):
            z += 1; g = np.random.default_rng((seed, z)); s = .18 + .84 * (j + g.random() * .6) / k; c = q[0] + (q[1] - q[0]) * s * 2 if s < .5 else q[1] + (q[2] - q[1]) * (s * 2 - 1); b = g.uniform(0, TAU); d = nz(o * .55 + V(math.cos(b), 0, math.sin(b)) * .75 + UP * g.uniform(-.30, .75) + V(combed * .7, 0, 0)); h = size * g.uniform(.78, 1.2) * (1.08 - .25 * u); keep, flip, ph, tint = g.random(), g.random() < .5, g.random(), g.uniform(.86, 1.12)
            if not near and keep > .33: continue
            g2 = 1. if near else 1.5
            light = lambda x: np.clip((.46 + .56 * min(1.1, np.hypot(*((x - along(T, x[1])) / wide)[[0, 2]]))) * (.84 + .2 * u) * 1.1 * tint, .16, 1); ball = lambda x: nz(nz((x - cen) / ext) * V(1, .6, 1) * .8 + UP * .45 + o * .2)
            leafy(m, c - d * h * .10, d, np.cross(d, UP) + V(*g.normal(0, .6, 3)), h * g2 * .82, h * g2, ('casuarina_a', 'casuarina_b')[g.integers(2)], ball, light, ph, sag=.62 if near or keep < .18 else .0001, flip=flip, stiff=.25)
    for j in range(3 if near else 2): a = j * 2.1; leafy(m, T[-1] - UP * size * .5, nz(UP + V(math.cos(a), 0, math.sin(a)) * .3), V(-math.sin(a), 0, math.cos(a)), size * .8, size * 1.05, 'casuarina_a', lambda x: nz(UP + (x - T[-1]) * V(1, 0, 1)), lambda x: 1., .5)
    return m

# ---------- mangrove ----------
def mangrove(kind, seed, H, wide, stems, n, size, pods):
    """Kandelia on the mud: a foot of flat props, a few crooked stems, and a dense round crown down to knee height with seedlings hanging out of it"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); foot = UP * .42; M = [(V(0, H * .57, 0), V(wide * .76, H * .43, wide * .76))]
    for i in range(7 if near else 4):                  # props: out of the stem, down in a bow, into the mud
        a = TAU * i / (7 if near else 4) + r.uniform(-.25, .25); o = V(math.cos(a), 0, math.sin(a)); L = r.uniform(.34, .62); y = r.uniform(.30, .58); limb(m, [o * .02 + UP * y, o * L * .62 + UP * y * .58, o * L - UP * .12] if near else [UP * y, o * L - UP * .12], [.042, .032, .024] if near else [.055, .03], 4 if near else 3, 'casuarina', .62)
    limb(m, [-UP * .1, foot + UP * .1], [.085, .07], 6 if near else 4, 'casuarina', .6)
    for i in range(stems):
        a = i * 2.39996 + r.uniform(-.4, .4); o = V(math.cos(a), 0, math.sin(a)); q = path(foot, nz(o * r.uniform(.5, .95) + UP), H * r.uniform(.45, .62), 3, r, .20, .4); k = r.uniform(.48, .62); M.append((q[-1] + o * .05, V(k, k * .78, k) * wide * .82))
        if near or i % 2 == 0: limb(m, q if near else q[[0, 3]], np.linspace(.055, .02, 4 if near else 2), 4 if near else 3, 'casuarina', .55)
    K0, K1 = np.array([c for c, _ in M]), np.array([k for _, k in M]); deep = lambda p: np.linalg.norm((p - K0) / K1, axis=1).min(); cen = V(0, H * .52, 0); ext = V(wide, H * .5, wide)
    def skin(o):
        t = np.linspace(.05, 2.4, 90)[:, None]; P = cen + o * t * V(1, 1, 1); d = np.linalg.norm((P[:, None] - K0) / K1, axis=2).min(1); i = np.nonzero(d >= 1)[0]; return cen + o * t[max(0, i[0] - 1) if len(i) else -1]
    for z in range(n):
        g = np.random.default_rng((seed, z)); y = 1 - 1.82 * ((z + .5) / n) ** .96; a = z * 2.39996 + g.uniform(-.3, .3); w = math.sqrt(max(0, 1 - min(1, abs(y)) ** 2)); o = nz(V(math.cos(a) * w, y, math.sin(a) * w) + g.normal(0, .07, 3)); hid = z % 4 == 3; p = cen + (skin(o) - cen) * (g.uniform(.45, .66) if hid else g.uniform(.84, .99)); d = nz(o * .75 + UP * g.uniform(.15, .75) + V(*g.normal(0, .32, 3))); h = size * g.uniform(.8, 1.2); keep, flip, ph, tint = g.random(), g.random() < .5, g.random(), g.uniform(.86, 1.12)
        if p[1] < .30 or (not near and keep > .34): continue
        g2 = 1. if near else 1.55; light = lambda x: np.clip((.22 + .80 * np.clip((deep(x) - .45) / .6, 0, 1)) * (.70 + .34 * np.clip(x[1] / H, 0, 1)) * 1.1 * tint, .12, 1); ball = lambda x: nz(nz((x - cen) / ext) * .75 + UP * .35 + o * .2)
        leafy(m, p - d * h * g2 * .42, d, np.cross(d, V(*g.normal(0, 1, 3))), h * g2 * .96, h * g2, 'mangrove', ball, light, ph, flip=flip, span=(.02, .98), stiff=.25)
    for z in range(pods if near else 0): g = np.random.default_rng((seed, 9000 + z)); a = z * 2.39996 + g.uniform(-.4, .4); o = nz(V(math.cos(a), g.uniform(-.35, .25), math.sin(a))); p = skin(o) * .99; h = g.uniform(.32, .42); leafy(m, p + o * .05, nz(-UP + o * .12), np.cross(o, UP), h * .42, h, 'pod', lambda x: nz(o + UP * .3), lambda x: .92, g.random(), flip=g.random() < .5, stiff=.1)
    return m

# name: Chinese name, how to make it, (metres between trees where the wood is thickest, usual height in metres as a wood)
KINDS = {
    'taiwan_red_pine_a': ('台灣二葉松（老樹，平頂散冠）', lambda k: pine(k, 7, 19., .50, 4.3, 11, .30, .05, 1.55, 1.30), True),
    'taiwan_red_pine_b': ('台灣二葉松（壯年，斜）', lambda k: pine(k, 29, 14., .34, 3.5, 13, .21, .07, 1.25, 1.18, .12, True), True),
    'taiwan_cypress_a': ('檜木（直幹）', lambda k: cypress(k, 5, 31., .36, 3.7, 84, .72, 2.1), True),
    'taiwan_cypress_b': ('檜木（老樹，多頂）', lambda k: cypress(k, 14, 29., .34, 4.2, 62, 1.12, 2.1, True), True),
    'taiwan_hemlock_a': ('鐵杉（老樹，傘頂）', lambda k: hemlock(k, 8, 23., .38, 6.0, 7, 8, .52, 2.3, .95), True),
    'taiwan_hemlock_b': ('鐵杉（壯年）', lambda k: hemlock(k, 21, 19., .24, 4.9, 10, 7, .34, 2.0, .35), True),
    'taiwan_fir_a': ('冷杉', lambda k: fir(k, 4, 20., .07, 2.7, 118, .27, 1.55), True),
    'taiwan_fir_b': ('冷杉（瘦、下枝少）', lambda k: fir(k, 17, 16., .20, 2.05, 92, .20, 1.40), True),
    'taiwan_fir_dead': ('冷杉枯立木', lambda k: fir_dead(k, 6, 15., 46, .25), True),
    'casuarina_a': ('木麻黃', lambda k: casuarina(k, 3, 16., .20, 2.7, 34, .24, 1.85), True),
    'casuarina_b': ('木麻黃（海風吹斜）', lambda k: casuarina(k, 12, 12., .22, 2.5, 28, .20, 1.70, .16, .45), True),
    'mangrove_a': ('水筆仔', lambda k: mangrove(k, 2, 3.6, 1.55, 6, 250, .62, 26), True),
    'mangrove_b': ('水筆仔（矮寬）', lambda k: mangrove(k, 9, 2.5, 1.60, 7, 220, .58, 22), True),
}
F.KINDS = KINDS
def box(m):
    """as in `forest/`, but the far pictures turn about the trunk: these trunks are thick, and off the middle one would see three of them"""
    P, W = np.concatenate(m.P), np.concatenate(m.W)[:, 0]; H = P[:, 1].max(); q = P[(W == 0) & (P[:, 1] > .08 * H) & (P[:, 1] < .6 * H) & (np.hypot(P[:, 0], P[:, 2]) < .12 * H)]; c = (q.min(0) + q.max(0)) / 2; return float(np.hypot(P[:, 0] - c[0], P[:, 2] - c[2]).max() * 1.01), float(H * 1.005), float(c[0]), float(c[2])
F.box = box
def main():
    only = [a for a in sys.argv[1:] if a in KINDS]; far = 'far' in sys.argv; os.makedirs(OUT, exist_ok=True); J = {}
    for i, (name, (zh, make, tree)) in enumerate(KINDS.items()):
        if not far: R, H, x, z = F.box(make('')); J[name] = dict(R=R, H=H, x=x, z=z, tree=tree, wood=.66, cells=[F.far_cell(i, j) for j in range(4)])
        if only and name not in only: continue
        if far: f = F.far(i, name, tree); p = f'{OUT}/{name}_far.glb'; F.save(f, name + '_far', p, True); bake.bake_in_place(p); print(f'{name}_far', f.tris()); continue
        a, b = make(''), make('_mid')
        for m, s in ((a, ''), (b, '_mid')): p = f'{OUT}/{name}{s}.glb'; F.save(m, name + s, p); bake.bake_in_place(p)
        print(f'{name:18} near {a.tris():5} mid {b.tris():4} ', [round(float(v), 1) for v in np.ptp(np.concatenate(a.P), 0)], os.path.getsize(f'{OUT}/{name}.glb') // 1024, 'KB')
    if not far: json.dump(J, open('/tmp/forest_trees_far.json', 'w'))
if __name__ == '__main__': main()
