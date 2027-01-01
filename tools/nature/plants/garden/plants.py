"""Plants of gardens, temple yards and streets as they look, made to be drawn by the thousand.
  python3 tools/nature/plants/garden/atlas.py && python3 tools/nature/plants/garden/plants.py [names] && THREE_DIR=<three package> node tools/nature/plants/forest/bake.mjs garden && python3 tools/nature/plants/garden/plants.py far [names]      then tools/bake.py on the files and tools/catalog.py --update
Same rules as ../forest/trees.py and ../farm/plants.py (vertex fields, _mid, _far, which side is the front), so a game draws them with the same code; the picture is another one: materials `Garden` and `GardenFar`.
The first five fill the outer box of the low-poly plant they replace (BOX), so they can take its place."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import importlib.util as _u
def _load(name, *p): s = _u.spec_from_file_location(name, os.path.join(HERE, *p)); m = _u.module_from_spec(s); s.loader.exec_module(m); return m
A = _load('garden_atlas', 'atlas.py'); T = _load('garden_parts', '..', 'farm', 'plants.py')        # the farm's tube, sheet, card and bow, a copy of our own that looks things up in our picture
T.A.STRIP.clear(); T.A.STRIP.update(A.STRIP); T.A.CELL.clear(); T.A.CELL.update(A.CELL)
F, Mesh, V, UP, nz, uv, tube, sheet, card, bow, OUT = T.F, T.Mesh, T.V, T.UP, T.nz, T.uv, T.tube, T.sheet, T.card, T.bow, A.OUT
FAR, FAR_S = 256, 2048                                 # the far picture is 2048 wide and 1024 high
BOX = {'shrub_round': ((-3.89, -.56, -3.05), (3.744, 1.526, 2.943)), 'cherry_tree': ((-2.75, 0, -2.53), (2.75, 5.76, 2.53)), 'pine': ((-1.34, 0, -1.546), (1.34, 3.9, 1.546)), 'court_tree': ((-1.962, 0, -1.962), (2.116, 10.5, 1.962)), 'tree_round': ((-1.62, 0, -1.9), (1.62, 4.22, 1.9))}

def save(m, name, far=False):
    """written by the wood's own writer, then pointed at the garden's pictures"""
    f = f'{OUT}/{name}.glb'; F.save(m, name, f, far); d = open(f, 'rb').read(); n = int.from_bytes(d[12:16], 'little'); j = json.loads(d[20:20 + n]); b = d[28 + n:]
    for i in j['images']: i['uri'] = i['uri'].replace('forest_', 'garden_')
    for q in j['materials']: q['name'] = q['name'].replace('Forest', 'Garden')
    j['asset']['generator'] = 'meshmoor garden'; F.save_glb(f, j, b[:j['buffers'][0]['byteLength']])
def fit(m, name, same=None):
    """stretched to the box of the low-poly one; what is under the ground stays there. same = the near one: then the very same stretch, so that stems and clumps stay where they were"""
    lo, hi = (np.array(q, float) for q in BOX[name]); P = np.concatenate(m.P); a, b = P.min(0), P.max(0); k = (hi - lo) / (b - a); k[1] = hi[1] / b[1]
    if same: k, a = same.k, same.raw
    for p in m.P: p[:, 0] = lo[0] + (p[:, 0] - a[0]) * k[0]; p[:, 2] = lo[2] + (p[:, 2] - a[2]) * k[2]; p[:, 1] *= k[1]
    m.k, m.raw = k, a; return m
def inside(m, lo, hi):
    """what still sticks out is drawn in"""
    for p in m.P: np.clip(p, V(lo[0], -9, lo[2]), hi, out=p)

# ---------- clipped shrub ----------
MOUNDS = [(-1.95, -2.02, .98, 1.40), (-2.86, -.98, 1.02, 1.36), (-1.50, .12, .78, 1.12), (.12, 1.52, 1.16, 1.50), (2.26, .02, 1.26, 1.46), (1.86, -1.28, 1.02, 1.34), (1.34, 1.90, .62, .92), (-.66, 2.44, .46, .70)]      # x, z, radius, height: the low-poly one's own
def shrub(kind):
    """eight round bushes, clipped, grown together in two groups. Each is covered with pieces of a clipped face, every leaf in them to be seen, laid over one another like scales round a dark heart; some shoots stand out of it, and under its skirt are the stems it grows from"""
    m, near = Mesh(), kind == ''
    def deep(p, i): return min((np.linalg.norm((p - V(x, h * .46, z)) / V(r, h * .54, r)) for j, (x, z, r, h) in enumerate(MOUNDS) if j != i), default=9)     # < 1: inside a neighbour
    for i, (x, z, r, h) in enumerate(MOUNDS):
        g = np.random.default_rng((5, i)); big = r > .7; n = 6 if near and big else 4; c = V(x, h * .46, z); ext = V(r, h * .54, r); a0 = g.uniform(0, 6.28); X, N, U, I = [], [], [], []
        for j, (y, q) in enumerate(((-.42, .80), (.46, .86))):                          # the heart
            for s in range(n): a = a0 + 2 * math.pi * (s + .5 * j) / n; o = V(math.cos(a) * q, y, math.sin(a) * q); X.append(c + o * ext * (.92 if near else 1.)); N.append(nz(o + UP * .3)); U.append(uv('shrub_mat', .5 + (.10, .37)[j] * math.cos(a), .5 + (.10, .37)[j] * math.sin(a)))
        X.append(c + UP * ext[1] * 1.0); N.append(UP); U.append(uv('shrub_mat', .5, .5)); I = [t for s in range(n) for t in ((s, (s + 1) % n, n + s), ((s + 1) % n, n + (s + 1) % n, n + s), (2 * n, n + s, n + (s + 1) % n))]; m.add(X, N, U, [(.08, .5)] * len(X), np.array([.24] * n + [.74] * n + [.96]), I)
        for s in range((5 if big else 2) if near else 0):               # stems under the skirt
            a = a0 + s * (1.257 if big else 2.5) + g.uniform(-.3, .3); o = V(math.cos(a), 0, math.sin(a)); w = .026 if near else .045; tube(m, [V(x, -.56, z) + o * r * (.22 + .3 * (s % 2)), c + o * r * .78 - UP * ext[1] * .40], [w * 1.3, w * .7], 3, 'smooth', [.92, .62], s * .3)
        def lay(p, out, turn, lift, H, cell, lit, flip, ph, stiff):
            tang = nz(UP - out * out[1] + np.cross(out, UP) * turn + V(.01, 0, .02)); d = nz(tang + out * lift); card(m, p - d * H * .5, d, np.cross(d, out), H, H, cell, lambda p, up, s, f: nz(nz((p - c) / ext) + UP * .22), lit, ph, stiff=stiff, flip=flip)
        k = (18 if r > 1.1 else 16 if big else 9) if near else (5 if big else 2); H0 = (.98 if big else .70) * (1 if near else 1.38)
        for s in range(k):
            y = 1.0 - 1.22 * (s / (k - 1)) ** .95; a = a0 + s * 2.39996 + g.uniform(-.15, .15); w = math.sqrt(max(0, 1 - y * y)); o = V(math.cos(a) * w, y, math.sin(a) * w); p = c + o * ext * (g.uniform(.90, .97) if near else .90); dd = deep(p, i); flip, ph, tint, turn, lift, sz = g.random() < .5, g.random(), g.uniform(.90, 1.08), g.uniform(-.7, .7), g.uniform(-.05, .12), g.uniform(.92, 1.1)
            if dd < .86: continue
            lay(p, nz(o / ext), turn, lift, H0 * sz, 'shrub_mat', lambda p, v, u: np.clip(1.14 * (.46 + .56 * np.clip(p[1] / h * 1.15, 0, 1) ** .9) * min(1, .5 + .5 * (dd - .86) / .3) * tint, .15, 1), flip, ph, (.10, .22))
        for s in range((7 if big else 3) if near else (1 if big else 0)):                # shoots the shears have missed
            a = a0 + s * 2.39996 + 1.; y = g.uniform(.05, .97); w = math.sqrt(1 - y * y); o = V(math.cos(a) * w, y, math.sin(a) * w); H = g.uniform(.46, .60) * (1 if big else .8) * (1 if near else 1.5); p = c + o * ext * 1.0; turn, lift, ph, flip = g.uniform(-.6, .6), g.uniform(.5, 1.1), g.random(), g.random() < .5
            if deep(p, i) < 1: continue
            lay(p + nz(o / ext) * H * .10, nz(o / ext), turn, lift, H, 'shrub_tip', lambda p, v, u: .62 + .38 * v, flip, ph, (.10, .55))
    return m
def shrub_round(kind):
    m = fit(shrub(kind), 'shrub_round', fit(shrub(''), 'shrub_round') if kind else None); inside(m, *BOX['shrub_round']); return m

# ---------- what the trees share ----------
def along(P, t): P = np.asarray(P, float); x = t * (len(P) - 1); i = min(len(P) - 2, int(x)); return P[i] + (P[i + 1] - P[i]) * (x - i)
def limb_end(P): return nz(np.asarray(P[-1], float) - P[-2])
def lathe(m, near, P, R, strip, sides, keep, dark):
    """a trunk; the middle one keeps only the points of `keep`"""
    i = list(range(len(P))) if near else list(keep); tube(m, [P[k] for k in i], [R[k] for k in i], sides if near else 5, strip, [dark[k] for k in i])

# ---------- cherry ----------
def cherry(kind):
    """in full flower: a short dark trunk that forks low into a vase of limbs, bunches of flowers all along the outer branches, the wood and the sky to be seen between them"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(21); S = []
    TR = np.array([V(0, -.25, 0), V(.0, .08, 0), V(.07, .62, .03), V(.02, 1.18, .07), V(-.05, 1.62, .02)]); lathe(m, near, TR, [.30, .215, .165, .150, .135], 'cherry', 7, (0, 2, 4), [.66, .80, .92, .88, .74])
    for k, (j, a, out, up, w) in enumerate([(4, .2, 1.95, 2.30, .088), (3, 1.45, 2.05, 2.35, .084), (4, 2.7, 1.85, 2.30, .086), (3, 3.85, 2.05, 2.45, .084), (4, 5.05, 1.95, 2.20, .084), (4, 2.2, .35, 2.95, .084)]):
        o = V(math.cos(a), 0, math.sin(a)); q = V(-o[2], 0, o[0]) * r.uniform(-.22, .22); p = TR[j]; Q = np.array([p - UP * .10, p + o * out * .26 + UP * up * .36 + q, p + o * out * .60 + UP * up * .68 - q * .7, p + o * out * .98 + UP * up * .90]); tube(m, Q if near else Q[[0, 2, 3]], [w, w * .74, w * .50, .016] if near else [w, w * .55, .02], 4 if near else 3, 'cherry', [.74, .80, .72, .6] if near else [.74, .7, .6], k * .9); S.append((Q, 1.))
        for i, (h, d) in enumerate(((1, -1), (1, 1), (2, -1), (2, 1))):
            g = a + d * r.uniform(.65, 1.2) * (1 if k < 5 else 1.5) + (k == 5) * (h - 1) * 1.6; b = Q[h]; l = r.uniform(.95, 1.45) * (1. if h == 1 else .78); e = b + V(math.cos(g), 0, math.sin(g)) * l + UP * r.uniform(.45, .95) * l * .8; c = (b + e) / 2 + UP * r.uniform(.05, .16); P = np.array([b, c, e])
            if near: tube(m, P[[0, 2]], [w * .42, .012], 3, 'cherry', [.70, .6], i * .7)
            S.append((P, .8))
    cen, ext = V(0, 3.7, 0), V(2.75, 2.0, 2.55); L = [np.linalg.norm(np.diff(P, axis=0), axis=1).sum() * w for P, w in S]; n = 316 if near else 78; z = 0
    for (P, w), l in zip(S, L):
        k = round(n * l / sum(L)); ax = nz(P[-1] - P[0]); s0 = nz(np.cross(ax, V(.2, 1, .1))); s1 = np.cross(ax, s0)
        for s in range(k):                                # round the branch, each bunch turned to where it is seen from
            z += 1; g = np.random.default_rng((21, z)); t = (.50 if w == 1 else .34) + (.52 if w == 1 else .70) * (s + g.random()) / k; b = s * 2.39996 + g.uniform(-.4, .4); rad = s0 * math.cos(b) + s1 * math.sin(b); q = along(P, min(t, 1)); out = nz(rad + nz((q - cen) / ext) * .55 + g.normal(0, .22, 3)); base = q + rad * g.uniform(.04, .22); tang = ax - out * (ax @ out); tang = nz(nz(tang + 1e-3) + np.cross(out, ax) * g.uniform(-1.3, 1.3)); d = nz(tang + out * g.uniform(-.05, .55)); H = (.70 if near else 1.26) * g.uniform(.80, 1.14); flip, ph, tint, pick = g.random() < .5, g.random(), g.uniform(.94, 1.05), g.random()
            light = lambda p, v, u: np.clip((.80 + .22 * min(1.1, np.linalg.norm((p - cen) / ext)) ** 1.5) * (.90 + .10 * np.clip((p[1] - 2.2) / 2.4, 0, 1)) * (.88 + .12 * v) * 1.06 * tint, .2, 1)
            card(m, base - d * H * .42, d, np.cross(d, out), H, H, 'cherry_a' if pick < .5 else 'cherry_b', lambda p, up, s, q: nz(nz((p - cen) / ext) * .55 + rad * .25 + UP * .75), light, ph, stiff=(.15, .9), flip=flip)
    return m
