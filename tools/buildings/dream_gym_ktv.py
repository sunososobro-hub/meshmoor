"""Dreamcore gym and karaoke bar (GH #558 batch 3). Original procedural models: no brand, no lettering. Metres, origin on the pavement in the middle of the footprint,
front = -y here (+z in the GLB). Each shop is a shell plus an interior, both put at the same place; use both, or both _far files:
  shop_gym_shell       6.0 x 7.0 x 4.0 m, one storey     + shop_gym_interior    3 treadmills, 2 benches, dumbbells, mirrors, mats
  shop_ktv_shell       6.0 x 8.0 x 7.5 m, two storeys    + shop_ktv_interior    lobby downstairs, one karaoke room upstairs (4.5 x 5.0 m). The roof board stands on top: 9.15 m
  shop_*_sidewalk      optional slab, its top is the shop's zero: lift everything 0.12 m when you use it on bare ground
Nodes: shop_* (painted by vertex colour), glass (the only see-through part), sign_* (blank board, UV 0..1, material sign_face: give it a texture), glow_* (lit faces; set the
material's emissive to 0 to switch them off; glow_neon takes its colours from a 4 x 4 pixel strip inside the file), light_1.. (empty nodes, numbers in `extras`, the same as
`lights` in index.json). The karaoke screen is material glow_screen, UV 0..1 over the whole screen, so a game can play its own picture on it.
  python3 tools/buildings/dream_gym_ktv.py [name ...] [--out folder]      (needs `pip install bpy`), then tools/bake.py on the output"""
import bpy, contextlib, math, os, random, struct, sys, zlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
from street_shops import SHELF, Set, Side, aircon, block, flat, hx, lathe, occlude, pipe, ring_beam, shade, sides, sweep
from bamboo_scaffold import Kit, material
from base import glb
V = Vector
PINK, CYAN, GOLD, LILAC = range(4)                               # columns of the neon strip
NEON = ('FF77D2', '62DFFF', 'FFD873', 'BE95FF')

class Shop(Set):
    """a Set with named layers: everything drawn inside `with k.on(node, material)` goes to that node. ink: which neon colour"""
    def __init__(self, far): super().__init__(far); self.layers, self.ink = {}, None
    @contextlib.contextmanager
    def on(self, node, mat, ink=None):
        keep = self.bm, self.col, self.ink
        if node not in self.layers: self.layers[node] = (Kit(self.far, {}), mat)
        self.bm, self.col, self.ink = self.layers[node][0].bm, self.layers[node][0].col, ink
        yield; self.bm, self.col, self.ink = keep
    def face(self, pts, color, glow=False):
        f = super().face(pts, color)
        if self.ink is not None:
            uv = self.bm.loops.layers.uv.verify()
            for l in f.loops: l[uv].uv = ((self.ink + .5) / 4, .5)
        return f
    def neon(self, ink): return self.on('glow_neon', 'glow_neon', ink)
    def lamp(self, mat='glow_lamp'): return self.on(mat, mat)
W1 = (1, 1, 1)

# ---- shapes on a facade
def prism(k, s, P, o0, o1, c, back=False, edge=None):
    """flat shape (counter-clockwise, seen from outside) with a thickness"""
    k.face([s.p(*p, o1) for p in P], c)
    if back: k.face([s.p(*p, o0) for p in P[::-1]], c)
    for a, b in zip(P, P[1:] + P[:1]): k.face((s.p(*a, o0), s.p(*b, o0), s.p(*b, o1), s.p(*a, o1)), edge or shade(c, .85))
def ribbon(k, s, P, w, o0, o1, c=W1, close=False, flat_only=False):
    """line of even width with mitred corners: front and both sides"""
    n = len(P); L, R = [], []
    for i, p in enumerate(P):
        a, b = (P[i - 1], P[(i + 1) % n]) if close else (P[max(i - 1, 0)], P[min(i + 1, n - 1)]); p, a, b = V(p), V(a), V(b)
        d, e = ((p - a) if a != p else (b - p)).normalized(), ((b - p) if b != p else (p - a)).normalized(); m = V((-d.y - e.y, d.x + e.x)); m = m / max(.35, 1 + d.dot(e)) * w / 2; L.append(p + m); R.append(p - m)
    for i in range(n if close else n - 1):
        j = (i + 1) % n; k.face([s.p(*q, o1) for q in (R[i], R[j], L[j], L[i])], c)
        if flat_only: continue
        k.face((s.p(*R[i], o0), s.p(*R[j], o0), s.p(*R[j], o1), s.p(*R[i], o1)), c); k.face((s.p(*L[j], o0), s.p(*L[i], o0), s.p(*L[i], o1), s.p(*L[j], o1)), c)
def loop(u0, z0, u1, z1, r=0):
    if not r: return [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
    return [(u0 + r, z0), (u1 - r, z0), (u1, z0 + r), (u1, z1 - r), (u1 - r, z1), (u0 + r, z1), (u0, z1 - r), (u0, z0 + r)]
def star(cu, cz, r, r2, n, turn=90): return [(cu + q * math.cos(a), cz + q * math.sin(a)) for q, a in ((r2 if i % 2 else r, math.radians(turn) + i * math.pi / n) for i in range(2 * n))]
def puff(cu, cz, s, far):
    """outline of a cloud: circles on a flat base, counter-clockwise"""
    C = ((.52, -.08, .22), (.20, .10, .31), (-.20, .16, .27), (-.53, -.06, .24)); base = -.30; out = []
    def hit(a, b):                                               # the crossing of two circles that lies on the outside
        d = V((b[0] - a[0], b[1] - a[1])); l = d.length; t = (l * l + a[2] ** 2 - b[2] ** 2) / 2 / l; h = math.sqrt(max(0, a[2] ** 2 - t * t)); d /= l; return V((a[0], a[1])) + d * t + V((d.y, -d.x)) * h
    x = lambda c, sg: c[0] + sg * math.sqrt(c[2] ** 2 - (base - c[1]) ** 2) if abs(base - c[1]) < c[2] else c[0]
    cuts = [V((x(C[0], 1), max(base, C[0][1] - C[0][2])))] + [hit(a, b) for a, b in zip(C, C[1:])] + [V((x(C[-1], -1), max(base, C[-1][1] - C[-1][2])))]
    for c, a, b in zip(C, cuts, cuts[1:]):
        a0, a1 = math.atan2(a.y - c[1], a.x - c[0]), math.atan2(b.y - c[1], b.x - c[0]); a1 += math.tau if a1 < a0 else 0; n = 2 if far else 4
        out += [(c[0] + c[2] * math.cos(a0 + (a1 - a0) * i / n), c[1] + c[2] * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n)]
    return [(cu + s * u, cz + s * z) for u, z in out + [tuple(cuts[-1])]]
def grow(P, d):
    c = V((sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P))); return [tuple(c + (V(p) - c) * (1 + d / max(.05, (V(p) - c).length))) for p in P]
def glazing(k, s, h, cols, rail, c, d=.10, t=.03):
    """frame set back in a wall hole, panes on the node `glass`. cols: list of u, rail: z of the cross bar or None"""
    u0, z0, u1, z1 = h; o0, o1 = -d - .03, -d + .03; U = [u0, *cols, u1]
    for i, u in enumerate(U): a = u if i == 0 else u - 2 * t if i == len(U) - 1 else u - t; s.box(a, z0, a + 2 * t, z1, o0, o1, c, 'btdlr' if k.far else 'td')
    for z in [z0, z1 - 2 * t] + ([rail] if rail else []): s.box(u0, z, u1, z + 2 * t, o0 + .004, o1 + .004, c, 'btdlr' if k.far else 'lr')
    with k.on('glass', 'glass'):
        if not k.far:
            for a, b in zip(U, U[1:]): s.sheet(a, z0, b, z1, -d)
def shine(k, s, u, z, w, h, o):
    """slanted streak of reflected sky on a pane"""
    with k.on('glass', 'glass'): k.sheet([s.p(u, z, o), s.p(u + w, z, o), s.p(u + w + h * .35, z + h, o), s.p(u + h * .35, z + h, o)])
