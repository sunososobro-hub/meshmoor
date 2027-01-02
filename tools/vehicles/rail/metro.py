#!/usr/bin/env python3
"""A metro train to sit in and look out of (#521): head car, middle car, gangway. Near, _mid and _far; the inside is a file of its own (`_cabin`, near and _mid), so a far train never loads it.
  python3 tools/vehicles/rail/metro.py [name ...]      needs numpy, pillow, scipy and bpy (only for the triangulation and the shade); writes, bakes and lists them in index.json
Our own design: no operator's livery, mark, number or line colour, and no real train's face.
Metres, y = 0 is the top of the rails, +z the way the car goes, +x its left. x = z = 0 is the middle of the car.
Every surface is a function (a, v) -> point. A window is an outline drawn on it: the same outline cuts the outer skin, the inner wall and the glass, flat side or curved nose alike."""
import io, json, math, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../../..')); sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'tools/nature/sea'), os.path.join(ROOT, 'tools/props/fittings')]
from kit import File, curve, shade, unit                 # noqa: E402
from station import Parts, hx                            # noqa: E402
from base import pixels                                  # noqa: E402
import bake                                              # noqa: E402
import bpy                                               # noqa: E402,F401  (brings mathutils along)

OUT = os.path.join(ROOT, 'styles/modern/realistic'); SHELF = 'vehicles/rail'; NEAR, MID, FAR = 0, 1, 2
# ---------------------------------------------------------------- the numbers
L, W, SKIRT, FLOOR, SPRING, CROWN = 11.75, 1.59, .82, 1.10, 3.28, 3.75      # half length, half width, lower edge of the body, floor, where the roof begins to bend, top of the skin
IN, CEIL = 1.46, 3.32                                                        # half width inside, ceiling
BOGIE, WHEEL, AXLE, GAP = 7.25, .43, 1.10, .60                               # bogie from the middle, radius of a wheel, axle from the middle of the bogie, between two cars
DOORS, DOOR, D0, D1 = (-7.4, 0., 7.4), .75, .96, 3.12                        # middle of each doorway, half its width, its lower and upper edge
W0, W1 = 1.84, 3.06                                                          # lower and upper edge of a window
NOSE, CAB = 8.75, 8.66                                                       # where the nose begins, the wall behind the driver
GANG, G1 = .72, 3.10                                                         # the way through: half width, top
OPEN = .05, .73                                                              # an opening leaf first moves out, then along
STRIPES = ((1.055, 1.095, 'orange'), (1.15, 1.42, 'green'))
COL = {k: hx(v) for k, v in dict(cream='e9e5d8', green='1f5a49', orange='dc8a2c', door='d3d0c4', rubber='17191a', black='14181b', roof='8f959a', roof_d='6d7377', under='2c2f31', frame='34383b', iron='3a3c3d', steel='a9aeb0', tread='8d8f90', rust='4a3d34',
       wall='e6e2d6', ceil='eceae3', trim='c9c6ba', dark='4b5054', bench='b9b8b0', strap='d9d4bf', ring='f0eee6', seat='2f6f5d', pan='235546', desk='3b4145', lens='f3ead0').items()}
LOOK = {'TrainPaint': dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.36)), 'TrainDark': dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.72)),
        'CabinPanel': dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.48)),
        'GlassOut': dict(pbrMetallicRoughness=dict(baseColorFactor=[.05, .075, .085, .52], metallicFactor=0, roughnessFactor=.05), alphaMode='BLEND'),
        'GlassIn': dict(pbrMetallicRoughness=dict(baseColorFactor=[.72, .82, .82, .05], metallicFactor=0, roughnessFactor=.05), alphaMode='BLEND'),
        'GlassDark': dict(pbrMetallicRoughness=dict(baseColorFactor=[.022, .032, .038, 1], metallicFactor=0, roughnessFactor=.08)),
        'HeadLamp': dict(pbrMetallicRoughness=dict(baseColorFactor=[.90, .84, .66, 1], metallicFactor=0, roughnessFactor=.2), emissiveFactor=[.55, .48, .32]),
        'TailLamp': dict(pbrMetallicRoughness=dict(baseColorFactor=[.34, .02, .02, 1], metallicFactor=0, roughnessFactor=.2)),
        'LampStrip': dict(pbrMetallicRoughness=dict(baseColorFactor=[1, 1, .97, 1], metallicFactor=0, roughnessFactor=.5), emissiveFactor=[1, .98, .92]),
        'SeatFabric': dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1)), 'FloorVinyl': dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.55))}
GLASS = {'GlassOut', 'GlassIn', 'GlassDark'}


# ---------------------------------------------------------------- outlines and surfaces
def rrect(a0, a1, v0, v1, r=.10, n=5):
    """a rectangle with round corners, as an outline"""
    r = min(r, (a1 - a0) / 2, (v1 - v0) / 2); out = []
    for cx, cy, t in ((a1 - r, v0 + r, -.5), (a1 - r, v1 - r, 0), (a0 + r, v1 - r, .5), (a0 + r, v0 + r, 1)):
        if n == 0: out.append((a1 if t in (-.5, 0) else a0, v0 if t in (-.5, 1) else v1))
        else: out += [(cx + r * math.cos(w), cy + r * math.sin(w)) for w in ((t + .5 * k / n) * math.pi for k in range(n + 1))]
    return np.array(out)
def grow(poly, d):
    """the same outline, d further out (the corners must run anticlockwise)"""
    e = np.roll(poly, -1, 0) - poly; n = np.stack([e[:, 1], -e[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; m = n + np.roll(n, 1, 0); m /= (m * n).sum(1, keepdims=True); return poly + m * d
def dense(poly, step):
    """more points along the outline: on a curved sheet a long straight edge would cut the corner. Not where the nose meets the side: both must have the same corners there"""
    return np.concatenate([a + (b - a) * np.arange(k := 1 if abs(a[0]) > HALF - 1e-6 and a[0] == b[0] else max(1, math.ceil(np.linalg.norm(b - a) / step)))[:, None] / k for a, b in zip(poly, np.roll(poly, -1, 0))])
def inside(p, poly):
    x, y = p[:, :1], p[:, 1:]; a, b = poly, np.roll(poly, -1, 0); c = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide='ignore', invalid='ignore'): return ((c & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0])).sum(1) % 2) == 1
def skin(us, vs, shapes, base):
    """cut the sheet us x vs along the outlines. shapes: [(outline, tag)], the later one wins. Returns {tag: (points on the sheet, triangles)}; the tag None is a hole"""
    from mathutils import Vector; from mathutils.geometry import delaunay_2d_cdt
    V, U = np.meshgrid(vs, us, indexing='ij'); pts = [*map(tuple, np.stack([U, V], -1).reshape(-1, 2))]; edges = []
    for poly, _ in shapes:
        k = len(pts); n = len(poly); pts += [*map(tuple, poly)]; edges += [(k + i, k + (i + 1) % n) for i in range(n)]
    P, _, F, *_ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5); P = np.array([tuple(p) for p in P]); F = np.array([list(f) for f in F])
    for k, ends in enumerate((us, vs)):                                          # the cutter works in single precision: put the rim back exactly where it was
        for t in ends: P[np.abs(P[:, k] - t) < 2e-5, k] = t
    a, b, c = (P[F[:, i]] for i in range(3)); area = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]; F = F[np.abs(area) > 2e-7]; F[area[np.abs(area) > 2e-7] < 0] = F[area[np.abs(area) > 2e-7] < 0][:, ::-1]
    m = P[F].mean(1); ok = (m[:, 0] > us[0]) & (m[:, 0] < us[-1]) & (m[:, 1] > vs[0]) & (m[:, 1] < vs[-1]); F, m = F[ok], m[ok]; tag = np.zeros(len(F), int)
    for i, (poly, _) in enumerate(shapes): tag[inside(m, poly)] = i + 1
    names = [base] + [t for _, t in shapes]; out = {}
    for t in dict.fromkeys(names):
        if t is None: continue
        G = F[np.isin(tag, [i for i, n in enumerate(names) if n == t])]
        if len(G): used, G = np.unique(G, return_inverse=True); out[t] = P[used], G.reshape(-1, 3)
    return out

