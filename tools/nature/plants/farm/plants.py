"""Betel palm, rice, acacia and banana as they look, made to be drawn by the thousand.
  python3 tools/nature/plants/farm/atlas.py && python3 tools/nature/plants/farm/plants.py [names] && THREE_DIR=<three package> node tools/nature/plants/forest/bake.mjs farm && python3 tools/nature/plants/farm/plants.py far [names]      then tools/bake.py on the files and tools/catalog.py --update
Same rules as the wood in ../forest/trees.py (vertex fields, _mid, _far, which side is the front), so a game draws them with the same code; the picture is another one: materials `Farm` and `FarmFar`.
Every kind fills the outer box of its low-poly namesake in styles/taiwan/lowpoly/nature (BOX), so it can take its place."""
import importlib.util, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
def _load(name, *p): s = importlib.util.spec_from_file_location(name, os.path.join(HERE, *p)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
A = _load('farm_atlas', 'atlas.py'); sys.path.insert(0, os.path.join(HERE, '..', 'forest'))
import trees as F                                       # the wood: mesh, paths, and how a file is written
from trees import Mesh, V, UP, nz, path
uv, OUT, S = A.uv, A.OUT, A.S
FAR, FAR_S = 256, 1024
BOX = {'betel_palm': ((-2.058, 0, -1.963), (1.991, 9.848, 2.012)), 'rice_patch': ((-1.086, 0, -1.150), (1.108, .650, 1.128)), 'acacia': ((-2.776, -.046, -2.507), (2.676, 7.327, 2.620)), 'banana': ((-1.546, 0, -1.446), (1.718, 3.238, 1.542))}

def save(m, name, far=False):
    """written by the wood's own writer, then pointed at the farm's pictures"""
    f = f'{OUT}/{name}.glb'; F.save(m, name, f, far); d = open(f, 'rb').read(); n = int.from_bytes(d[12:16], 'little'); j = json.loads(d[20:20 + n]); b = d[28 + n:]
    for i in j['images']: i['uri'] = i['uri'].replace('forest_', 'farm_')
    for q in j['materials']: q['name'] = q['name'].replace('Forest', 'Farm')
    j['asset']['generator'] = 'meshmoor farm'; F.save_glb(f, j, b[:j['buffers'][0]['byteLength']])
def fit(m, name):
    """stretched to the box of the low-poly one; what is under the ground stays there"""
    lo, hi = (np.array(q, float) for q in BOX[name]); P = np.concatenate(m.P); a, b = P.min(0), P.max(0); k = (hi - lo) / (b - a); k[1] = hi[1] / b[1]
    for p in m.P: p[:, 0] = lo[0] + (p[:, 0] - a[0]) * k[0]; p[:, 2] = lo[2] + (p[:, 2] - a[2]) * k[2]; p[:, 1] *= k[1]
    m.k, m.raw = k, a; return m

# ---------- parts ----------
SIZED = ('betel',)                                      # marks of a real size (the rings of a palm): laid 6.4 m a turn whatever the thickness
def tube(m, P, R, sides, pic, dark=1., v0=0., v1=1., light=None, flutter=0., cap=False):
    """a round stem. pic = a strip (repeats as often as the thickness asks for, F.skin) or a cell (v0..v1 of it along the stem; goes round there and back, so there is no seam)"""
    P = np.asarray(P, float); n = len(P); R = np.broadcast_to(R, n); f = None; X, N, U, W, C, I = [], [], [], [], [], []; D = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if pic in A.STRIP: col, long, side = F.skin(P, R, *(q / S for q in A.STRIP[pic]), sides, v0 * 6.4, pic not in SIZED)
    else: col, side = [(k, *uv(pic, 1 - abs(1 - 2 * k / sides), 0)) for k in range(sides + 1)], [(k, k + 1) for k in range(sides)]
    for i in range(n):
        d = nz(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]); f = nz(np.cross(d, V(.3, .1, 1))) if f is None else nz(f - d * (f @ d)); s = np.cross(d, f); c = dark[i] if np.ndim(dark) else dark
        for k, u, v in col: a = 2 * math.pi * k / sides; q = f * math.cos(a) + s * math.sin(a); X.append(P[i] + q * R[i]); N.append(q); W.append((flutter, .5)); C.append(c); U.append((u, v + D[i] / long if pic in A.STRIP else uv(pic, 0, v0 + (v1 - v0) * D[i] / D[-1])[1]))
    q = len(col)
    for i in range(n - 1):
        for a, b in side: a += i * q; b += i * q; I += [(a, b, a + q), (b, b + q, a + q)]
    m.add(X, N, U, W, np.array(C), I)
