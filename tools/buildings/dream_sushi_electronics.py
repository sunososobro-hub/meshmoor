"""Conveyor-belt sushi shop and electronics shop (GH #558 batch 4). Original procedural models, no brands, no lettering. Metres, origin on the ground in the middle of
the 6 x 7 m walls, front = -y here (+z in the GLB). Every shop is three files that go to the same place:
  shop_<name>_shell      walls, roof, doors, blank board (node sign_board, material sign_face, UV 0..1), see-through panes (node glass), inner wall faces, floor
  shop_<name>_interior   furniture and lamps
  shop_<name>_sidewalk   optional slab, its top is the shop's zero: lift everything 0.12 m when you use it on bare ground
Lit faces are materials glow_*: emissive only, set emissive to 0 to switch off. light_1, light_2 are empty nodes, numbers in `extras`, same as `lights` in index.json.
  sushi         the floor is 0.28 m up, behind a boardwalk. In the interior the node `belt` is the track; its children dish_01.. are pairs of plates. belt.extras.path is the
                closed middle line [[x, z]...] in the belt's own frame, `length` its length, dish extras.s where that pair starts: add speed * time to s, modulo length,
                put the pair on the line and turn it along (the track is not a circle, so turning the whole node would push it through the counter)
  electronics   all old televisions and gadgets share one material glow_screen with a 64 x 32 palette picture (4 x 2 cells)
Each file has a _far version: no glass, no light nodes.
  python3 tools/buildings/dream_sushi_electronics.py [sushi_shell ...] [--out folder]      (needs `pip install bpy`), then tools/bake.py on the output"""
import bpy, contextlib, math, os, random, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
from street_shops import BOARD, SHELF, Set, Side, aircon, block, flat, hx, jitter, lathe, occlude, pipe, ring_beam, shade, sides, sweep
from base import glb
V = Vector
mix = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))

class Shop(Set):
    """a Set whose lit faces, panes and boards each collect in one node"""
    def __init__(s, far): super().__init__(far); s.bag = {}
    @contextlib.contextmanager
    def on(s, node, mat=None):
        if node not in s.bag: t = Set(s.far); s.bag[node] = (t.bm, t.col, mat or node)
        keep = s.bm, s.col; s.bm, s.col = s.bag[node][:2]
        try: yield
        finally: s.bm, s.col = keep

def frame(s, h, c, t=.05, o0=-.08, o1=.0, skip='b', bottom=True):
    """four bars round a hole"""
    u0, z0, u1, z1 = h
    for a, b in ((u0, u0 + t), (u1 - t, u1)): s.box(a, z0, b, z1, o0, o1, c, skip + 'td')
    for a, b in ((z0, z0 + t), (z1 - t, z1)) if bottom else ((z1 - t, z1),): s.box(u0 + t, a, u1 - t, b, o0, o1, c, skip + 'lr')
def cheeks(s, h, c, d=.12, sill=True):
    """the four sides of a hole, facing into it"""
    u0, z0, u1, z1 = h; p = s.p; f = s.k.face; i = -d
    f((p(u0, z0, i), p(u0, z1, i), p(u0, z1, 0), p(u0, z0, 0))[::1], c); f((p(u1, z0, 0), p(u1, z1, 0), p(u1, z1, i), p(u1, z0, i)), c); f((p(u0, z1, i), p(u1, z1, i), p(u1, z1, 0), p(u0, z1, 0)), shade(c, .7))
    if sill: f((p(u0, z0, 0), p(u1, z0, 0), p(u1, z0, i), p(u0, z0, i)), c)
def seg(s, a, b, w, c, o=0):
    """flat beam between two points of a facade"""
    a, b = V(a), V(b); d = (b - a).normalized(); n = V((-d.y, d.x)) * w / 2; s.k.face([s.p(*q, o) for q in (a - n, b - n, b + n, a + n)], c)

# ---------------------------------------------------------------- sushi
WOOD, WOOD_D, WOOD_L, BEAM = hx('bd9878'), hx('76594a'), hx('d6b692'), hx('ab8467')
PLASTER, TILE, TILE_D, STONE, CLOTH, TAN = hx('f0e7d3'), hx('787a80'), hx('46484d'), hx('a29d93'), hx('f0e6d0'), hx('c3a077')
STEEL, DARK, IRON = hx('a9aeae'), hx('34373a'), hx('6c7275')
HW, YF, YB, FL, WT = 3.0, -3.5, 3.5, .28, 2.64
RIDGE, SLOPE, EAVE_F, EAVE_B, EAVE_X = 3.86, .335, -4.25, 4.0, 3.42
S_WIN, S_DOOR, S_SIDE = (-2.72, 1.17, -.88, 2.30), (-.68, FL, 1.34, 2.30), (-2.95, 1.20, -1.15, 2.10)
roof_z = lambda y: RIDGE - SLOPE * abs(y)
LANTERNS = [(x, -4.02) for x in (-3.02, -1.20, 1.28, 3.02)] + [(-3.20, 3.0), (3.20, 3.0)]

def paper_lantern(k, x, y, top, node='glow_lantern', r=.15, h=.40, cord=.12):
    """ribbed paper lantern on a cord; the paper is a lit face, rims and cord are painted"""
    n = 4 if k.far else 6; z1 = top - cord; z0 = z1 - h
    with k.on(node): lathe(k, [(r * .9, z0), (r * .9, z1)] if k.far else [(r * .66, z0), (r, z0 + h * .28), (r, z1 - h * .28), (r * .66, z1)], [BOARD] * 3, n, (x, y), False)
    if k.far: return
    for a, b in ((z1 - .005, z1 + .035), (z0 - .035, z0 + .005)): lathe(k, [(r * .70, a), (r * .70, b)], [WOOD_D], n, (x, y), b > z1)
    k.face([V((x + r * .7 * math.cos((i + .5) * math.tau / n), y + r * .7 * math.sin((i + .5) * math.tau / n), z0 - .035)) for i in range(n)][::-1], WOOD_D)
    sweep(k, [(x, y, z1 + .03), (x, y, top + .02)], .008, DARK, 3)

def tiled_slope(k, y0, sgn, cols, rows, n=16):
    """one roof slope from the eave (y0) to the ridge: overlapping rows, round ribs on top"""
    P = lambda x, y, d=0: V((x, y, roof_z(y) + d)); W = lambda *q: q if sgn < 0 else q[::-1]; X = EAVE_X
    for j in range(rows):
        a, b = y0 * (1 - j / rows), y0 * (1 - (j + 1) / rows)
        for i in range(cols): x0, x1 = -X + 2 * X * i / cols, -X + 2 * X * (i + 1) / cols; k.face(W(P(x0, a, .035), P(x1, a, .035), P(x1, b), P(x0, b)), jitter(TILE, .16))
        k.face(W(P(-X, a, -.01), P(X, a, -.01), P(X, a, .035), P(-X, a, .035)), TILE_D)
    if k.far: return
    w, h = .056, .085
    for i in range(n + 1):
        x = -X + w + (2 * X - 2 * w) * i / n; c = jitter(TILE, .08)
        k.face(W(P(x - w, y0 - .0, .01), P(x, y0, h), P(x, 0, h - .03), P(x - w, 0, -.01)), shade(c, .86)); k.face(W(P(x, y0, h), P(x + w, y0, .01), P(x + w, 0, -.01), P(x, 0, h - .03)), shade(c, 1.14))
        k.face(W(P(x - w, y0 - sgn * -.004, -.02), P(x + w, y0 - sgn * -.004, -.02), P(x, y0 - sgn * -.004, h)), TILE_D)