def cherry_tree(kind): return fit(cherry(kind), 'cherry_tree', fit(cherry(''), 'cherry_tree') if kind else None)

# ---------- pine ----------
def pine_tree(kind):
    """the pine of a temple yard: a bent trunk in scales, limbs that go out level, each with its own flat cloud of needles, air between the clouds"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(33); TR = np.array([V(0, -.20, 0), V(.0, .05, 0), V(.13, .55, .02), V(.10, 1.05, .12), V(-.10, 1.60, .16), V(-.17, 2.15, .02), V(-.02, 2.75, -.10), V(.05, 3.52, -.04)]); R = [.215, .155, .128, .112, .096, .078, .056, .018]; lathe(m, near, TR, R, 'pine', 8, (0, 2, 4, 7), [.66, .82, .92, .9, .84, .76, .66, .6])
    # clouds: (from where on the trunk, towards, how far out, higher by, half width, thickness)
    PADS = [(3, .25, .82, .22, .60, .17), (3, 2.55, .92, .12, .56, .16), (4, 4.30, .86, .18, .60, .17), (4, 1.35, .88, .34, .54, .16), (5, 5.75, .70, .22, .52, .16), (5, 3.25, .74, .30, .54, .16), (6, 1.9, .46, .26, .46, .15), (6, 4.9, .44, .22, .44, .15), (7, 0., .02, .06, .46, .20)]; z = 0
    for k, (j, a, out, up, hw, th) in enumerate(PADS):
        o = V(math.cos(a), 0, math.sin(a)); p = TR[j]; c = p + o * out + UP * up; w = R[j] * .50
        if k < 8:
            b = p + o * out * .48 + UP * up * .15 + V(-o[2], 0, o[0]) * r.uniform(-.12, .12); tube(m, [p, b, c - UP * th * .6] if near else [p, c - UP * th * .6], [w, w * .72, w * .35] if near else [w, w * .4], 4 if near else 3, 'pine', [.66, .70, .5] if near else [.7, .5], k * .6)
            for i in range(2 if near else 0): g = a + (i - .5) * 1.7 + r.uniform(-.2, .2); tube(m, [b + (c - b) * (.25 + .2 * i), c + V(math.cos(g), 0, math.sin(g)) * hw * .66 - UP * th * .15], [w * .38, .008], 3, 'pine', [.6, .45], i * .5)
        n = round((335 if near else 335) * hw ** 2 / sum(q[4] ** 2 for q in PADS))
        for s in range(n):
            z += 1; g = np.random.default_rng((33, z)); q = math.sqrt((s + .5) / n); b = s * 2.39996 + g.uniform(-.3, .3); d0 = V(math.cos(b), 0, math.sin(b)); base = c + d0 * hw * q * .80 + UP * (th * (1 - q * q) * g.uniform(-.5, .9) - .03); d = nz(d0 * (.25 + .95 * q) + UP * g.uniform(.45, 1.15) * (1.15 - .62 * q) + g.normal(0, .16, 3)); H = .50 * g.uniform(.82, 1.14); keep, flip, ph, tint, tw, pick = g.random(), g.random() < .5, g.random(), g.uniform(.88, 1.10), g.normal(0, 1, 3), g.random(); top = pick > .86
            if not near and s % 4 != 1: continue
            f = 1. if near else 1.66; rel = lambda p: np.clip((p[1] - c[1] + th) / (2.4 * th), 0, 1)
            light = lambda p, v, u: np.clip((.40 + .60 * rel(p)) * (.72 + .30 * min(1, np.linalg.norm((p - c)[[0, 2]]) / hw)) * (.84 + .18 * p[1] / 3.6) * 1.16 * tint, .14, 1); nor = lambda p, up, s, q: nz(nz((p - c) / V(hw, th * 2.2, hw)) * .7 + UP * .55)
            if top: e = V(1, 0, 0) * math.cos(b) + V(0, 0, 1) * math.sin(b); card(m, base + UP * th * .55 - e * H * f * .36, nz(e + UP * g.uniform(-.25, .25)), np.cross(UP, e) + UP * g.uniform(-.3, .3), H * f * .72, H * f * .72, 'pine_top', nor, light, ph, stiff=(.3, .5))
            else: card(m, base - d * H * f * .42, d, tw, H * f, H * f, 'pine_a' if pick < .45 else 'pine_b', nor, light, ph, stiff=(.12, .6), flip=flip)
    return m
def pine(kind): return fit(pine_tree(kind), 'pine', fit(pine_tree(''), 'pine') if kind else None)

# ---------- cypress ----------
def court(kind):
    """a slender spire: a shredded trunk bare to above a man's head, and round it flat fans of green that all stand up, in flames of unequal length, dark in between"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(41); top, low = 10.1, 2.15; TR = np.array([V(0, -.25, 0), V(0, .10, 0), V(.03, 1.1, .02), V(-.03, 2.6, .03), V(.03, 5.2, -.03), V(0, top - .5, 0)]); lathe(m, near, TR, [.34, .235, .185, .155, .10, .015], 'cypress', 8, (0, 2, 5), [.62, .78, .90, .62, .40, .4])
    prof = lambda t: 1.80 * (1 - t) ** .78 * min(1, .42 + 3.6 * t); mid = lambda y: V(np.interp(y, TR[:, 1], TR[:, 0]), y, np.interp(y, TR[:, 1], TR[:, 2])); z = 0
    flames = 46; n = 8
    for i in range(flames):                              # one bough each: it leaves the trunk, turns up, and carries its fans along
        t = ((i + .5) / flames) ** 1.12; a = i * 2.39996 + r.uniform(-.25, .25); o = V(math.cos(a), 0, math.sin(a)); s = V(-o[2], 0, o[0]); R0 = prof(t) * r.uniform(.84, 1.10); y = low + (top - low) * t; L = (1.55 - .75 * t) * r.uniform(.85, 1.15); foot = mid(y) + o * .05
        if near and i < 24 and i % 2 == 0: tube(m, [foot - UP * .15, mid(y) + o * R0 * .62 + UP * .10], [.030, .012], 3, 'cypress', [.5, .35], i * .3)
        k = (9 if i < 30 else 6) if near else (2 if i < 30 else 1)
        for j in range(k):
            z += 1; g = np.random.default_rng((41, z)); u = (j + .5) / k; deep = near and j < 1 + (i < 20); q = (.30 if deep else .64 + .27 * g.random()) if near else .74; b = a + (0 if deep else g.uniform(-.55, .55)); oo = V(math.cos(b), 0, math.sin(b)); rise = L * (u - .42) * .95 if near else L * (u - .5) * .7; base = mid(y) + oo * R0 * q * (1 - .22 * max(0, u - .4)) + UP * rise; d = nz(UP * 1.0 + oo * g.uniform(.06, .62) * (1 - .45 * t) + g.normal(0, .09, 3)); H = (1.10 - .34 * t) * g.uniform(.82, 1.14) * (1 if near else 1.75); turn = g.normal(0, .62); sd = np.cross(d, oo); sd = nz(sd * math.cos(turn) + np.cross(d, sd) * math.sin(turn)); flip, ph, tint, pick = g.random() < .5, g.random(), g.uniform(.90, 1.10), g.random()
            over = np.linalg.norm((base - mid(base[1])) * V(1, 0, 1)) + H * (.40 * abs(sd @ oo) + .30 * max(0, d @ oo)) - 1.06 * prof(np.clip((base[1] - low) / (top - low), .04, .93)); base = base - oo * max(0, over)      # no fan sticks out alone
            ax = lambda p: p * V(1, 0, 1); e = lambda p: np.linalg.norm(ax(p - mid(p[1]))) / max(.35, prof(np.clip((p[1] - low) / (top - low), 0, .93)))
            light = lambda p, v, x: np.clip((.30 + .68 * min(1.1, e(p)) ** 1.3) * (.66 + .36 * v) * (.84 + .18 * np.clip((p[1] - low) / (top - low), 0, 1)) * 1.20 * tint, .12, 1)
            card(m, base - d * H * .5, d, sd, H * .84, H, 'court_a' if pick < .5 else 'court_b', lambda p, up, s, f: nz(nz(ax(p - mid(p[1])) + oo * .15) * .9 + UP * .42), light, ph, stiff=(.08, .42), flip=flip)
    for j in range(3 if near else 1): a = j * 2.1; card(m, V(0, top - .75, 0), UP, V(math.cos(a), 0, math.sin(a)), .62, 1.15, 'court_a', lambda p, up, s, f: nz(UP + p * V(1, 0, 1)), lambda p, v, x: .98, .5, stiff=(.2, .5))
    return m