def sheet(m, M, side, up, W, cell, normal, light, phase, stiff, us=(0, .5, 1), fold=.0, vs=None, flip=False, uspan=(0, 1)):
    """a long leaf along the points M: side, up = its directions at every point, W = its width there, fold = how far the edges hang (-) or stand up (+), as a share of half the width"""
    n = len(M); vs = np.linspace(0, 1, n) if vs is None else vs; X, N, U, T, C = [], [], [], [], []; fold = np.broadcast_to(fold, n)
    for i in range(n):
        for u in us:
            x = (u - .5) * 2; c = math.cos(fold[i]); s = math.sin(fold[i]); p = M[i] + side[i] * x * W[i] / 2 * c + up[i] * abs(x) * W[i] / 2 * s; X.append(p); N.append(nz(normal(p, up[i], side[i] * np.sign(x), fold[i]))); uu = uspan[0] + (uspan[1] - uspan[0]) * (1 - u if flip else u); U.append(uv(cell, uu, vs[i])); T.append((stiff(vs[i], abs(x)), phase)); C.append(light(p, vs[i], abs(x)))
    c = len(us); m.add(X, N, U, T, np.array(C), [t for k in range(n - 1) for x in range(c - 1) for q in [k * c + x] for t in ((q, q + 1, q + c), (q + 1, q + c + 1, q + c))])
def bow(p, a, e, L, n, hang, twist=0., grow=1.6):
    """the line of a leaf that starts at p towards a (round) and e (up), and bows down by hang over its length. Returns points, sides, ups"""
    o = V(math.cos(a), 0, math.sin(a)); M, E = [np.array(p, float)], [e]
    for i in range(n): t = (i + .5) / n; ee = e - hang * t ** grow; M.append(M[-1] + (o * math.cos(ee) + UP * math.sin(ee)) * L / n); E.append(e - hang * ((i + 1) / n) ** grow)
    M = np.array(M); s0 = V(-math.sin(a), 0, math.cos(a)); sd, up = [], []
    for i, ee in enumerate(E): u = -o * math.sin(ee) + UP * math.cos(ee); w = twist * i / n; sd.append(s0 * math.cos(w) + u * math.sin(w)); up.append(u * math.cos(w) - s0 * math.sin(w))
    return M, np.array(sd), np.array(up)
def card(m, p, d, side, w, h, cell, normal, light, phase, rows=1, bend=0., fold=0., stiff=(.2, 1.), flip=False, wide=False):
    """a small picture standing on p along d, bowed over by bend"""
    side = nz(side - d * (side @ d)); up = np.cross(side, d); M, sd, u2 = [], [], []
    for i in range(rows + 1): t = i / rows; M.append(p + d * h * (t - .18 * abs(bend) * t * t) - up * h * bend * t * t); u2.append(nz(up + d * 2 * bend * t)); sd.append(side)
    sheet(m, np.array(M), sd, u2, [w] * (rows + 1), cell, normal, light, phase, lambda v, x: stiff[0] + (stiff[1] - stiff[0]) * v, (0, .5, 1) if wide else (0, 1), fold, flip=flip)

# ---------- betel palm ----------
def plume(m, M, side, up, W, cell, rise, drop, normal, light, phase, flip):
    """a feather whose leaflets go out from the rib and then hang: five points across, rise = angle of the inner half, drop = of the outer half, at every point of the rib"""
    n = len(M); X, N, U, T, C = [], [], [], [], []
    for i in range(n):
        v = i / (n - 1)
        for x in (-1, -.5, 0, .5, 1):
            s, e = np.sign(x), abs(x); q = side[i] * s; a = q * math.cos(rise[i]) + up[i] * math.sin(rise[i]); b = q * math.cos(drop[i]) + up[i] * math.sin(drop[i]); p = M[i] + (a * min(e, .5) + b * max(0, e - .5)) * W[i] / 2; X.append(p); N.append(nz(normal(p, up[i], q * e, 0))); u = (x + 1) / 2; U.append(uv(cell, 1 - u if flip else u, v)); T.append((.08 + .50 * v + .34 * e, phase)); C.append(light(p, v, e))
    m.add(X, N, U, T, np.array(C), [t for k in range(n - 1) for x in range(4) for q in [k * 5 + x] for t in ((q, q + 1, q + 5), (q + 1, q + 6, q + 5))])