def sushi_roof(k):
    far = k.far
    tiled_slope(k, EAVE_F, -1, 1 if far else 16, 4 if far else 7); tiled_slope(k, EAVE_B, 1, 1 if far else 3, 3 if far else 6, 12)
    t = .09; X = EAVE_X
    for y0, s in ((EAVE_F, -1), (EAVE_B, 1)):                  # underside, eave board, barge boards
        q = [V((-X, y0, roof_z(y0) - t)), V((X, y0, roof_z(y0) - t)), V((X, 0, RIDGE - t)), V((-X, 0, RIDGE - t))]; k.face(q[::-1] if s < 0 else q, WOOD_D)
        E = Side(k, (0, y0, 0), (1, 0, 0) if s < 0 else (-1, 0, 0)); z = roof_z(y0); E.rect(-X, z - t, X, z - .01, BEAM)
        for x, d in ((X, 1), (-X, -1)):
            q = [V((x + d * .03, y, roof_z(y) + e)) for y, e in ((y0 * 1.01, -.17), (0, -.17), (0, .04), (y0 * 1.01, .04))]; k.face(q if (d > 0) == (s < 0) else q[::-1], BEAM)
            e = [] if far else [V((x + e, y, roof_z(y) + .04)) for y, e in ((y0 * 1.01, -d * .05), (0, -d * .05), (0, d * .03), (y0 * 1.01, d * .03))]
            if far: continue
            k.face(e[::-1] if (d > 0) == (s < 0) else e, shade(BEAM, 1.1))
            b = [V((x + e, y, roof_z(y) - .17)) for y, e in ((y0 * 1.01, -d * .06), (0, -d * .06), (0, d * .03), (y0 * 1.01, d * .03))]; k.face(b if (d > 0) == (s < 0) else b[::-1], WOOD_D)
            i = [V((x - d * .06, y, roof_z(y) + e)) for y, e in ((y0 * 1.01, -.17), (0, -.17), (0, -t), (y0 * 1.01, -t))]; k.face(i[::-1] if (d > 0) == (s < 0) else i, WOOD_D)
            c = [V((x + e, y0 * 1.01, roof_z(y0) + f)) for e, f in ((-.06 * d, -.17), (.03 * d, -.17), (.03 * d, .04), (-.06 * d, .04))]; k.face(c if (d > 0) == (s < 0) else c[::-1], BEAM)
    for a, z0, z1 in ((.15, 3.80, 3.90), (.10, 3.90, 4.0)) if not far else ((.13, 3.80, 4.0),): block(k, -X + .02, -a, z0, X - .02, a, z1, TILE_D if a > .12 else TILE, TILE)
    if far: return
    for s in (-1, 1): block(k, s * (X - .04) - .07, -.17, 3.74, s * (X - .04) + .07, .17, 4.0, TILE_D, TILE, True)
    for i in range(9):                                         # rafter ends under the front eave
        x = -3.20 + i * .80; z = lambda y: roof_z(y) - t; w = .035
        A, B = [[V((x + a, y, z(y) + b)) for a, b in ((-w, 0), (-w, -.07), (w, -.07), (w, 0))] for y in (-4.20, -3.5)]
        k.face(A, WOOD)
        for p, q in ((0, 1), (1, 2), (2, 3)): k.face((A[q], A[p], B[p], B[q]), BEAM)

def grille(k, s, h, n, c, o0=-.045, o1=-.01, rails=(), t=.016):
    """upright slats and a few rails"""
    u0, z0, u1, z1 = h
    for i in range(n): u = u0 + (u1 - u0) * (i + 1) / (n + 1); s.box(u - t, z0, u + t, z1, o0, o1, c, 'btd')
    for z in rails: s.box(u0, z - t, u1, z + t, o0, o1 - .008, c, 'blr')