def court_tree(kind): return fit(court(kind), 'court_tree', fit(court(''), 'court_tree') if kind else None)

# ---------- round tree ----------
def round_(kind):
    """low and wide, shade over a bench: a short fluted trunk that divides at the height of a man's chest, a full round head of thick shining leaves in billows, a few air roots hanging from the limbs"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(52); TR = np.array([V(0, -.22, 0), V(0, .06, 0), V(.03, .45, .03), V(-.02, 1.02, 0)]); lathe(m, near, TR, [.33, .215, .165, .185], 'smooth', 8, (0, 2, 3), [.62, .80, .88, .66]); S = []
    BIL = [(.0, .05, 3.28, .86), (.30, .92, 2.86, .78), (1.52, .96, 2.96, .80), (2.72, .94, 2.80, .78), (3.95, .96, 2.98, .80), (5.15, .92, 2.84, .78), (.92, 1.14, 2.06, .68), (2.15, 1.10, 2.02, .66), (3.35, 1.16, 2.08, .68), (4.55, 1.12, 2.00, .66), (5.78, 1.14, 2.08, .68)]          # towards, how far out, how high, size
    B = [(V(math.cos(a) * q, y, math.sin(a) * q) + r.normal(0, .05, 3), k) for a, q, y, k in BIL]; z = 0
    for i, (c, k) in enumerate(B):                        # limbs to the upper billows, thinner ones on to the lower
        o = nz(c * V(1, 0, 1) + V(.01, 0, 0)); p = V(-.02, .92, 0)
        if 0 < i < 6: q = p + (c - p) * .46 + o * .12 - UP * .05; tube(m, [p - UP * .12 + o * .05, q, c] if near else [p - UP * .12, c], [.105, .070, .022] if near else [.10, .03], 4 if near else 3, 'smooth', [.66, .62, .45] if near else [.66, .5], i * .5); S.append(q)
        elif i > 5 and near: q = S[i - 6]; tube(m, [q, c], [.05, .014], 3, 'smooth', [.60, .45], i * .5)
    for i in range(5 if near else 0): q = S[i] * V(.90, .97, .90); l = r.uniform(.45, 1.05); tube(m, [q, q + V(.05, -l * .55, .03), q + V(.02, -l, .0)], [.015, .011, .004], 3, 'smooth', [.5, .66, .74], i * .9)     # air roots, still short of the ground
    C, K = np.array([b[0] for b in B]), np.array([b[1] for b in B]); deep = lambda p, i: np.delete(np.linalg.norm((p - C) / K[:, None] / V(1, .86, 1), axis=1), i).min(); cen, ext = V(0, 2.35, 0), V(1.85, 1.75, 1.85)
    for i, (c, k) in enumerate(B):
        n = round((430 if near else 100) * k ** 2 / (K ** 2).sum())
        for s in range(n):
            z += 1; g = np.random.default_rng((52, z)); y = 1 - 1.66 * (s + .5) / n; a = s * 2.39996 + i; w = math.sqrt(max(0, 1 - y * y)); o = nz(V(math.cos(a) * w, y, math.sin(a) * w) + g.normal(0, .10, 3)); p = c + o * k * V(1, .86, 1) * g.uniform(.74, .98); dd = deep(p, i); flip, ph, tint, pick, turn, lift = g.random() < .5, g.random(), g.uniform(.88, 1.10), g.random(), g.uniform(-1.1, 1.1), g.uniform(-.05, .75)
            if dd < .86: continue
            up = UP if y > -.25 else nz(UP * .2 + o * V(1, 0, 1)); tang = nz(up - o * (up @ o) + np.cross(o, UP) * turn + V(.01, 0, .02)); d = nz(tang + o * lift); H = (.66 if near else 1.12) * g.uniform(.82, 1.14)
            light = lambda p, v, x: np.clip((.40 + .58 * min(1.08, np.linalg.norm((p - cen) / ext)) ** 1.6) * min(1, .55 + .45 * (dd - .86) / .35) * (.74 + .28 * v) * (.72 + .30 * np.clip((p[1] - 1.1) / 1.8, 0, 1)) * 1.26 * tint, .12, 1)
            card(m, p - d * H * .46, d, np.cross(d, o), H, H, 'round_a' if pick < .5 else 'round_b', lambda p, up, s, f: nz(nz((p - cen) / ext) * .6 + nz(p - c) * .5 + UP * .30), light, ph, stiff=(.15, .75), flip=flip)
    return m
def tree_round(kind): return fit(round_(kind), 'tree_round', fit(round_(''), 'tree_round') if kind else None)
LIFT = 1.35                                            # so much higher is the crown of the one beside a pavement: nothing of it hangs below 2.3 m
def round_tall(kind):
    """the same tree with its lower limbs taken off in time: one clear stem that divides above a man's head"""
    a, m = round_(kind), Mesh(); lathe(m, kind == '', np.array([V(0, -.22, 0), V(0, .06, 0), V(.045, .58, .03), V(.055, 1.20, -.02), V(.01, 1.82, -.03), V(-.02, 1.02 + LIFT, 0)]), [.30, .205, .160, .142, .140, .172], 'smooth', 8, (0, 2, 4, 5), [.62, .80, .90, .92, .84, .66]); at = len(a.P[0])
    for P, N, U, W, C, I in list(zip(a.P, a.N, a.U, a.W, a.C, a.I))[1:]: m.add(P + UP * LIFT, N, U, W, C, I - at); at += len(P)
    return m