def betel(kind):                                       # (.84: what the crown is drawn in by to fill the box; trunk and sleeve keep their thickness)
    """a slim ringed trunk, a green sleeve, and a crown of long feathers: each arches over, its leaflets hang from the rib like a curtain"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(3); lean = lambda y: V(.05 * math.sin(y * .42), 0, .05 * math.sin(y * .33 + 1)) - V(0, 0, .05 * math.sin(1)); ST, SH = 7.05, 7.95
    ys = [-.18, .12, .6, 2.4, 4.6, ST] if near else [-.18, .5, ST]; R = np.interp(ys, [-.2, .12, .6, 2.4, 7.05], [.170, .135, .108, .098, .080]) / .84; tube(m, [lean(y) + UP * y for y in ys], R, 10 if near else 5, 'betel', [.62, .80, .95, .98, .92, .66] if near else [.66, .92, .72])
    ys = [ST - .02, ST + .10, ST + .5, SH + .08] if near else [ST, ST + .2, SH + .05]; tube(m, [lean(y) + UP * y for y in ys], np.array([.088, .116, .098, .056] if near else [.092, .112, .058]) / .84, 8 if near else 4, 'shaft', [.74, .94, .86, .55] if near else [.85, .9, .6])
    hub = lean(SH) + UP * SH; n = 14 if near else 12; cen = hub + UP * .1
    def light(tone, old): return lambda p, v, x: np.clip((.46 + .58 * min(1, np.linalg.norm(p - hub) / 1.5) ** .85) * tone * (1 - .14 * old) * (1 - .10 * x), .15, 1)
    def normal(p, up, s, f): return nz(up * .85 + s * .55 + nz(p - cen + UP * .25) * .5 + UP * .25)
    for i in range(n):
        u = (i + .5) / n; a = i * 2.39996 + r.uniform(-.16, .16); L = 2.95 * r.uniform(.93, 1.05) * (1 - .12 * abs(u - .55)); e = 1.40 - .92 * u ** .95 + r.uniform(-.06, .06); hang = (1.45 + .75 * u) * r.uniform(.92, 1.08); ph, tone, tw = r.random(), r.uniform(.92, 1.08), r.uniform(-.40, .40); cell = ('frond_a', 'frond_b')[i % 2]; fl = r.random() < .5
        seg = 5 if near else 3; M, sd, up = bow(hub - UP * (.02 + .10 * u), a, e, L, seg, hang, tw, 1.25); T = np.linspace(0, 1, seg + 1); wide = L * .40
        if near: plume(m, M, sd, up, [wide] * (seg + 1), cell, .30 - .30 * T - .10 * u, -.55 - .55 * T - .25 * u, normal, light(tone, u), ph, fl)
        else: sheet(m, M, sd, up, [wide] * (seg + 1), cell, normal, light(tone, u), ph, lambda v, x: .08 + .55 * v + .30 * x, fold=-.30 - .40 * T - .2 * u, flip=fl)
    M, sd, up = bow(hub - UP * .05, 1.0, 1.50, 1.55, 2 if near else 1, .12); sheet(m, M, sd, up, [.16] * len(M), 'frond_a', normal, lambda p, v, x: .95, .5, lambda v, x: .1 + .4 * v, us=(0, 1), uspan=(.36, .64))           # the spear: the next leaf, still closed
    for i in range(3 if near else 2):                   # fruit under the sleeve: separate clusters, each on its own stalk
        a = (.55, 2.35, 4.6)[i]; o = V(math.cos(a), 0, math.sin(a)); p = lean(ST) + UP * (ST - .01 - .06 * (i % 2)) + o * .085; s = (.46, .38, .42)[i] * (1 if near else 1.1)
        for k in range(2 if near else 1): card(m, p, nz(o * (1.05 if near else .7) - UP * .80), np.cross(o, UP) * (1 - k) + o * k, s * .80, s, 'nuts', lambda p, up, s, f: nz(o + UP * .35), lambda p, v, x: .72 + .28 * v, .3 * i, 3 if near else 1, -.42 * (1 - k) if near else 0, stiff=(.0, .12))
    return fit(m, 'betel_palm')

# ---------- rice ----------
def rice(kind):
    """a piece of paddy, 2 x 2 m from seed to seed: hills of rice in rows a little out of line, on a grid that goes on in the next piece, so no border shows.
    Every hill is a few tufts that lean apart; what hangs over the edge of one piece fills the next"""
    m, near = Mesh(), kind == ''; q = 6 if near else 4; z = 0; r = np.random.default_rng(12); top = .62
    for i in range(q):
        for j in range(q):
            x, y = ((k + .5) / q * 2 - 1 for k in (i, j)); c = V(x + r.uniform(-.085, .085), 0, y + r.uniform(-.085, .085)); a0 = r.uniform(0, 6.28); tall = r.uniform(.86, 1.06); tone = r.uniform(.90, 1.10)
            for k in range(3):
                a = a0 + k * 2.094 + r.uniform(-.35, .35); o = V(math.cos(a), 0, math.sin(a)); ph, flip = r.random(), r.random() < .5; ears = r.random() < .34; h = top * tall * r.uniform(.90, 1.06); w = .60 if near else .86
                if not near and k == 2 and (i + j) % 2: continue
                light = lambda p, v, u: np.clip((.30 + .74 * v ** .8) * tone, .1, 1); normal = lambda p, up, s, f: nz(UP * .85 + o * .35 + (p - c) * V(1, 0, 1) * 1.2)
                card(m, c - o * .03 - UP * .02, nz(UP + o * r.uniform(.14, .46)), np.cross(UP, o), w, h * 1.06, 'rice_b' if ears else 'rice_a', normal, light, ph, 2 if near else 1, r.uniform(.25, .60) if near else .16, stiff=(0., .55), flip=flip)
    lo, hi = (np.array(b, float) for b in BOX['rice_patch']); P = np.concatenate(m.P); a, b = P.min(0), P.max(0); m.k = V(1, hi[1] / b[1], 1)       # only what hangs over the edge is drawn in: the hills keep their places, or a strip would stay bare between two pieces
    for p in m.P:
        p[:, 1] *= m.k[1]
        for c in (0, 2): x, y = p[:, c].copy(), .93; p[:, c] = np.where(x > y, y + (x - y) * (hi[c] - y) / (b[c] - y), np.where(x < -y, -y + (x + y) * (lo[c] + y) / (a[c] + y), x))
    return m
def rice_far():
    """rows of the near one's side pictures, two each way, and its picture from above"""
    m = Mesh(); R, H, mx, mz = F.box(rice('')); e = 1.5 / FAR; i = ORDER.index('rice_patch'); sc = FAR / FAR_S
    def quad(cell, f, n):
        cx, cy = far_cell(i, cell); X = [f(u, v) for v in (0, 1) for u in (0, 1)]; m.add(X, [nz(n)] * 4, [((cx + e + (1 - 2 * e) * u) * sc, (cy + 1 - e - (1 - 2 * e) * v) * sc) for v in (0, 1) for u in (0, 1)], [(.06 + .4 * v, .5) for v in (0, 1) for u in (0, 1)], np.array([.62, .62, 1., 1.]) if cell < 3 else np.full(4, .88), [(0, 1, 3), (0, 3, 2)])
    for k in (-.5, .5):
        quad(0, lambda u, v: V(mx + R * (2 * u - 1), H * v, mz + k), UP + V(0, 0, .15)); quad(1, lambda u, v: V(mx + k, H * v, mz - R * (2 * u - 1)), UP + V(.15, 0, 0))
    quad(3, lambda u, v: V(mx + R * (2 * u - 1), H * .60, mz - R * (2 * v - 1)), UP); return m

