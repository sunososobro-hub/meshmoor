"""Dessert shop and ice cream shop (GH #558 batch 5). Original procedural models, no brands, no lettering. Metres, origin on the ground in the middle of the footprint,
front = -y here (+z in the GLB). Each shop is a shell plus an interior, put at the same place:
  shop_dessert_shell    5.0 x 6.0 x 4.0 m, bay window and recessed door      + shop_dessert_interior
  shop_icecream_shell   4.5 x 5.0 x 4.0 m, serving window; the cone goes 1.7 m higher      + shop_icecream_interior
  shop_*_sidewalk       optional slab, its top is the shop's zero: lift everything 0.12 m when you use it on bare ground
Nodes: `sign` (blank board, UV 0..1, material sign_face), `glass` (the only see-through part), `outdoor` (table, stools, pots, bin in front: hide it if the street brings its own),
`cone` (the big cone, origin where it stands on the roof), glow_* (lit faces, emissive only: set emissive to 0 to switch off),
light_1, light_2 (empty nodes in the lamps; numbers in `extras`, same as `lights` in index.json). The _far versions keep glow_* and have no light nodes.
  python3 tools/buildings/dream_dessert_icecream.py [name ...]      (needs `pip install bpy`), then tools/bake.py on the output"""
import bpy, bmesh, math, os, random, sys
from contextlib import contextmanager
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
from base import glb
from bamboo_scaffold import Kit
from street_shops import SHELF, Set, Side, aircon, block, flat, hx, lathe, material, occlude, plant, shade, sides, slab, sweep
V = Vector

class Shop(Set):
    """a Set whose pieces can go to a named node with its own material at any time"""
    def __init__(self, far): super().__init__(far); self.parts = {}
    @contextmanager
    def on(self, node, mat='shop_paint', at=(0, 0, 0)):
        keep = self.bm, self.col
        if node not in self.parts: f = Kit(self.far, {}); self.parts[node] = (f.bm, f.col, V(at), mat)
        self.bm, self.col = self.parts[node][:2]
        yield
        self.bm, self.col = keep
    def glass(self): return self.on('glass', 'glass')
    def glow(self, kind): return self.on('glow_' + kind, 'glow_' + kind)

# ---- flat drawings on a facade
def inside(p, P):
    c = False
    for (x1, y1), (x2, y2) in zip(P, P[1:] + P[:1]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1: c = not c
    return c
def rect(u0, z0, u1, z1): return [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
def punched(s, outline, holes, c, o=0, cuts=()):
    """outline (u, z) with polygon holes, in one net of triangles; cuts: extra lines ('u', x) or ('z', y), more corners for the soft shade"""
    vs, es = [], []
    for P in (outline, *holes): n = len(vs); vs += [V(p) for p in P]; es += [(n + i, n + (i + 1) % len(P)) for i in range(len(P))]
    us, zs = [p[0] for p in outline], [p[1] for p in outline]
    for ax, at in () if s.k.far else cuts: n = len(vs); vs += [V((at, min(zs) - .1)), V((at, max(zs) + .1))] if ax == 'u' else [V((min(us) - .1, at)), V((max(us) + .1, at))]; es.append((n, n + 1))
    co, _, F, *_ = delaunay_2d_cdt(vs, es, [], 0, 1e-5)
    for f in F:
        m = sum((co[i] for i in f), V((0, 0))) / 3; area = (co[f[1]] - co[f[0]]).cross(co[f[2]] - co[f[0]])
        if abs(area) > 1e-7 and inside(m, outline) and not any(inside(m, h) for h in holes): s.k.face([s.p(*co[i], o) for i in (f if area > 0 else f[::-1])], c)
def cheeks(s, P, c, o0, o1=0, skip=()):
    """inner sides of a hole, from o1 (front) back to o0"""
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])):
        if i not in skip: s.k.face((s.p(*a, o1), s.p(*b, o1), s.p(*b, o0), s.p(*a, o0)), c)
def prism(s, P, o0, o1, c, rim=None):
    """outline standing off the facade: face and edge, no back"""
    s.k.face([s.p(*p, o1) for p in P], c)
    if not s.k.far:
        for a, b in zip(P, P[1:] + P[:1]): s.k.face((s.p(*a, o0), s.p(*b, o0), s.p(*b, o1), s.p(*a, o1)), rim or shade(c, .82))
def grow(P, d):
    """counter-clockwise outline moved outwards"""
    out = []
    for i, p in enumerate(P):
        a, p, b = V(P[i - 1]), V(p), V(P[(i + 1) % len(P)]); e, f = (p - a).normalized(), (b - p).normalized(); n = V((e.y + f.y, -e.x - f.x)); out.append(tuple(p + n / max(.45, 1 + e.dot(f)) * d))
    return out
def band(s, P, Q, c, o):
    """flat ring between two outlines with the same number of corners, P inside Q"""
    for i in range(len(P)): j = (i + 1) % len(P); s.k.face([s.p(*q, o) for q in (Q[i], Q[j], P[j], P[i])], c)
def label(k, s, P, o, name='sign'):
    """blank sign: the outline's box is the whole 0..1 UV"""
    with k.on(name, 'sign_face'):
        u0, u1, z0, z1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P); f = k.face([s.p(*p, o) for p in P], (1, 1, 1)); uv = k.bm.loops.layers.uv.verify()
        for l, p in zip(f.loops, P): l[uv].uv = ((p[0] - u0) / (u1 - u0), (p[1] - z0) / (z1 - z0))
def behind(s, t):
    """the same wall seen from the other side, t metres further in; u changes sign"""
    return Side(s.k, s.p(0, 0, -t), -s.r)
mirror = lambda P: [(-u, z) for u, z in P[::-1]]

def cloud(u, z, w, h=None, far=False):
    """three puffs on a flat foot; u, z = middle of the foot"""
    h = h or w * .60; out = []
    if far: return [(u + x * w, z + y * h) for x, y in ((-.42, 0), (.42, 0), (.5, .36), (.26, .64), (0, 1), (-.28, .60), (-.5, .30))]
    for cx, cy, r, A in ((.36, .25, .23, (-90, -30, 35, 110)), (-.01, .42, .31, (25, 68, 112, 155)), (-.37, .23, .21, (75, 140, 205, 270))):
        for a in A: a = math.radians(a); out.append((u + (cx + r * math.cos(a)) * w / 1.17, z + (cy + r * math.sin(a) - .02) * h / .70))
    return out
def star(k, s, u, z, r, c, o=.02, lift=.05, turn=0):
    """five points, raised in the middle"""
    P = [(u + q * math.sin(a), z + q * math.cos(a)) for i in range(10) for q, a in ((r if i % 2 == 0 else r * .5, -(i * math.pi / 5 + turn)),)]
    if k.far: return k.face([s.p(*p, o + .01) for p in (P if r > .15 else [(u + 1.0 * r * a, z + 1.0 * r * b) for a, b in ((-.8, .35), (0, -.85), (.8, .35), (0, 1))])], c)
    for a, b in zip(P, P[1:] + P[:1]): k.face((s.p(*a, o), s.p(*b, o), s.p(u, z, o + lift)), c)

class Bend:
    """a wall along a bent line on the ground, P from left to right when you look at it; o outwards, i = corner number"""
    def __init__(self, k, P):
        self.k, self.P = k, [V(p) for p in P]; E = [(b - a).normalized() for a, b in zip(self.P, self.P[1:])]; self.N = []
        for i in range(len(P)):
            a, b = E[max(0, i - 1)], E[min(i, len(E) - 1)]; n = V((a.y + b.y, -a.x - b.x)); self.N.append(n / (1 + a.dot(b)))
    def p(self, i, z, o=0): q = self.P[i] + self.N[i] * o; return V((q.x, q.y, z))
    def strip(self, I, z0, z1, c, o=0, back=False, o1=None):
        for a, b in zip(I, I[1:]): f = (self.p(a, z0, o), self.p(b, z0, o), self.p(b, z1, o if o1 is None else o1), self.p(a, z1, o if o1 is None else o1)); self.k.face(f[::-1] if back else f, c)
    def ledge(self, I, z, o0, o1, c, up=True):
        for a, b in zip(I, I[1:]): f = (self.p(a, z, o1), self.p(b, z, o1), self.p(b, z, o0), self.p(a, z, o0)); self.k.face(f if up else f[::-1], c)
    def bar(self, I, z0, z1, o0, o1, c, skip=''):
        """rail along the line; skip: f front, b back, t top, d down"""
        if 'f' not in skip: self.strip(I, z0, z1, c, o1)
        if 'b' not in skip: self.strip(I, z0, z1, shade(c, .9), o0, True)
        if 't' not in skip: self.ledge(I, z1, o0, o1, shade(c, 1.06))
        if 'd' not in skip: self.ledge(I, z0, o0, o1, shade(c, .7), False)
    def post(self, i, z0, z1, w, o0, o1, c, skip=''):
        n = self.N[i].normalized(); t = V((-n.y, n.x)); q = lambda a, o, z: V((*(self.P[i] + t * a + n * o), z)); h = w / 2
        for x, f in dict(f=((-h, o1), (h, o1)), b=((h, o0), (-h, o0)), l=((-h, o0), (-h, o1)), r=((h, o1), (h, o0))).items():
            if x not in skip: self.k.face((q(*f[0], z0), q(*f[1], z0), q(*f[1], z1), q(*f[0], z1)), c if x in 'fb' else shade(c, .85))