class Car(Parts):
    """Parts, plus sheets cut by outlines"""
    def sheet(self, F, cut, look, out=1, lift=0, node='body', only=None, skip=()):
        """look: tag -> (colour, material). out=-1 turns the sheet round; lift: metres towards its front"""
        for tag, (q, G) in cut.items():
            if tag in skip or (only and tag not in only): continue
            e = 2e-3; lo, hi = F.box; A = lambda da, dv: F(np.clip(q[:, 0] + da, lo[0], hi[0]), np.clip(q[:, 1] + dv, lo[1], hi[1]))
            M = np.cross(A(e, 0) - A(-e, 0), A(0, e) - A(0, -e)); M[np.linalg.norm(M, axis=1) < 1e-8] = [0, F.side, 0]; N = unit(M) * F.side; P = F(q[:, 0], q[:, 1]) + N * out * lift; g = np.cross(P[G[:, 1]] - P[G[:, 0]], P[G[:, 2]] - P[G[:, 0]]); turn = (g * N[G].sum(1)).sum(1) * out < 0
            G = np.where(turn[:, None], G[:, ::-1], G); ok = np.linalg.norm(g, axis=1) > 1e-7; c, mat = look[tag]; self.add(P, G[ok], COL[c] if isinstance(c, str) else c, node=node, mat=mat, N=N * out)
    def reveal(self, F, poly, d0, d1, colour, mat, node='body', out=1):
        """the thickness of the wall round a hole, from d0 to d1 metres along the surface's own normal (+ is outward)"""
        e = 2e-3; q = poly; N = unit(np.cross(F(q[:, 0] + e, q[:, 1]) - F(q[:, 0] - e, q[:, 1]), F(q[:, 0], q[:, 1] + e) - F(q[:, 0], q[:, 1] - e))) * F.side; P = F(q[:, 0], q[:, 1]); a, b = P + N * d0, P + N * d1; n = len(q); i = np.arange(n); j = (i + 1) % n
        m = P.mean(0); G = np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1)]); Q = np.concatenate([a, b]); t = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); M = np.cross(t, N); M *= np.sign(((m - P) * M).sum(1, keepdims=True)) * out; M = np.concatenate([M, M])
        g = np.cross(Q[G[:, 1]] - Q[G[:, 0]], Q[G[:, 2]] - Q[G[:, 0]]); G = np.where(((g * M[G].sum(1)).sum(1) < 0)[:, None], G[:, ::-1], G); self.add(Q, G, COL[colour], node=node, mat=mat, N=M)
    def tube(self, pts, r, n, colour, mat='TrainDark', caps=True, node='body'):
        """a round bar through the points"""
        Q = np.asarray(pts, float); D = unit(np.gradient(Q, axis=0)) if len(Q) > 2 else np.repeat(unit(Q[1] - Q[0])[None], 2, 0); R = np.broadcast_to(r, len(Q)); t = unit(np.cross(D[0], [0, 0, 1] if abs(D[0][2]) < .9 else [1, 0, 0])); P, N = [], []; a = np.arange(n) * 2 * np.pi / n
        for q, d, s in zip(Q, D, R): t = unit(t - d * (t @ d)); b = np.cross(d, t); u = np.cos(a)[:, None] * t + np.sin(a)[:, None] * b; P.append(q + u * s); N.append(u)
        k = len(Q); i = np.arange(n); j = (i + 1) % n; F = np.concatenate([np.concatenate([np.stack([h * n + i, h * n + j, h * n + n + j], 1), np.stack([h * n + i, h * n + n + j, h * n + n + i], 1)]) for h in range(k - 1)]); self.add(np.concatenate(P), F, colour, node=node, mat=mat, N=np.concatenate(N))
        if caps:
            fan = np.array([[0, m, m + 1] for m in range(1, n - 1)]); self.add(P[-1], fan, colour, node=node, mat=mat, N=np.repeat(D[-1:], n, 0)); self.add(P[0], fan[:, ::-1], colour, node=node, mat=mat, N=np.repeat(-D[:1], n, 0))
    def pillow(self, lo, hi, r, n, colour, mat, node='body', lean=0, size=None):
        """a box with round edges, soft as a cushion; lean: turned about its lower edge, radians"""
        lo, hi = np.array(lo, float), np.array(hi, float); r = min(r, (hi - lo).min() / 2 - 1e-4); P, N, F, T = [], [], [], []
        w = np.r_[0, 1] if n == 0 else np.sin(np.linspace(0, 1, n + 1) * np.pi / 4) / np.cos(np.linspace(0, 1, n + 1) * np.pi / 4)
        for a in range(3):
            u, v = (a + 1) % 3, (a + 2) % 3; g = [np.r_[lo[k] + r - r * w[::-1], hi[k] - r + r * w] if n else np.array([lo[k], hi[k]]) for k in (u, v)]
            for s in (-1, 1):
                B, A = np.meshgrid(g[1], g[0], indexing='ij'); Q = np.zeros((*A.shape, 3)); Q[..., u], Q[..., v], Q[..., a] = A, B, (lo, hi)[s > 0][a]
                if n: C = np.clip(Q, lo + r, hi - r); M = unit(Q - C); Q = C + M * r
                else: M = np.zeros_like(Q); M[..., a] = s
                h, c = A.shape; i = np.arange(h * c).reshape(h, c); k0 = sum(map(len, P)); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); f = f if s > 0 else f[:, ::-1]
                Q = Q.reshape(-1, 3); P.append(Q); N.append(M.reshape(-1, 3)); F.append(f + k0); T.append(np.stack([Q[:, 2] if a != 2 else Q[:, 0], Q[:, 1] if a != 1 else Q[:, 0]], 1) * 2.2)
        P, N, F, T = map(np.concatenate, (P, N, F, T)); g = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1); F = F[g > 1e-9]
        if lean: c, s = math.cos(lean), math.sin(lean); O = np.array([(lo[0] + hi[0]) / 2, lo[1], 0]); R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]); P = (P - O) @ R.T + O; N = N @ R.T
        self.add(P, F, COL[colour], node=node, mat=mat, N=N, T=T if mat == 'SeatFabric' else None)
    def turned(self, since, sign):
        """mirror in z the pieces added since; for what is the same at both ends"""
        for g in self.list[since:]: g['P'] = g['P'] * [1, 1, sign]; g['N'] = g['N'] * [1, 1, sign]; g['F'] = g['F'] if sign > 0 else g['F'][:, ::-1]

class Surface:
    def __init__(self, f, box, side=1): self.f, self.box, self.side = f, box, side
    def __call__(self, a, v): return self.f(np.asarray(a, float), np.asarray(v, float))

# the cross-section: v is the height up to SPRING, from there the way along the bend of the roof
_t = np.linspace(0, np.pi / 2, 400); _x = W * np.cos(_t) ** (2 / 3.2); _y = SPRING + (CROWN - SPRING) * np.sin(_t); _s = np.r_[0, np.cumsum(np.hypot(np.diff(_x), np.diff(_y)))]; VTOP = SPRING + _s[-1]
def prof(v): v = np.asarray(v, float); x = np.where(v < SPRING, W - .035 * np.clip((.97 - v) / .15, 0, 1) ** 2, np.interp(v - SPRING, _s, _x)); return x, np.where(v < SPRING, v, np.interp(v - SPRING, _s, _y))
def body(side, z0, z1, round_ends=(1, 1)):
    """one side from the skirt to the middle of the roof"""
    def f(z, v):
        x, y = prof(v); d = np.minimum(z - z0 if round_ends[0] else 9, z1 - z if round_ends[1] else 9); k = .055 * (1 - np.sqrt(1 - np.clip(1 - d / .09, 0, 1) ** 2)); return np.stack([side * (x - k * np.minimum(1, x / .5)), y - k * np.clip((v - SPRING) / .3, 0, 1), np.broadcast_to(z, np.shape(x))], -1)
    return Surface(f, ((z0, SKIRT), (z1, VTOP)), -side)
# the nose: every height has its own plan, a soft arch from one side to the other
_front = curve([.40, .82, 1.25, 1.8, 3.2, 3.42, 3.60, 3.70, CROWN], [11.60, 11.70, 11.75, 11.67, 11.10, 10.90, 10.55, 10.15, 9.5])
_a = np.linspace(-np.pi / 2, np.pi / 2, 1601); _arch = lambda a: (np.sign(a) * np.abs(np.sin(a)) ** (2 / 2.7), np.where(np.cos(a) < 1e-9, 0, np.abs(np.cos(a))) ** (2 / 6)); _ax, _az = _arch(_a); _as = np.r_[0, np.cumsum(np.hypot(np.diff(_ax * W), np.diff(_az * 2.9)))]; HALF = _as[-1] / 2
def nose(inset=0):
    """a runs from the right side (-HALF) over the middle (0) to the left (+HALF), in metres"""
    def f(a, v):
        x, y = prof(v); y = np.where(v < SKIRT, v, y); w = np.interp(a + HALF, _as, _a); ax, az = _arch(w); far = _front(np.clip(y, .40, CROWN)) - NOSE; return np.stack([ax * (x - inset), y - inset * np.clip((v - SPRING) / .5, 0, 1), NOSE + az * (far - inset)], -1)
    return Surface(f, ((-HALF, .40), (HALF, VTOP)), 1)