def sushi_shell(k):
    far = k.far; F, R, B, L = sides(k, HW, YF, YB); wall = lambda z: STONE if z < FL else PLASTER
    F.wall(-HW, 0, HW, WT, [S_WIN, S_DOOR], wall, 0, (FL,))
    mir = (-S_SIDE[2], S_SIDE[1], -S_SIDE[0], S_SIDE[3])
    R.wall(YF, 0, YB, WT, [S_SIDE], wall, 0, (FL,)); L.wall(-YB, 0, -YF, WT, [mir], wall, 0, (FL,)); BW = (.9, 1.35, 2.1, 2.0); B.wall(-HW, 0, HW, WT, [] if far else [BW], wall, 0, (FL,))
    for s, d in ((R, 1), (L, -1)):                             # gable: plaster, tie beam, king post, struts
        top = lambda u: roof_z(u) - .05
        s.k.face([s.p(u, z) for u, z in ((-3.5, WT), (3.5, WT), (3.5, top(3.5)), (0, top(0)), (-3.5, top(3.5)))], PLASTER)
        s.box(-3.5, WT - .10, 3.5, WT + .06, 0, .05, BEAM, 'blr'); s.box(-.09, WT + .06, .09, 3.66, 0, .05, BEAM, 'btd')
        if not far:
            for e in (-1, 1): s.box(e * 1.55 - .06, WT + .06, e * 1.55 + .06, top(1.5), 0, .04, BEAM, 'btd'); seg(s, (0, 3.0) if e < 0 else (1.5, 3.0), (-1.5, 3.0) if e < 0 else (0, 3.0), .10, WOOD, .03)
        for u in (-3.42, -1.05, 1.15, 3.42): s.box(u - .08, FL, u + .08, WT - .1, 0, .05, BEAM, 'btd' + ('' if abs(u) < 3 else ''))
        s.box(-3.5, 1.06, 3.5, 1.16, 0, .045, BEAM, 'blr'); s.planks(-3.34, FL, 3.34, 1.06, WOOD, .67 if d > 0 else .84, .015)
        h = S_SIDE if d > 0 else mir; cheeks(s, h, WOOD_D, .07)
        with k.on('glow_paper'): s.rect(*h, BOARD, -.06)
        frame(s, h, BEAM, .05, -.06, .03) if not far else None
        if not far:
            u = (h[0] + h[2]) / 2; s.box(u - .035, h[1], u + .035, h[3], -.06, .02, BEAM, 'btd')
            for a, b in ((h[0] + .05, u - .035), (u + .035, h[2] - .05)): grille(k, s, (a, h[1] + .05, b, h[3] - .05), 1, WOOD, -.06, -.025, ((h[1] + h[3]) / 2,))
    # back: door, high window, beams
    for u in (-2.92, 0, 2.92): B.box(u - .08, FL, u + .08, WT, 0, .05, BEAM, 'btd')
    B.box(-HW, 1.06, HW, 1.16, 0, .045, BEAM, 'blr'); B.planks(-2.84, FL, 2.84, 1.06, WOOD, .7, .015); B.box(-2.3, FL, -1.2, 2.28, 0, .06, WOOD_D, 'bd'); B.rect(-2.22, FL, -1.28, 2.2, WOOD, .065)
    if not far:
        cheeks(B, BW, WOOD_D, .07); frame(B, BW, BEAM, .05, -.06, .03); grille(k, B, BW, 4, WOOD, -.06, -.02); B.box(-1.42, 1.15, -1.38, 1.35, .065, .10, DARK)
        with k.on('glow_paper'): B.rect(*BW, BOARD, -.06)
    # front: posts, beams, wainscot
    for a, b in ((-3.05, -2.72), (-.88, -.68), (1.34, 1.52), (2.72, 3.05)): F.box(a, 0, b, WT - .1, 0, .06, BEAM, 'btd' if far or abs(a + b) < 5 else 'td')
    F.box(-3.05, 2.30, 3.05, 2.42, 0, .075, BEAM, 'b' if far else ''); F.box(-2.72, 1.07, -.88, 1.17, 0, .05, BEAM, 'blr'); F.box(1.52, 1.07, 2.72, 1.17, 0, .05, BEAM, 'blr')
    F.planks(-2.72, FL, -.88, 1.07, WOOD, .23, .015); F.planks(1.52, FL, 2.72, 1.07, WOOD, .23, .015)
    cheeks(F, S_WIN, WOOD_D, .12, True); cheeks(F, S_DOOR, WOOD_D, .12, False)
    if not far:
        frame(F, S_WIN, WOOD, .05, -.09, .0); grille(k, F, (-2.67, 1.22, -.93, 2.25), 11, WOOD_L, -.07, -.02, (1.50, 1.98))
        for i, (a, b) in enumerate(((-.68, .36), (.30, 1.34))):  # two sliding doors, one behind the other
            o = -.045 - .045 * i; z = .86
            for u, v in ((a, a + .07), (b - .07, b)): F.box(u, FL, v, 2.30, o - .035, o, BEAM, 'btd')
            F.box(a + .07, 2.22, b - .07, 2.30, o - .035, o, BEAM, 'blr'); F.box(a + .07, z, b - .07, z + .07, o - .035, o, BEAM, 'blr'); F.planks(a + .07, FL, b - .07, z, WOOD, .30, o - .01)
            grille(k, F, (a + .07, z + .07, b - .07, 2.22), 5, WOOD_L, o - .03, o - .006, (1.55,), .013); F.box(*((b - .05, 1.05, b - .02, 1.30) if i == 0 else (b - .05, 1.05, b - .02, 1.30)), o, o + .006, DARK)
        with k.on('glass'):
            k.face([F.p(u, z, -.08) for u, z in ((-2.72, 1.17), (-.88, 1.17), (-.88, 2.30), (-2.72, 2.30))], BOARD)
            for i, (a, b) in enumerate(((-.61, .29), (.37, 1.27))): F.rect(a, .93, b, 2.22, BOARD, -.08 - .045 * i)
    # shop curtain
    n = 1 if far else 5; u0, u1 = -.62, 1.28; o = .15
    if not far: sweep(k, [F.p(u0 - .08, 2.27, o), F.p(u1 + .08, 2.27, o)], .018, WOOD_D, 4)
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n + .008, u0 + (u1 - u0) * (i + 1) / n - .008; w = (0, .035, 0) if not far else (0, 0, 0); m = (a + b) / 2; z0, z1, zt = 1.62, 1.72, 2.285
        for (p, e), (q, f) in (((a, 0), (m, .03)), ((m, .03), (b, 0))) if not far else (((a, 0), (b, 0)),):
            k.face([F.p(p, z1, o + e), F.p(q, z1, o + f), F.p(q, zt, o), F.p(p, zt, o)], CLOTH if e or far else shade(CLOTH, .93)); k.face([F.p(p, z0, o + e * 1.2), F.p(q, z0, o + f * 1.2), F.p(q, z1, o + f), F.p(p, z1, o + e)], TAN)
    # lamp on the right bay
    with k.on('glow_lantern'): F.box(1.99, 1.52, 2.25, 1.92, .03, .17, BOARD, 'btd')
    F.box(1.93, 1.92, 2.31, 1.98, 0, .23, WOOD_D, 'b'); F.box(1.95, 1.47, 2.29, 1.52, 0, .20, WOOD_D, 'b')
    if not far:
        for u in (1.99, 2.25): F.box(u - .015, 1.52, u + .015, 1.92, .03, .185, WOOD_D, 'btd')
        F.box(2.105, 1.52, 2.135, 1.92, .17, .18, WOOD_D, 'btd')
    # boardwalk and the step in front of the door
    y0, y1 = -4.22, YF
    if far: block(k, -3.05, y0, .0, 3.05, y1, FL, WOOD_D, WOOD)
    else:
        for i in range(5): a = y0 + (y1 - y0) * i / 5; c = jitter(WOOD_L, .10); flat(k, -3.05, a + .006, 3.05, a + (y1 - y0) / 5 - .006, FL, c)
        D = Side(k, (0, y0, 0), (1, 0, 0)); D.box(-3.05, FL - .11, 3.05, FL - .001, -.72, 0, BEAM, 'bt'); flat(k, -3.04, y0 + .01, 3.04, y1, FL - .012, WOOD_D)
        for x in (-2.95, -1.0, 1.0, 2.95): D.box(x - .05, 0, x + .05, FL - .11, -.14, -.03, WOOD_D, 'btd')
        D.rect(-3.0, 0, 3.0, FL - .11, shade(WOOD_D, .25), -.35)
    block(k, -.30, y0 - .36, 0, 1.0, y0 - .02, .14, STONE, shade(STONE, 1.12))
    sushi_roof(k)
    for x, y in LANTERNS[:4] if far else LANTERNS: paper_lantern(k, x, y, roof_z(y) - .09)
    # blank board standing on the roof
    S = Side(k, (0, -2.78, 0), (1, 0, 0)); b0, b1, z0, z1 = -1.90, 1.90, 3.16, 3.93; S.box(b0, z0, b1, z1, -.12, 0, BEAM, '')
    with k.on('sign_board', 'sign_face'): S.sheet(b0 + .08, z0 + .08, b1 - .08, z1 - .08, .012)
    if not far:
        frame(S, (b0, z0, b1, z1), WOOD, .08, 0, .03)
        for u in (-1.5, 0, 1.5): S.box(u - .05, 2.86, u + .05, z0, -.10, -.02, WOOD_D, 'td')
        for u in (-1.5, 1.5): sweep(k, [S.p(u, 3.75, -.12), S.p(u, 3.30, -1.15)], .02, WOOD_D, 3, (1, 0, 0))
    # services on the right wall
    aircon(k, R, 1.45, .06, .80, .62, .32)
    if not far: R.box(.35, 1.35, .68, 1.80, 0, .13, IRON); R.rect(.40, 1.55, .63, 1.74, DARK, .136); pipe(k, R, [(.5, 1.35, .07), (.5, .12, .07)], .02, IRON); pipe(k, R, [(1.55, .68, .1), (1.55, 1.95, .07), (1.55, 1.97, 0)], .025, STEEL); flat(k, 2.96, 1.35, 3.5, 2.35, .05, STONE); R.box(1.35, 0, 2.35, .05, .0, .5, STONE)
    # inner faces
    cut = () if far else (1.1,)
    x0, x1, a, b = -HW + .12, HW - .12, YF + .12, YB - .12; inn = lambda z: WOOD if z < 1.1 and not far else shade(PLASTER, .95); holes = lambda *H: [(-h[2], h[1], -h[0], h[3]) for h in H]
    flat(k, x0, YF, x1, b, FL, WOOD_L) if far else [flat(k, x0, YF + (b - YF) * i / 9, x1, YF + (b - YF) * (i + 1) / 9, FL, jitter(shade(WOOD_L, .85), .10)) for i in range(9)]
    flat(k, x0, a, x1, b, WT - .02, BEAM, False)
    Side(k, (0, a, 0), (-1, 0, 0)).wall(x0, FL, x1, WT - .02, holes(S_WIN, S_DOOR), inn, 0, cut); Side(k, (0, b, 0), (1, 0, 0)).wall(x0, FL, x1, WT - .02, [], inn, 0, cut)
    for x, r in ((x1, -1), (x0, 1)):
        W = Side(k, (x, 0, 0), (0, r, 0)); h = S_SIDE if r > 0 else mir; W.wall(-b if r < 0 else a, FL, -a if r < 0 else b, WT - .02, [], inn, 0, cut)
        with k.on('glow_paper'): W.rect(*h, BOARD, .01)
        if not far: W.box((h[0] + h[2]) / 2 - .03, h[1], (h[0] + h[2]) / 2 + .03, h[3], 0, .025, BEAM, 'btd')