def reveal(k, s, h, c, d=.18, sill=True):
    """the four cheeks of a hole, d deep, facing into the hole (Side.reveal is drawn the other way round and needs a two-sided material)"""
    u0, z0, u1, z1 = h; p = s.p; k.face((p(u0, z0, -d), p(u0, z1, -d), p(u0, z1), p(u0, z0))[::-1], c); k.face((p(u1, z0), p(u1, z1), p(u1, z1, -d), p(u1, z0, -d))[::-1], c)
    k.face((p(u0, z1, -d), p(u1, z1, -d), p(u1, z1), p(u0, z1)), shade(c, .7))
    if sill: k.face((p(u0, z0), p(u1, z0), p(u1, z0, -d), p(u0, z0, -d)), shade(c, 1.1))
def inner(x0, y0, x1, y1):
    """the four walls of a room seen from inside: front, right, back, left. u is -x, -y, x, y"""
    return Side(None, (0, y0, 0), (-1, 0, 0)), Side(None, (x1, 0, 0), (0, -1, 0)), Side(None, (0, y1, 0), (1, 0, 0)), Side(None, (x0, 0, 0), (0, 1, 0))
def lining(k, x0, y0, x1, y1, z0, z1, c, ceil, front=(), right=(), cuts=()):
    S = inner(x0, y0, x1, y1)
    for s in S: s.k = k
    F, R, B, L = S; F.wall(-x1, z0, -x0, z1, [(-h[2], h[1], -h[0], h[3]) for h in front], c, 0, cuts); R.wall(-y1, z0, -y0, z1, [(-h[2], h[1], -h[0], h[3]) for h in right], c, 0, cuts)
    B.wall(x0, z0, x1, z1, [], c, 0, cuts); L.wall(y0, z0, y1, z1, [], c, 0, cuts); flat(k, x0, y0, x1, y1, z1, ceil, False); return S