def tree_round_tall(kind): return fit(round_tall(kind), 'tree_round', fit(round_(''), 'tree_round'))

# ---------- shell ginger ----------
def shell_ginger(kind):
    """canes that lean out from one root, long leaves in two rows along each, every leaf a picture of its own; from the ends of some hang the white and yellow flowers"""
    m, near = Mesh(), kind == ''; n = 8; z = 0
    for i in range(n):
        g = np.random.default_rng((61, i)); a = i * 2.39996 + g.uniform(-.25, .25); q = math.sqrt((i + .4) / n); o = V(math.cos(a), 0, math.sin(a)); s = V(-o[2], 0, o[0]); L = (1.58 - .26 * q) * g.uniform(.95, 1.05); foot = o * .20 * q; lean = .06 + .50 * q; dr = nz(UP + o * lean); at = lambda t: foot + dr * L * t - UP * .07 * (t == 0); flower = i in (1, 3, 4, 6, 7)
        if not near and i in (2, 5): continue
        tube(m, [at(t) for t in (0, .97)], [.019, .008] if near else [.024, .012], 3, 'ginger_a', [.5, .95], v0=.02, v1=.16)
        k = 5 if near else 2
        for j in range(k):
            t = .20 + .78 * (j + (.9 if near else .8)) / k; sg = 1 if (j + i) % 2 else -1; z += 1; r = np.random.default_rng((61, 9, z)); last = j == k - 1; l = .84 * (1 - .7 * (t - .66) ** 2) * r.uniform(.92, 1.06) * (1 if near else 1.14); d = o * (.55 if last else .18) + s * sg * (.25 if last else 1.) + V(.001, 0, 0); b = math.atan2(d[2], d[0]); e = (1.25 if last else .98) - .30 * (1 - t) + r.uniform(-.10, .10); seg = 3 if near else 2; M, sd, up = bow(at(t), b, e, l, seg, (1.05 if last else 1.35) * r.uniform(.85, 1.15), sg * r.uniform(-.15, .55), 1.4); ph, tone = r.random(), r.uniform(.90, 1.08)
            light = lambda p, v, x: np.clip((.52 + .44 * np.clip(p[1] / 1.5, 0, 1)) * (.78 + .24 * v) * 1.06 * tone, .15, 1)
            sheet(m, M, sd, up, [l * (.225 if near else .27)] * (seg + 1), 'ginger_a' if r.random() < .5 else 'ginger_b', lambda p, up, s, f: nz(up * .9 + UP * .45 + s * .12), light, ph, lambda v, x: .06 + .5 * v + .1 * x, us=(0, 1), flip=r.random() < .5)
        if flower and (near or i in (3, 7)):
            p = at(.97); d = nz(o * .66 - UP * .85); card(m, p - d * .02, d, s, .25, .48, 'raceme', lambda p, up, s, f: nz(o * .6 + UP * .7), lambda p, v, x: 1., .5, 1, 0., -.62, stiff=(.05, .25), wide=near)
    P = np.concatenate(m.P); m.k = V(1, 1, 1)
    return m