def plane(z, side): return Surface(lambda a, v: np.stack([a, v, np.full(np.shape(a), float(z))], -1), ((-9, -9), (9, 9)), side)
def at_z(z, y=1.3):
    """the place on the nose's side that lies at z"""
    a = np.linspace(.2, HALF, 800); return float(np.interp(-z, -nose()(a, np.full(800, y))[:, 2], a))


# ---------------------------------------------------------------- where the openings are
def windows(head):
    out = []
    for a, b in ((-7.4, 0), (0, 7.4)):
        m = (a + b) / 2; out += [(m - 2.66, m - .10), (m + .10, m + 2.66)]
    out.append((-10.98, -8.44)); return out if head else out + [(8.44, 10.98)]
def nose_shapes(level):
    n = {NEAR: 6, MID: 3, FAR: 0}[level]; a0, a1 = at_z(11.0, 1.9), at_z(9.02)
    side = lambda s: np.array([(s * p[0], p[1]) for p in rrect(a0 + .09, a1, 1.84, 3.10, .13, n)][::s])
    return rrect(-a0 + .045, a0 - .045, 1.80, 3.20, .16, n), [side(1), side(-1)], rrect(-a1 - .07, a1 + .07, 1.74, 3.27, .19, n)
ROOF = [np.array(t) for t in ((.06, .12, .18, .25, .33, .45, .57, .70, .85, 1), (.12, .25, .45, .7, 1), (.25, .6, 1))]      # steps along the bend of the roof, by level
def pick(level, *v): return v[level]
def grid(a, b, step): return np.linspace(a, b, max(2, int(round((b - a) / step)) + 1))

def paint(K, col=None):
    """weather: a little road dust low on the sides and rain marks under the roof's edge"""
    for g in K.list:
        if g['mat'] == 'TrainPaint' and g['node'] != 'x':
            y = g['P'][:, 1]; d = np.clip((1.55 - y) / .8, 0, 1) ** 1.5 * .22; c = np.broadcast_to(g['col'], (len(y), 3)); g['col'] = c * (1 - d[:, None]) + hx('6b5f50') * d[:, None]


# ---------------------------------------------------------------- outside
def shell(K, head):
    lv = K.level; n = pick(lv, 5, 3, 0); z1 = NOSE if head else L; step = pick(lv, .74, 2.4, 6)
    glass = [('GlassOut', 1, 0), ('GlassIn', -1, 0)] if lv == NEAR else [('GlassDark', 1, 0)]
    look = {'cream': ('cream', 'TrainPaint'), 'green': ('green', 'TrainPaint'), 'orange': ('orange', 'TrainPaint'), 'groove': ('dark', 'TrainPaint'), 'gasket': ('rubber', 'TrainPaint'), 'black': ('black', 'TrainPaint'), 'roof': ('roof', 'TrainPaint')}
    vs = np.r_[pick(lv, (SKIRT, .97, 1.30, 1.84, 2.15, 2.45, 2.75, 3.06), (SKIRT, 1.30, 1.84, 2.45), (SKIRT, 1.30, 2.0)), SPRING, SPRING + (VTOP - SPRING) * ROOF[lv]]
    stripes = lambda a, b: [(rrect(a, b, y0, y1, 0, 0), t) for y0, y1, t in STRIPES]
    for side in (-1, 1):
        ends = (1, 0 if head else 1) if lv < FAR else (0, 0); F = body(side, -L, z1, ends); lo, hi = (-L + .09 * ends[0], z1 - .09 * ends[1]); us = grid(lo, hi, step)
        S = stripes(lo, hi)
        if lv == NEAR: S += [(rrect(c + s * 1.02 - .005, c + s * 1.02 + .005, SKIRT, SPRING, 0, 0), 'groove') for c in DOORS for s in (-1, 1)] + [(rrect(lo, hi, SPRING - .009, SPRING, 0, 0), 'groove')]
        wins = [rrect(a, b, W0, W1, .13, n) for a, b in windows(head)]
        if lv < FAR: S += [(grow(w, .028), 'gasket') for w in wins]
        S += [(w, 'glass') for w in wins]
        for c in DOORS:
            d = rrect(c - DOOR, c + DOOR, D0, D1, .05, pick(lv, 2, 0, 0))
            if lv < FAR: S.append((grow(d, .022), 'gasket'))
            S.append((d, None))
        K.sheet(F, skin(np.unique(np.r_[us, [x for p, t in S if t == 'groove' for x in p[:, 0]]]), vs[vs >= SPRING], [], 'cream'), look)        # the roof by itself: its steps are long and narrow and must stay a plain grid
        t = np.array(pick(lv, (0, .012, .04, .09), (0, .03, .09), (0, .09))); ys = np.unique(np.r_[vs, [y for q in STRIPES for y in q[:2]], [SPRING - .009] if lv == NEAR else []])      # the rounded ends, a plain grid as well
        for c in ([-L + t] if ends[0] else []) + ([z1 - t[::-1]] if ends[1] else []): K.sheet(F, skin(c, ys, stripes(c[0], c[-1]) + ([(rrect(c[0], c[-1], SPRING - .009, SPRING, 0, 0), 'groove')] if lv == NEAR else []), 'cream'), look)
        cut = skin(us, vs[vs <= SPRING], S, 'cream'); K.sheet(F, cut, look, skip=('glass',))
        for mat, out, lift in glass: K.sheet(F, cut, {'glass': ((1, 1, 1), mat)}, out=out, lift=-.004 * out, only=('glass',))
        for c in DOORS:
            d = rrect(c - DOOR, c + DOOR, D0, D1, .05, pick(lv, 2, 0, 0))
            if lv < FAR: K.reveal(F, d, 0, -.062, 'dark', 'TrainPaint'); K.box(*sorted((side * IN, side * (W - .066))), D0 - .04, FLOOR - .03, c - DOOR - .03, c + DOOR + .03, COL['dark'], mat='TrainPaint', bevel=0, skip='yY')      # sill behind the leaves
        # the leaves: two to a doorway; all that move the same way on one side are one node
        for s in (-1, 1):
            node = f"doors_{'left' if side > 0 else 'right'}_{'f' if s > 0 else 'r'}"
            for c in DOORS:
                a, b = sorted((c + s * (.006 if lv == NEAR else 0), c + s * (DOOR - .004))); hole = rrect(c + s * .375 - .235, c + s * .375 + .235, 1.66, 2.96, .11, n); Xo, Xi = W - .018, W - .060
                for X, out in ((Xo, 1), (Xi, -1)):
                    if out < 0 and lv > NEAR: continue
                    G = Surface(lambda z, v, X=X: np.stack([np.full(np.shape(z), side * X), v, z], -1), ((a, D0), (b, D1)), -side); shp = []
                    if lv < FAR: shp.append((grow(hole, .022), 'gasket'))
                    if lv == NEAR and out > 0: shp += [(rrect(c + s * .03 - .012, c + s * .03 + .012, D0 + .01, D1 - .01, 0, 0), 'gasket'), (rrect(c + s * .16 - .03, c + s * .16 + .03, 1.28, 1.52, .03, 3), 'groove')]
                    shp.append((hole, 'glass')); cut = skin(np.array([a, b]), np.array([D0 + .01, D1 - .01]), shp, 'door'); lk = {'door': ('door' if out > 0 else 'wall', 'TrainPaint'), 'gasket': ('rubber', 'TrainPaint'), 'groove': ('steel', 'TrainPaint')}
                    K.sheet(G, cut, lk, out=out, node=node, skip=('glass',)); mats = [('GlassOut' if out > 0 else 'GlassIn')] if lv == NEAR else ['GlassDark']
                    for m in mats: K.sheet(G, cut, {'glass': ((1, 1, 1), m)}, out=out, lift=-.006, only=('glass',), node=node)
                if lv == NEAR:                                                   # edges of the leaf
                    for zz, q in ((c + s * .006, -s), (c + s * (DOOR - .004), s)):
                        x0, x1 = sorted((side * Xi, side * Xo)); e = [(x0, D0 + .01, zz), (x1, D0 + .01, zz), (x1, D1 - .01, zz), (x0, D1 - .01, zz)]; K.quad(*(e if q > 0 else e[::-1]), COL['rubber'], node=node, mat='TrainPaint')
    # end walls with the way through
    for e in ((-1,) if head else (-1, 1)):
        v = np.r_[SKIRT, .97, SPRING, SPRING + (VTOP - SPRING) * ROOF[lv]]; x, y = prof(v); k = .055 if lv < FAR else 0; x = x - k * np.minimum(1, x / .5); y = y - k * np.clip((v - SPRING) / .3, 0, 1); O = np.array([*zip(x, y), *zip(-x[-2::-1], y[-2::-1])])
        cut = skin(np.array([-1.7, 1.7]), np.array([.7, 3.9]), [(O, 'end'), (rrect(-GANG, GANG, FLOOR, G1, .12, pick(lv, 4, 2, 0)), None)], None); K.sheet(plane(e * L, e), cut, {'end': ('trim', 'TrainPaint')})
        if lv == NEAR:
            for s in (-1, 1): K.tube([(s * 1.30, 1.2, e * (L - .01)), (s * 1.30, 1.25, e * (L + .05)), (s * 1.30, 2.55, e * (L + .05)), (s * 1.30, 2.6, e * (L - .01))], .014, 6, COL['steel'], 'TrainPaint', caps=False)
        K.box(-.16, .16, .62, .86, *sorted((e * (L - .5), e * (L + .22))), COL['iron'], mat='TrainDark'); K.box(-.10, .10, .66, .84, *sorted((e * (L + .22), e * (L + GAP / 2))), COL['rust'], mat='TrainDark', bevel=.02)
    # roof
    r0, r1 = -L + .75, (8.55 if head else L - .75); K.box(-.98, .98, 3.62, 3.87, r0, r1, COL['roof'], mat='TrainPaint', bevel=.05, skip='y')
    if lv < FAR:
        for c in (-5.6, 5.0 if head else 5.6):
            K.box(-.86, .86, 3.87, 3.94, c - 1.7, c + 1.7, COL['roof'], mat='TrainPaint', bevel=.025, skip='y')
            for q in (-.95, .95):
                K.stud((0, 3.94, c + q), .46, .012, COL['dark'], pick(lv, 20, 8, 6), axis=1, mat='TrainPaint')
                if lv == NEAR:
                    for k in range(5): K.box(-.42 + .0 * k, .42, 3.951, 3.957, c + q - .32 + k * .16 - .008, c + q - .32 + k * .16 + .008, COL['roof_d'], 0, skip='y', mat='TrainPaint')
            if lv == NEAR:
                for s in (-1, 1):
                    for k in range(9): K.box(*sorted((s * .979, s * .986)), 3.69, 3.81, c - 1.5 + k * .36, c - 1.5 + k * .36 + .26, COL['roof_d'], 0, skip='X' if s < 0 else 'x', mat='TrainPaint')
    # under the floor
    zz = 8.9 if head else L - .1; K.box(-1.50, 1.50, .84, .90, -L + .1, zz, COL['under'], mat='TrainDark', bevel=0, skip='Y')
    for i, (a, b, lo, hw) in enumerate(((-5.0, -3.1, .36, 1.32), (-2.85, -.55, .30, 1.36), (-.3, 1.0, .42, 1.25), (1.3, 3.0, .32, 1.35), (3.2, 5.0, .40, 1.30)) if lv < FAR else ((-5.0, 5.0, .34, 1.33),)):
        K.box(-hw, hw, lo, .84, a, b, COL['under'] * (1.15 if i % 2 else .9), mat='TrainDark', bevel=.03, skip='Y')
        if lv == NEAR:
            for s in (-1, 1):
                k = int((b - a) / .62); w = (b - a - .1) / k
                for j in range(k): K.box(*sorted((s * hw, s * (hw + .012))), lo + .06, .78, a + .05 + j * w + .02, a + .05 + (j + 1) * w - .02, COL['under'] * 1.4, .005, skip='X' if s < 0 else 'x', mat='TrainDark')
    if lv == NEAR:
        for s in (-1, 1): K.tube([(s * .9, .80, -5.0), (s * .9, .80, -9.9)], .03, 6, COL['iron']); K.tube([(s * .7, .80, 5.0), (s * .7, .80, 8.6)], .03, 6, COL['iron'])