def checker(k, x0, y0, x1, y1, z, size, colors):
    nx, ny = round((x1 - x0) / size), round((y1 - y0) / size)
    if k.far: nx, ny = max(1, nx // 2), max(1, ny // 2)
    for i in range(nx):
        for j in range(ny): flat(k, x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * (j + 1) / ny, z, colors(i, j))
def disc(k, s, u, z, r, o, c, n=8): k.face([s.p(u + r * math.cos((i + .5) * math.tau / n), z + r * math.sin((i + .5) * math.tau / n), o) for i in range(n)], c)
def signboard(k, name, s, u0, z0, u1, z1, o0, o1, c, fr=.06):
    s.box(u0, z0, u1, z1, o0, o1, c, '' if o0 > .05 or o0 < 0 else 'b'); k.split(name, (0, 0, 0), lambda: s.sheet(u0 + fr, z0 + fr, u1 - fr, z1 - fr, o1 + .006), 'sign_face')
def agave(k, x, y, s=1, pot=hx('c98a6c'), z=0, n=9):
    """pot with pointed leaves, drawn from both sides"""
    if k.far:
        block(k, x - .15 * s, y - .15 * s, z, x + .15 * s, y + .15 * s, z + .33 * s, pot)
        for a in (.4,): d = V((math.cos(a), math.sin(a), 0)) * .3 * s; b = V((x, y, z + .3 * s)); P = (b, b + d + V((0, 0, .6 * s)), b + V((0, 0, .85 * s)), b - d + V((0, 0, .6 * s))); k.face(P, hx('82bd98')); k.face(P[::-1], hx('82bd98'))
        return
    lathe(k, [(.13 * s, z), (.18 * s, z + .30 * s), (.18 * s, z + .34 * s)], [pot, shade(pot, 1.15)], 7, (x, y)); b = V((x, y, z + .32 * s))
    for i in range(n):
        a = i * 2.4; d = V((math.cos(a), math.sin(a), 0)); t = V((-d.y, d.x, 0)) * .05 * s; r, h = (.16 + .16 * (i % 3) / 2) * s, (.78 - .26 * (i % 3) / 2 + .05 * (i % 2)) * s; c = shade(hx('82bd98'), 1 - .14 * (i % 3))
        m, e = b + d * r * .55 + V((0, 0, h * .55)), b + d * r * 1.25 + V((0, 0, h))
        for P in ((b - t * .5, b + t * .5, m + t, m - t), (m - t, m + t, e)): k.face(P, c); k.face(P[::-1], shade(c, .8))

# ---- gym: 6.0 x 7.0, one storey
MINT, MINT_D, MAUVE, MAUVE_D, GREY, GREY_D, INK = hx('b9dfd9'), hx('a3cdc6'), hx('d6bfd2'), hx('ae98b4'), hx('b6bcc8'), hx('8f96a5'), hx('4f4f60')
G_HW, G_YF, G_YB, G_FLOOR, G_CEIL = 2.92, -3.42, 3.42, .06, 3.0
G_WIN, G_DOOR, G_WIN2, G_SIDE = (-2.5, .40, .5, 2.85), (.5, .05, 1.5, 2.85), (1.5, .40, 2.5, 2.85), (-3.05, .40, -1.5, 2.85)
def gym_shell(k):
    F, R, B, L = sides(k, G_HW, G_YF, G_YB); T = 3.84; f = MAUVE_D
    F.wall(-G_HW, 0, G_HW, T, [G_WIN, G_DOOR, G_WIN2], MINT); R.wall(G_YF, 0, G_YB, T, [G_SIDE], MINT); B.rect(-G_HW, 0, G_HW, T, MINT); L.rect(-G_YB, 0, -G_YF, T, MINT)
    flat(k, -G_HW + .1, G_YF + .1, G_HW - .1, G_YB - .1, 3.80, hx('bdb6c8'))
    # mauve trim: plinth, band over the windows, parapet cap
    P = .38
    for a, b, sk in ((-3.0, .5, 'bd'), (1.5, 3.0, 'bd')): F.box(a, 0, b, P, 0, .08, MAUVE, sk, shade(MAUVE, 1.1))
    for s, a, b in ((R, G_YF, 1.10), (R, 2.10, G_YB), (L, -G_YB, -G_YF), (B, -3.0, 3.0)): s.box(a, 0, b, P, 0, .08, MAUVE, 'bd', shade(MAUVE, 1.1))
    if not k.far:                                                # heavier blocks at the corners
        for a, sk in ((-3.02, 'bdl'), (2.48, 'bdr')): F.box(a, 0, a + .54, .44, 0, .10, shade(MAUVE, .95), sk, shade(MAUVE, 1.08))
        R.box(G_YF - .10, 0, G_YF + .36, .44, .0, .10, shade(MAUVE, .95), 'bdl', shade(MAUVE, 1.08)); L.box(-G_YF - .36, 0, -G_YF + .10, .44, .0, .10, shade(MAUVE, .95), 'bdr', shade(MAUVE, 1.08))
    ring_beam(k, -3.0, -3.5, 3.0, 3.5, 2.87, 3.07, .09, MAUVE, shade(MAUVE, 1.1)); ring_beam(k, -3.0, -3.5, 3.0, 3.5, 3.78, 4.0, .30, MAUVE, shade(MAUVE, 1.1))
    # cheeks of the long opening, then the window frames
    q = F.p; d = -.18; w = MINT_D
    for u, z, sg in ((-2.5, .40, 1), (2.5, .40, -1)): X = (q(u, z, d), q(u, z, 0), q(u, 2.85, 0), q(u, 2.85, d)); k.face(X[::-sg], w)
    k.face((q(-2.5, 2.85, d), q(2.5, 2.85, d), q(2.5, 2.85, 0), q(-2.5, 2.85, 0)), shade(w, .7))
    for a, b in ((-2.5, .5), (1.5, 2.5)): k.face((q(a, .40, 0), q(b, .40, 0), q(b, .40, d), q(a, .40, d)), shade(MAUVE, 1.1))
    for u, sg in ((.5, 1), (1.5, -1)): X = (q(u, .05, d), q(u, .05, 0), q(u, .40, 0), q(u, .40, d)); k.face(X[::-sg], MAUVE)
    k.face((q(.5, .05, .08), q(1.5, .05, .08), q(1.5, .05, d), q(.5, .05, d)), shade(MAUVE, .9)); k.face((q(.5, 0, .08), q(1.5, 0, .08), q(1.5, .05, .08), q(.5, .05, .08)), shade(MAUVE, .8))
    reveal(k, R, G_SIDE, w)
    glazing(k, F, G_WIN, (-1.5, -.5), 2.22, f); glazing(k, F, G_WIN2, (), 2.22, f); glazing(k, R, G_SIDE, (-2.3,), 2.22, f)
    [F.box(.5, a, 1.5, a + .06, -.13, -.066, f, 'btdlr' if k.far else 'lr') for a in (2.22, 2.79)]
    if not k.far:                                                # door leaf
        for a, b in ((.53, .62), (1.38, 1.47)): F.box(a, .06, b, 2.20, -.135, -.075, shade(f, .88), 'td')
        for a, b in ((.06, .26), (2.11, 2.20)): F.box(.62, a, 1.38, b, -.135, -.078, shade(f, .88), 'lrd')
        with k.on('glass', 'glass'): F.sheet(.62, .26, 1.38, 2.11, -.105); F.sheet(.56, 2.28, 1.5, 2.79, -.10)
        sweep(k, [F.p(.70, .95, -.10), F.p(.70, .95, -.03), F.p(.70, 1.45, -.03), F.p(.70, 1.45, -.10)], .016, GREY, 4, (1, 0, 0))
        for u, z, a, h in ((-2.25, .65, .16, 1.3), (-1.98, .65, .06, 1.3), (-.18, 1.0, .12, 1.0), (1.72, .8, .12, 1.2)): shine(k, F, u, z, a, h, -.094)
        shine(k, R, -2.15, .8, .12, 1.2, -.094)
    signboard(k, 'sign_front', F, -1.76, 3.14, 1.70, 3.72, 0, .10, shade(MAUVE, 1.12), .045)
    # right side: wall lamp, staff door, pipes
    R.box(1.10, 0, 2.10, 2.16, 0, .03, MAUVE_D, 'bd'); R.rect(1.17, .04, 2.03, 2.09, hx('9d97ab'), .036)
    u, z = -.72, 2.18
    with k.lamp(): R.box(u - .07, z - .13, u + .07, z + .10, .07, .19, W1, 't' if not k.far else 'btdlr')
    if not k.far:
        R.rect(1.26, 1.15, 1.94, 1.95, shade(hx('9d97ab'), .9), .042); R.box(1.90, 1.0, 1.95, 1.12, .036, .09, GREY_D); R.box(u - .09, z + .10, u + .09, z + .15, 0, .21, GREY_D, 'b'); R.box(u - .05, z - .10, u + .05, z + .10, 0, .07, GREY_D, 'bf')
        pipe(k, R, [(-1.22, 3.78, .13), (-1.22, .46, .13), (-1.22, .46, .02)], .03, GREY); R.box(-1.28, 2.0, -1.16, 2.06, 0, .15, GREY_D); R.box(-1.28, .9, -1.16, .96, 0, .15, GREY_D)
        pipe(k, R, [(.55, 3.45, .0), (.55, 3.45, .07), (2.55, 3.45, .07), (2.55, 2.5, .13), (2.55, .9, .13)], .028, GREY); R.box(2.38, .62, 2.72, 1.05, 0, .14, GREY); R.box(-.25, 1.25, .05, 1.65, 0, .10, GREY)
        pipe(k, R, [(-.1, 1.65, .05), (-.1, 2.86, .05)], .018, GREY); pipe(k, L, [(1.6, 3.78, .045), (1.6, .05, .045)], .035, GREY); pipe(k, B, [(-2.3, 3.78, .13), (-2.3, .05, .13)], .035, GREY)
        aircon(k, B, .8, 2.0, .85, .62); aircon(k, B, -.5, 2.0, .85, .62)
        B.box(1.9, 2.1, 2.5, 2.5, 0, .05, GREY); [B.rect(1.94, 2.14 + i * .09, 2.46, 2.18 + i * .09, GREY_D, .056) for i in range(4)]
    # roof: bent duct, air handler, vents
    z = 3.80
    if k.far: block(k, -1.5, -1.5, z, -.4, -1.0, 4.28, GREY); block(k, .95, .2, z, 1.85, .9, 4.32, GREY); block(k, 1.9, 2.1, z, 2.1, 2.3, 4.45, GREY_D); return
    X, h = [(-1.70, z), (-1.30, z), (-1.30, 4.13), (-1.24, 4.19), (-.70, 4.19), (-.64, 4.13), (-.64, z), (-.24, z), (-.24, 4.36), (-.42, 4.54), (-1.52, 4.54), (-1.70, 4.36)], .44
    D = Side(k, (0, -1.5, 0), (1, 0, 0)); prism(k, D, X, -h, 0, GREY, True, shade(GREY, 1.06))
    for u in (-1.70, -.64): D.box(u - .03, 3.98, u + .43, 4.04, -h - .03, .03, GREY_D, 'd')
    block(k, .95, .2, z, 1.85, .9, 4.30, GREY, shade(GREY, 1.1)); A = Side(k, (0, .2, 0), (1, 0, 0)); [A.rect(1.02, 3.90 + i * .09, 1.78, 3.94 + i * .09, GREY_D, .006) for i in range(4)]; lathe(k, [(.24, 4.30), (.24, 4.34)], [GREY_D], 10, (1.4, .55))
    for x, y, h in ((2.02, 2.1, .72), (2.28, 2.25, .55)): lathe(k, [(.06, z), (.06, z + h), (.10, z + h), (.10, z + h + .06)], [GREY, GREY_D, GREY_D], 6, (x, y))
    sweep(k, [(1.85, .55, 3.90), (2.35, .55, 3.90), (2.35, 1.7, 3.90), (2.35, 1.7, z)], .035, GREY, 4, (0, 0, 1)); sweep(k, [(-.28, -1.27, 3.9), (1.2, -1.27, 3.9), (1.2, .2, 3.9)], .03, GREY, 4, (0, 0, 1))

def plate(k, x, y, z, r, w, c, n=8): k.tube((x - w / 2, y, z), (x + w / 2, y, z), r, r, c, n)
def treadmill(k, x, y):
    z = G_FLOOR; c = hx('8f93a6'); S = Side(k, (x + .37, 0, 0), (0, 1, 0))
    if k.far: block(k, x - .37, y - .85, z, x + .37, y + .85, z + .16, c, INK); S.box(y - .78, 1.15, y - .55, 1.32, -.74, 0, INK, 'd'); return
    prism(k, S, [(y - .58, z), (y + .86, z), (y + .86, z + .12), (y - .58, z + .16)], -.74, 0, c)
    k.face([V((x + a, y + b, z + h)) for a, b, h in ((-.27, -.56, .164), (.27, -.56, .164), (.27, .84, .125), (-.27, .84, .125))], INK)
    prism(k, S, [(y - .86, z), (y - .56, z), (y - .56, z + .27), (y - .66, z + .32), (y - .84, z + .20)], -.74, 0, shade(c, 1.15), True)
    for s in (-1, 1): sweep(k, [(x + s * .345, y - .62, z + .15), (x + s * .345, y - .74, 1.24)], .028, c, 4, (1, 0, 0)); sweep(k, [(x + s * .345, y - .66, 1.16), (x + s * .345, y - .30, 1.05), (x + s * .345, y - .24, .98)], .022, MAUVE, 4, (1, 0, 0))
    prism(k, S, [(y - .84, 1.24), (y - .62, 1.13), (y - .58, 1.20), (y - .80, 1.36)], -.74, 0, INK, True)
    with k.lamp('glow_screen'):                                  # small display
        a, b = V((0, y - .60, 1.214)), V((0, y - .775, 1.342)); n = V((0, .005, .007)); k.sheet([a + n + V((x - .16, 0, 0)), a + n + V((x + .16, 0, 0)), b + n + V((x + .16, 0, 0)), b + n + V((x - .16, 0, 0))])
def bench(k, x, y):
    """weight bench with its rack at the back and a loaded bar"""
    z = G_FLOOR; pad, c = hx('5d5f74'), hx('8f93a6'); zb = 1.28
    if k.far:
        block(k, x - .15, y - 1.3, .42, x + .15, y - .1, .54, pad)
        for s in (-1, 1): block(k, x + s * .48 - .04, y - .04, z, x + s * .48 + .04, y + .04, 1.5, c); block(k, x + s * .78 - .07, y - .20, zb - .2, x + s * .78 + .07, y + .12, zb + .2, INK, None, True)
        return
    for s in (-1, 1):
        u = x + s * .48; block(k, u - .035, y - .035, z + .06, u + .035, y + .035, 1.58, c); block(k, u - .04, y - .45, z, u + .04, y + .30, z + .06, shade(c, .85)); block(k, u - .03, y - .13, zb - .07, u + .03, y - .035, zb - .03, MAUVE, None, True)
        plate(k, x + s * .74, y - .09, zb, .215, .055, INK, 9); plate(k, x + s * .815, y - .09, zb, .15, .05, (hx('c98aa8'), hx('7fb0c0'))[x > 0], 8)
    Side(k, (0, y, 0), (1, 0, 0)).box(x - .45, 1.48, x + .45, 1.54, -.03, .03, c, 'lr'); sweep(k, [(x - .92, y - .09, zb), (x + .92, y - .09, zb)], .016, GREY, 4, (0, 1, 0), True)
    S = Side(k, (x + .15, 0, 0), (0, 1, 0)); prism(k, S, [(y - 1.32, .42), (y - .72, .42), (y - .72, .52), (y - 1.32, .52)], -.30, 0, pad, True); prism(k, S, [(y - .69, .42), (y - .10, .62), (y - .13, .72), (y - .72, .52)], -.30, 0, pad, True)
    for a in (y - 1.2, y - .35): block(k, x - .03, a - .03, z, x + .03, a + .03, .45 if a < y - 1 else .54, c); block(k, x - .2, a - .035, z, x + .2, a + .035, z + .05, shade(c, .85))
def batten(k, s, u, z, l, upright, mat):
    """strip light on a wall or ceiling"""
    w = .055; h = (u - w, z - l / 2, u + w, z + l / 2) if upright else (u - l / 2, z - w, u + l / 2, z + w)
    if not k.far: s.box(h[0] - .02, h[1] - .02, h[2] + .02, h[3] + .02, 0, .03, hx('d8cfdc'))
    with k.lamp(mat): s.box(*h, .03, .085, W1, 'b' if not k.far else 'btdlr')
def mirror(k, s, u0, z0, u1, z1, n=3):
    s.box(u0, z0, u1, z1, 0, .035, MAUVE_D); s.rect(u0 + .05, z0 + .05, u1 - .05, z1 - .05, hx('cde4ea'), .041)
    if not k.far:
        for i in range(n): a = u0 + (u1 - u0) * (i + .3) / n; h = (z1 - z0) * .6; zz = z0 + (z1 - z0) * .2; w = .10 + .08 * (i % 2); k.face([s.p(x, y, .047) for x, y in ((a, zz), (a + w, zz), (a + w + h * .4, zz + h), (a + h * .4, zz + h))], hx('e6f3f5'))
def gym_interior(k):
    x0, x1, y0, y1 = -2.74, 2.74, G_YF + .18, 3.26; c = hx('d6e8de')
    F, R, B, L = lining(k, x0, y0, x1, y1, G_FLOOR, G_CEIL, c, hx('eceeea'), ((-2.5, .40, .5, 2.85), (.5, G_FLOOR, 1.5, 2.85), (1.5, .40, 2.5, 2.85)), (G_SIDE,))
    tiles = [hx('e9b9bd'), hx('f0e4d8'), hx('bcd9d0')]; checker(k, x0, y0, x1, y1, G_FLOOR, .5, (lambda i, j: tiles[(i + j) % 2] if (i * 3 + j * 5) % 7 or (i + j) % 2 else tiles[2]) if not k.far else lambda i, j: shade(tiles[(i + j) % 2], .97))
    if not k.far:
        for s, a, b in ((B, x0, x1), (L, y0, y1), (R, -y1, -y0), (F, -.5, 2.74)): s.box(a, G_FLOOR, b, G_FLOOR + .12, 0, .02, MAUVE, 'bdlr')
    for x in (-2.15, -1.20, -.25): treadmill(k, x, -2.12)
    for x in (-.95, 1.20): bench(k, x, 2.55)
    mirror(k, B, -1.55, .55, 1.85, 2.35, 4); mirror(k, R, -1.15, .55, .95, 2.25, 3)
    # dumbbells on the left wall
    a, b, h = -.55, .95, (.40, .80, 1.20); rc = hx('8f93a6'); tone = [hx(c) for c in ('5d5f74', 'd9b45f', 'c98aa8', '7fb0c0')]
    if k.far: L.box(a, G_FLOOR, b, 1.35, .05, .45, rc, 'bd')
    else:
        for u in (a, b - .05): prism(k, Side(k, (0, u, 0), (1, 0, 0)), [(x0 + .03, G_FLOOR), (x0 + .55, G_FLOOR), (x0 + .55, G_FLOOR + .05), (x0 + .28, 1.38), (x0 + .18, 1.38)], -.05, 0, rc, True)
        for r, z in enumerate(h):
            o = .50 - r * .10; L.box(a + .05, z - .04, b - .05, z, o - .34, o, MAUVE_D, 'lr')
            for i in range(4): u = a + .24 + i * .34; col = tone[(i + r) % 4]; q = lambda o: V((x0 + o, u, z + .075)); k.tube(q(o - .11), q(o - .01), .078, .078, col, 6); k.tube(q(o - .32), q(o - .22), .078, .078, col, 6, False); k.tube(q(o - .22), q(o - .11), .018, .018, GREY, 3, False)
    # water cooler, mats, soft box, ball
    block(k, -2.50, 2.66, G_FLOOR, -2.14, 3.02, 1.06, hx('dfe3ea')); lathe(k, [(.07, 1.06), (.15, 1.14), (.15, 1.44), (.10, 1.50)], [hx('8fc4de')] * 3, 5 if k.far else 8, (-2.32, 2.84))
    if not k.far: W = Side(k, (0, 2.66, 0), (1, 0, 0)); W.rect(-2.44, .68, -2.20, .94, INK, .004); W.box(-2.39, .80, -2.36, .86, 0, .04, hx('7fb0c0')); W.box(-2.28, .80, -2.25, .86, 0, .04, hx('c98aa8')); lathe(k, [(.10, G_FLOOR), (.13, .40)], [MAUVE], 7, (-1.92, 2.95), False); k.face([V((-1.92 + .12 * math.cos(i * math.tau / 7), 2.95 + .12 * math.sin(i * math.tau / 7), .398)) for i in range(7)], INK)
    for y, c in ((-.55, hx('d99bbd')), (.25, hx('8fc4cf'))): block(k, 1.05, y - .29, G_FLOOR, 2.55, y + .29, G_FLOOR + .025, c, shade(c, 1.1))
    block(k, 2.12, -2.25, G_FLOOR, 2.62, -1.75, .52, hx('c98ab0'), hx('dba3c4'))
    lathe(k, [(.12, G_FLOOR), (.27, G_FLOOR + .13), (.31, G_FLOOR + .31), (.22, G_FLOOR + .53), (0, G_FLOOR + .62)], [shade(hx('a9a0dc'), x) for x in (.8, .95, 1.05, 1.15)], 5 if k.far else 9, (2.30, 1.15))
    if not k.far:
        k.tube((1.95, .78, G_FLOOR + .09), (2.60, .78, G_FLOOR + .09), .09, .09, hx('e0c27a'), 8)
        disc(k, B, 2.3, 2.45, .17, .03, INK, 10); disc(k, B, 2.3, 2.45, .145, .035, hx('f3efe6'), 10); [k.face([B.p(2.3 + p * math.cos(t) - q * math.sin(t), 2.45 + p * math.sin(t) + q * math.cos(t), .04) for p, q in ((0, -.008), (l, -.008), (l, .008), (0, .008))], INK) for t, l in ((1.9, .09), (.3, .12))]
    # strip lights: two on the ceiling carry the light nodes, the rest only glow
    U = Side(k, (0, 0, G_CEIL), (1, 0, 0)); U.p = lambda u, z, o=0: V((u, -z, G_CEIL - o))
    for y in (-1.5, 1.2): batten(k, U, 0, -y, 1.9, False, 'glow_tube')
    for s, u, z, up in ((B, -.85, 2.62, False), (B, 1.10, 2.62, False), (L, -1.45, 1.75, True), (L, 1.65, 1.75, True), (R, -1.6, 1.75, True), (R, 1.05 + .15, 1.55, True)): batten(k, s, u, z, 1.15, up, 'glow_tube')

# ---- karaoke bar: 6.0 x 8.0, ground floor 3.5, first floor 4.0
PURP, PURP_D, BAND, FRM, ROOM = hx('b7a6e0'), hx('9c8bca'), hx('c8afe8'), hx('675c8a'), hx('a198d0')
K_HW, K_YF, K_YB, K_F1, K_F2 = 2.92, -3.92, 3.92, .30, 3.85
K_DOOR, K_WIN, K_SIDE = (-1.9, .30, 1.9, 3.0), (-1.62, 4.40, 1.62, 6.30), (-2.80, 4.40, -.20, 6.30)
def cloud(k, s, u, z, size, c, ink):
    P = puff(u, z, size, k.far)
    if k.far:
        with k.neon(ink): k.face([s.p(*p, .12) for p in P], W1)
        k.face([s.p(u + (a - u) * .82, z + (b - z) * .80, .14) for a, b in P], c); return
    k.face([s.p(*p, .15) for p in P], c)
    for a, b in zip(P, P[1:] + P[:1]): k.face((s.p(*a, .0), s.p(*b, .0), s.p(*b, .15), s.p(*a, .15)), shade(c, .8))
    inn = [(u + (a - u) * .55 - .06 * size, z + (b - z) * .5 + .05 * size) for a, b in P]; k.face([s.p(*p, .158) for p in inn], shade(c, 1.12))
    with k.neon(ink): ribbon(k, s, P, .05, .10, .18, W1, True)
def spark(k, s, u, z, r):
    with k.neon(GOLD):
        if k.far: k.face([s.p(*p, .08) for p in star(u, z, r, r * .3, 4)], W1)
        else: prism(k, s, star(u, z, r, r * .30, 4), 0, .08, W1, edge=W1)
def ktv_shell(k):
    F, R, B, L = sides(k, K_HW, K_YF, K_YB); T, M = 7.14, 3.5; low = shade(PURP, .94); paint = lambda z: PURP if z >= M else low
    F.wall(-K_HW, 0, K_HW, T, [K_DOOR, K_WIN], paint, 0, (M,)); R.wall(K_YF, 0, K_YB, T, [K_SIDE], paint, 0, (M,))
    for s, a in ((B, K_HW), (L, K_YB)): s.wall(-a, 0, a, T, [], paint, 0, () if k.far else (M,))
    flat(k, -K_HW + .1, K_YF + .1, K_HW - .1, K_YB - .1, 7.12, hx('a79fca'))
    ring_beam(k, -3.0, -4.0, 3.0, 4.0, 3.45, 3.85, .09, BAND, shade(BAND, 1.1)); ring_beam(k, -3.0, -4.0, 3.0, 4.0, 7.08, 7.5, .30, BAND, shade(BAND, 1.1))
    for s, a in ((F, K_HW), (R, K_YB), (L, K_YB), (B, K_HW)):   # dark foot, broken by the door
        for u0, u1 in ((-a - .05, -2.0), (2.0, a + .05)) if s is F else ((-a, a),): s.box(u0, 0, u1, .28, 0, .05, PURP_D, 'bdlr' if k.far else 'bd')
    with k.neon(PINK):                                           # lines round the two bands
        for s, a in ((F, 3.0), (R, 4.0), (L, 4.0)):
            for z in (3.65, 7.29): s.box(-a - .03, z - .035, a + .03, z + .035, .08, .11, W1, 'b' if not k.far else 'btdlr')
    # street door
    for h in (K_DOOR, K_WIN): reveal(k, F, h, shade(PURP, .85), .2, h is K_WIN)
    reveal(k, R, K_SIDE, shade(PURP, .85), .2)
    block(k, -1.95, K_YF - .34, 0, 1.95, K_YF + .2, .30, hx('b9b0cf'), hx('cdc5dd')); block(k, -2.15, K_YF - .68, 0, 2.15, K_YF - .34, .15, hx('aaa0c4'), hx('cdc5dd'))
    f = FRM; glazing(k, F, (-1.9, .30, -.95, 3.0), (), 2.42, f, .14); glazing(k, F, (.95, .30, 1.9, 3.0), (), 2.42, f, .14)
    for z in (2.42, 2.94): F.box(-.95, z, .95, z + .06, -.17, -.106, f, 'btdlr' if k.far else 'lr')
    for s in (-1, 1):
        if k.far: F.box(min(s * .03, 0), .30, max(s * .03, 0), 2.42, -.17, -.11, f, 'btd'); continue
        a, b = sorted((s * .005, s * .93)); g = shade(f, 1.12)
        for u0, u1 in ((a, a + .09), (b - .09, b)): F.box(u0, .32, u1, 2.41, -.175, -.115, g, 'td')
        for z0, z1 in ((.32, .56), (2.32, 2.41)): F.box(a + .09, z0, b - .09, z1, -.175, -.118, g, 'lr')
        u = s * .16; sweep(k, [F.p(u, 1.0, -.14), F.p(u, 1.0, -.06), F.p(u, 1.6, -.06), F.p(u, 1.6, -.14)], .018, hx('d9d2e6'), 4, (1, 0, 0))
        with k.on('glass', 'glass'): F.sheet(a + .09, .56, b - .09, 2.32, -.145)
    if not k.far:
        with k.on('glass', 'glass'): F.sheet(-.95, 2.48, .95, 2.94, -.14)
        for u, z, a, h in ((-.72, .9, .13, 1.1), (-.50, .9, .05, 1.1), (1.15, .8, .13, 1.2)): shine(k, F, u, z, a, h, -.128)
    # windows upstairs
    glazing(k, F, K_WIN, (-.81, 0, .81), None, f, .12); glazing(k, R, K_SIDE, (-1.93, -1.07), None, f, .12)
    if not k.far:
        for u, a, h in ((-.60, .14, 1.0), (.95, .14, 1.0)): shine(k, F, u, 4.75, a, h, -.108)
        shine(k, R, -1.78, 4.75, .14, 1.0, -.108)
    for s, h in ((F, K_WIN), (R, K_SIDE)):
        u0, z0, u1, z1 = h
        if not k.far: s.box(u0 - .08, z0 - .09, u1 + .08, z0, 0, .09, BAND, 'b', shade(BAND, 1.1))
        with k.neon(PINK): ribbon(k, s, loop(u0 - .17, z0 - .17, u1 + .17, z1 + .15, 0 if k.far else .07), .05, 0, .06, W1, True, k.far)
        with k.neon(CYAN): ribbon(k, s, loop(u0 - .36, z0 - .33, u1 + .36, z1 + .31, 0 if k.far else .10), .065, 0, .08, W1, True, k.far)
    with k.neon(PINK): ribbon(k, F, [(-2.08, .34), (-2.08, 3.08), (-1.98, 3.18), (1.98, 3.18), (2.08, 3.08), (2.08, .34)] if not k.far else [(-2.08, .34), (-2.08, 3.18), (2.08, 3.18), (2.08, .34)], .07, 0, .07, W1, False, k.far)
    with k.neon(CYAN):
        for u in (-2.76, 2.76): F.box(u - .03, .34, u + .03, 3.36, 0, .07, W1, 'b' if not k.far else 'btdlr')
        R.box(-3.77, .34, -3.71, 3.36, 0, .07, W1, 'b' if not k.far else 'btdlr')
    # clouds and stars
    cloud(k, F, -2.20, 6.52, .84, hx('cfe3fa'), CYAN); cloud(k, F, 1.98, 4.28, .84, hx('e6c9f4'), LILAC)
    if not k.far: cloud(k, F, -1.32, 6.90, .36, hx('f4bfe6'), PINK)
    for u, z, r in ((2.12, 6.72, .17), (2.46, 6.34, .26), (-2.46, 4.72, .30), (-1.98, 4.36, .15)): spark(k, F, u, z, r)
    with k.neon(PINK):
        P = star(2.48, 4.98, .25, .115, 5); k.face([F.p(*p, .08) for p in P], W1) if k.far else ribbon(k, F, P, .045, 0, .08, W1, True)
    # wall lamps by the door
    for u in (-2.42, 2.42):
        with k.lamp(): F.box(u - .065, 1.84, u + .065, 2.22, .05, .15, W1, 'b' if not k.far else 'btdlr')
        if not k.far: F.box(u - .085, 2.22, u + .085, 2.27, 0, .17, f); F.box(u - .085, 1.79, u + .085, 1.84, 0, .17, f); F.box(u - .05, 1.84, u + .05, 2.22, 0, .05, f, 'bftd')
    for x, s in ((-2.42, 1.15), (2.42, 1.1)): agave(k, x, K_YF - .42, s)
    # roof board on two legs
    S = Side(k, (0, -3.62, 0), (1, 0, 0)); z0, z1 = 7.78, 9.15; P = loop(-2.18, z0, 2.18, z1, 0 if k.far else .12); prism(k, S, P, -.26, 0, hx('8a78b4'), True)
    k.split('sign_roof', (0, 0, 0), lambda: S.sheet(-1.95, z0 + .21, 1.95, z1 - .21, .012), 'sign_face')
    with k.neon(PINK): ribbon(k, S, loop(-2.04, z0 + .13, 2.04, z1 - .13, 0 if k.far else .09), .07, 0, .035, W1, True, k.far)
    for x in (-1.7, 1.7):
        block(k, x - .06, -3.80, 7.12, x + .06, -3.68, z0, FRM)
        if not k.far: sweep(k, [V((x, -3.34, 8.75)), V((x, -2.35, 7.12))], .035, FRM, 4, (1, 0, 0)); block(k, x - .11, -2.46, 7.12, x + .11, -2.24, 7.17, FRM)
    # right side: machines, boxes, pipes
    w = hx('dcdbe8')
    for u, z in ((1.35, 5.45), (-2.35, 1.75)): R.box(u, z, u + .95, z + .72, .06, .40, w, 'bd') if k.far else aircon(k, R, u, z, .95, .72, .34, w)
    if k.far: block(k, 1.1, 1.9, 7.12, 2.2, 2.6, 7.95, w); R.box(-.05, 1.25, .45, 1.95, 0, .18, GREY, 'bd'); return
    R.box(-.05, 1.25, .45, 1.95, 0, .18, GREY); R.box(.07, 1.55, .21, 1.72, .18, .19, hx('e8d79a')); R.box(1.0, 1.2, 1.45, 2.1, 0, .16, GREY); R.rect(1.06, 1.26, 1.39, 2.04, shade(GREY, .9), .166); R.box(-3.35, .30, -2.95, 1.05, 0, .16, GREY_D)
    pipe(k, R, [(1.85, 5.42, .06), (1.85, 4.15, .06), (2.35, 4.15, .06), (2.35, 3.9, .13), (2.35, 3.3, .13), (2.35, .3, .06)], .035, GREY); pipe(k, R, [(.2, 1.95, .06), (.2, 2.7, .06), (1.2, 2.7, .06), (1.2, 2.1, .06)], .025, GREY)
    pipe(k, R, [(.1, 1.25, .06), (.1, .05, .06)], .025, GREY); pipe(k, R, [(1.22, 1.2, .06), (1.22, .05, .06)], .025, GREY); pipe(k, R, [(-1.88, 1.72, .06), (-1.88, 1.2, .06), (-.05, 1.45, .06)], .025, GREY); pipe(k, R, [(3.55, 7.1, .13), (3.55, .05, .13)], .045, PURP_D)
    pipe(k, L, [(1.8, 7.1, .045), (1.8, .05, .045)], .045, PURP_D); pipe(k, B, [(2.5, 7.1, .13), (2.5, .05, .13)], .045, PURP_D); B.box(-1.9, 0, -.9, 2.1, 0, .03, FRM, 'bd'); B.box(-1.83, .04, -.97, 2.03, .03, .036, hx('857aa8')); B.box(-1.05, .95, -1.0, 1.1, .036, .09, w); aircon(k, B, .6, 4.9, .95, .72, .34, w)
    block(k, 1.1, 1.9, 7.16, 2.25, 2.6, 7.95, w, shade(w, 1.05)); A = Side(k, (0, 1.9, 0), (1, 0, 0)); disc(k, A, 1.52, 7.55, .28, .006, INK, 10); disc(k, A, 1.52, 7.55, .08, .012, w, 6); [A.rect(1.90, 7.30 + i * .11, 2.15, 7.35 + i * .11, shade(w, .6), .006) for i in range(5)]
    sweep(k, [(2.25, 2.3, 7.35), (2.6, 2.3, 7.35), (2.6, 3.3, 7.35), (2.6, 3.3, 7.12)], .04, GREY, 4, (0, 0, 1))

def curtain(k, s, u0, u1, z0, z1, o, c, tie):
    """pleated cloth gathered towards the edge; drawn from both sides"""
    if k.far: k.face([s.p(u0, z0, o), s.p(u1, z0, o), s.p(u1, z1, o), s.p(u0, z1, o)][::-1], c); return
    n = 7; zm = z0 + (z1 - z0) * .42; edge = u0 if tie < 0 else u1; row = lambda z, f: [(edge + (u0 + (u1 - u0) * i / n - edge) * f, z, o + (.035 if i % 2 else -.035)) for i in range(n + 1)]
    R = [row(z0, .80), row(zm, .55), row(z1, 1.0)]
    for A, B in zip(R, R[1:]):
        for i in range(n): P = [s.p(*q) for q in (A[i], A[i + 1], B[i + 1], B[i])]; x = shade(c, 1.08 if i % 2 else .88); k.face(P, x); k.face(P[::-1], x)
def sofa(k, s, a, b, n, z, c, skip=False):
    """seat with a back against the wall s (seen from the room): a..b along the wall, n cushions"""
    e = Side(k, s.p(0, 0, 0), s.r); w = (b - a) / n
    for i in range(1 if k.far else n):                           # the outline runs in (out, z); it is pushed along the wall
        u0, u1 = (a, b) if k.far else (a + w * i + .012, a + w * (i + 1) - .012); P = [(.02, z + .08), (.86, z + .08), (.88, z + .40), (.84, z + .46), (.34, z + .44), (.24, z + .92), (.06, z + .94)]
        A, B = [e.p(u0, h, o) for o, h in P], [e.p(u1, h, o) for o, h in P]; m = len(P)
        for j in range(m):
            if j not in (0, 6): q = (j + 1) % m; k.face((A[j], A[q], B[q], B[j])[::-1], c if j != 3 else shade(c, 1.1))
        k.face(A, shade(c, .9)); k.face(B[::-1], shade(c, .9))
def ball(k, c, r, n, m):
    """mirror ball: every facet its own pale tint"""
    tint = [hx(x) for x in ('f2e9ff', 'bfe6ff', 'ffc9ec', 'c9b8f0', 'fff2c9', 'a9c2ee')]; P = lambda i, j: V(c) + V((math.sin(j * math.pi / m) * math.cos(i * math.tau / n), math.sin(j * math.pi / m) * math.sin(i * math.tau / n), -math.cos(j * math.pi / m))) * r
    for j in range(m):
        for i in range(n): Q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]; k.face(Q[:1] + Q[2:] if j == 0 else Q[:3] if j == m - 1 else Q, random.choice(tint))