# ---------- hibiscus ----------
def flower(m, near, p, d, R, ph):
    """an open flower that looks towards d: five petals, each its own piece, bent back at the edge, and the long column out of the middle"""
    s0 = nz(np.cross(d, V(.13, 1, .07))); s1 = np.cross(s0, d); nor = lambda q, up, s, f: nz(d * .7 + nz(q - p) * .35 + UP * .35)
    if not near: M = [p + s1 * R * 1.05, p - s1 * R * 1.05]; sheet(m, np.array(M), [s0, s0], [d, d], [R * 2.1] * 2, 'hib_flower', nor, lambda p, v, x: 1., ph, lambda v, x: .2, us=(0, 1)); return
    for i in range(5):
        a = i * 2 * math.pi / 5 + ph * 2.6; o = s0 * math.cos(a) + s1 * math.sin(a); sd = np.cross(d, o); M = np.array([p - d * R * .28 + o * R * .03, p + d * R * .10 + o * R * .62, p - d * R * .02 + o * R * 1.06]) + d * .004 * (i % 3); tw = .16
        sheet(m, M, [nz(sd + d * tw)] * 3, [nz(d - o * .5), d, nz(d + o * .4)], [R * 1.16] * 3, 'petal', nor, lambda q, v, x: .80 + .22 * v, ph, lambda v, x: .10 + .25 * v, us=(0, 1), vs=(0, .60, 1))
    c = nz(d * .9 - UP * .22 + s0 * .12)
    for s in (s0, s1): card(m, p - d * R * .2, c, s, R * .44, R * 1.72, 'stamen', nor, lambda q, v, x: 1., ph, stiff=(.1, .2))