def front(K):
    """the nose: one curved sheet, cut by the same kind of outlines"""
    lv = K.level; F = nose(); wind, sides, mask = nose_shapes(lv); na = pick(lv, 38, 18, 8); v = np.r_[pick(lv, (SKIRT, .97, 1.30, 1.84, 2.15, 2.45, 2.75, 3.06), (SKIRT, 1.30, 1.84, 2.45), (SKIRT, 1.30, 2.0)), SPRING, SPRING + (VTOP - SPRING) * ROOF[lv]]      # the same heights as the sides, or the joint shows
    lamp = [np.array([(s * p[0], p[1]) for p in rrect(at_z(11.45, 1.55), at_z(11.0, 1.55), 1.50, 1.615, .05, pick(lv, 4, 2, 0))][::s]) for s in (1, -1)]; tail = [np.array([(s * p[0], p[1]) for p in rrect(at_z(10.95, 1.55), at_z(10.55, 1.55), 1.50, 1.615, .05, pick(lv, 4, 2, 0))][::s]) for s in (1, -1)]
    S = [(rrect(-HALF, HALF, a, b, 0, 0), t) for a, b, t in STRIPES] + [(mask, 'black')] + [(x, 'glass') for x in (wind, *sides)]
    if lv == NEAR: S += [(rrect(-HALF, HALF, SPRING - .009, SPRING, 0, 0), 'groove'), (rrect(-1.0, 1.0, SKIRT, .99, 0, 0), 'dark')] + [(grow(p, .02), 'black') for p in lamp + tail] + [(mask, 'black')] + [(x, 'glass') for x in (wind, *sides)]
    S += [(p, 'lamp') for p in lamp] + [(p, 'tail') for p in tail]
    S = [(dense(p, 2 * HALF / na), t) for p, t in S]; cut = skin(np.linspace(-HALF, HALF, na + 1), v, S, 'cream'); look = {'cream': ('cream', 'TrainPaint'), 'green': ('green', 'TrainPaint'), 'orange': ('orange', 'TrainPaint'), 'black': ('black', 'TrainPaint'), 'groove': ('dark', 'TrainPaint'), 'dark': ('dark', 'TrainPaint'), 'lamp': ((1, 1, 1), 'HeadLamp'), 'tail': ((1, 1, 1), 'TailLamp')}
    K.sheet(F, cut, look, skip=('glass',))
    for mat, out in ((('GlassOut', 1), ('GlassIn', -1)) if lv == NEAR else (('GlassDark', 1),)): K.sheet(F, cut, {'glass': ((1, 1, 1), mat)}, out=out, lift=-.004 * out, only=('glass',))
    # apron, coupler behind its cover, wiper
    G = nose(.07); cut = skin(np.linspace(-2.35, 2.35, pick(lv, 20, 10, 4) + 1), np.array([.42, .60, SKIRT + .03]), [], 'under'); K.sheet(G, cut, {'under': ('under', 'TrainDark')})
    K.box(-1.50, 1.50, .84, .90, 8.9, 10.6, COL['under'], mat='TrainDark', bevel=0, skip='Yz')
    if lv == NEAR:
        K.box(-.24, .24, .50, .74, 11.48, 11.60, COL['iron'], mat='TrainDark', bevel=.02)
        for s in (-1, 1):
            p = lambda a, b, d=.022: F(np.array([a]), np.array([b]))[0] + np.array([0, .3, .95]) * d
            K.tube([p(s * .10, 1.77), p(s * .36, 1.80), p(s * .62, 1.835)], .011, 5, COL['rubber'], 'TrainPaint'); K.tube([p(s * .18 + s * t, 1.845 + .012 * t, .014) for t in (0, .28, .56, .84)], .009, 4, COL['rubber'], 'TrainPaint')