def ktv_interior(k):
    # downstairs: lobby
    x0, x1, y0, y1, z0, z1 = -2.74, 2.74, K_YF + .2, .70, K_F1 + .005, 3.32; c = hx('ecccdc')
    F, R, B, L = lining(k, x0, y0, x1, y1, z0, z1, c, hx('f2e6ee'), ((-1.9, z0, 1.9, 3.0),)); mid = [hx('e6cfe0'), hx('cfc4e4')]; checker(k, x0, y0, x1, y1, z0, .62, lambda i, j: mid[(i + j) % 2])
    D = Side(k, (0, -1.15, 0), (1, 0, 0)); w = hx('a8849a')     # reception desk
    block(k, -2.05, -1.15, z0, -.15, -.55, 1.30, hx('b98ab4'), None); block(k, -2.12, -1.24, 1.30, -.08, -.48, 1.37, hx('efe2ee'), None, True)
    with k.neon(PINK): D.box(-2.0, .48, -.2, .53, 0, .02, W1, 'b' if not k.far else 'btdlr')
    U = Side(k, (0, 0, z1), (1, 0, 0))
    def ceiling(x, y, r, z):
        n = 5 if k.far else 9
        if not k.far: lathe(k, [(r + .03, z - .05), (r + .03, z)], [hx('cbbbd8')], n, (x, y), False); k.face([V((x + (r + .03) * math.cos((i + .5) * math.tau / n), y - (r + .03) * math.sin((i + .5) * math.tau / n), z - .05)) for i in range(n)], hx('cbbbd8'))
        with k.lamp(): k.face([V((x + r * math.cos(i * math.tau / n), y - r * math.sin(i * math.tau / n), z - .055)) for i in range(n)], W1)
    ceiling(0, -1.9, .30, z1)
    if not k.far:
        for i in range(3): D.box(-1.95 + i * .6, .64, -1.45 + i * .6, 1.16, 0, .02, hx('c99fc4'))
        block(k, -1.55, -1.0, 1.37, -1.15, -.94, 1.66, INK, None, True); block(k, -1.42, -1.02, 1.37, -1.28, -.90, 1.39, INK); block(k, -.62, -1.05, 1.37, -.38, -.85, 1.42, hx('f4efe2'))
        B.box(-2.0, 1.65, -.3, 1.70, 0, .24, w, ''); [B.box(u, 1.70, u + .09, 1.70 + h, .06, .16, hx(c)) for u, h, c in ((-1.85, .28, '7fb0c0'), (-1.68, .22, 'c98aa8'), (-1.5, .30, 'd9b45f'), (-1.15, .24, '8fc49a'), (-.95, .28, 'c98aa8'), (-.7, .2, '7fb0c0'))]
        B.box(.55, z0, 1.45, 2.45, 0, .04, w, 'bd'); B.rect(.63, z0 + .04, 1.37, 2.37, hx('8d76a0'), .046); B.box(1.24, 1.25, 1.29, 1.45, .046, .10, hx('efe2ee'))
        with k.neon(GOLD): ribbon(k, B, star(2.10, 2.35, .30, .14, 5), .04, 0, .05, W1, True)
        for s, a, b in ((L, y0, y1), (R, -y1, -y0)): s.box(a, z0, b, z0 + .12, 0, .02, shade(c, .8), 'bdlr')
    sofa(k, R, .55, 2.25, 2, z0, hx('cf83b4')); agave(k, 2.30, .25, 1.0, hx('b9a0dc'), z0, 7); agave(k, -2.38, -2.9, .95, hx('b9a0dc'), z0, 7)
    # upstairs: one karaoke room
    x0, y1, z0, z1 = -1.75, 1.28, K_F2, 6.95; zn = z0 + 1.10
    F, R, B, L = lining(k, x0, y0, x1, y1, z0, z1, lambda z: ROOM if z >= zn else hx('b98cc6'), hx('8078b0'), (K_WIN,), (K_SIDE,), (zn,))
    T = [hx(c) for c in ('e7c3dc', 'bfd3ee', 'efe2c6', 'cdbfe8')]; checker(k, x0, y0, x1, y1, z0, .56, lambda i, j: T[(i + 2 * j) % 4])
    with k.neon(PINK):
        for s, a, b in ((B, x0, x1), (L, y0, y1)): s.box(a, zn - .03, b, zn + .03, 0, .035, W1, 'blr' if not k.far else 'btdlr')
    pk = hx('d070a8'); sofa(k, B, x0 + .02, 2.30, 4, z0, pk); sofa(k, L, -2.55, .38, 3, z0, pk)
    if not k.far: block(k, x0 + .02, .36, z0 + .44, x0 + .30, 1.20, z0 + .93, pk)
    for s, a in ((B, 2.30), (L, -2.72)): s.box(a, z0 + .06, a + .17, z0 + .66, .02, .88, shade(pk, .88), 'bd', pk)
    S = Side(k, B.p(0, 0, 0), B.r); S.box(.05, zn + .18, 2.20, zn + 1.46, 0, .07, INK)           # big screen
    k.split('glow_screen', (0, 0, 0), lambda: S.sheet(.12, zn + .25, 2.13, zn + 1.39, .076), 'glow_screen')
    block(k, -.10, -1.75, z0 + .40, 1.30, -.95, z0 + .46, hx('c9a0b4'), hx('dfbfcb'), True)        # table
    for x in (-.02, 1.16):
        for y in (-1.68, -1.08): block(k, x, y, z0, x + .06, y + .06, z0 + .40, hx('a8849a'))
    c = (.35, -1.35, 6.02); ball(k, c, .27, 7 if k.far else 12, 4 if k.far else 7)
    block(k, c[0] - .012, c[1] - .012, c[2] + .26, c[0] + .012, c[1] + .012, z1, INK); k.far or block(k, c[0] - .07, c[1] - .07, z1 - .04, c[0] + .07, c[1] + .07, z1, INK, None, True)
    U = lambda s, u0, u1, o: s.box(u0, z1 - .10, u1, z1 - .06, o - .02, o + .02, INK, ''); U(B, -1.3, 1.9, .75); U(L, -2.3, .1, .75)          # lamp rails
    for i, (s, u, ink) in enumerate(((B, -.9, CYAN), (B, .6, PINK), (B, 1.7, GOLD), (L, -1.9, LILAC), (L, -.5, CYAN))):
        a = s.p(u, z1 - .14, .75); d = V((.35 - a.x, -1.35 - a.y, -1.6)).normalized() * .5 + V((0, 0, -.75)); d.normalize(); b = a + d * .24
        if not k.far: k.tube(a, b, .055, .085, FRM, 7); k.tube(s.p(u, z1 - .06, .75), a + d * .05, .018, .018, INK, 3, False)
        q = d.to_track_quat('Z', 'Y'); n = 4 if k.far else 7
        with k.neon(ink): k.face([b + d * .004 + q @ V((.073 * math.cos(j * math.tau / n), .073 * math.sin(j * math.tau / n), 0)) for j in range(n)], W1)
    cu = hx('9c82cf')
    for s, h in ((F, K_WIN), (R, K_SIDE)):
        a, b = -h[2], -h[0]; curtain(k, s, a - .04, a + .62, 4.36, 6.46, .10, cu, -1); curtain(k, s, b - .62, b + .04, 4.36, 6.46, .10, cu, 1)
        if not k.far: s.box(a - .10, 6.46, b + .10, 6.50, .07, .12, FRM, '')
    for s, u in ((B, -1.45), (L, -3.3)):                         # loudspeakers
        s.box(u, 5.95, u + .36, 6.50, .06, .34, INK, 'b' if k.far else '')
        if not k.far: disc(k, s, u + .18, 6.12, .12, .346, hx('8d86a8')); disc(k, s, u + .18, 6.36, .065, .346, hx('8d86a8'), 7)
    if k.far: return
    for u, z, r, col in ((-2.35, zn + .62, .34, 'c98aa8'), (-1.45, zn + .78, .30, '8fb8d8'), (-.55, zn + .62, .34, 'b49adc')):          # pictures, no lettering
        L.box(u - r, z - .42, u + r, z + .42, 0, .035, FRM); L.rect(u - r + .05, z - .37, u + r - .05, z + .37, shade(hx(col), .62), .041)
    with k.neon(GOLD): ribbon(k, L, star(-2.35, zn + .62, .21, .10, 5), .03, .03, .06, W1, True); ribbon(k, B, star(-.55, zn + .95, .24, .11, 5), .035, 0, .05, W1, True)
    wave = lambda u0, z, n: [(u0 + i * .11, z + .07 * math.sin(i * 1.25)) for i in range(n)]
    with k.neon(CYAN): ribbon(k, L, wave(-.80, zn + .55, 6), .03, .03, .06); ribbon(k, B, wave(-1.25, zn + .42, 9), .035, 0, .05)
    with k.neon(PINK): ribbon(k, L, wave(-.80, zn + .73, 6), .03, .03, .06); ribbon(k, B, wave(-1.25, zn + .58, 9), .035, 0, .05)
    zt = z0 + .46                                                # drinks, song book, microphone
    for x, y, col in ((.10, -1.15, 'e79aa8'), (.28, -1.02, 'f0c987'), (.95, -1.10, '9fd0d8'), (.12, -1.50, 'c9a6e4')): lathe(k, [(.038, zt), (.05, zt + .15)], [hx(col)], 6, (x, y)); sweep(k, [(x, y, zt + .12), (x + .03, y + .02, zt + .23)], .007, hx('f4efe2'), 3)
    block(k, .72, -1.40, zt, 1.02, -1.18, zt + .03, hx('f4efe2')); k.tube((.46, -1.55, zt + .035), (.68, -1.47, zt + .035), .018, .028, INK, 5); ball(k, (.71, -1.46, zt + .04), .042, 5, 4)
    for u, t, col in ((-.9, .2, 'f0c0dc'), (1.2, -.25, 'bfd3ee')): P = [V((u + .19 * math.cos(a), .93 + o, z0 + .68 + .19 * math.sin(a))) for o in (0, .12) for a in (t + j * math.pi / 2 for j in range(4))]; col = hx(col); k.face(P[:4], col); [k.face((P[j], P[j + 4], P[(j + 1) % 4 + 4], P[(j + 1) % 4]), shade(col, .85)) for j in range(4)]