# the belt: a rounded rectangle; every other outline of the counter is this one moved in or out
CX, CY, BX, BY, BR, BZ = 0, -.10, 1.10, 1.70, .62, 1.115
def loop(d, n):
    """counter-clockwise outline of the belt's middle line moved out by d; n steps per corner"""
    hx_, hy_, r = BX + d, BY + d, max(.02, BR + d); out = []
    for q, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        for i in range(n + 1): t = (q - 1 + i / n) * math.pi / 2; out.append((CX + sx * (hx_ - r) + r * math.cos(t), CY + sy * (hy_ - r) + r * math.sin(t)))
    return out
def along(P, s):
    """point and direction at distance s on a closed line"""
    L = [math.dist(p, q) for p, q in zip(P, P[1:] + P[:1])]; s %= sum(L)
    for p, q, l in zip(P, P[1:] + P[:1], L):
        if s <= l: return (p[0] + (q[0] - p[0]) * s / l, p[1] + (q[1] - p[1]) * s / l), math.atan2(q[1] - p[1], q[0] - p[0])
        s -= l
PATH = loop(0, 6); LENGTH = sum(math.dist(p, q) for p, q in zip(PATH, PATH[1:] + PATH[:1])); PAIRS = 11; GAP = LENGTH / PAIRS / 2

def band(k, d0, z0, d1, z1, c, n):
    """ring between two outlines, its visible side to the right-hand side of going from (d0, z0) to (d1, z1)"""
    A, C = [[V((*p, z)) for p in loop(d, n)] for d, z in ((d0, z0), (d1, z1))]; m = len(A)
    for i in range(m):
        j = (i + 1) % m
        if (A[i] - A[j]).length > 1e-4 or (C[i] - C[j]).length > 1e-4: k.face((A[i], A[j], C[j], C[i]), c(i) if callable(c) else c)