def bogie(K, node, z):
    """made where it stands; write() moves it to its own middle"""
    lv = K.level; n = pick(lv, 28, 14, 8); D = dict(mat='TrainDark'); B = lambda *a, **k: K.box(*a, **{**D, 'node': node, **k}); k0 = len(K.list)
    for s in (-1, 1):
        B(*sorted((s * .93, s * 1.09)), .40, .56, -.62, .62, COL['iron'], bevel=.02)
        for e in (-1, 1): B(*sorted((s * .93, s * 1.09)), .50, .68, *sorted((e * .58, e * 1.42)), COL['iron'], bevel=.02)
        if lv < FAR:
            for e in (-1, 1):
                B(*sorted((s * .95, s * 1.13)), .33, .53, e * AXLE - .15, e * AXLE + .15, COL['under'] * 1.3, bevel=.03)
                if lv == NEAR:
                    K.stud((s * 1.13, WHEEL, e * AXLE), .085, .03, COL['iron'] * 1.3, 12, axis=0, sign=s, node=node, mat='TrainDark')
                    for q in (-.21, .21): K.tube([(s * 1.01, .36, e * AXLE + q), (s * 1.01, .52, e * AXLE + q)], .055, 10, COL['rubber'] * 1.4, node=node)
                B(*sorted((s * .66, s * .84)), .24, .44, *sorted((e * .56, e * .64)), COL['rust'], bevel=.01)
            K.tube([(s * 1.0, .56, 0), (s * 1.0, .68, 0), (s * 1.0, .74, 0), (s * 1.0, .84, 0)], [.20, .27, .27, .20], pick(lv, 18, 8, 6), COL['rubber'] * 1.3, node=node)
            if lv == NEAR: K.tube([(s * 1.16, .46, .16), (s * 1.16, .82, .34)], .035, 8, COL['steel'] * .6, node=node)
    B(-.93, .93, .46, .64, -.26, .26, COL['iron'], bevel=.02, skip='xX'); B(-.13, .13, .64, .84, -.13, .13, COL['iron'], skip='Yy')
    for i, e in enumerate((1, -1)):
        nm = f'{node}_axle_{i + 1}'; c = e * AXLE
        for s in (-1, 1):
            rim = [(.675, WHEEL + .028), (.70, WHEEL + .028), (.712, WHEEL + .004), (.80, WHEEL - .004)] if lv == NEAR else [(.675, WHEEL + .02), (.80, WHEEL)]
            K.tube([(s * x, WHEEL, c) for x, _ in rim], [r for _, r in rim], n, COL['tread'], node=nm, caps=False)
            for x, q in ((.80, s), (.675, -s)):
                if lv == FAR and q != s: continue
                a = np.arange(n) * 2 * np.pi / n; rr = [WHEEL - .004, WHEEL - .05, .17, .10] if lv == NEAR else [WHEEL, 0] if lv == FAR else [WHEEL - .004, .12]; xx = [x, x, x - (q * .035 if q == s else -s * .03) * s * s, x] if lv == NEAR else [x] * len(rr)
                rr[0] = rim[0 if q != s else -1][1]                              # as wide as the tread's own edge on that side
                for (r0, x0, r1, x1, col) in zip(rr, xx, rr[1:], xx[1:], (COL['tread'] * .8, COL['rust'], COL['rust'] * .8) if lv == NEAR else (COL['rust'],)):
                    R = lambda r, x: np.stack([np.full(n, s * x), WHEEL + r * np.sin(a), c + r * np.cos(a)], 1); i0 = np.arange(n); j0 = (i0 + 1) % n; f = np.concatenate([np.stack([i0, j0, n + j0], 1), np.stack([i0, n + j0, n + i0], 1)]) if r1 else np.stack([i0, j0, n + i0], 1); K.add(np.r_[R(r0, x0), R(r1, x1)], f if q < 0 else f[:, ::-1], col, node=nm, mat='TrainDark')
        if lv < FAR: K.tube([(-.84, WHEEL, c), (.84, WHEEL, c)], pick(lv, .108, .135, 0), pick(lv, 12, 8, 4), COL['rust'], node=nm)
        if lv < FAR: B(-.42, .42, .22, .56, *sorted((c - e * .12, c - e * .62)), COL['under'], bevel=.05)
    for g in K.list[k0:]: g['P'] = g['P'] + [0, 0, z]

def head(level): K = Car(level); shell(K, True); front(K); bogie(K, 'bogie_f', BOGIE); bogie(K, 'bogie_r', -BOGIE); paint(K); return K
def middle(level): K = Car(level); shell(K, False); bogie(K, 'bogie_f', BOGIE); bogie(K, 'bogie_r', -BOGIE); paint(K); return K