def paving(k, x0, y0, x1, y1, step):
    c = hx('c9c5d6'); block(k, x0, y0, -.12, x1, y1, -.004, shade(c, .75), shade(c, .8)); nx, ny = (1, 1) if k.far else (round((x1 - x0) / step), round((y1 - y0) / step)); g = .012
    for i in range(nx):
        for j in range(ny): flat(k, x0 + (x1 - x0) * i / nx + g, y0 + (y1 - y0) * j / ny + g, x0 + (x1 - x0) * (i + 1) / nx - g, y0 + (y1 - y0) * (j + 1) / ny - g, 0, shade(c, random.uniform(.95, 1.05)))
def gym_sidewalk(k): paving(k, -3.4, -5.0, 3.4, 3.9, 1.1)
def ktv_sidewalk(k): paving(k, -3.5, -5.6, 3.5, 4.4, 1.15)

# ---- lights: suggested values for three.js physical lights at exposure 1, tuned on pictures, not measured in a game. Positions in the GLB's frame (y up, front +z)
def kelvin(t):
    """sRGB colour of a glowing body (Tanner Helland's fit)"""
    t /= 100; g = 99.4708 * math.log(t) - 161.1196; b = 0 if t <= 19 else 138.5177 * math.log(t - 10) - 305.0448; return '#%02X%02X%02X' % (255, round(max(0, min(255, g))), round(max(0, min(255, b))))