def hibiscus(kind):
    """a shrub of many stems, shining toothed leaves, red flowers as wide as a hand that look out of it on all sides, and some buds"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(71); cen, ext = V(0, 1.12, 0), V(.86, .86, .86); z = 0
    for i in range(6 if near else 3):
        a = i * 2.39996 * (1 if near else 1.6) + .4; o = V(math.cos(a), 0, math.sin(a)); h = r.uniform(1.15, 1.6); q = r.uniform(.30, .52); w = .024 if near else .036; P = [o * .06 - UP * .12, o * q * .42 + UP * h * .5, o * q + UP * h]; tube(m, P if near else [P[0], P[2]], [w, w * .72, .008] if near else [w, .012], 3, 'smooth', [.66, .72, .5] if near else [.66, .5], i * .7)
    LOBES = [(V(0, 1.36, 0), .54)] + [(V(math.cos(a) * .42, y, math.sin(a) * .42), k) for a, y, k in ((.4, .84, .48), (1.65, 1.08, .47), (2.9, .76, .48), (4.15, 1.04, .47), (5.4, .80, .48))]; n = 148 if near else 33; K = np.array([k for _, k in LOBES]); C = np.array([c for c, _ in LOBES]); deep = lambda p, i: np.delete(np.linalg.norm(p - C, axis=1) / K, i).min()
    for i, (c, k) in enumerate(LOBES):
        nn = round(n * k ** 2 / (K ** 2).sum())
        for s in range(nn):
            z += 1; g = np.random.default_rng((71, z)); y = 1 - 1.70 * (s + .5) / nn; a = s * 2.39996 + i * 1.3; w = math.sqrt(max(0, 1 - y * y)); o = nz(V(math.cos(a) * w, y, math.sin(a) * w) + g.normal(0, .14, 3)); p = c + o * k * g.uniform(.62, .95); dd = deep(p, i); flip, ph, tint, turn, lift = g.random() < .5, g.random(), g.uniform(.88, 1.10), g.uniform(-1., 1.), g.uniform(.10, 1.0)
            if dd < .66: continue
            tang = nz(UP - o * o[1] + np.cross(o, UP) * turn + V(.01, 0, .02)); d = nz(tang + o * lift); H = (.54 if near else .92) * g.uniform(.82, 1.14); light = lambda p, v, x: np.clip((.42 + .56 * min(1.08, np.linalg.norm((p - cen) / ext)) ** 1.5) * min(1, .6 + .4 * (dd - .66) / .4) * (.76 + .26 * v) * (.68 + .34 * np.clip(p[1] / 1.4, 0, 1)) * 1.26 * tint, .12, 1)
            card(m, p - d * H * .46, d, np.cross(d, o), H, H, 'hib', lambda p, up, s, f: nz(nz((p - cen) / ext) * .6 + nz(p - c) * .45 + UP * .32), light, ph, stiff=(.15, .8), flip=flip)
    for i, (a, y) in enumerate(((1.15, .92), (1.95, 1.46), (.15, 1.16), (3.2, 1.22), (4.3, .90), (5.3, 1.42))):
        if not near and i in (0, 3): continue
        o = V(math.cos(a), 0, math.sin(a)); f = nz(o + UP * (.22 + .25 * (y > 1.4))); t = np.linspace(1.3, .1, 60); p = next((V(0, y, 0) + o * x for x in t if (np.linalg.norm(V(0, y, 0) + o * x - C, axis=1) / K).min() < .97), V(0, y, 0) + o * .6); flower(m, near, p + f * .12, f, .105, i * .9 % 1)
        if near: q = p + np.cross(o, UP) * .17 + UP * .05 - o * .04; e = nz(o * .8 + UP * .75); [card(m, q - e * .03, e, s, .050, .20, 'calyx', lambda p, up, s, f: nz(o + UP * .5), lambda p, v, x: 1., .5, stiff=(.1, .3)) for s in (np.cross(o, UP), np.cross(np.cross(o, UP), e))] if i in (0, 2, 4) else None
    return m

# name: Chinese name, how to make it, is it a tree, does it stand in for a low-poly one (and where that is)
KINDS = {'shrub_round': ('矮樹叢（寫實）', shrub_round, False), 'cherry_tree': ('櫻花（寫實）', cherry_tree, True), 'pine': ('松樹（寫實）', pine, True), 'court_tree': ('庭院樹（柏，寫實）', court_tree, True), 'tree_round': ('圓樹（寫實）', tree_round, True), 'tree_round_tall': ('圓樹，修過下枝（寫實）', tree_round_tall, True), 'shell_ginger': ('月桃（寫實）', shell_ginger, False), 'hibiscus': ('朱槿（寫實）', hibiscus, False)}
ORDER = ['shrub_round', 'cherry_tree', 'pine', 'court_tree', 'tree_round', 'shell_ginger', 'hibiscus']

# ---------- far ----------
CAP = {'pine': 1.75, 'court_tree': 4.4}                 # a spire wears its picture from above where it is widest; higher up it would be a brim
def far_cell(i, j): return (i * 4 + j) % (FAR_S // FAR), (i * 4 + j) // (FAR_S // FAR)
def far(name):
    """the wood's own far plant, with the garden's places in the picture"""
    if name == 'tree_round_tall':                     # the picture of the other one: its lower line of points goes down to where the stem is still one, and only what is below it gets longer
        m = far('tree_round'); k = fit(round_(''), 'tree_round').k[1]; bare = .42
        for p, u in list(zip(m.P, m.U))[:3]:
            y = np.unique(p[:, 1].round(3)); line = np.isclose(p[:, 1], y[1], atol=.01); foot, top = u[p[:, 1] < .01, 1].mean(), u[p[:, 1] > y[-1] - .01, 1].mean()
            p[line, 1] = bare; u[line, 1] = foot + (top - foot) * bare / y[-1]; p[p[:, 1] > .1, 1] += LIFT * k
        m.P[3][:, 1] += LIFT * k                       # and the one from above
        return m
    F.KINDS[name] = KINDS[name][:3]; old = F.far_cell, F.FAR_S; F.far_cell, F.FAR_S = far_cell, FAR_S
    try:
        m = F.far(ORDER.index(name), name, KINDS[name][2])
        if name in CAP: m.P[-1][:, 1] += CAP[name] - m.P[-1][:, 1].mean()
        for u in m.U: u[:, 1] *= 2                     # the lower half of the square is not kept
        return m
    finally: F.far_cell, F.FAR_S = old; del F.KINDS[name]
def index():
    f = os.path.join(OUT, '../../index.json'); J = json.load(open(f, encoding='utf8')); it = J['categories']['nature']['items']
    for name, (zh, make, tree) in KINDS.items():
        a, b, c = make(''), make('_mid'), far(name); P = np.concatenate(a.P); tags = it.get(name, {}).get('tags') or ['garden', 'plant', 'tree' if tree else 'shrub']; it[name] = dict(zh=zh, file=f'nature/garden/{name}.glb', mid=f'nature/garden/{name}_mid.glb', far=f'nature/garden/{name}_far.glb', tris=a.tris(), tris_mid=b.tris(), tris_far=c.tris(), size=[round(float(v), 2) for v in np.ptp(np.maximum(P, [-99, 0, -99]), 0)], parts=[], tags=tags)
    open(f, 'w', encoding='utf8').write(json.dumps(J, ensure_ascii=False, indent=1) + '\n')
if __name__ == '__main__':
    only = [a for a in sys.argv[1:] if a in KINDS] or list(KINDS); J = {}
    for name in only:
        if 'far' in sys.argv: f = far(name); save(f, name + '_far', True); print(name + '_far', f.tris()); continue
        a, b = KINDS[name][1](''), KINDS[name][1]('_mid'); save(a, name); save(b, name + '_mid'); P = np.concatenate(a.P); k = getattr(a, 'k', V(1, 1, 1)); print(f'{name:12} near {a.tris():5} mid {b.tris():4}  stretched {k.round(2)}  box {P.min(0).round(2)} {P.max(0).round(2)}')
    if 'far' in sys.argv: index()
    else:
        for name, (zh, make, tree) in ((n, KINDS[n]) for n in ORDER): R, H, x, z = F.box(make('')); J[name] = dict(R=R, H=H, x=x, z=z, tree=tree, cells=[far_cell(ORDER.index(name), j) for j in range(4)])
        json.dump(J, open('/tmp/garden_far.json', 'w'))