# ---------------------------------------------------------------- inside
_ip = np.array([(IN, FLOOR), (IN, 3.10), (1.43, 3.155), (1.02, 3.275), (.94, 3.30), (0, CEIL)]); _is = np.r_[0, np.cumsum(np.hypot(*np.diff(_ip, axis=0).T))]; ITOP = FLOOR + _is[-1]; COVE = FLOOR + _is[2], FLOOR + _is[4]
def room(side, z0, z1): return Surface(lambda z, v: np.stack([side * np.interp(v - FLOOR, _is, _ip[:, 0]), np.interp(v - FLOOR, _is, _ip[:, 1]), np.broadcast_to(z, np.shape(v))], -1), ((z0, FLOOR), (z1, ITOP)), -side)
PANEL = 'CabinPanel'
def cabin(level, head):
    K = Car(level); near = level == NEAR; n = 5 if near else 3; z0, z1 = -L, CAB if head else L; B = lambda *a, **k: K.box(*a, **{'mat': PANEL, **k}); rail = 1.00, 3.04
    for side in (-1, 1):
        F = room(side, z0, z1); S = [(rrect(z0, z1, FLOOR, FLOOR + .10, 0, 0), 'dark'), (rrect(z0, z1, COVE[0], COVE[1], 0, 0), 'cove')]; wins = [rrect(a, b, W0, W1, .13, n) for a, b in windows(head)]
        if near: S += [(rrect(m - .004, m + .004, FLOOR + .1, 3.10, 0, 0), 'trim') for m in (-3.7, 3.7)]
        S += [(rrect(z0, z1, VL - .085, VL + .085, 0, 0), 'lamp') for VL in (FLOOR + _is[4] + .40,)] + [(grow(w, .038), 'frame') for w in wins] + [(w, None) for w in wins]
        dd = [rrect(c - DOOR, c + DOOR, FLOOR, 3.05, .05, 2 if near else 0) for c in DOORS]; S += [(grow(d, .03), 'trim') for d in dd] + [(d, None) for d in dd]
        vs = np.r_[FLOOR, 1.45, W0, 2.45, W1, FLOOR + _is[1:]]; cut = skin(grid(z0, z1, .6 if near else 2.4), vs, S, 'wall')
        K.sheet(F, cut, {'wall': ('wall', PANEL), 'dark': ('dark', PANEL), 'cove': ('ceil', PANEL), 'trim': ('trim', PANEL), 'frame': ('frame', PANEL), 'lamp': ((1, 1, 1), 'LampStrip')}, out=-1)
        flat = Surface(lambda z, v: np.stack([np.full(np.shape(z), side * IN), v, z], -1), ((-20, -9), (20, 9)), -side)
        for w in wins: K.reveal(flat, w, 0, W - IN - .012, 'frame', PANEL)
        for c, d in zip(DOORS, dd): K.reveal(flat, d, 0, .07, 'trim', PANEL); B(*sorted((side * (IN - .003), side * (W - .07))), FLOOR - .03, FLOOR + .004, c - DOOR, c + DOOR, COL['steel'] * .8, bevel=.003, skip='y')
        # benches
        runs = [(a + .92, b - .92, True, True) for a, b in zip(DOORS, DOORS[1:])] + [(-11.15, -8.32, False, True)] + ([] if head else [(8.32, 11.15, True, False)])
        for a, b, g0, g1 in runs:
            X = lambda p, q: sorted((side * p, side * q)); k = int(round((b - a) / .505)); w = (b - a) / k
            B(*X(1.06, IN), FLOOR + .10, FLOOR + .36, a + .02, b - .02, COL['bench'], skip='X' if side > 0 else 'x'); B(*X(.985, IN), FLOOR + .345, FLOOR + .385, a, b, COL['dark'], bevel=.008, skip='X' if side > 0 else 'x')
            if near:
                for j in range(int((b - a) / .08) - 1): B(*X(1.055, 1.062), FLOOR + .17, FLOOR + .29, a + .08 + j * .08, a + .08 + j * .08 + .03, COL['dark'], bevel=0, skip='X' if side > 0 else 'x')      # heater slots
            for j in range(k):
                p, q = a + j * w + .008, a + (j + 1) * w - .008
                x0, x1 = X(.975, 1.405); K.pillow((x0, FLOOR + .375, p), (x1, FLOOR + .455, q), .035 if near else 0, 2 if near else 0, 'pan', 'SeatFabric')
                x0, x1 = X(1.345, 1.425); K.pillow((x0, FLOOR + .44, p), (x1, FLOOR + .745, q), .038 if near else 0, 2 if near else 0, 'seat', 'SeatFabric', lean=side * .09)
            # rail, straps, poles
            K.tube([(side * rail[0], rail[1], a - .02), (side * rail[0], rail[1], b + .02)], .016, 8 if near else 4, COL['steel'], PANEL)
            poles = [z for z, g in ((a - .02, g0), (b + .02, g1)) if g] + ([(a + b) / 2] if b - a > 4 else [])
            for z in poles: K.tube([(side * rail[0], FLOOR + (.0 if z != (a + b) / 2 else .40), z), (side * rail[0], 3.285, z)], .0165, 10 if near else 4, COL['steel'], PANEL, caps=False)
            for z in [a - .02, b + .02] + list(np.arange(a + 1.3, b - 1, 1.35)):
                if z not in poles: K.tube([(side * rail[0], rail[1], z), (side * rail[0], 3.285, z)], .011, 6 if near else 3, COL['steel'], PANEL, caps=False)
            for j in range(int((b - a) / .42)):
                z = a + .21 + j * .42; x = side * rail[0]
                if min(abs(z - q) for q in poles) < .1: continue
                B(x - .002, x + .002, 2.83, 3.022, z - .013, z + .013, COL['strap'], bevel=0, skip='yY'); B(x - .021, x + .021, 3.018, 3.060, z - .017, z + .017, COL['strap'], bevel=.006)
                t = np.linspace(0, 2 * np.pi, 15 if near else 7); K.tube([(x + .0 * u, 2.772 + .062 * math.cos(u), z + .062 * math.sin(u)) for u in t], .0085, 5 if near else 3, COL['ring'], PANEL, caps=False)
            for z, g in ((a - .05, g0), (b + .05, g1)):                          # screen between the last seat and the doorway
                if not g: continue
                B(*X(1.03, IN), FLOOR + .10, FLOOR + .74, z - .018, z + .018, COL['wall'], bevel=.008, skip='X' if side > 0 else 'x')
                x0, x1 = X(1.03, IN - .01); K.quad((x0, FLOOR + .74, z), (x1, FLOOR + .74, z), (x1, FLOOR + 1.36, z), (x0, FLOOR + 1.36, z), mat='GlassIn'); K.quad((x1, FLOOR + .74, z), (x0, FLOOR + .74, z), (x0, FLOOR + 1.36, z), (x1, FLOOR + 1.36, z), mat='GlassIn')
                K.tube([(side * 1.03, FLOOR + .72, z), (side * 1.03, FLOOR + 1.33, z), (side * 1.06, FLOOR + 1.36, z), (side * IN, FLOOR + 1.36, z)], .011, 6 if near else 4, COL['steel'], PANEL, caps=False)
        for c in DOORS:                                                          # over the doorway: a box with an empty strip for the next stop
            x = lambda p: side * p; P = [(x(IN), 3.07), (x(1.36), 3.07), (x(1.28), 3.215), (x(1.28), 3.24)]
            for (xa, ya), (xb, yb), col in zip(P, P[1:], (COL['trim'], COL['wall'], COL['trim'])):
                q = [(xa, ya, c - .72), (xa, ya, c + .72), (xb, yb, c + .72), (xb, yb, c - .72)]; K.quad(*(q if side > 0 else q[::-1]), col, mat=PANEL)
            m = lambda t, off: (x(1.36 - .08 * t) - side * off, 3.07 + .145 * t - off * .5); (xa, ya), (xb, yb) = m(.2, .002), m(.85, .002); q = [(xa, ya, c - .5), (xa, ya, c + .5), (xb, yb, c + .5), (xb, yb, c - .5)]; K.quad(*(q if side > 0 else q[::-1]), COL['black'], mat=PANEL)
            for s in (-.72, .72): T = [(x(IN), 3.07, c + s), (x(1.36), 3.07, c + s), (x(1.28), 3.24, c + s), (x(IN), 3.24, c + s)]; K.quad(*(T if (s > 0) == (side < 0) else T[::-1]), COL['trim'], mat=PANEL)
            if near:
                for s in (-1, 1): z = c + s * .815; K.tube([(x(IN), FLOOR + .95, z), (x(IN - .045), FLOOR + .98, z), (x(IN - .045), FLOOR + 1.52, z), (x(IN), FLOOR + 1.55, z)], .012, 7, COL['steel'], PANEL, caps=False)
    # floor, with a darker patch inside each doorway
    S = [(rrect(c - .72, c + .72, -1.34, 1.34, .06, 2), 'pad') for c in DOORS] if near else []; cut = skin(grid(z0, z1, .6 if near else 3), np.array([-IN, -1.06, -.5, .5, 1.06, IN]) if near else np.array([-IN, IN]), S, 'floor'); k0 = len(K.list)
    K.sheet(Surface(lambda z, x: np.stack([x, np.full(np.shape(x), FLOOR), z], -1), ((z0, -IN), (z1, IN)), 1), cut, {'floor': ((1, 1, 1), 'FloorVinyl'), 'pad': ((.62, .64, .66), 'FloorVinyl')})
    for g in K.list[k0:]: g['T'] = g['P'][:, [0, 2]] / 1.2
    if near:                                                                     # air outlets down the middle of the ceiling
        B(-.13, .13, CEIL - .022, CEIL + .01, z0 + .3, z1 - .3, COL['trim'], bevel=.006, skip='Y')
        for s in (-1, 1):
            for z in np.arange(z0 + .5, z1 - .9, .9): B(*sorted((s * .03, s * .10)), CEIL - .0245, CEIL - .021, z, z + .72, COL['dark'], bevel=0, skip='Y')
    # end walls
    way = rrect(-GANG, GANG, FLOOR, G1, .12, 4 if near else 2)
    for e in (-1,) if head else (-1, 1):
        cut = skin(np.array([-IN, -1.05, 1.05, IN]), np.array([FLOOR, 1.84, 2.5, 3.33]), [(grow(way, .04), 'frame'), (way, None)], 'wall'); K.sheet(plane(e * (L - .07), -e), cut, {'wall': ('wall', PANEL), 'frame': ('steel', PANEL)}); K.reveal(plane(e * (L - .07), -e), way, 0, -.07, 'trim', PANEL)
        for s in (-1, 1): a, b = sorted((e * 11.18, e * (L - .07))); B(*sorted((s * 1.04, s * IN)), FLOOR, FLOOR + 1.15, a, b, COL['wall'], skip='y' + ('X' if s > 0 else 'x') + ('Z' if e > 0 else 'z'))        # cupboard beside the way through
    if head: cab(K)
    return K