def point(n, at, k, cd, r, color=None): return dict(name=f'light_{n}', at=at, type='point', kelvin=k, color=color or kelvin(k), intensity=cd, range=r)
LIGHTS = {'gym_shell': [point(1, [3.05, 2.165, .72], 2700, 3, 5)],
          'gym_interior': [point(1, [0, 2.65, 1.5], 3500, 8, 8), point(2, [0, 2.65, -1.2], 3500, 8, 8)],
          'ktv_shell': [point(1, [0, 2.6, 5.1], 6500, 7, 7, '#FF77D2'), point(2, [0, 8.46, 5.3], 6500, 9, 6, '#FFB3E6')],
          'ktv_interior': [point(1, [0, 3.0, 1.9], 2700, 7, 7), point(2, [.35, 6.02, 1.35], 2700, 7, 7, '#FFB59A')]}

def png(w, h, px):
    raw = b''.join(b'\0' + bytes(v for x in range(w) for v in px(x, y)) for y in range(h)); part = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(raw, 9)) + part(b'IEND', b'')
def strip_picture(): return png(4, 4, lambda x, y: bytes.fromhex(NEON[x]))
def screen_picture():
    """soft pastel diamonds and dots, drawn here"""
    r = random.Random(5); D = [(r.uniform(0, 64), r.uniform(0, 32), r.uniform(3, 9), r.choice((1, 2)), bytes.fromhex(r.choice(('FF8FD0', '8FE3FF', 'FFE08F', 'B89CFF', 'A8F0D0')))) for _ in range(26)]
    def px(x, y):
        c = [150 + 60 * x / 64, 130 + 50 * y / 32, 225]
        for a, b, s, p, col in D: d = (abs(x - a) ** p + abs(y - b) ** p) ** (1 / p); t = max(0, min(1, (s - d) * .8)) * .6; c = [u + (v - u) * t for u, v in zip(c, col)]
        return [round(v) for v in c]
    return png(64, 32, px)