# ---------- acacia ----------
def acacia(kind):
    """a crooked grey trunk that forks low into long limbs; at their ends loose clumps of sickle leaves, with sky and wood to be seen between them"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(6); T = np.array([V(0, -.20, 0), V(.02, .10, 0), V(.10, .9, .05), V(.02, 1.75, .12), V(-.10, 2.5, .04)]); W = [.235, .185, .150, .135, .125]; pick = [0, 1, 2, 3, 4] if near else [0, 2, 4]; tube(m, T[pick], [W[i] for i in pick], 8 if near else 5, 'acacia', [(.62, .78, .86, .80, .70)[i] for i in pick])
    # limbs: (from where on the trunk, towards, out, up, thick)
    LIMBS = [(4, .35, 1.75, 2.9, .088), (4, 1.75, 1.55, 3.15, .080), (3, 2.95, 1.95, 3.15, .086), (4, 4.15, 1.45, 3.55, .084), (3, 5.35, 1.90, 2.95, .080), (4, 0.9, .35, 4.05, .085)]; B = []
    for k, (j, a, out, up, w) in enumerate(LIMBS):
        o = V(math.cos(a), 0, math.sin(a)); p = T[j]; side = V(-o[2], 0, o[0]) * r.uniform(-.28, .28); Q = np.array([p - UP * .12, p + o * out * .30 + UP * up * .34 + side, p + o * out * .62 + UP * up * .68 - side * .6, p + o * out * .95 + UP * up * .97]); tube(m, Q if near else Q[[0, 2, 3]], [w, w * .78, w * .52, .018] if near else [w, w * .6, .02], 4 if near else 3, 'acacia', [.66, .70, .62, .5] if near else [.66, .62, .5], k * .7)
        B.append((Q[3] + o * .12 + UP * .05, r.uniform(.84, .98)))
        for i, (h, d) in enumerate(((1, 1), (2, -1), (2, 1))):   # forks
            if k == 5 and i: continue
            g = a + d * r.uniform(.75, 1.25); e = Q[h] + V(math.cos(g), 0, math.sin(g)) * r.uniform(.72, 1.02) + UP * r.uniform(.62, 1.05) * (1.5 if h == 1 else .75)
            if near: tube(m, [Q[h], (Q[h] + e) / 2 + r.normal(0, .07, 3) + UP * .08, e], [w * .45, w * .30, .012], 3, 'acacia', [.62, .58, .5], i * .9)
            B.append((e, r.uniform(.62, .80)))
    M, K = np.array([b[0] for b in B]), np.array([b[1] for b in B]); lo, hi = (M - K[:, None] * .8).min(0), (M + K[:, None] * .8).max(0); cen, ext = (lo + hi) / 2, (hi - lo) / 2; share = K ** 2 / (K ** 2).sum(); z = 0; n = 296
    for (c, k), q in zip(B, share):
        for _ in range(round(n * q)):
            z += 1; g = np.random.default_rng((6, z)); o = nz(g.normal(0, 1, 3) + UP * .15); p = c + o * k * V(1, .60, 1) * g.uniform(.35, 1.1); d = nz(o * V(1, .6, 1) * .9 + nz(g.normal(0, 1, 3)) * .55 + UP * .10); h = .86 * g.uniform(.78, 1.16); keep, flip, ph, tint, side = g.random(), g.random() < .5, g.random(), g.uniform(.86, 1.12), g.normal(0, 1, 3); pick = g.random()
            cell = 'acacia_f' if pick < .20 else 'acacia_a' if pick < .62 else 'acacia_b'
            if not near and keep > .25: continue
            def light(x, v, u): e, f = min(1.15, np.linalg.norm((x - cen) / ext)), min(1.15, np.linalg.norm((x - c) / (k * V(1, .7, 1)))); return np.clip((.40 + .58 * e ** 1.5) * (.58 + .44 * f ** 1.4) * (.74 + .28 * np.clip((x[1] - c[1]) / k + .55, 0, 1)) * (.84 + .18 * np.clip((x[1] - lo[1]) / (hi[1] - lo[1]) * 1.5, 0, 1)) * 1.26 * tint, .12, 1)
            g2 = 1. if near else 1.62; card(m, p - d * h * g2 * .42, d, side, h * g2, h * g2, cell, lambda x, up, s, f: nz(nz((x - cen) / ext) * .55 + nz((x - c) / k) * .50 + UP * .24), light, ph, 1, 0, 0, (.35, 1.), flip)
    return fit(m, 'acacia')

# ---------- banana ----------
PLANTS = [(0, 0, 2.05, 10, 1.92, .158), (.62, .34, 1.25, 6, 1.34, .112), (-.42, .50, .60, 4, .92, .074)]     # x, z, height of the stem, leaves, length of a leaf, half thickness: the same family as the low-poly one
MID_OUT = ((0, 1), (0, 6), (0, 8), (0, 9), (1, 0), (1, 3), (2, 3))      # leaves the middle one goes without; those that reach the edge of the box stay
def banana(kind):
    """three plants of different age from one root: thick sheathed stems, great leaves one picture each, the young ones up, the old ones hanging and torn, dead ones against the stem, one bunch with its bud"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(8)
    for i, (x, z, h, n, L, w) in enumerate(PLANTS):
        foot = V(x, 0, z); top = foot * 1.10 + V(.03, h, 0); at = lambda y: foot + (top - foot) * (y / h); ys = ([-.10, .06, h * .5, h + .06], [-.10, .06, h + .04], [-.10, h])[i] if near else [-.10, h]; R = [w * (1.25, 1.12, .92, .52)[k] for k in ((0, 1, 2, 3), (0, 1, 3), (0, 3))[i]] if near else [w * 1.15, w * .55]
        tube(m, [at(y) for y in ys], R, (8, 6, 5)[i] if near else (5, 4, 3)[i], 'pseudo', list(np.interp(ys, [-.1, .1, h * .7, h], [.50, .68, .84, .62])), v0=(.10, .26, .50)[i]); hub = top - UP * .04
        a0 = i * 1.3 + .5; cen = hub + UP * L * .2
        for k in range(n):
            u = (k + .5) / n; a = a0 + k * 2.39996 + r.uniform(-.2, .2); l = L * r.uniform(.90, 1.06) * (1 - .12 * u * (i == 0)); e = 1.27 - .92 * u + r.uniform(-.06, .06); hang = (.92 + 1.15 * u) * r.uniform(.9, 1.1); ph, tone, flip = r.random(), r.uniform(.88, 1.10), r.random() < .5; torn = u > .30 + .25 * r.random(); tw = r.uniform(-.45, .45)
            if not near and (i, k) in MID_OUT: continue
            seg = (6, 5, 4)[i] if near else 2; M, sd, up = bow(hub - UP * .10 * u, a, e, l, seg, hang, tw, 1.5); T = np.linspace(0, 1, seg + 1); f = (.42 - .95 * u) * np.clip(T * 2.2, 0, 1) - .10 * T
            light = lambda p, v, x: np.clip((.46 + .56 * min(1, np.linalg.norm(p - hub) / (L * .8)) ** .9) * tone * (.96 if x == 0 else 1) * (1 - .14 * u) * (.80 + .20 * np.clip(p[1] / 2., 0, 1)), .15, 1)
            sheet(m, M, sd, up, [l * .33] * (seg + 1), 'banana_b' if torn else 'banana_a', lambda p, q, s, g: nz(q * .95 + s * (.28 if g < 0 else -.28) + nz(p - cen) * .30 + UP * .30), light, ph, lambda v, x: .05 + .45 * v + .25 * x, us=(0, .5, 1), fold=f, flip=flip)
        if i < 2:                                      # dead leaves, folded down along the stem
            for k in range((3, 1)[i] if near else (1, 0)[i]): a = a0 + 1.0 + k * 2.1; o = V(math.cos(a), 0, math.sin(a)); s = h * r.uniform(.50, .66); card(m, hub - UP * .10 + o * w * .5, nz(o * .24 - UP), np.cross(o, UP), s * .46, s, 'dry', lambda p, up, s, f: nz(o + UP * .25), lambda p, v, x: .72 - .10 * v, r.random(), 2 if near else 1, -.05, stiff=(.0, .30))
        if i == 0:                                     # the shoot: the next leaf, still rolled up
            M, sd, up = bow(hub - UP * .1, .8, 1.46, L * .60, 2 if near else 1, .18); sheet(m, M, sd, up, [.34] * len(M), 'banana_a', lambda p, up, s, f: nz(-up * .6 + s * .6 + UP * .4), lambda p, v, x: .98, .5, lambda v, x: .1 + .3 * v, fold=1.22)
            d = V(math.cos(1.15), 0, math.sin(1.15)); S0 = [hub, hub + d * .30 + UP * .10, hub + d * .47 - UP * .18]; B = hub + d * .49
            tube(m, S0 if near else [S0[0], S0[2]], [.042, .038, .032] if near else [.04, .03], 4 if near else 3, 'shaft', .70)
            tube(m, [B - UP * y for y in ((.90, .70, .38, .15, .09) if near else (.90, .12))], (.075, .135, .165, .105, .02) if near else (.125, .14), 7 if near else 4, 'bunch', [.62, .80, .92, .86, .60] if near else [.72, .9])
            tube(m, [B - UP * .86, B - UP * 1.12], [.016, .014], 3, 'shaft', .6) if near else None; tube(m, [B - UP * y for y in ((1.10, 1.22, 1.38) if near else (.90, 1.14, 1.38))], (.030, .062, .006) if near else (.010, .062, .006), 5 if near else 3, 'bud', .95)
    if near: return fit(m, 'banana')
    n = banana(''); m.k = n.k; lo = np.array(BOX['banana'][0]); raw = n.raw                                   # the same stretch as the near one, so that stems and leaves stay where they were
    for p in m.P: p[:, 0] = lo[0] + (p[:, 0] - raw[0]) * n.k[0]; p[:, 2] = lo[2] + (p[:, 2] - raw[2]) * n.k[2]; p[:, 1] *= n.k[1]
    return m