def cab(K):
    """the driver's room: open glass to the saloon, so passengers see the line ahead"""
    lv = K.level; near = lv == NEAR; n = 5 if near else 3; B = lambda *a, **k: K.box(*a, **{'mat': PANEL, **k}); wind, sides, mask = nose_shapes(lv)
    panes = [rrect(-.40, .40, 1.72, 2.98, .09, n), rrect(.56, 1.34, 1.84, 2.98, .09, n), rrect(-1.34, -.56, 1.84, 2.98, .09, n)]
    for z, e, colour in ((CAB - .001, -1, 'wall'), (CAB + .045, 1, 'trim')):
        S = [(grow(p, .025), 'frame') for p in panes] + ([(rrect(s * .46 - .004, s * .46 + .004, FLOOR + .01, 3.10, 0, 0), 'frame') for s in (-1, 1)] if near else []) + [(p, 'glass') for p in panes]
        cut = skin(np.array([-IN, IN]), np.array([FLOOR, 1.84, 2.5, 3.33]), S, 'wall'); K.sheet(plane(z, e), cut, {'wall': (colour, PANEL), 'frame': ('frame', PANEL), 'glass': ((1, 1, 1), 'GlassIn')})
    for p in panes: K.reveal(plane(CAB, 1), p, 0, .045, 'frame', PANEL)
    if near: K.tube([(.36, 2.06, CAB - .01), (.36, 2.06, CAB - .05), (.24, 2.06, CAB - .05)], .010, 6, COL['steel'], PANEL)
    # lining: the nose again, 9 cm further in
    F = nose(.09); base = nose(); va = np.r_[FLOOR, 1.40, 1.84, 2.45, 3.06, SPRING, SPRING + (VTOP - SPRING) * np.array((.1, .2, .35, .6, 1.))]; S = [(mask, 'post')] + [(grow(w, .0), None) for w in (wind, *sides)]
    na = 30 if near else 14; S = [(dense(p, 2 * HALF / na) if p is not None else p, t) for p, t in S]; wind, sides = S[1][0], [S[2][0], S[3][0]]; cut = skin(np.linspace(-HALF, HALF, na + 1), va, S, 'wall'); K.sheet(F, cut, {'wall': ('trim', PANEL), 'post': ('desk', PANEL)}, out=-1)
    for w in (wind, *sides):                                                     # from the lining to the glass
        P, Q = F(w[:, 0], w[:, 1]), base(w[:, 0], w[:, 1]) * 1.0; Q = P + (Q - P) * .88; m = len(w); i = np.arange(m); j = (i + 1) % m; G = np.r_[np.stack([i, j, m + j], 1), np.stack([i, m + j, m + i], 1)]; A = np.r_[P, Q]; c = P.mean(0); g = np.cross(A[G[:, 1]] - A[G[:, 0]], A[G[:, 2]] - A[G[:, 0]]); G = np.where(((g * (c - A[G].mean(1))).sum(1) < 0)[:, None], G[:, ::-1], G); K.add(A, G, COL['desk'], mat=PANEL)
    k0 = len(K.list); e = F(np.linspace(-HALF, HALF, 25), np.full(25, FLOOR)); K.add(np.r_[[(0, FLOOR, CAB)], [(-IN, FLOOR, CAB)], e, [(IN, FLOOR, CAB)]], [[0, i, i + 1] for i in range(1, 27)], (.55, .57, .6), mat='FloorVinyl'); g = K.list[k0]; g['T'] = g['P'][:, [0, 2]] / 1.2
    # desk: follows the arch of the front
    a = np.linspace(-1.02, 1.02, 15 if near else 7); E = F(a, np.full(len(a), 1.72)); fx = E[:, 0]; zf = E[:, 2] - .01; prof_ = [(FLOOR, .62), (1.50, .62), (1.66, .78), (1.72, .74), (1.80, .30), (1.80, .0)]          # height, metres back from the glass
    rows = [np.stack([fx, np.full(len(a), y), zf - b], 1) for y, b in prof_]; m = len(a)
    for r0, r1, col in zip(rows, rows[1:], ('desk', 'desk', 'dark', 'desk', 'rubber')):
        for i in range(m - 1): K.quad(r0[i + 1], r0[i], r1[i], r1[i + 1], COL[col], mat=PANEL)
    mid = lambda t: float(np.interp(t, fx, zf))
    for x, w in ((-.02, .17), (.42, .15), (-.44, .13)):                           # screens, dark and empty
        z = mid(x) - .36; y = 1.795
        B(x - w - .02, x + w + .02, 1.74, 1.935, z + .03, z + .06, COL['rubber'], bevel=.008, skip='y'); K.quad((x + w, 1.78, z + .029), (x - w, 1.78, z + .029), (x - w, 1.92, z + .029), (x + w, 1.92, z + .029), COL['black'] * 1.6, mat=PANEL)
    if near:
        z = mid(.66) - .62; K.tube([(.68, 1.72, z), (.68, 1.84, z - .03)], .014, 8, COL['steel'], PANEL); B(.62, .74, 1.84, 1.872, z - .05, z - .015, COL['rubber'], bevel=.012); B(.58, .78, 1.715, 1.735, z - .12, z + .10, COL['frame'])
        for i in range(8): x = -.72 + i * .052 + (.9 if i > 3 else 0) * 0; K.stud((x, 1.742, mid(x) - .60), .012, .012, (COL['green'] * 2, COL['orange'], COL['steel'], hx('a3281f'))[i % 4], 8, axis=1, mat=PANEL)
    # seat, set to the left so that the middle stays free to look out
    x = .55; z = 9.85; K.pillow((x - .24, 1.52, z - .22), (x + .24, 1.62, z + .24), .04, 2 if near else 0, 'dark', 'SeatFabric'); K.pillow((x - .22, 1.64, z - .30), (x + .22, 2.20, z - .21), .04, 2 if near else 0, 'dark', 'SeatFabric'); K.tube([(x, FLOOR, z), (x, 1.53, z)], .05, 10 if near else 5, COL['frame'], PANEL); B(x - .2, x + .2, FLOOR, FLOOR + .03, z - .2, z + .2, COL['frame'], skip='y')


# ---------------------------------------------------------------- between two cars
def gangway(level):
    """0.60 m long. Each half goes with its own car; the sleeve inside and the plate hide the gap that opens in a bend"""
    K = Car(level); n = pick(level, 4, 2, 1); folds = pick(level, 3, 2, 1); H = GAP / 2
    def ring(w, y0, y1, r, z): p = rrect(-w, w, y0, y1, r, n); return np.c_[p, np.full(len(p), z)]
    def sweep(rings, colour, mat, node, out):
        for a, b in zip(rings, rings[1:]):
            m = len(a); i = np.arange(m); j = (i + 1) % m; P = np.r_[a, b]; F = np.r_[np.stack([i, j, m + j], 1), np.stack([i, m + j, m + i], 1)]; c = np.array([0, 2.1, 0]); g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); o = (P[F].mean(1) - c) * [1, 1, 0]; F = np.where(((g * o).sum(1) * out < 0)[:, None], F[:, ::-1], F); ok = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) > 1e-9; K.add(P, F[ok], colour, node=node, mat=mat)
    for s, node in ((1, 'half_f'), (-1, 'half_r')):
        zz = np.linspace(s * .004, s * H, folds * 2 + 1); deep = .05 if level < FAR else 0
        sweep([ring(1.02 - (deep if k % 2 else 0), .98 + (deep if k % 2 else 0), 3.42 - (deep if k % 2 else 0), .16, z) for k, z in enumerate(zz)], COL['rubber'] * 1.5, 'TrainDark', node, 1)
        sweep([ring(GANG + (deep * .5 if k % 2 else 0), FLOOR - (deep * .5 if k % 2 else 0), G1 + (deep * .5 if k % 2 else 0), .12, z) for k, z in enumerate(zz)], COL['bench'] * .8, PANEL, node, -1)
        a, b = ring(1.02, .98, 3.42, .16, s * .004), ring(GANG, FLOOR, G1, .12, s * .004); P = np.r_[a, b]; m = len(a); i = np.arange(m); j = (i + 1) % m; F = np.r_[np.stack([i, j, m + j], 1), np.stack([i, m + j, m + i], 1)]; g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); K.add(P, np.where((g[:, 2] * -s < 0)[:, None], F[:, ::-1], F), COL['rubber'] * 1.5, node=node, mat='TrainDark')
    if level < FAR:
        sweep([ring(GANG + .06, FLOOR - .06, G1 + .06, .14, z) for z in (-.16, .16)], COL['rubber'] * 2, PANEL, 'sleeve', -1)
        K.box(-.60, .60, FLOOR + .002, FLOOR + .014, -H - .10, H + .10, COL['steel'] * .75, mat=PANEL, bevel=.004, skip='y', node='sleeve')
        if level == NEAR:
            for k in range(12): K.box(-.55, .55, FLOOR + .014, FLOOR + .0165, -.36 + k * .064, -.36 + k * .064 + .02, COL['steel'] * .55, mat=PANEL, bevel=0, skip='y', node='sleeve')
    return K


# ---------------------------------------------------------------- mounts
def sockets(head, gang=False):
    """{name: [eye, a point one metre along the way it looks]} or one point"""
    r = lambda p: [round(float(v), 4) for v in p]; eye = lambda p, d: [r(p), r(np.add(p, unit(np.array(d, float))))]
    if gang: return {'car_f': [[0, 0, GAP / 2]], 'car_r': [[0, 0, -GAP / 2]]}
    S = {}; y = FLOOR + 1.20                                                     # the eye of somebody sitting
    for side, name in ((1, 'left'), (-1, 'right')):                              # the bench across the aisle, in front of a window's middle
        for i, z in enumerate((2.32, -2.32)): S[f'view_window_{name}_{i + 1}'] = eye((-side * 1.02, y, z), (side, -.02, 0))
    if head: S['view_front'] = eye((0, FLOOR + 1.45, 10.25), (0, -.03, 1))
    S.update(bogie_f=[[0, 0, BOGIE]], bogie_r=[[0, 0, -BOGIE]], coupling_r=[[0, .75, -L - GAP / 2]], door_left=[[W, FLOOR, z] for z in DOORS], door_right=[[-W, FLOOR, z] for z in DOORS])
    if not head: S['coupling_f'] = [[0, .75, L + GAP / 2]]
    return S
SLIDE = {f'doors_{a}_{b}': [[s * OPEN[0], 0, 0], [s * OPEN[0], 0, t * OPEN[1]]] for a, s in (('left', 1), ('right', -1)) for b, t in (('f', 1), ('r', -1))}