def finish(path, name, far):
    """pictures of the glowing materials and the light nodes: written into the file directly"""
    g, blob = glb.load(path); blob = bytearray(blob[:g['buffers'][0]['byteLength']])
    for m in g['materials']:
        if m['name'] not in ('glow_neon', 'glow_screen') or name == 'gym_interior': continue
        blob += b'\0' * (-len(blob) % 4); data = strip_picture() if m['name'] == 'glow_neon' else screen_picture(); near = m['name'] == 'glow_neon'
        g.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data)}); blob += data
        for key, v in (('images', {'bufferView': len(g['bufferViews']) - 1, 'mimeType': 'image/png', 'name': m['name']}), ('samplers', {'magFilter': 9728, 'minFilter': 9728, 'wrapS': 33071, 'wrapT': 33071} if near else {'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071})): g.setdefault(key, []).append(v)
        g.setdefault('textures', []).append({'source': len(g['images']) - 1, 'sampler': len(g['samplers']) - 1}); t = {'index': len(g['textures']) - 1}
        m['emissiveTexture'] = t; m['pbrMetallicRoughness']['baseColorTexture'] = t; m['pbrMetallicRoughness']['baseColorFactor'] = [.55, .55, .55, 1] if near else [.25, .25, .25, 1]; m['emissiveFactor'] = [1, 1, 1]
    g['buffers'][0]['byteLength'] = len(blob)
    for l in [] if far else LIGHTS.get(name, ()):
        g['scenes'][0]['nodes'].append(len(g['nodes'])); g['nodes'].append({'name': l['name'], 'translation': l['at'], 'extras': {k: v for k, v in l.items() if k not in ('name', 'at')}})
    glb.save(path, g, bytes(blob))

LOOK = {'sign_face': ('f4f1f6', .5), 'glass': ('b9dbe4', .08), 'glow_lamp': ('f3e3c4', .4, 'FFD08A'), 'glow_tube': ('f3ecd8', .4, 'FFE9BE'), 'glow_neon': ('ffffff', .4, 'FFFFFF'), 'glow_screen': ('5a7f8c', .4, '8FDCE8')}
def look(n):
    m = material(n, False); m.use_backface_culling = True; b = m.node_tree.nodes['Principled BSDF']
    if n == 'shop_paint': b.inputs['Roughness'].default_value = .8; return m
    m.node_tree.links.clear(); out = next(x for x in m.node_tree.nodes if x.type == 'OUTPUT_MATERIAL'); m.node_tree.links.new(b.outputs[0], out.inputs[0]); c = LOOK[n]; b.inputs['Base Color'].default_value = (*hx(c[0]), 1); b.inputs['Roughness'].default_value = c[1]
    if n == 'glass': b.inputs['Alpha'].default_value = .16; m.surface_render_method = 'BLENDED'
    if c[2:]: b.inputs['Emission Color'].default_value = (*hx(c[2]), 1); b.inputs['Emission Strength'].default_value = 1
    return m
def draw(f, far): random.seed(7); k = Shop(far); f(k); return k
def build(n, far, out):
    bpy.ops.wm.read_factory_settings(use_empty=True); k = draw(THINGS[n], far); solid = [k.bm]; shop, part = n.split('_')
    if part != 'sidewalk': solid.append(draw(THINGS[shop + ('_interior' if part == 'shell' else '_shell')], far).bm)
    v, p = [], []
    for bm in solid:
        m = len(v); bm.verts.index_update(); v += [x.co.copy() for x in bm.verts]; p += [[m + x.index for x in y.verts] for y in bm.faces]
    m = len(v); v += [V((a, b, -.001)) for a, b in ((-20, -20), (20, -20), (20, 20), (-20, 20))]; p.append([m, m + 1, m + 2, m + 3])
    if part != 'sidewalk': occlude(k.bm, BVHTree.FromPolygons(v, p), .45, .9)
    name = 'shop_' + n; tris, mats = {}, {}; L = [(name, k.bm, 'shop_paint')] + [(a, x.bm, b) for a, (x, b) in k.layers.items()] + [(a, b, d) for a, b, c, d in k.nodes]
    for node, bm, mat in L:
        if not bm.faces: continue
        bm.normal_update(); me = bpy.data.meshes.new(node); bm.to_mesh(me); bm.free(); me.materials.append(mats.setdefault(mat, None) or mats.update({mat: look(mat)}) or mats[mat])
        if mat != 'shop_paint': me.color_attributes.remove(me.color_attributes['Color'])
        if mat in ('glass', 'glow_lamp', 'glow_tube') and me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
        o = bpy.data.objects.new(node, me); bpy.context.scene.collection.objects.link(o); me.calc_loop_triangles(); tris[node] = len(me.loop_triangles)
    os.makedirs(out, exist_ok=True); path = os.path.join(out, name + ('_far' if far else '') + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB'); finish(path, n, far); print('STATS', os.path.basename(path), sum(tris.values()), tris)

THINGS = {f.__name__: f for f in (gym_shell, gym_interior, gym_sidewalk, ktv_shell, ktv_interior, ktv_sidewalk)}
if __name__ == '__main__':
    A = sys.argv[1:]; out = os.path.join(SHELF, 'shops')
    if '--out' in A: i = A.index('--out'); out = A[i + 1]; del A[i:i + 2]
    for n in A or THINGS:
        for far in (False, True): build(n, far, out)