def bend(c, r, a0, a1, n): return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

# ---- parts both shops use
def crown(k, hx_, hy, z0, z1, deck, out, t, c, top, inner, roof):
    """cap round the roof edge, the inside of the parapet and the roof itself"""
    q = lambda d, z: [V((a * (hx_ + d), b * (hy + d), z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    A, B, C, D, E, F = q(0, z0), q(out, z0), q(out, z1), q(-t, z1), q(-t, deck), q(0, z0)
    for i in range(4):
        j = (i + 1) % 4
        for P, Q, col in (() if k.far else ((A, B, shade(c, .3)),)) + ((B, C, c), (C, D, top), (D, E, inner)): k.face((P[i], P[j], Q[j], Q[i]), col)
    k.face(E, roof)
def belt(k, hx_, hy, z0, z1, out, c):
    q = lambda d, z: [V((a * (hx_ + d), b * (hy + d), z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; R = (q(0, z0), q(out, z0), q(out, z1), q(0, z1))
    for A, B, col in list(zip(R, R[1:], (shade(c, .3), c, shade(c, 1.08))))[int(k.far):]:
        for i in range(4): j = (i + 1) % 4; k.face((A[i], A[j], B[j], B[i]), col)
def awning(k, s, u0, u1, z0, z1, out, hem, n, cols, flare=.0):
    """striped canvas with a round hem, seen from above and from below"""
    p = s.p; f = flare
    for i in range(n):
        c = cols[i % 2]; g = lambda t, o: u0 + (u1 - u0) * t / n + (t / n * 2 - 1) * f * o; a, b, m, w = g(i, 0), g(i + 1, 0), g(i, 1), g(i + 1, 1)
        k.face((p(m, z1, out), p(w, z1, out), p(b, z0, .01), p(a, z0, .01)), c)
        if k.far: continue
        H = [(m, z1), (m, z1 - hem * .55)] + [(m + (w - m) * t, z1 - hem * v) for t, v in ((.15, .84), (.5, 1), (.85, .84))] + [(w, z1 - hem * .55), (w, z1)]
        k.face([p(*q, out + .004) for q in H], shade(c, .93))
        k.face([p(*q, out - .004) for q in H[::-1]], shade(c, .62))
    if k.far: s.rect(u0 - f, z1 - hem * .75, u1 + f, z1, [(a + b) / 2 * .93 for a, b in zip(*cols)], out)
    k.face((p(u0, z0 - .03, .01), p(u1, z0 - .03, .01), p(u1 + f, z1 - .005, out), p(u0 - f, z1 - .005, out)), shade(cols[1], .58))
    for u, d in ((u0, -f), (u1, f)):
        T = [p(u, z0, .01), p(u + d, z1, out), p(u, z1, .01)]; T = T[::-1] if u == u0 else T; k.face(T, shade(cols[0], .85)); k.face([q + s.r * (.006 if u == u0 else -.006) for q in T[::-1]], shade(cols[0], .55))
def box(k, x, y, z, w, d, h, c, top=None, bottom=False): block(k, x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + h, c, top, bottom)
def stool(k, x, y, h, seat, leg):
    if k.far: return block(k, x - .13, y - .13, h - .06, x + .13, y + .13, h, seat) or block(k, x - .07, y - .07, 0, x + .07, y + .07, h - .06, leg)
    lathe(k, [(.150, h - .05), (.155, h)], [seat], 8, (x, y))
    for i in range(4): a = (i + .5) * math.pi / 2; c, s = math.cos(a), math.sin(a); sweep(k, [(x + c * .165, y + s * .165, 0), (x + c * .10, y + s * .10, h - .05)], .017, leg, 3, (-s, c, 0))
def table(k, x, y, r, h, top, leg):
    if k.far: lathe(k, [(r, h - .05), (r, h)], [top], 6, (x, y)); return lathe(k, [(.15, 0), (.03, h)], [leg], 3, (x, y), False)
    lathe(k, [(r * .97, h - .05), (r, h)], [top], 12, (x, y))
    lathe(k, [(.17, 0), (.15, .035), (.035, .07), (.035, h - .05)], [leg] * 3, 6, (x, y), False)
def pot(k, x, y, s, c, n=8, z=0):
    """pot plant; near: every leaf also has an underside"""
    if k.far: lathe(k, [(.11 * s, z), (.15 * s, z + .28 * s)], [c], 4, (x, y))
    else:
        tmp = Kit(False, {}); plant(tmp, 0, 0, s, c, n); o = V((x, y, z))
        for f in tmp.bm.faces:
            f.normal_update(); P = [v.co + o for v in f.verts]; col = f.loops[0][tmp.col][:3]; k.face(P, col)
            if f.calc_center_median().z > .30 * s: k.face([p - f.normal * .004 for p in P[::-1]], shade(col, .7))
        return tmp.bm.free()
    g = hx('4f8f45')
    for i in range(4): a = i * math.pi / 2 + .5; d, t = V((math.cos(a), math.sin(a), 0)) * s, V((-math.sin(a), math.cos(a), 0)) * .11 * s; b = V((x, y, .28 * s)); m = b + d * .16 + V((0, 0, .32 * s)); k.face((b, m + t, b + d * .34 + V((0, 0, .36 * s)), m - t), shade(g, (1, .8)[i % 2])); k.face((b, m - t, b + d * .34 + V((0, 0, .36 * s)), m + t), shade(g, .6))
def pendant(k, x, y, z, top, c, r=.13, n=7):
    """lit globe on a rod, hanging from the ceiling"""
    if k.far:
        with k.glow('lamp'): lathe(k, [(.001, z - r), (r, z), (.001, z + r)], [(1, 1, 1)] * 2, 4, (x, y), False)
        return k.tube((x, y, z + r * .8), (x, y, top), .012, .012, c, 3, False)
    lathe(k, [(.001, top - .045), (.055, top - .025), (.055, top)], [c] * 2, 5, (x, y), False); k.tube((x, y, z + r), (x, y, top - .02), .01, .01, c, 3, False); lathe(k, [(r * .55, z + r * .75), (.02, z + r * 1.35)], [c], n, (x, y))
    with k.glow('lamp'): lathe(k, [(.001, z - r), (r * .72, z - r * .7), (r, z), (r * .55, z + r * .8)], [(1, 1, 1)] * 3, n, (x, y), False)
def cake(k, x, y, z, r, h, c, top, kind=0):
    """big shapes only: 0 round with icing and a berry, 1 loaf, 2 flat tart"""
    if k.far: return box(k, x, y, z, r * 1.7, r * 1.7, h, c, top)
    if kind == 1: box(k, x, y, z, r * 2.1, r * 1.5, h * .6, c); box(k, x, y, z + h * .6, r * 1.9, r * 1.3, h * .3, top); return
    if kind == 2: lathe(k, [(r * .8, z), (r, z + h * .45)], [c], 8, (x, y), False); lathe(k, [(r, z + h * .45), (r * .5, z + h * .68)], [top], 8, (x, y)); return
    lathe(k, [(r, z), (r, z + h * .55), (r * .96, z + h)], [c, top], 8, (x, y)); lathe(k, [(r * .24, z + h), (0, z + h * 1.45)], [BERRY], 4, (x, y))

# ======== dessert shop: 5.0 x 6.0 x 4.0
CREAM, CREAM_IN, MINT, MINT_D, IVORY = hx('f6ead0'), hx('ffe3a6'), hx('98d6b6'), hx('66ab8d'), hx('faf5e4')
TILE_G, TILE_W, WOOD, WOOD_D, IRON, DUCT = hx('8fcbac'), hx('f8f3e0'), hx('b9834f'), hx('7d5233'), hx('4a423d'), hx('aeb3b4')
POT, BERRY, CHOC, PINK, LEMON, CARAMEL, TIN = hx('c4754b'), hx('c8433f'), hx('7a4a30'), hx('f0a9ab'), hx('f3d774'), hx('cf8a46'), hx('b6babb')
D_HW, D_YF, D_YB, D_T = 2.5, -3.0, 3.0, .15
D_HEAD, D_SILL, D_CEIL = 2.5, .84, 2.78
D_WIN = rect(.95, 1.30, 1.75, 2.25)                                  # side window: y, z
def bay(k): return Bend(k, [(-1.98 + 1.74 * i / 9, D_YF) for i in range(9)] + bend((-.24, D_YF + .64), .64, -90, 0, 5))
BAY = [0, 9, 10, 11, 12, 13, 14]
def dessert_shell(k):
    F, R, B, L = sides(k, D_HW, D_YF, D_YB); far = k.far; wallcut = [('z', .62), ('z', 2.87)]
    punched(F, rect(-D_HW, 0, D_HW, 3.84), [rect(-1.98, 0, 1.97, D_HEAD)], CREAM, 0, [('z', 2.87)])
    punched(R, rect(D_YF, 0, D_YB, 3.84), [D_WIN], CREAM, 0, wallcut + [('u', -1), ('u', .6), ('u', 2.1)]); cheeks(R, D_WIN, shade(CREAM, .85), -D_T)
    for s, w in ((L, 3.0), (B, 2.5)): punched(s, rect(-w, 0, w, 3.84), [], CREAM, 0, wallcut + [('u', -1), ('u', 1)])
    crown(k, D_HW, D_YB, 3.82, 4.0, 3.55, .08, .24, MINT, IVORY, shade(CREAM, .92), hx('cfcabb')); belt(k, D_HW, D_YB, 2.87, 3.05, .08, MINT)
    # lining, floor, ceiling
    i = D_T; CREAM_IN = shade(globals()['CREAM_IN'], 1.35); x, y0, y1 = D_HW - i, D_YF + i, D_YB - i
    flat(k, -x, D_YF, x, y1, .012, IVORY); flat(k, -x, D_YF + .05, x, y1, D_CEIL, shade(CREAM_IN, .8), False)
    for s, w, holes in ((behind(R, i), y1, [mirror(D_WIN)]), (behind(L, i), y1, []), (behind(B, i), x, [])): punched(s, rect(-w, 0, w, D_CEIL), holes, CREAM_IN, 0, [('z', 1.3), ('u', 0)])
    J = behind(F, i); J.rect(1.98, 0, x, D_CEIL, CREAM_IN); J.rect(-x, 0, -1.97, D_CEIL, CREAM_IN)
    # shop front: bay, recessed door, slanted sidelight
    b = bay(k); BAY = (0, 9, 11, 14) if far else globals()['BAY']; d = Bend(k, [(.40, -2.30), (1.36, -2.30)]); e = Bend(k, [(1.36, -2.30), (1.97, D_YF + .03)]); all_ = range(15)
    head = Bend(k, [b.P[i] for i in BAY] + [(.40, -2.30), (1.36, -2.30), (1.97, D_YF + .03)]); head.strip(range(len(head.P)), D_HEAD, D_CEIL, shade(CREAM_IN, .9), -.08, True)      # above the glass, inside
    k.face([V((*p, D_HEAD)) for p in [tuple(q) for q in (b.P[9:] if not far else [b.P[i] for i in BAY[1:]])] + [(.40, -2.30), (1.36, -2.30), (1.97, D_YF + .03), (1.97, D_YF)]], shade(CREAM, .78))       # soffit over the step
    cheeks(F, rect(-1.98, 0, 1.97, D_CEIL), shade(CREAM, .85), -D_T, 0, (0, 2)); b.ledge(BAY, D_HEAD - .002, -.16, -.02, MINT_D, False) if not far else None
    b.strip(BAY, 0, .12, MINT_D, .03); b.ledge(BAY, .12, 0, .03, MINT)
    if far: b.strip(BAY, .12, .74, [(p + q) / 2 for p, q in zip(TILE_G, TILE_W)])
    else:
        for c in range(14):
            for r in range(3): b.strip((c, c + 1), .12 + r * .62 / 3, .12 + (r + 1) * .62 / 3, (TILE_G, TILE_W)[(c + r) % 2])
    b.strip(BAY, 0, .74, shade(CREAM_IN, .85), -.10, True); b.bar(BAY, .74, D_SILL, -.10, .05, MINT, 'bd' if far else '')
    b.bar(BAY, 2.40, D_HEAD, -.08, .02, MINT_D, 'tbd' if far else 't')
    for q, w in ((0, .09), (8, .06), (14, .09)): b.post(q, D_SILL if q == 8 else 0, D_HEAD, w, -.09, {0: .04, 8: .03, 14: .06}[q], MINT, 'b' if far else '')
    if not far: b.bar(BAY, 2.00, 2.05, -.05, .02, MINT)
    S = Side(k, (0, -2.30, 0), (1, 0, 0)); leaf, pane = rect(.47, .03, 1.29, 2.05), rect(.61, .84, 1.15, 1.92)
    for a, c in ((.40, .47), (1.29, 1.36)): S.box(a, 0, c, D_HEAD, -.08, .03, MINT, 'td')
    S.box(.47, 2.05, 1.29, 2.12, -.08, .03, MINT, 'lr'); S.box(.47, 2.44, 1.29, D_HEAD, -.08, .02, MINT, 'lrt')
    punched(S, leaf, [pane], shade(MINT, .9), -.02); punched(behind(S, .06), mirror(leaf), [mirror(pane)], shade(MINT, .9)); cheeks(S, pane, MINT_D, -.06, -.02)
    e.strip((0, 1), 0, D_SILL - .1, MINT); e.strip((0, 1), 0, D_SILL - .1, shade(CREAM_IN, .85), -.06, True); e.bar((0, 1), D_SILL - .1, D_SILL, -.06, .03, MINT); e.bar((0, 1), 2.42, D_HEAD, -.06, .02, MINT, 't'); e.post(1, 0, D_HEAD, .10, -.08, .05, MINT)
    if not far:
        S.box(.62, .16, 1.14, .68, -.02, .0, MINT_D); S.box(.66, .20, 1.10, .64, .0, .008, MINT); S.box(.50, .98, .545, 1.26, -.02, .035, hx('b98a4c')); e.bar((0, 1), 2.05, 2.11, -.05, .02, MINT); e.strip((0, 1), .12, .60, MINT_D, .004)
        for a, c in ((.45, -2.75), (.77, -2.43), (.77, -3.0 + .01), (1.09, -2.75), (1.41, -3.0 + .01)):                # green tiles on the step
            if c > -2.5: flat(k, a, c, a + .32, -2.30, .018, TILE_G)
            else: flat(k, a, c, a + .32, c + (.32 if c > -2.9 else .24), .018, TILE_G)
    if not far: e.post(0, 0, D_HEAD, .11, -.11, .02, MINT)
    with k.glass():
        b.strip(BAY, D_SILL, 2.40, (1, 1, 1), -.02); k.face([S.p(*q, -.04) for q in pane], (1, 1, 1)); S.rect(.47, 2.12, 1.29, 2.44, (1, 1, 1), -.02); e.strip((0, 1), D_SILL, 2.42, (1, 1, 1), -.02); k.face([R.p(*q, -.08) for q in D_WIN], (1, 1, 1))
    awning(k, F, -2.16, 2.16, 2.86, 2.50, .92, .24, 17, (MINT, IVORY), .05)
    F.box(-1.72, 3.13, 1.72, 3.74, 0, .06, MINT_D, 'b'); F.box(-1.66, 3.19, 1.66, 3.68, .06, .075, MINT, 'b') if not far else None; label(k, F, rect(-1.60, 3.25, 1.60, 3.62), .082)
    # tiled foot of the walls
    def foot(s, u0, u1):
        t0, t1 = u0 + .020, u1 - .020; s.rect(t0, .10, t1, .60, TILE_W if not far else [(p + q) / 2 for p, q in zip(TILE_G, TILE_W)], .012); s.box(u0, 0, u1, .10, 0, .035, MINT_D, 'bdlrt' if far else 'bdlr'); s.box(u0, .60, u1, .68, 0, .035, MINT, 'bdlrt' if far else 'bdlr')
        n, m = round((u1 - u0) / .25), 2
        for a in () if far else range(n):
            for r in range(m):
                if (a + r) % 2 == 0: s.rect(t0 + (t1 - t0) * a / n, .10 + .25 * r, t0 + (t1 - t0) * (a + 1) / n, .10 + .25 * (r + 1), TILE_G, .017)
    foot(F, -D_HW - .035, -2.0); foot(F, 2.0, D_HW + .035); foot(R, D_YF - .035, D_YB + .035); foot(L, -D_YB - .035, -D_YF + .035); foot(B, -D_HW - .035, 1.0); foot(B, 1.9, D_HW + .035)
    # lanterns
    for u in (-2.24, 2.24): lantern(k, F, u, 1.98)
    # right side: window with shutters, meter box; back: door, pipe
    if not far:
        cu = 1.35; G = hx('a7b58a')
        for z in (1.30, 1.60, 1.90, 2.21): R.box(.95, z, 1.75, z + .04, -.10, -.05, G, 'lr')
        for u in (.95, cu - .02, 1.71): R.box(u, 1.30, u + .04, 2.25, -.10, -.045, G, 'td')
        for a, c in ((.52, .93), (1.77, 2.18)): R.box(a, 1.28, c, 2.27, 0, .045, MINT_D); R.box(a + .06, 1.34, c - .06, 2.21, .045, .055, shade(MINT_D, .8))
        R.box(-1.88, .86, -1.58, 1.34, .04, .18, DUCT, ''); R.box(-1.76, 0, -1.70, .86, .08, .14, shade(DUCT, .8), 'td'); R.rect(-1.82, 1.10, -1.64, 1.26, shade(DUCT, .55), .186)
        B.box(1.03, 0, 1.87, 2.06, 0, .05, MINT_D); B.box(1.10, .04, 1.80, 1.99, .05, .06, hx('b9b8ad')); B.box(1.70, .95, 1.74, 1.07, .06, .11, IRON); sweep(k, [B.p(-2.1, 2.86, .07), B.p(-2.1, .03, .07)], .045, CREAM, 5, B.n)
    for u0, u1, z0, z1 in ((.88, 1.82, 1.22, 1.30), (.88, 1.82, 2.25, 2.35)): R.box(u0, z0, u1, z1, 0, .09, IVORY, 'bd' if far else 'b')
    # roof
    aircon(k, Side(k, (0, 2.1, 0), (1, 0, 0)), -1.72, 3.66, .9, .66, .34, hx('dcd8cc'))
    for u in () if far else (-1.6, -1.0): box(k, u, 1.88, 3.55, .10, .44, .10, IRON)
    sweep(k, [(-1.75, -1.2, 3.54), (-1.75, -1.2, 3.88), (-1.64, -1.2, 4.05), (-1.30, -1.2, 4.10)][::3 if far else 1], .19, DUCT, 4, (0, 1, 0), True)
    H = Side(k, (1.02, 0, 0), (0, -1, 0)); prism(H, [(.1, 3.54), (1.0, 3.54), (.72, 4.18), (.1, 4.18)], -.66, 0, DUCT, shade(DUCT, 1.08)); prism(behind(H, .66), mirror([(.1, 3.54), (1.0, 3.54), (.72, 4.18), (.1, 4.18)]), 0, 0, DUCT, DUCT)
    if far: k.face([H.p(u, z, o) for u, z, o in ((1.0, 3.54, 0), (1.0, 3.54, -.66), (.72, 4.18, -.66), (.72, 4.18, 0))], DUCT); k.face([H.p(u, 4.18, o) for u, o in ((.72, 0), (.72, -.66), (.1, -.66), (.1, 0))], shade(DUCT, 1.08))
    with k.on('outdoor'):
        table(k, -1.35, -3.72, .36, .72, WOOD, IRON)
        for x in () if far else (-1.92, -.78): stool(k, x, -3.72, .46, WOOD, WOOD_D)
        pot(k, -2.25, -3.28, .95, POT); pot(k, 2.27, -3.28, .85, POT); pot(k, 1.66, -2.95, 1.1, POT) if not far else None
def lantern(k, s, u, z):
    p = s.p; x, y, _ = p(u, 0, .17); n = 4 if k.far else 6
    with k.glow('lamp'): lathe(k, [(.050, z - .13), (.085, z + .10)], [(1, 1, 1)], n, (x, y), False)
    if k.far: lathe(k, [(.11, z + .10), (0, z + .26)], [IRON], 4, (x, y)); return
    lathe(k, [(0.001, z - .20), (.058, z - .13), (.058, z - .12)], [IRON] * 2, n, (x, y)); lathe(k, [(.001, z + .10), (.115, z + .10), (.045, z + .19), (.045, z + .21), (0, z + .25)], [IRON] * 4, n, (x, y))
    s.box(u - .035, z + .02, u + .035, z + .24, 0, .025, IRON); sweep(k, [p(u, z + .06, .02), p(u, z + .30, .07), p(u, z + .33, .14), p(u, z + .23, .17)], .012, IRON, 3, s.r)

def dessert_interior(k):
    far = k.far; x0, x1, y0, y1 = -D_HW + D_T, D_HW - D_T, D_YF + D_T, D_YB - D_T; W = (1, 1, 1)
    nx, ny = (0, 0) if far else (12, 13); tx, ty = (x1 - x0) / 12, (y1 + 2.22) / 13; flat(k, x0, -2.22, x1, y1, .020, IVORY if not far else [(p + q) / 2 for p, q in zip(TILE_G, IVORY)])
    for a in range(nx):
        for c in range(ny):
            if (a + c) % 2: flat(k, x0 + a * tx, -2.22 + c * ty, x0 + (a + 1) * tx, -2.22 + (c + 1) * ty, .026, TILE_G)
    # cakes in the bay window: bench and two shelves that follow the glass
    b = bay(k); I = (0, 9, 11, 13) if far else BAY; b.ledge(I, .80, -.52, -.10, IVORY); b.strip(I, 0, .80, MINT, -.52, True); k.face([b.p(I[-1], z, o) for z, o in ((0, -.10), (0, -.52), (.80, -.52), (.80, -.10))], MINT)
    for z in (1.20, 1.60): b.bar(I, z, z + .025, -.44, -.12, hx('e9d9b4'), 'bd' if far else ''); k.face([b.p(I[-1], q, o) for q, o in ((z, -.12), (z, -.44), (z + .025, -.44), (z + .025, -.12))], hx('e9d9b4')) if not far else None
    if not far:
        for q in (0, 4, 8, 11): b.post(q, .80, 1.62, .03, -.45, -.41, hx('b98a4c'))
    with k.glow('case'): b.bar((0, 9, 11, 14) if far else BAY, 2.36, 2.40, -.16, -.08, W, 't'); [b.ledge((0, 9), z - .004, -.36, -.30, W, False) for z in (1.20, 1.60) if not far]
    sorts = [(PINK, IVORY, 0), (LEMON, IVORY, 0), (CHOC, CARAMEL, 1), (CARAMEL, PINK, 2), (IVORY, LEMON, 0), (CHOC, IVORY, 0), (PINK, BERRY, 2), (CARAMEL, LEMON, 1), (IVORY, PINK, 0)]
    for j, z in enumerate((.80, 1.225, 1.625)):
        for m, u in enumerate((.18, .52) if far else (.12, .30, .47, .66)): q = V((-1.98 + 1.74 * u * 1.28, D_YF + .29)); c, t, kind = sorts[(m * 2 + j * 4) % 9]; cake(k, q.x, q.y, z, .135, .17 + .03 * ((m + j) % 2), c, t, kind)
        if not far: c, t, kind = sorts[(j * 3 + 1) % 9]; cake(k, .03, -2.52, z, .12, .17, c, t, kind)
    # curved counter with its glass front
    w = Bend(k, [(x0, -1.62), (-1.15, -1.62)] + bend((-1.15, -.87), .75, -90, 0, 3 if far else 6) + [(-.40, .62)]); n = len(w.P); A = range(n)
    w.strip(A, .02, .10, MINT_D, -.03); w.strip(A, .10, .50, MINT); w.bar(A, .50, .56, -.60, .03, IVORY, 'bd'); w.bar(A, 1.14, 1.18, -.60, -.46, MINT, 'b'); w.strip(A, .0, 1.18, shade(MINT, .8), -.60, True); w.strip(A, .56, 1.15, IVORY, -.58)
    with k.glass(): w.strip(A, .56, 1.15, W, .0, False, -.20); w.ledge(A, 1.15, -.46, -.20, W)
    with k.glow('case'): w.ledge(A, 1.13, -.56, -.48, W, False)
    e = [w.p(n - 1, z, o) for z, o in ((0, 0), (.56, 0), (1.18, -.20), (1.18, -.60), (0, -.60))]; k.face(e[::-1], MINT); k.face([q - V((0, .02, 0)) for q in (e[2], e[3], e[4] + V((0, 0, .56)), e[1])], IVORY) if not far else None
    for j, (u, v) in enumerate(((-2.1, -1.36), (-1.70, -1.36), (-1.28, -1.36), (-.86, -1.16), (-.70, -.72), (-.70, -.28), (-.70, .16))[::3 if far else 1]): c, t, kind = sorts[(j * 2 + 1) % 9]; cake(k, u, v, .56, .145, .18, c, t, kind)
    # service counter on the right, kitchen behind it
    box(k, 1.50, .55, .02, 1.70, .52, .90, MINT); box(k, 1.47, .55, .92, 1.76, .60, .05, IVORY); box(k, 1.0, .58, .97, .34, .32, .14, hx('8d9294')); box(k, 1.0, .68, 1.11, .28, .05, .16, IRON)
    box(k, .95, 2.56, .02, 1.25, .56, .84, hx('cfc8b6')); box(k, .95, 2.56, .86, 1.29, .60, .05, IVORY) if not far else None; box(k, 2.05, 1.62, .02, .58, 1.10, .84, hx('cfc8b6')); box(k, 2.05, 1.62, .86, .60, 1.14, .05, IVORY) if not far else None; box(k, 1.99, 2.52, .02, .66, .62, 1.72, TIN)
    K = Side(k, (0, y1, 0), (1, 0, 0)); E = Side(k, (x0, 0, 0), (0, 1, 0))
    for z in (1.50,) if far else (1.50, 1.86): K.box(.35, z, 1.55, z + .04, 0, .26, WOOD)
    box(k, x0 + .21, 1.55, .02, .42, 1.15, 1.85, WOOD, WOOD_D); box(k, x0 + .19, .0, .02, .38, 1.25, 1.0, WOOD)
    K.box(-2.0, .0, -1.14, 2.08, 0, .05, MINT_D); K.box(-1.92, .02, -1.22, 2.0, .05, .06, hx('b9b8ad'), 'btdlr' if far else 'b')
    table(k, 1.84, -1.52, .33, .72, WOOD, IRON); table(k, 1.88, -.38, .33, .72, WOOD, IRON)
    for x, y in () if far else ((1.36, -1.52), (1.84, -1.02), (1.40, -.38), (1.90, -2.03)): stool(k, x, y, .46, WOOD, WOOD_D)
    if not far:
        box(k, .62, 2.58, .91, .30, .24, .18, TIN); box(k, 1.35, 2.50, .912, .40, .30, .006, shade(TIN, .6)); box(k, 2.05, 1.62, .912, .40, .46, .006, shade(TIN, .55)); sweep(k, [(2.27, 1.62, .91), (2.27, 1.62, 1.14), (2.12, 1.62, 1.12)], .014, TIN, 4, (0, 1, 0))
        k.face([V((1.655, 2.52 + a, z)) for a, z in ((.31, 1.2), (-.31, 1.2), (-.31, 1.216), (.31, 1.216))], shade(TIN, .5)); box(k, 1.645, 2.30, .75, .02, .03, .30, shade(TIN, .5))
        for u in (.68, 1.23): k.face([V((u + a, 2.277, z)) for a, z in ((-.24, .12), (.24, .12), (.24, .78), (-.24, .78))], hx('b9b19d'))
        for i, u in enumerate((.50, .72, .94, 1.16, 1.38)):
            for z in (1.54, 1.90):
                if (i + int(z * 2)) % 3: lathe(k, [(.055, z), (.06, z + .15)], [(CARAMEL, PINK, IVORY)[i % 3]], 6, (u, y1 - .14))
        for z in (.55, 1.0, 1.45): k.face([E.p(u, v, .425) for u, v in ((1.03, z), (2.07, z), (2.07, z + .36), (1.03, z + .36))], WOOD_D)
        for z in (.10, .55): k.face([E.p(u, v, .385) for u, v in ((-.57, z), (.57, z), (.57, z + .38), (-.57, z + .38))], WOOD_D)
        box(k, -.45, 2.62, .02, .85, .42, .72, WOOD); k.face([K.p(u, v, .445) for u, v in ((-.82, .12), (-.08, .12), (-.08, .62), (-.82, .62))], WOOD_D)
        c = [(-.45 + .20 * math.cos(a), 2.12 + .20 * math.sin(a)) for a in (i * math.tau / 10 for i in range(10))]; prism(K, c, 0, .04, MINT_D); k.face([K.p(-.45 + (u + .45) * .82, 2.12 + (z - 2.12) * .82, .045) for u, z in c], IVORY)
        for p, q in (((-.45, 2.12), (-.45, 2.24)), ((-.45, 2.12), (-.37, 2.09))): d = (V(q) - V(p)).normalized() * .01; k.face([K.p(*v, .05) for v in ((p[0] + d.y, p[1] - d.x), (q[0] + d.y, q[1] - d.x), (q[0] - d.y, q[1] + d.x), (p[0] - d.y, p[1] + d.x))], IRON)
        pot(k, -.70, 2.62, .55, POT, 4, .74); pot(k, 2.10, .55, .5, POT, 4, .97)
    for x, y in ((-1.35, -.55), (1.05, -.95)) + (() if far else ((.35, 1.55),)): pendant(k, x, y, 2.18, D_CEIL, hx('b98a4c'), .14, 7)
def dessert_sidewalk(k): slab(k, -2.75, -4.15, 2.95, 3.2, .95)

# ======== ice cream shop: 4.5 x 5.0 x 4.0
ROSE, ROSE_L, ROSE_D, SKY, SKY_D, STEEL = hx('f7b0c4'), hx('f9dadd'), hx('e291a9'), hx('b8e1f2'), hx('98b7d0'), hx('b3c5d3')
SNOW, LILAC, GOLD, WAFFLE, WAFFLE_D, ICE_P, ICE_B = hx('fafafc'), hx('c6c0e6'), hx('f2cf73'), hx('ecb56f'), hx('d9984f'), hx('f9c3dc'), hx('c3e6f7')
I_HW, I_YF, I_YB, I_T, I_CEIL, I_DECK = 2.25, -2.5, 2.5, .15, 2.85, 3.58
I_OPEN = rect(-1.82, .90, 1.82, 2.62); I_DOOR = (-1.72, -.74); I_PANE = rect(-1.56, 1.12, -.90, 1.94)
def cloud_window(far=False): return cloud(1.02, 1.20, 1.52, 1.02, far)
def icecream_shell(k):
    F, R, B, L = sides(k, I_HW, I_YF, I_YB); far = k.far; w1, W = cloud_window(far), (1, 1, 1); wc = [('z', .84), ('z', 2.93)]
    punched(F, rect(-I_HW, 0, I_HW, 3.84), [I_OPEN], ROSE_L, 0, wc); punched(R, rect(I_YF, 0, I_YB, 3.84), [w1, I_PANE], ROSE_L, 0, wc + [('u', 0)])
    for s, w in ((L, 2.5), (B, 2.25)): punched(s, rect(-w, 0, w, 3.84), [], ROSE_L, 0, wc + [('u', 0)])
    for s, w in ((F, I_HW), (R, I_YB), (B, I_HW), (L, I_YB)): s.rect(-w - .012, 3.10, w + .012, 3.82, SKY, .012)
    crown(k, I_HW, I_YB, 3.82, 4.0, I_DECK, .08, .24, ROSE, ROSE, shade(ROSE, .9), hx('c3e3ef')); belt(k, I_HW, I_YB, 2.93, 3.12, .08, ROSE)
    # lining
    i = I_T; x, y = I_HW - i, I_YB - i; PINK_IN = shade(ROSE_L, 1.3); flat(k, -x, -y, x, y, .012, ROSE_L); flat(k, -x, -y, x, y, I_CEIL, shade(LILAC, .85), False)
    for s, w, holes in ((behind(F, i), x, [mirror(I_OPEN)]), (behind(R, i), y, [mirror(w1), mirror(I_PANE)]), (behind(L, i), y, []), (behind(B, i), x, [])): punched(s, rect(-w, 0, w, I_CEIL), holes, PINK_IN, 0, [('z', 1.3), ('u', 0)])
    cheeks(F, I_OPEN, shade(STEEL, .9), -i, 0, (0,)); cheeks(R, w1, GOLD, -i, .05); cheeks(R, I_PANE, STEEL, -i, .03)
    # boarded foot, rails
    def foot(s, u0, u1):
        s.rect(u0 + .032, .16, u1 - .032, .76, ROSE, .018); s.box(u0, 0, u1, .16, 0, .05, SKY_D, 'bdlrt' if far else 'bdlr'); s.box(u0, .76, u1, .84, 0, .05, SKY_D, 'bdlrt' if far else 'bdlr')
        for a in () if far else range(1, round((u1 - u0) / .19)): u = u0 + (u1 - u0) * a / round((u1 - u0) / .19); s.rect(u - .008, .16, u + .008, .76, ROSE_D, .023)
    foot(F, -I_HW - .05, I_HW + .05); foot(R, I_YF - .05, I_DOOR[0] - .08); foot(R, I_DOOR[1] + .08, I_YB + .05); foot(L, -I_YB - .05, -I_YF + .05); foot(B, -I_HW - .05, .85); foot(B, 1.85, I_HW + .05)
    F.box(-1.94, .80, 1.94, .90, -i - .02, .30, hx('cfe4ee'), 'b' if far else '')
    # serving window: two fixed panes, the middle is open
    for a, c in ((-1.82, -1.74), (1.74, 1.82)): F.box(a, .90, c, 2.62, -.12, .03, STEEL, 'td')
    for a, c in ((-1.74, -.84), (.84, 1.74)):
        if not far:
            for u in (a, c - .07): F.box(u, .90, u + .07, 2.56, -.10, -.03, SNOW, 'td')
            F.box(a, .90, c, .98, -.10, -.025, SNOW, 'lrd')
        with k.glass(): F.rect(a, .90, c, 2.56, W, -.065)
    F.box(-1.82, 2.54, 1.82, 2.62, -.12, .03, STEEL, 'lrt')
    awning(k, F, -1.96, 1.96, 2.92, 2.50, .92, .26, 13, (ROSE, SKY), .05)
    O = lambda a, b, c, d, e: [(a + e, b), (c - e, b), (c, b + e), (c, d - e), (c - e, d), (a + e, d), (a, d - e), (a, b + e)]
    prism(F, O(-1.24, 3.03, 1.24, 3.93, .14), .0, .11, SKY_D); prism(F, O(-1.18, 3.09, 1.18, 3.87, .12), .11, .125, hx('cfe4ee')) if not far else None; label(k, F, O(-1.10, 3.17, 1.10, 3.79, .10), .132)
    # side door and cloud window on the right, blank back door
    a, b = I_DOOR; leaf = rect(a + .0, .04, b, 2.10); punched(R, leaf, [I_PANE], ROSE, .03, [])
    for u0, z0, u1, z1 in ((a - .09, 0, a, 2.19), (b, 0, b + .09, 2.19), (a, 2.10, b, 2.19)): R.box(u0, z0, u1, z1, 0, .08, SKY_D, 'bdlrt' if far else 'bd' if z0 == 0 else 'blr')
    if not far:
        band(R, I_PANE, grow(I_PANE, .05), SKY_D, .036); R.box(-.86, .98, -.82, 1.12, .03, .09, STEEL); R.rect(a + .14, .18, b - .14, .88, ROSE_D, .034)
        B.box(.88, 0, 1.82, 2.16, 0, .05, SKY_D); B.box(.97, .04, 1.73, 2.07, .05, .06, ROSE); B.box(1.62, .98, 1.66, 1.12, .06, .11, STEEL); B.box(-1.6, 2.20, -1.0, 2.62, 0, .07, STEEL)
        for j in range(4): B.rect(-1.55, 2.25 + j * .09, -1.05, 2.29 + j * .09, shade(STEEL, .5), .076)
    Q = grow(w1, .09)
    for A, C, c, o in ((w1, Q, GOLD, .05), (Q, grow(Q, .06), ROSE, .035))[:1 if far else 2]: band(R, A, C, c, o)
    if not far: P = grow(Q, .06); [k.face((R.p(*p, 0), R.p(*q, 0), R.p(*q, .035), R.p(*p, .035)), ROSE_D) for p, q in zip(P, P[1:] + P[:1])]
    with k.glass(): k.face([R.p(*q, -.07) for q in w1], W); k.face([R.p(*q, -.05) for q in I_PANE], W)
    # clouds, stars and the line they hang on
    puff = lambda s, u, z, w, o=.012, d=.05: prism(s, cloud(u, z, w, None, far), o, o + d, SNOW, hx('b9c6d8'))
    line = lambda s, P, o=.03: None if far else sweep(k, [s.p(*p, o) for p in P], .012, ROSE, 3, s.n)
    line(F, [(-2.25, 3.44), (-1.98, 3.42), (-1.62, 3.34), (-1.24, 3.46)]); line(F, [(1.24, 3.44), (1.45, 3.34), (1.70, 3.40), (1.95, 3.44), (2.25, 3.44)])
    line(R, [(-2.5, 3.44), (-1.9, 3.38), (-1.1, 3.46), (-.35, 3.30), (.35, 3.56), (1.05, 3.44), (1.75, 3.40), (2.5, 3.46)]); line(L, [(-2.5, 3.46), (-1.5, 3.34), (-.5, 3.52), (.6, 3.34), (1.6, 3.50), (2.5, 3.44)])
    puff(F, -1.82, 3.24, .62); puff(R, -1.82, 3.20, .78); puff(R, 1.86, 3.22, .78); puff(L, .05, 3.20, .8)
    for s, u, z, w in ((R, -1.95, 2.28, .50), (R, -.28, 2.30, .60), (R, 2.02, 2.45, .46), (L, -1.1, 1.75, .9), (L, .7, 2.1, .6)): puff(s, u, z, w, 0)
    with k.glow('star'):
        for s, u, z, r in ((F, 1.90, 3.44, .17), (F, 1.50, 3.60, .09), (F, -1.42, 3.62, .09), (F, -2.04, 1.92, .13), (F, 2.04, 1.92, .13), (R, -.35, 3.34, .13), (R, .40, 3.56, .11), (R, .95, 3.45, .10), (L, -1.4, 3.40, .13), (L, 1.5, 3.48, .11)):
            if r > .1 or not far: star(k, s, u, z, r, W, .03 if z > 3 else .012, .05, .12 * (1 if u > 0 else -1))
    with k.on('cone', at=CONE): big_cone(k)
    with k.on('outdoor'):
        bx, by = 2.62, -.28; n = 4 if far else 10; lathe(k, [(.17, 0), (.20, .62)], [STEEL], n, (bx, by), False); lathe(k, [(.215, .62), (.05, .84)] if far else [(.215, .62), (.215, .68), (.15, .80), (.05, .84)], [SKY_D] * 3, n, (bx, by)); stool(k, 2.66, .30, .50, ROSE, STEEL) if not far else None
CONE, TILT = (-.84, -1.25, I_DECK), math.radians(47)
def big_cone(k):
    """waffle cone leaning to the right, cut off flat where it meets the roof; two-colour swirl on top"""
    far = k.far; n = 6 if far else 16; o = V(CONE); ax = V((math.sin(TILT), 0, math.cos(TILT))); e1, e2 = V((math.cos(TILT), 0, -math.sin(TILT))), V((0, 1, 0)); rim, slope = 1.51, math.tan(math.radians(13))
    ang = lambda i: i * math.tau / n; r0 = .47 - (rim - .38) * slope
    def ring(s, r): return [o + ax * s + (e1 * math.cos(ang(i)) + e2 * math.sin(ang(i))) * r for i in range(n)]
    def foot():
        out = []
        for i in range(n): q = e1.z * math.cos(ang(i)); s = -r0 * q / (ax.z + slope * q); out.append(o + ax * s + (e1 * math.cos(ang(i)) + e2 * math.sin(ang(i))) * (r0 + slope * s) - V((0, 0, .01)))
        return out
    def skin(A, C, c):
        for i in range(n): j = (i + 1) % n; k.face((A[i], A[j], C[j], C[i]), c(i) if callable(c) else c)
    top = rim - .38; R = [foot()] + [ring(s, r0 + slope * s) for s in ((top,) if far else (.52, .83, top))]
    for m, (A, C) in enumerate(zip(R, R[1:])): skin(A, C, WAFFLE if far else lambda i: WAFFLE if (i + m) % 2 else WAFFLE_D)
    C = [ring(top, .47), ring(top, .53), ring(rim - .05, .63), ring(rim, .61), ring(rim, .50)]
    for A, D, c in ((C[0], C[2], hx('f3c684')), (C[2], C[4], hx('f8d6a0'))) if far else zip(C, C[1:], (WAFFLE_D, hx('f3c684'), hx('f8d6a0'), WAFFLE_D)): skin(A, D, c)
    k.tube(o + V((1.42, 0, 0)), o + V((1.42, 0, .74)), .045, .045, STEEL, 4 if far else 8, False)
    # swirl: rows follow the two ribbons, so every colour edge is a clean line
    T, M, H = 2.9, 2 if far else 4, 1.42; lobe = (.88, 1.06) if far else (.80, 1.0, 1.07, 1.01)
    def body(h): P = ((0, .58), (.10, .69), (.28, .67), (.46, .57), (.64, .42), (.80, .25), (.92, .10), (1, .004)); return next(a[1] + (b[1] - a[1]) * (h - a[0]) / (b[0] - a[0]) for a, b in zip(P, P[1:]) if h <= b[0])
    def at(j, i):
        h = (j / M - 2 * i / n) / T; q = min(1, max(0, h)); r = body(q) * (lobe[j % M] if M > 1 else 1) if q < 1 else 0; up = max(0, q - .62) ** 1.6
        return o + ax * (rim - .04 + q * H) + (e1 * math.cos(ang(i)) + e2 * math.sin(ang(i))) * r + V((-.55, 0, .62)) * up, h
    for j in range(int((T + 2) * M) + 1):
        c = (ICE_P, ICE_B)[(j // M) % 2]
        for i in range(n):
            Q = [at(j, i), at(j, i + 1), at(j + 1, i + 1), at(j + 1, i)]
            if all(q[1] <= 0 for q in Q) or all(q[1] >= 1 for q in Q): continue
            P = []
            for q in Q:
                if not any((q[0] - p).length < 1e-3 for p in P): P.append(q[0])
            if len(P) > 2: k.face(P, shade(c, .86 if M > 2 and j % M == 3 else 1))

def tub(k, x, y, z, w, d, c):
    """ice cream in its steel tub: a soft pillow"""
    q = lambda f, zz: [V((x + a * w / 2 * f, y + b * d / 2 * f, zz + .05 * b)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; A, B = q(.94, z), q(.55, z + .05)
    if k.far: return k.face(A, c)
    for i in range(4): j = (i + 1) % 4; k.face((A[i], A[j], B[j], B[i]), shade(c, .9))
    k.face(B, c)
def icecream_interior(k):
    far = k.far; i = I_T; x0, x1, y0, y1 = -I_HW + i, I_HW - i, I_YF + i, I_YB - i; W = (1, 1, 1); nx, ny = (0, 0) if far else (11, 12); tx, ty = (x1 - x0) / 11, (y1 - y0) / 12
    flat(k, x0, y0, x1, y1, .020, hx('f6d3da') if not far else hx('cfd4df'))
    for a in range(nx):
        for c in range(ny):
            if (a + c) % 2: flat(k, x0 + a * tx, y0 + c * ty, x0 + (a + 1) * tx, y0 + (c + 1) * ty, .026, SKY)
    K, E, G = Side(k, (0, y1, 0), (1, 0, 0)), Side(k, (x0, 0, 0), (0, 1, 0)), Side(k, (x1, 0, 0), (0, -1, 0))       # back, left, right wall from inside
    # upper wall: lilac sky with a wavy lower edge, blue foot
    def sky(s, a, b):
        m = 1 if far else round((b - a) / .42); P = [(b, I_CEIL - .01), (a, I_CEIL - .01)]
        for j in range(m): u = a + (b - a) * j / m; d = (b - a) / m; P += [(u, 2.34), (u + d * .25, 2.27), (u + d * .75, 2.27)] if not far else [(u, 2.30)]
        s.k.face([s.p(*p, .012) for p in P + [(b, 2.34 if not far else 2.30)]], LILAC)
        if not far: [s.k.face([s.p(u, z, .015) for u, z in (p, q, (q[0], q[1] + .035), (p[0], p[1] + .035))], ROSE) for p, q in zip(P[2:], P[3:] + [(b, 2.34)])]
    sky(K, x0, x1); sky(E, y0, y1); sky(G, -y1, -y0)
    K.rect(x0, .03, x1, .95, SKY, .012); G.rect(-y1, .03, .66, .95, SKY, .012); E.rect(-.9, .03, y1, .95, SKY, .012)
    for s, u, z, w in ((K, -1.5, 2.33, .8), (K, -.25, 2.36, .55), (E, .5, 2.30, .75), (G, -1.9, 2.30, .6)): prism(s, cloud(u, z, w, None, far), .012, .06, SNOW, hx('b9c6d8'))
    for s, u, z, r in ((K, .42, 2.50, .11), (K, 1.25, 2.46, .09), (K, 1.75, 2.42, .11), (G, -.1, 2.50, .10)): star(k, s, u, z, r, GOLD, .02)
    # freezer behind the serving window
    a, b, yf, yb = -2.02, .28, -2.26, -1.36; f = Side(k, (0, yf, 0), (1, 0, 0)); box(k, (a + b) / 2, (yf + yb) / 2, .02, b - a, yb - yf, .92, SNOW, hx('dbe7ee')); k.face([V(p) for p in ((b, yb, .94), (a, yb, .94), (a, yb, 1.40), (b, yb, 1.40))], SNOW); k.face([V(p) for p in ((a, yb - .02, .94), (b, yb - .02, .94), (b, yb - .02, 1.42), (a, yb - .02, 1.42))], hx('dbe7ee'))
    block(k, a, yb - .30, 1.40, b, yb + .02, 1.45, STEEL, None, True)
    arc_ = [(yf + .02, .95), (yf + .08, 1.16), (yf + .24, 1.32), (yb - .30, 1.42)]; arc_ = arc_[::3] if far else arc_
    with k.glass():
        for p, q in zip(arc_, arc_[1:]): k.face((V((a, *p)), V((b, *p)), V((b, *q)), V((a, *q))), W)
        for x in (a - .005, b + .005): k.face([V((x, *p)) for p in arc_ + [(yb, 1.40), (yb, .95)]], W)
    with k.glow('case'): flat(k, a + .05, yb - .26, b - .05, yb - .14, 1.395, W, False)
    flav = [hx(c) for c in ('8fd3c8', 'f0a3c0', 'f7e39a', 'f2b6cb', 'e58fb4', 'f5ea9f', 'ef9bb3', 'e6cf8a', 'd6b2dc', 'f4eec4', 'f7bcd0', 'c9a0cf', 'bfe5b8', 'a9cdea')]; m = 7
    for j in range(2):
        for c in range(m): tub(k, a + .17 + c * .327, yf + .24 + j * .36, 1.01 + .10 * j, .29, .33, flav[j * 7 + c])
    for c in () if far else (.02, 2.28 / 2): box(k, a + c, yf, .95, .03, .03, .04, STEEL)
    # curved till counter
    w = Bend(k, [(b + .02, -2.18), (.52, -2.18)] + bend((.52, -1.56), .62, -90, 0, 3 if far else 6) + [(1.14, .25)]); A = range(len(w.P)); n = len(w.P) - 1
    w.strip(A, .02, .12, SKY_D, -.03); w.strip(A, .12, .96, ROSE); w.bar(A, .96, 1.02, -.52, .04, SNOW); w.strip(A, .0, .96, shade(ROSE, .8), -.48, True); k.face([w.p(n, z, o) for z, o in ((0, 0), (0, -.48), (.96, -.48), (.96, 0))], ROSE)
    k.face([w.p(n, z, o) for z, o in ((.96, .04), (.96, -.52), (1.02, -.52), (1.02, .04))], SNOW); k.face([w.p(0, z, o) for z, o in ((0, -.48), (0, 0), (.96, 0), (.96, .04), (1.02, .04), (1.02, -.48))], shade(ROSE, .8))
    box(k, .62, -1.86, 1.02, .36, .32, .12, STEEL); box(k, .62, -1.76, 1.14, .30, .05, .18, SKY_D); box(k, .88, -.02, 1.02, .30, .24, .16, hx('d9a873'))
    # kitchen along the back wall
    box(k, -1.76, 2.02, .02, .64, .62, 1.78, TIN); box(k, -.45, 2.06, .02, 1.85, .54, .86, hx('c9d4dc')); box(k, -.45, 2.06, .88, 1.89, .58, .05, SNOW); K.box(-1.32, 1.52, -.48, 1.98, 0, .30, hx('cfdae2'), 'b')
    for z in (1.48, 1.80): K.box(-.35, z, .62, z + .04, 0, .24, SNOW)
    box(k, -1.78, .45, .02, .58, .70, .84, hx('c9d4dc'), TIN); K.box(.98, 0, 1.92, 2.16, 0, .05, SKY_D); K.box(1.07, .03, 1.83, 2.07, .05, .06, ROSE)
    for y in (.72, 1.34): stool(k, 1.72, y, .56, ROSE, STEEL)
    if not far:
        k.face([V((a_, 1.704, z)) for a_, z in ((-2.07, 1.25), (-1.45, 1.25), (-1.45, 1.27), (-2.07, 1.27))], shade(TIN, .5)); box(k, -1.52, 1.695, .75, .03, .03, .34, shade(TIN, .5))
        for u in (-1.12, -.62):
            box(k, u, 2.04, .932, .38, .32, .004, shade(TIN, .5)); sweep(k, [(u, 2.28, .93), (u, 2.28, 1.16), (u, 2.12, 1.14)], .014, TIN, 4, (1, 0, 0))
        for u in (-1.12, -.66, -.2, .26): k.face([V((u + d, 1.787, z)) for d, z in ((-.20, .12), (.20, .12), (.20, .80), (-.20, .80))], hx('aebcc7'))
        K.box(-.905, 1.55, -.895, 1.95, .30, .306, shade(TIN, .5)); K.box(1.20, 1.15, 1.70, 1.90, .06, .066, hx('d5ebf4')); K.box(1.72, .98, 1.76, 1.12, .06, .11, STEEL)
        for j, (u, z) in enumerate([(u, z) for z in (1.52, 1.84) for u in (-.22, .02, .26, .48)] + [(-.02, .93), (.18, .93), (.36, .93)]): lathe(k, [(.06, z), (.065, z + .13), (.045, z + .16)], [(ICE_P, hx('f2e2a8'), ICE_B, CARAMEL)[j % 4], SNOW], 7, (u, y1 - .13))
        lathe(k, [(.16, .86), (.17, 1.10)], [SNOW], 8, (-1.74, .32)); box(k, -1.74, .66, .86, .20, .20, .42, SKY); box(k, -1.74, .50, 1.20, .18, .46, .14, SKY)
        for x, y in ((1.02, -1.20), (.90, -1.02)): lathe(k, [(.035, 1.02), (.05, 1.14)], [ICE_P], 7, (x, y))
        lathe(k, [(.02, 1.02), (.06, 1.16)], [WAFFLE], 6, (.34, -1.92), False); lathe(k, [(.07, 1.16), (.07, 1.20), (0, 1.27)], [ICE_P, ICE_P], 6, (.34, -1.92))
    for x, y in ((-.85, -1.00), (1.10, .55)): pendant(k, x, y, 2.24, I_CEIL, SKY_D, .15)
def icecream_sidewalk(k): slab(k, -2.5, -3.6, 3.0, 2.7, .9)

# ---- lights: suggested values for three.js physical lights at exposure 1, not measured in a game. Positions in GLB axes (y up, front +z)
def kelvin(t):
    """sRGB colour of a glowing body (Tanner Helland's fit), same as red_van.py"""
    t /= 100; g = 99.4708 * math.log(t) - 161.1196; b = 0 if t <= 19 else 138.5177 * math.log(t - 10) - 305.0448; return '#%02X%02X%02X' % (255, round(max(0, min(255, g))), round(max(0, min(255, b))))
def lamp(n, at, t, cd, reach): return dict(name='light_%d' % n, at=list(at), type='point', kelvin=t, color=kelvin(t), intensity=cd, range=reach)
LIGHTS = dict(
    dessert_shell=[lamp(1, (-2.24, 1.98, 3.17), 2700, 2.5, 4), lamp(2, (2.24, 1.98, 3.17), 2700, 2.5, 4)],
    dessert_interior=[lamp(1, (1.05, 2.18, .95), 3000, 9, 8), lamp(2, (-1.35, 2.18, .55), 3000, 9, 8)],
    icecream_shell=[lamp(1, (-2.04, 1.92, 2.85), 3000, 1.2, 4), lamp(2, (2.04, 1.92, 2.85), 3000, 1.2, 4)],
    icecream_interior=[lamp(1, (-.85, 2.24, 1.00), 4000, 9, 7), lamp(2, (1.10, 2.24, -.55), 4000, 7, 6)])
def light_nodes(path, lights):
    g, blob = glb.load(path); scene = g['scenes'][g.get('scene', 0)]['nodes']
    for l in lights: scene.append(len(g['nodes'])); g['nodes'].append({'name': l['name'], 'translation': l['at'], 'extras': {k: v for k, v in l.items() if k not in ('name', 'at')}})
    glb.save(path, g, blob)

# ---- output
GLOW = dict(lamp=('fff1d2', 'ffcf87'), case=('fff6e2', 'ffe2ae'), star=('ffe9a8', 'ffd257'))
def make(n):
    if n == 'shop_paint': m = material(n, False); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8; return m
    m = bpy.data.materials.new(n); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .5
    if n == 'glass': b.inputs['Base Color'].default_value = (*hx('c6dde3'), 1); b.inputs['Alpha'].default_value = .16; b.inputs['Roughness'].default_value = .08; m.surface_render_method = 'BLENDED'
    elif n == 'sign_face': b.inputs['Base Color'].default_value = (*hx('fbf8f0'), 1)
    else: c, e = GLOW[n[5:]]; b.inputs['Base Color'].default_value = (*hx(c), 1); b.inputs['Emission Color'].default_value = (*hx(e), 1); b.inputs['Emission Strength'].default_value = 1
    m.use_backface_culling = n != 'glass'; return m
def draw(f, far): random.seed(7); k = Shop(far); f(k); return k
def bodies(k): return [k.bm] + [p[0] for n, p in k.parts.items() if p[3] == 'shop_paint']
def build(f, far):
    bpy.ops.wm.read_factory_settings(use_empty=True); k = draw(f, far); kind = f.__name__; solid = bodies(k)
    if kind.endswith('interior'): solid = solid + bodies(draw(THINGS[kind.split('_')[0] + '_shell'], far))
    v, p = [], []
    for bm in solid:
        n = len(v); bm.verts.index_update(); v += [x.co.copy() for x in bm.verts]; p += [[n + x.index for x in y.verts] for y in bm.faces]
    n = len(v); v += [V((a, b, -.001)) for a, b in ((-20, -20), (20, -20), (20, 20), (-20, 20))]; p.append([n, n + 1, n + 2, n + 3]); tree = BVHTree.FromPolygons(v, p)
    if not kind.endswith('sidewalk'): [occlude(bm, tree, .42, .8) for bm in bodies(k)]
    name = 'shop_' + kind; tris, mats = {}, {}
    for node, bm, at, main in [(name, k.bm, V(), 'shop_paint')] + [(a, *(b[0], b[2], b[3])) for a, b in k.parts.items()]:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:]); bmesh.ops.translate(bm, verts=bm.verts[:], vec=-at); bm.normal_update()
        me = bpy.data.meshes.new(node); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(33))
        if main not in mats: mats[main] = make(main)
        me.materials.append(mats[main])
        if main != 'shop_paint': me.color_attributes.remove(me.color_attributes['Color'])
        o = bpy.data.objects.new(node, me); o.location = at; bpy.context.scene.collection.objects.link(o); me.calc_loop_triangles(); tris[node] = len(me.loop_triangles)
    out = os.path.join(SHELF, 'shops'); os.makedirs(out, exist_ok=True); path = os.path.join(out, name + ('_far' if far else '') + '.glb'); bpy.ops.export_scene.gltf(filepath=path, export_format='GLB')
    if not far: light_nodes(path, LIGHTS.get(kind, []))
    print('STATS', os.path.basename(path), sum(tris.values()), tris)

THINGS = {f.__name__: f for f in (dessert_shell, dessert_interior, dessert_sidewalk, icecream_shell, icecream_interior, icecream_sidewalk)}
if __name__ == '__main__':
    for n, f in THINGS.items():
        if sys.argv[1:] and n not in sys.argv[1:]: continue
        for far in (False, True): build(f, far)