# ---------------------------------------------------------------- files
def vinyl(size):
    """floor covering: grey, with fine light and dark flecks; repeats both ways. One picture is 1.2 m"""
    rng = np.random.default_rng(521); N = 1024; f = np.fft.fftfreq(N); soft = lambda s: np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * np.exp(-2 * (np.pi * s) ** 2 * (f[:, None] ** 2 + f[None] ** 2)))); nrm = lambda a: a / a.std()
    a = 92 + nrm(soft(40)) * 1.6 + nrm(soft(2)) * 1.5; g = nrm(soft(2.4)); h = nrm(soft(1.8)); a = np.where(g > 2.15, a + 44, a); a = np.where(h > 2.2, a - 34, a); im = np.stack([a * .97, a * 1.0, a * 1.02], -1)
    im = np.asarray(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).resize((size, size), Image.BOX)); pixels.require(im.astype(float), 'baseColor', wrap='xy', name='floor_vinyl'); return jpg(im, 86)
def jpg(a, q): b = io.BytesIO(); Image.fromarray(a).save(b, 'JPEG', quality=q, subsampling=0, optimize=True); return b.getvalue()
def cloth(size): return [jpg(np.asarray(Image.open(f'{ROOT}/base/textures/surface/fabric_{e}.jpg').convert('RGB').resize((size, size), Image.LANCZOS)), 84) for e in ('n', 'orm')]

def write(path, name, K, extras):
    if K.level == FAR:                                                           # so far off no door is seen to open and no wheel to turn: fewer draws
        for g in K.list: g['node'] = 'body' if g['node'].startswith('doors_') else g['node'].split('_axle')[0]
    solid = [g for g in K.list if g['mat'] not in GLASS]; dim = .62 if K.level == NEAR or 'cabin' in name else .25      # few corners carry the shade badly
    if K.level < FAR: shade(solid, rays=40 if K.level == NEAR else 24, reach=.45)
    f = File(); j = f.j; mats, meshes, nodes = [], [], [{'name': name, 'children': []}]; order = list(dict.fromkeys(g['node'] for g in K.list)); index = {}; origin = {'bogie_f': np.array([0, 0, BOGIE]), 'bogie_r': np.array([0, 0, -BOGIE])}
    for o, z in (('bogie_f', BOGIE), ('bogie_r', -BOGIE)):
        for i, e in ((1, 1), (2, -1)): origin[f'{o}_axle_{i}'] = np.array([0, WHEEL, z + e * AXLE])
    for node in order:
        prims = []; O = origin.get(node, np.zeros(3))
        for mat in sorted({g['mat'] for g in K.list if g['node'] == node}, key=lambda m: (m in GLASS, m)):
            G = [g for g in K.list if g['node'] == node and g['mat'] == mat]; k = 0; F = []
            for g in G: F.append(g['F'] + k); k += len(g['P'])
            cat = lambda key: np.concatenate([g[key] for g in G]); P = (cat('P') - O).astype('<f4'); N = cat('N'); at = {'POSITION': f.put(P, bounds=True), 'NORMAL': f.put((np.clip(N, -1, 1) * 127).round().astype('i1'), norm=True)}
            if all(g['T'] is not None for g in G): at['TEXCOORD_0'] = f.put(cat('T').astype('<f4'))
            if mat not in GLASS and mat not in ('HeadLamp', 'TailLamp', 'LampStrip'):
                c = np.concatenate([np.broadcast_to(g['col'], (len(g['P']), 3)) * (1 - dim + dim * np.clip(g.get('ao', np.ones(len(g['P']))), 0, 1))[:, None] for g in G]); at['COLOR_0'] = f.put((np.c_[np.clip(c, 0, 1), np.ones(len(c))] * 255).round().astype('u1'), norm=True)
            if mat not in mats: mats.append(mat)
            F = np.concatenate(F).ravel(); prims.append({'attributes': at, 'indices': f.put(F.astype('<u2' if len(P) < 65535 else '<u4'), 34963), 'material': mats.index(mat)})
        meshes.append({'name': node, 'primitives': prims}); index[node] = len(nodes); nodes.append({'name': node, 'mesh': len(meshes) - 1})
    for node in order:
        up = node.rsplit('_axle', 1)[0] if '_axle' in node else None; i = index[node]; O = origin.get(node, np.zeros(3)) - (origin[up] if up else 0); nodes[index[up] if up else 0].setdefault('children', []).append(i)
        if np.abs(O).max() > 0: nodes[i]['translation'] = [round(float(v), 4) for v in O]
    M = [{'name': m, **json.loads(json.dumps(LOOK[m]))} for m in mats]; size = 512 if K.level == NEAR else 128; pics = []
    def pic(b, n): pics.append((b, n)); return {'index': len(pics) - 1}
    if 'SeatFabric' in mats: m = M[mats.index('SeatFabric')]; a, b = cloth(size); m['normalTexture'] = pic(a, 'fabric_n'); m['pbrMetallicRoughness']['metallicRoughnessTexture'] = pic(b, 'fabric_orm'); m['extras'] = {'surface_id': 'fabric_woven_01'}
    if 'FloorVinyl' in mats: M[mats.index('FloorVinyl')]['pbrMetallicRoughness']['baseColorTexture'] = pic(vinyl(size), 'floor_vinyl_c')
    for m in M:
        if m['name'] in ('GlassOut', 'GlassIn'): m['extras'] = {'surface_id': 'glass_clear'}
        if m['name'] in ('TrainPaint', 'CabinPanel'): m['extras'] = {'surface_id': 'paint_smooth'}
    if pics: j.update(samplers=[{'magFilter': 9729, 'minFilter': 9987}], textures=[{'sampler': 0, 'source': i} for i in range(len(pics))], images=[{'bufferView': f.view(b), 'mimeType': 'image/jpeg', 'name': n} for b, n in pics])
    nodes[0]['extras'] = extras; j.update(materials=M, meshes=meshes, nodes=nodes, scenes=[{'nodes': [0]}]); f.save(path); bake.bake_in_place(path)
    P = np.concatenate([g['P'] for g in K.list]); return sum(len(g['F']) for g in K.list), [round(float(v), 2) for v in np.ptp(P, 0)], order, sum(len(m['primitives']) for m in meshes)

LOD = (('', NEAR), ('_mid', MID), ('_far', FAR)); CAR = {'slide': SLIDE}
JOBS = {'metro_head': (head, LOD, '電車車頭（外觀）', {'sockets': sockets(True), **CAR}, '配 metro_head_cabin；原點在軌面、車中央，+z 往前，+x 是左邊；開門照 extras.slide；轉向架 bogie_f、bogie_r 繞自己的中心轉'),
        'metro_middle': (middle, LOD, '電車中間節（外觀）', {'sockets': sockets(False), **CAR}, '配 metro_middle_cabin；兩節之間空 0.60 m 放 metro_gangway'),
        'metro_gangway': (gangway, LOD, '電車連通道', {'sockets': sockets(False, True)}, '放在兩節正中間；half_f 跟前車、half_r 跟後車轉'),
        'metro_head_cabin': (lambda lv: cabin(lv, True), LOD[:2], '電車車頭（車內）', {'sockets': sockets(True)}, '和 metro_head 同一個原點疊上去；遠景不用載'),
        'metro_middle_cabin': (lambda lv: cabin(lv, False), LOD[:2], '電車中間節（車內）', {'sockets': sockets(False)}, '和 metro_middle 同一個原點疊上去；遠景不用載')}

if __name__ == '__main__':
    ix = f'{OUT}/index.json'; raw = open(ix, encoding='utf8').read(); J = json.loads(raw); os.makedirs(f'{OUT}/{SHELF}', exist_ok=True); cat = J['categories'].setdefault(SHELF, {'zh': '軌道車輛', 'items': {}})
    for name in sys.argv[1:] or JOBS:
        make, levels, zh, extras, note = JOBS[name]; it = {'zh': zh, 'file': f'{SHELF}/{name}.glb'}
        for end, level in levels:
            p = f'{OUT}/{SHELF}/{name}{end}.glb'; tris, size, order, draws = write(p, name, make(level), extras); print(f'{name + end:24} {tris:6} triangles {draws:3} draws {os.path.getsize(p):8} bytes {size}', flush=True)
            if level == NEAR: it.update(tris=tris, size=size, parts=[n for n in order if n != 'body'], note=note)
            else: it[end[1:]] = f'{SHELF}/{name}{end}.glb'; it['tris' + end] = tris
        cat['items'][name] = it
    open(ix, 'w', encoding='utf8').write(json.dumps(J, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