KINDS = {'betel_palm': ('檳榔樹（寫實）', betel, True), 'rice_patch': ('水稻田塊（寫實）', rice, False), 'acacia': ('相思樹（寫實）', acacia, True), 'banana': ('香蕉叢（寫實）', banana, True)}

# ---------- far ----------
def far_cell(i, j): return (i * 4 + j) % (FAR_S // FAR), (i * 4 + j) // (FAR_S // FAR)
ORDER = ['betel_palm', 'rice_patch', 'acacia', 'banana']
def far(name):
    """the wood's own far tree (three upright pictures and one from above), with the farm's places in the picture"""
    if name == 'rice_patch': return rice_far()
    F.KINDS[name] = (KINDS[name][0], KINDS[name][1], KINDS[name][2]); old = F.far_cell, F.FAR_S; F.far_cell, F.FAR_S = far_cell, FAR_S
    try: return F.far(ORDER.index(name), name, KINDS[name][2])
    finally: F.far_cell, F.FAR_S = old; del F.KINDS[name]
def index():
    f = os.path.join(OUT, '../../index.json'); J = json.load(open(f, encoding='utf8')); it = J['categories']['nature']['items']
    for name, (zh, make, tree) in KINDS.items():
        a, b, c = make(''), make('_mid'), far(name); P = np.concatenate(a.P); it[name] = dict(zh=zh, file=f'nature/farm/{name}.glb', mid=f'nature/farm/{name}_mid.glb', far=f'nature/farm/{name}_far.glb', tris=a.tris(), tris_mid=b.tris(), tris_far=c.tris(), size=[round(float(v), 2) for v in np.ptp(np.maximum(P, [-99, 0, -99]), 0)], parts=[])
    open(f, 'w', encoding='utf8').write(json.dumps(J, ensure_ascii=False, indent=1) + '\n')
if __name__ == '__main__':
    only = [a for a in sys.argv[1:] if a in KINDS] or list(KINDS); J = {}
    for name in only:
        if 'far' in sys.argv: f = far(name); save(f, name + '_far', True); print(name + '_far', f.tris()); continue
        a, b = KINDS[name][1](''), KINDS[name][1]('_mid'); save(a, name); save(b, name + '_mid'); P = np.concatenate(a.P); print(f'{name:12} near {a.tris():5} mid {b.tris():4}  stretched {a.k.round(2)} {b.k.round(2)}  box {P.min(0).round(2)} {P.max(0).round(2)}')
    if 'far' in sys.argv: index()
    else:
        for name, (zh, make, tree) in KINDS.items(): R, H, x, z = F.box(make('')); J[name] = dict(R=R, H=H, x=x, z=z, tree=tree, cells=[far_cell(ORDER.index(name), j) for j in range(4)])
        json.dump(J, open('/tmp/farm_far.json', 'w'))