PLATES = [hx(c) for c in ('d9584a', '4f86b8', 'e9c04f', '6aa678', 'f1ece2', 'c77fa6')]
FOOD = [hx(c) for c in ('f08a5d', 'd9483b', 'f4c95d', 'f3e3cf', '8fb35a', '5b2f22')]
def dish_pair(k, v):
    """two small plates GAP apart along x, middle at 0"""
    def disc(x, y, r, z, n, c): k.face([V((x + r * math.cos((i + .5) * math.tau / n), y + r * math.sin((i + .5) * math.tau / n), z)) for i in range(n)], c)
    for e, x in enumerate((-GAP / 2, GAP / 2)):
        c = PLATES[(v * 2 + e * 3 + v // 3) % 6]; f = FOOD[(v + e * 2) % 6]; lathe(k, [(.055, 0), (.118, .024)], [c], 6, (x, 0), False); disc(x, 0, .118, .024, 6, mix(c, (1, 1, 1), .35))
        if (v + e) % 3 == 2:                                   # two rolls
            for a, b in ((-.040, -.015), (.040, .015)): lathe(k, [(.036, .024), (.036, .070)], [hx('2c3a30')], 5, (x + a, b), False); disc(x + a, b, .036, .070, 5, FOOD[3] if f == FOOD[5] else f)
        else:                                                  # two fingers of rice with a topping
            for y in (-.036, .036):
                P = [V((x + a * .068, y + b * .028, .024)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; Q = [V((x + a * .060, y + b * .020, .070)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                k.face(Q, f); [k.face((P[i], P[(i + 1) % 4], Q[(i + 1) % 4], Q[i]), shade(f, .85) if i % 2 == 0 else hx('f4efe4')) for i in range(4)]

def chair(k, x, y, a):
    """back to the outside; a = direction away from the counter"""
    n = V((math.cos(a), math.sin(a), 0)); S = Side(k, (x, y, FL), (-n.y, n.x, 0)); c = jitter(WOOD, .10)
    if k.far: S.box(-.19, 0, .19, .46, -.19, .19, c, 'd'); return S.box(-.19, .46, .19, .84, .15, .19, c, 'd')
    S.box(-.20, .42, .20, .465, -.20, .19, WOOD_L, 'd'); S.box(-.19, .60, .19, .84, .155, .185, c, 'd')
    for u in (-.17, .17): sweep(k, [S.p(u, .84, .17), S.p(u, 0, .19)], .020, WOOD_D, 3, n); sweep(k, [S.p(u, .43, -.17), S.p(u, 0, -.17)], .020, WOOD_D, 3, n)

def sushi_interior(k):
    far = k.far; n = 1 if far else 4; top, rail = 1.08, 1.125
    vary = lambda c: (lambda i: shade(c, 1 + .07 * ((i * 7) % 5 - 2) / 2))
    band(k, .50, FL, .50, top - .05, vary(WOOD), n); band(k, .56, top - .05, .56, top, WOOD_D, n); band(k, .56, top, .20, top, vary(WOOD_L), n)
    if not far: band(k, .20, top, .20, rail, STEEL, n); band(k, .20, rail, .165, rail, STEEL, n); band(k, -.165, rail, -.20, rail, STEEL, n)
    band(k, -.20 if not far else .20, top, -.44, top, STEEL if not far else IRON, n); band(k, -.44, top, -.44, FL, IRON, n)
    # inside the ring: floor, worktable, boards, rice tub, pots
    flat(k, -.66, CY - 1.26, .66, CY + 1.26, FL + .006, IRON)
    block(k, -.27, CY - .80, FL, .27, CY + .80, 1.14, STEEL, hx('c9cdca'))
    if not far:
        for y, c in ((-.50, WOOD_L), (.05, WOOD_L)): block(k, -.18, CY + y - .17, 1.14, .18, CY + y + .17, 1.17, c)
        for y, f in ((-.56, FOOD[0]), (-.44, FOOD[1]), (.0, FOOD[2]), (.12, FOOD[3])): block(k, -.12, CY + y - .035, 1.17, .10, CY + y + .035, 1.21, f)
        lathe(k, [(.15, 1.14), (.17, 1.34)], [WOOD], 6, (0, CY + .56), False); lathe(k, [(.17, 1.30), (0, 1.35)], [hx('f4efe4')], 6, (0, CY + .56), False)
        for x, y, h in ((-.52, 1.06, .22), (.52, -1.08, .20)): lathe(k, [(.11, top), (.11, top + h), (.03, top + h + .04)], [STEEL, IRON], 7, (x, CY + y))
    # chairs, backs to the walls
    for s in (1, -1):
        for i in range(5): chair(k, s * (BX + .80), CY - 1.36 + i * .68, 0 if s > 0 else math.pi)
        for x in (-.36, .36): chair(k, x, CY + s * (BY + .80), s * math.pi / 2)
    # back wall: cupboard with sink, shelf with plates and jars; frames on the side walls
    y = YB - .12; B = Side(k, (0, y, 0), (1, 0, 0)); B.box(-2.6, FL, 1.1, 1.15, 0, .46, WOOD, 'bd', STEEL); B.box(-2.4, 1.72, .9, 1.76, 0, .28, WOOD_D, 'b'); B.box(1.5, FL, 2.4, 2.25, 0, .05, WOOD_D, 'bd'); B.rect(1.57, FL, 2.33, 2.18, WOOD, .055)
    for s in (1, -1):
        W = Side(k, (s * (HW - .12), 0, 0), (0, -s, 0))
        for u, w, h, c in ((-.55, .55, .70, hx('7d9a8c')), (.55, .62, .48, hx('c98b62')), (-1.9, .50, .66, hx('8b9db0'))):
            u *= s; W.box(u - w / 2, 1.42, u + w / 2, 1.42 + h, 0, .035, WOOD_D, 'b'); W.rect(u - w / 2 + .05, 1.47, u + w / 2 - .05, 1.37 + h, PLASTER, .04)
            if not far: W.rect(u - w / 2 + .12, 1.47 + h * .15, u + w / 2 - .12, 1.47 + h * .45, c, .045)
    if not far:
        for i in range(4): B.box(-2.52 + i * .92, FL + .10, -1.70 + i * .92, 1.06, .46, .475, WOOD_L, 'bd')
        for i in range(6): c = PLATES[i % 6]; x = -2.2 + i * .55; lathe(k, [(.08, 1.76), (.10, 1.83 + .05 * (i % 3))] if i % 2 else [(.06, 1.76), (.06, 1.96)], [c], 5, (x, y - .14))
        B.box(-.2, 1.15, .35, 1.155, .08, .38, DARK, 'bd'); sweep(k, [B.p(.08, 1.15, .05), B.p(.08, 1.42, .05), B.p(.08, 1.42, .2)], .015, STEEL, 3, (1, 0, 0)); [lathe(k, [(.10, 1.15), (.11, 1.38)], [c], 7, (x, y - .22)) for x, c in ((-2.3, hx('8c4a34')), (-1.85, hx('47606b')))]
        for yy in (-2.0, -.1, 1.8): block(k, -HW + .12, yy - .07, 2.44, HW - .12, yy + .07, 2.62, WOOD_D, None, True)
    for yy in (-1.30, CY, 1.10): paper_lantern(k, 0, yy, 2.45, 'glow_lamp', .21, .34, .14)
    if far: return
    with k.on('belt', 'shop_paint'): band(k, .168, top + .012, -.168, top + .012, lambda i: shade(hx('50565a'), 1.12 if i % 2 else .94), n)

def pave(k, y0, c, step=1.27):
    """grey paving slabs, top at 0"""
    block(k, -3.8, y0, -.12, 3.8, 4.15, -.004, shade(c, .72), shade(c, .68)); nx, ny = (1, 1) if k.far else (6, round((4.15 - y0) / step)); g = .010; dx, dy = 7.6 / nx, (4.15 - y0) / ny
    for i in range(nx):
        for j in range(ny): flat(k, -3.8 + dx * i + g, y0 + dy * j + g, -3.8 + dx * (i + 1) - g, y0 + dy * (j + 1) - g, 0, jitter(c, .05))
def sushi_sidewalk(k): pave(k, -4.85, hx('b4b2ac'))

# ---------------------------------------------------------------- electronics
WALL, WALL_D, TRIM, ROOFC, FRAME = hx('c8cacb'), hx('9fa2a4'), hx('dadcdc'), hx('b2b4b6'), hx('55626d')
PINK, CYAN, VIOLET, MINT = hx('ff9fd6'), hx('7fe9ee'), hx('b79cff'), hx('9ff0c4')
E_WIN, E_DOOR, EFL, E_IN = (-2.50, .56, .38, 2.66), (.60, .05, 2.50, 2.66), .05, 3.05
def screen(k, pts, cell):
    """lit face that shows one cell of the palette picture; cell 0..7"""
    f = k.bm.faces.new([k.bm.verts.new(p) for p in pts]); uv = k.bm.loops.layers.uv.verify(); i, j = cell % 4, cell // 4
    for l, (a, b) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = ((i + .03 + .94 * a) / 4, (j + .03 + .94 * b) / 2)
def palette():
    """eight small screens: bright middle, darker rim, faint lines"""
    W, H = 64, 32; img = bpy.data.images.new('screens', W, H); px = []; C = ['ff9ad2', '73e6ee', 'b596ff', '8fe8c0', 'f7b7e6', 'a6f2f6', '8f9dff', 'f4f0ff']
    for y in range(H):
        for x in range(W):
            c = [int(C[x // 16 + 4 * (y // 16)][i:i + 2], 16) / 255 for i in (0, 2, 4)]; u, v = (x % 16 - 7.5) / 7.5, (y % 16 - 7.5) / 7.5; m = 1 - .34 * max(abs(u), abs(v)) ** 3 - (.07 if y % 2 else 0); s = .22 * max(0, 1 - ((u + .35) ** 2 + (v - .4) ** 2) * 2.2); px += [min(1, q * m + s) for q in c] + [1]
    img.pixels.foreach_set(px); img.pack(); return img

def shell_seams(s, u0, u1, z0, z1, cols, rows, c, o=.004):
    """thin dark joints between concrete panels"""
    if s.k.far: return
    for i in range(1, cols): u = u0 + (u1 - u0) * i / cols; s.rect(u - .010, z0, u + .010, z1, c, o)
    for j in range(1, rows): z = z0 + (z1 - z0) * j / rows; s.rect(u0, z - .010, u1, z + .010, c, o + .001)

def electronics_shell(k):
    far = k.far; F, R, B, L = sides(k, HW, YF, YB); top = 3.72; seam = shade(WALL_D, .72); low = lambda z: WALL_D if z < .5 else WALL
    F.wall(-HW, 0, HW, top, [E_WIN, (E_DOOR[0], 0, E_DOOR[2], E_DOOR[3])], low, 0, (.5,))
    for s, hw in ((R, 3.5), (L, 3.5), (B, 3.0)):
        s.wall(-hw, 0, hw, top, [], low, 0, (.5,)); s.box(-hw - .03, 0, hw + .03, .46, 0, .05, WALL_D, 'bdlr'); shell_seams(s, -hw, hw, .5, top, 4 if hw > 3 else 3, 3, seam)
    ring_beam(k, -HW - .05, YF - .05, HW + .05, YB + .05, top, 4.0, .28, TRIM, shade(TRIM, 1.06)); flat(k, -HW + .1, YF + .1, HW - .1, YB - .1, top + .04, ROOFC)
    # front: pilasters, plinth, door step
    for a, b in ((-3.05, -2.50), (2.50, 3.05)):
        F.box(a, 0, b, 2.78, 0, .07, TRIM, 'd')
        if not far: F.box(a - .02 if a < 0 else 2.56, 0, b + .02 if b > 0 else b, .52, .0, .12, WALL_D, 'd', WALL)
        if not far: [F.rect(a, z - .01, b, z + .01, seam, .075) for z in (.70, 1.40, 2.10)]
    F.box(-2.50, 0, .49, .50, 0, .10, WALL_D, 'bd', shade(WALL, 1.05)); F.box(.38, .0, .60, 2.66, 0, .03, FRAME, 'btd'); F.box(-3.05, 2.66, 3.05, 2.78, 0, .07, TRIM, 'b')
    cheeks(F, E_WIN, FRAME, .14, True); cheeks(F, (E_DOOR[0], 0, E_DOOR[2], E_DOOR[3]), FRAME, .14, False); flat(k, E_DOOR[0], YF - .10, E_DOOR[2], YF + .2, EFL, WALL_D); F.box(E_DOOR[0], 0, E_DOOR[2], EFL, 0, .10, WALL_D, 'bdt')
    if not far:
        f = FRAME; frame(F, E_WIN, f, .05, -.12, -.03); F.box(-1.06 - .02, .56, -1.06 + .02, 2.66, -.12, -.04, f, 'btd')
        frame(F, E_DOOR, f, .06, -.12, -.03); F.box(.66, 2.16, 2.44, 2.23, -.12, -.03, f, 'blr'); F.box(1.515, EFL, 1.585, 2.16, -.12, -.035, f, 'btd')
        for a, b in ((.66, 1.515), (1.585, 2.44)): F.box(a, EFL, b, .24, -.12, -.04, f, 'bdlr')
        for u in (1.44, 1.66): F.box(u - .015, .95, u + .015, 1.45, -.04, .02, STEEL, 'b')
        with k.on('glass'):
            for a, b, z0, z1 in ((-2.45, -1.08, .61, 2.61), (-1.04, .33, .61, 2.61), (.66, 1.515, .24, 2.16), (1.585, 2.44, .24, 2.16), (.66, 2.44, 2.23, 2.60)): F.rect(a, z0, b, z1, BOARD, -.09)
    # lit lines round the door and along the board
    with k.on('glow_cyan'):
        for h in ((.555, .0, .585, 2.69), (2.515, .0, 2.545, 2.69), (.585, 2.66, 2.515, 2.69)): F.box(*h, .07 if h[0] > 1 or h[3] - h[1] < .1 else .03, .10, BOARD, 'b')
    if not far:
        F.box(-3.05, 3.60, 3.05, 3.72, 0, .05, TRIM, 'bt'); R.box(-3.5, 3.60, 3.5, 3.72, 0, .05, TRIM, 'btlr'); L.box(-3.5, 3.60, 3.5, 3.72, 0, .05, TRIM, 'btlr')
        for a, b, z in ((-3.05, -2.50, .78), (2.50, 3.05, 1.48)): u = a + .33 if a < 0 else a + .22; F.rect(u - .01, z - .07, u + .01, z + .61, seam, .075)
        for u, z, w, h in ((-2.83, 2.02, .20, .05), (2.92, .62, .16, .07), (-2.30, .36, .30, .05)): F.rect(u, z, u + w, z + h, shade(WALL_D, .85), .077 if abs(u) > 2.5 else .104)
    s0, s1, z0, z1 = -2.58, 2.58, 2.90, 3.74; F.box(s0, z0, s1, z1, 0, .20, FRAME, 'b')
    with k.on('sign_board', 'sign_face'): F.sheet(s0 + .09, z0 + .09, s1 - .09, z1 - .09, .212)
    with k.on('glow_violet'):
        for h in ((s0 + .03, z0 + .03, s1 - .03, z0 + .06), (s0 + .03, z1 - .06, s1 - .03, z1 - .03), (s0 + .03, z0 + .06, s0 + .06, z1 - .06), (s1 - .06, z0 + .06, s1 - .03, z1 - .06)): F.box(*h, .20, .225, BOARD, 'b') if not far else F.rect(*h, BOARD, .21)
    # roof: hut, vent
    block(k, -2.35, 1.2, top, -1.15, 2.2, 4.42, WALL); block(k, -2.42, 1.13, 4.42, -1.08, 2.27, 4.50, TRIM, TRIM, True); block(k, 1.35, 2.2, top + .1, 2.15, 2.8, 4.18, WALL_D, TRIM, True)
    if not far:
        H = Side(k, (0, 1.2, 0), (1, 0, 0)); H.rect(-2.05, top + .04, -1.45, 4.34, FRAME, .01); G = Side(k, (0, 2.2, 0), (1, 0, 0)); [G.rect(1.42, 3.88 + i * .07, 2.08, 3.91 + i * .07, DARK, .006) for i in range(4)]; H2 = Side(k, (-1.15, 0, 0), (0, 1, 0)); H2.rect(1.5, 3.95, 1.9, 4.25, DARK, .01)
        for x, y in ((1.5, 2.3), (2.0, 2.7)): block(k, x - .05, y - .05, top, x + .05, y + .05, top + .1, IRON)
    # services: pipes, boxes, air conditioner
    aircon(k, R, -2.35, .07, .86, .66, .34); R.box(-2.45, 0, -1.40, .06, .05, .46, WALL_D, 'b'); R.box(-.72, 2.0, -.34, 2.5, 0, .14, IRON, 'b'); F.box(2.66, 1.35, 2.90, 1.72, .07, .15, IRON, 'b')
    if not far:
        pipe(k, R, [(-1.75, .72, .2), (-1.75, 1.15, .07), (-1.75, 3.05, .07), (-1.45, 3.35, .07), (-1.45, 3.60, .07), (-1.45, 3.62, 0)], .035, STEEL); pipe(k, R, [(-.53, 2.5, .06), (-.53, 2.95, .06), (1.9, 2.95, .06), (1.9, 3.5, .06), (1.9, 3.52, 0)], .03, STEEL); pipe(k, R, [(-.53, 2.0, .06), (-.53, .05, .06)], .025, STEEL); pipe(k, R, [(3.1, 3.72, .07), (3.1, .05, .07)], .05, IRON)
        R.rect(-.67, 2.28, -.39, 2.42, DARK, .146); [R.box(u - .05, z, u + .05, z + .05, 0, .11, DARK, 'b') for u, z in ((-1.75, 1.6), (-1.75, 2.6), (.6, 2.925), (3.1, 1.1), (3.1, 2.6))]
        F.rect(2.70, 1.52, 2.86, 1.66, DARK, .156); pipe(k, L, [(-2.9, 3.72, .07), (-2.9, .05, .07)], .05, IRON)
        B.box(-.6, 0, .5, 2.2, 0, .05, WALL_D, 'bd'); B.rect(-.52, 0, .42, 2.12, IRON, .055); B.box(.30, 1.0, .34, 1.15, .055, .10, DARK, 'b'); B.box(1.5, 2.1, 2.3, 2.6, 0, .05, IRON, 'b'); [B.rect(1.56, 2.16 + i * .1, 2.24, 2.21 + i * .1, DARK, .055) for i in range(4)]; B.box(-.75, 2.35, .65, 2.43, 0, .45, TRIM, 'b')
    else: B.rect(-.52, 0, .42, 2.12, IRON, .02)
    # inner faces
    x0, x1, a, b = -HW + .14, HW - .14, YF + .14, YB - .14; paint = hx('c8e0e1')
    if far: flat(k, x0, YF, x1, b, EFL, hx('b7c4c6'))
    else:
        for i in range(6):
            for j in range(7): c = hx('bccacc'); c = mix(c, (VIOLET, CYAN, PINK)[(i * 2 + j) % 3], .22) if (i * 3 + j * 5) % 7 in (1, 4) else jitter(c, .05); flat(k, x0 + (x1 - x0) * i / 6, YF + (b - YF) * j / 7, x0 + (x1 - x0) * (i + 1) / 6, YF + (b - YF) * (j + 1) / 7, EFL, c)
    flat(k, x0, a, x1, b, E_IN, hx('c3cbca'), False); holes = [(-h[2], h[1], -h[0], h[3]) for h in (E_WIN, (E_DOOR[0], EFL, E_DOOR[2], E_DOOR[3]))]
    Side(k, (0, a, 0), (-1, 0, 0)).wall(x0, EFL, x1, E_IN, holes, paint); Side(k, (0, b, 0), (1, 0, 0)).rect(x0, EFL, x1, E_IN, paint)
    for x, r in ((x1, -1), (x0, 1)): W = Side(k, (x, 0, 0), (0, r, 0)); W.rect(-b if r < 0 else a, EFL, -a if r < 0 else b, E_IN, shade(paint, .92))

TV_BODY = [hx(c) for c in ('8d8a86', 'a39a8c', '6e7378', 'b5afa6', '857a86')]
def tv(k, x, y, z, w, h, cell, turn=0):
    """old tube television, screen to the street"""
    a = math.radians(turn); S = Side(k, (x, y, z), (math.cos(a), math.sin(a), 0)); c = random.choice(TV_BODY); hw = w / 2; d = w * .36; q = S.p
    if k.far: S.box(-hw, 0, hw, h, -d, 0, c, 'bd')
    else:
        S.box(-hw, 0, hw, h, -d, 0, c, 'bfd'); A = [(-hw, 0), (hw, 0), (hw, h), (-hw, h)]; I = [(-hw + .035, .075), (hw - .035, .075), (hw - .035, h - .035), (-hw + .035, h - .035)]
        for i in range(4): j = (i + 1) % 4; k.face((q(*A[i], 0), q(*A[j], 0), q(*I[j], -.012), q(*I[i], -.012)), shade(c, 1.12 if i != 2 else .95))
        T = [(x_ * .62, h * .12 if z_ == 0 else h * .80) for x_, z_ in A]                         # tapered back
        for i in range(4): j = (i + 1) % 4; k.face((q(*A[j], -d), q(*A[i], -d), q(*T[i], -d - .17), q(*T[j], -d - .17)), shade(c, .7)) if i else None
        k.face([q(*p, -d - .17) for p in T][::-1], shade(c, .55))
        for u in (hw - .07, hw - .13): S.rect(u - .018, .022, u + .018, .055, DARK, .004)
    with k.on('glow_screen'):
        e = .002 if k.far else -.010; P = [(-hw + .035, .075), (hw - .035, .075), (hw - .035, h - .035), (-hw + .035, h - .035)]; screen(k, [q(*p, e) for p in P], cell)

def table(k, x, y, w, d, far):
    """white display table with a lit edge-free top"""
    block(k, x - w / 2 + .05, y - d / 2 + .05, EFL, x + w / 2 - .05, y + d / 2 - .05, .78, hx('9fb0b4')); block(k, x - w / 2, y - d / 2, .78, x + w / 2, y + d / 2, .85, TRIM, hx('e9ebe8'), not far)
def laptop(k, x, y, r, cell, z=.85):
    S = Side(k, (x, y, 0), (math.cos(r), math.sin(r), 0)); S.box(-.15, z, .15, z + .018, -.11, .11, IRON, 'bd'); p = S.p; A = [p(-.15, z + .018, -.10), p(.15, z + .018, -.10), p(.15, z + .21, -.17), p(-.15, z + .21, -.17)]
    k.face(A[::-1], IRON); n = S.n * .006
    with k.on('glow_screen'): screen(k, [q + n for q in A], cell)

def electronics_interior(k):
    far = k.far; random.seed(11)
    # tiers behind the window with the stack of televisions
    y0 = YF + .34
    block(k, -2.48, y0 - .16, EFL, .30, y0 + .62, .60, hx('7f8f95'), hx('a8b6ba')); z = .60
    rows = ((4, (.60, .54, .62, .58), .47), (4, (.56, .62, .54, .60), .46), (3, (.58, .55, .60), .45)); cells = (0, 1, 2, 4, 2, 0, 5, 1, 1, 6, 0)
    i = 0
    for r, (n, ws, h) in enumerate(rows):
        x = -2.36 + r * .05
        for w in ws: hh = h * random.uniform(.94, 1.0) if r == 2 else h; tv(k, x + w / 2, y0 + .10 + .03 * r + random.uniform(-.02, .02), z, w, hh, cells[i], random.uniform(-4, 4) if not far else 0); x += w + .035; i += 1
        z += h
    if not far:                                                # rabbit ears on three of them
        for x, zz in ((-2.02, 1.97), (-.75, 1.97), (-.30, 1.52)):
            block(k, x - .07, y0 + .17, zz, x + .07, y0 + .27, zz + .04, DARK)
            for e in (-1, 1): sweep(k, [(x + e * .02, y0 + .22, zz + .03), (x + e * .20, y0 + .20, zz + .42)], .008, STEEL, 3)
    # four tables with gadgets
    T = ((-1.35, -.55, .80, 1.35), (1.30, -.55, .80, 1.35), (-1.35, 1.35, 1.60, .62), (1.30, 1.35, 1.60, .62))
    for a, (x, y, w, d) in enumerate(T):
        table(k, x, y, w, d, far)
        if far: continue
        if a < 2:
            for j, yy in enumerate((-.42, .0, .42)): laptop(k, x - .17, y + yy, -math.pi / 2, (1, 2, 7)[j]); block(k, x + .12, y + yy - .08, .85, x + .27, y + yy + .06, .87 + .03 * j, (PINK, TRIM, CYAN)[j]) if j != 1 else laptop(k, x + .2, y + yy, math.pi / 2, 4)
        else:
            laptop(k, x - .5, y, 0, 5); block(k, x - .1, y - .12, .85, x + .12, y + .1, .93, hx('b8a6d9')); block(k, x + .35, y - .14, .85, x + .62, y + .12, 1.02, TV_BODY[2])
            with k.on('glow_screen'): screen(k, [V((x + .37, y - .143, .88)), V((x + .60, y - .143, .88)), V((x + .60, y - .143, 1.0)), V((x + .37, y - .143, 1.0))], 3)
    # shelves on both side walls
    for s in (1, -1):
        W = Side(k, (s * (HW - .14), 0, 0), (0, -s, 0)); u0, u1 = (.0, 2.3) if s > 0 else (-2.3, .0); W.box(u0, EFL, u1, 2.2, 0, .03, hx('90a3a8'), 'bd')
        for z in (.45, .95, 1.45, 1.95):
            W.box(u0, z, u1, z + .035, .03, .30, TRIM, 'b' if not far else 'bdlr')
            if far: W.rect(u0 + .1, z + .035, u1 - .1, z + .30, hx('8f9fb8'), .2) if z < 1.9 else None; continue
            if z > 1.9: continue
            u = u0 + .08
            while u < u1 - .3:
                w = random.uniform(.16, .30); h = random.uniform(.16, .33); c = random.choice((TRIM, hx('8fb7c4'), hx('b9a3d6'), hx('e3a9c8'), hx('6e7378'), hx('d9d3c4'))); W.box(u, z + .035, u + w, z + .035 + h, .07, .24, c, 'bd'); u += w + random.uniform(.05, .16)
    # back wall: lit panel with headphones, door, cupboard
    B = Side(k, (0, YB - .14, 0), (1, 0, 0)); B.box(-2.3, 1.25, .75, 2.35, 0, .05, hx('5d6b76'), 'b'); B.box(-2.5, EFL, .95, .95, 0, .46, hx('9fb0b4'), 'bd', TRIM); B.box(1.55, EFL, 2.45, 2.12, 0, .04, FRAME, 'bd'); B.rect(1.62, EFL, 2.38, 2.05, hx('7f8f95'), .045)
    with k.on('glow_screen'): [screen(k, [B.p(*q, .06) for q in ((a, 2.25), (b, 2.25), (b, 2.31), (a, 2.31))], 5) for a, b in ((-2.2, .65),)]
    if not far:
        for i in range(6):                                     # headphones on hooks
            u = -2.02 + i * .50; c = (PINK, CYAN, VIOLET, MINT, TRIM, hx('e88aa8'))[i]; P = [(u + .13 * math.cos(t), 1.80 + .15 * math.sin(t)) for t in (math.pi * j / 5 for j in range(6))]; sweep(k, [B.p(*p, .10) for p in P], .018, shade(c, .8), 3, B.n)
            for e in (-1, 1): B.box(u + e * .13 - .035, 1.66, u + e * .13 + .035, 1.82, .065, .15, c, 'b')
        for i in range(4): u = -2.2 + i * .78; laptop(k, u + .1, YB - .38, 0, (2, 0, 1, 6)[i], .95)
        [block(k, -HW + .14, yy - .06, 2.90, HW - .14, yy + .06, E_IN, TRIM, None, True) for yy in (-.05, 2.15)]
    for x in (-1.35, 1.35):                                    # ceiling tubes
        for y in (-1.15, 1.05):
            block(k, x - .65, y - .07, 2.96, x + .65, y + .07, 3.045, TRIM, None, True)
            with k.on('glow_tube'): block(k, x - .62, y - .045, 2.915, x + .62, y + .045, 2.96, BOARD, None, True)

def electronics_sidewalk(k): pave(k, -4.5, hx('b6b9bb'))

# ---------------------------------------------------------------- lights: suggested values for three.js physical lights at exposure 1, not measured in a game. at = glTF metres
def kelvin(t):
    """sRGB colour of a glowing body (Tanner Helland's fit)"""
    t /= 100; r = 255 if t <= 66 else 329.6987 * (t - 60) ** -.1332; g = 99.4708 * math.log(t) - 161.1196 if t <= 66 else 288.1222 * (t - 60) ** -.0755; b = 255 if t >= 66 else 138.5177 * math.log(t - 10) - 305.0448
    return '#%02X%02X%02X' % tuple(round(max(0, min(255, v))) for v in (r, g, b))
lamp = lambda i, at, k, cd, rng, color=None: dict(name=f'light_{i}', at=at, type='point', kelvin=k, color=color or kelvin(k), intensity=cd, range=rng)
LIGHTS = dict(sushi_shell=[lamp(1, [-1.20, 2.10, 4.02], 2400, 5, 6), lamp(2, [1.28, 2.10, 4.02], 2400, 5, 6)],
              sushi_interior=[lamp(1, [0, 2.14, 1.30], 2700, 9, 6), lamp(2, [0, 2.14, -1.10], 2700, 9, 6)],
              electronics_shell=[lamp(1, [0, 2.60, 4.55], 7500, 6, 7, '#C9A6FF'), lamp(2, [1.55, 2.40, 4.05], 7500, 3, 5, '#8FEFF4')],
              electronics_interior=[lamp(1, [0, 2.35, 0], 6000, 14, 8), lamp(2, [-1.10, 1.30, 3.55], 7500, 4, 4, '#C4A0FF')])

def finish(path, name, far):
    """light nodes and the belt's numbers"""
    g, blob = glb.load(path); scene = g['scenes'][g.get('scene', 0)]['nodes']
    for l in LIGHTS.get(name, ()):
        scene.append(len(g['nodes'])); g['nodes'].append({'name': l['name'], 'translation': l['at'], 'extras': {k: v for k, v in l.items() if k not in ('name', 'at')}})
    for n in g['nodes']:
        if n.get('name') == 'belt': n['extras'] = dict(path=[[round(x - CX, 4), round(CY - y, 4)] for x, y in PATH], length=round(LENGTH, 4))
        if n.get('name', '').startswith('dish_'): n['extras'] = dict(s=round((int(n['name'][5:]) - 1) * LENGTH / PAIRS, 4))
    glb.save(path, g, blob)

GLOWS = dict(glow_lantern=('ffe2ad', 'ffb65c'), glow_paper=('ffe9c0', 'f7b866'), glow_lamp=('ffeccb', 'ffd08a'), glow_cyan=('bdf4f4', '5fdfe6'), glow_violet=('e6d0ff', 'd08cff'), glow_tube=('f4fbff', 'e6f6ff'), glow_screen=('20242a', 'ffffff'))
def build(name, far, out):
    bpy.ops.wm.read_factory_settings(use_empty=True); shop, part = name.split('_'); made = {}
    def draw(n): random.seed(7); k = Shop(far); THINGS[n](k); return k
    k = draw(name); solid = [k.bm] + ([draw(shop + ('_interior' if part == 'shell' else '_shell')).bm] if part != 'sidewalk' else [])
    def mat(n):
        if n in made: return made[n]
        made[n] = m = bpy.data.materials.new(n); m.use_backface_culling = n != 'shop_paint'      # the paint is seen from both sides: cloth, slats and frames are single sheets
        N = m.node_tree; b = N.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .8
        if n == 'shop_paint': a = N.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Color'; N.links.new(a.outputs[0], b.inputs['Base Color'])
        elif n == 'glass': b.inputs['Base Color'].default_value = (*hx('b9cdd2'), 1); b.inputs['Alpha'].default_value = .16; b.inputs['Roughness'].default_value = .08
        elif n == 'sign_face': b.inputs['Base Color'].default_value = (*hx('fbf5e4'), 1); b.inputs['Roughness'].default_value = .5
        else:
            c = GLOWS[n]; b.inputs['Base Color'].default_value = (*hx(c[0]), 1); b.inputs['Emission Color'].default_value = (*hx(c[1]), 1); b.inputs['Emission Strength'].default_value = 1; b.inputs['Roughness'].default_value = .4
            if n == 'glow_screen': t = N.nodes.new('ShaderNodeTexImage'); t.image = palette(); t.interpolation = 'Linear'; N.links.new(t.outputs[0], b.inputs['Emission Color'])
        return m
    if part != 'sidewalk':
        v, p = [], []
        for bm in solid: n = len(v); bm.verts.index_update(); v += [x.co.copy() for x in bm.verts]; p += [[n + x.index for x in y.verts] for y in bm.faces]
        n = len(v); v += [V((a, b, -.001)) for a, b in ((-20, -20), (20, -20), (20, 20), (-20, 20))]; p.append([n, n + 1, n + 2, n + 3]); tree = BVHTree.FromPolygons(v, p); occlude(k.bm, tree, .42)
        if 'belt' in k.bag: occlude(k.bag['belt'][0], tree, .4)
    tris = {}
    def put(node, bm, material, at=(0, 0, 0), parent=None):
        bm.normal_update(); me = bpy.data.meshes.new(node); bm.to_mesh(me); bm.free(); me.materials.append(mat(material))
        if material != 'shop_paint': me.color_attributes.remove(me.color_attributes['Color'])
        if any(at): me.transform(__import__('mathutils').Matrix.Translation(-V(at)))
        return place(node, me, at, parent)
    def place(node, me, at, parent=None, turn=0):
        o = bpy.data.objects.new(node, me); o.location = at; o.rotation_euler = (0, 0, turn); o.parent = parent; bpy.context.scene.collection.objects.link(o); me.calc_loop_triangles(); tris[node] = len(me.loop_triangles); return o
    put('shop_' + name, k.bm, 'shop_paint')
    for node, (bm, _, m) in k.bag.items():
        o = put(node, bm, m, (CX, CY, 1.092) if node == 'belt' else (0, 0, 0))
        if node != 'belt': continue
        kinds = []
        for v_ in range(4):
            t = Shop(False); dish_pair(t, v_); t.bm.normal_update(); me = bpy.data.meshes.new(f'dish_{"abcd"[v_]}'); t.bm.to_mesh(me); me.materials.append(mat('shop_paint')); kinds.append(me)
        for i in range(PAIRS): (x, y), a = along(PATH, i * LENGTH / PAIRS); place(f'dish_{i + 1:02d}', kinds[i % 4], (x - CX, y - CY, .004), o, a)
    path = os.path.join(out, 'shop_' + name + ('_far' if far else '') + '.glb'); os.makedirs(out, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB')
    if not far: finish(path, name, far)
    print('STATS', os.path.basename(path), sum(tris.values()), tris)

THINGS = {f.__name__: f for f in (sushi_shell, sushi_interior, sushi_sidewalk, electronics_shell, electronics_interior, electronics_sidewalk)}
if __name__ == '__main__':
    A = sys.argv[1:]; out = os.path.join(SHELF, 'shops')
    if '--out' in A: i = A.index('--out'); out = A[i + 1]; del A[i:i + 2]
    for n in THINGS:
        if A and n not in A: continue
        for far in (False, True): build(n, far, out)
