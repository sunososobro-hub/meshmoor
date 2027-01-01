"""Hong Kong tong lau: ground floor with its arcade, and a plain concrete stair (GH #499 batch 4). Original procedural models, no lettering. Metres, front = -y here (+z in the GLB),
origin on the ground in the middle of the footprint.
  tong_lau_ground      6.0 x 5.2 x 4.0 m: arcade 2.2 m deep on two corner columns, shop bay 4.4 m with a half open folding gate, stair door bay 1.2 m. Repeat every 6 m along X;
                       the rim of its flat top is at exactly 4.0 m, so the next storey stands on it. Node sign_door is a small blank plate (whole 0..1 UV, material sign_face)
  tong_lau_stair       2.9 x 4.5 x 4.0 m, two flights of 1.4 m: 22 risers of 0.182, treads 0.28. Up the right lane (+x) to a landing at 2.36 m, back down the left lane (-x) to a slab at 4.0 m.
                       Behind a ground floor: put it 4.85 m further back and its top slab meets the roof rim
  tong_lau_sidewalk, tong_lau_stair_pad   optional slabs, their top is the model's zero: lift everything 0.15 m when you use them on bare ground. The sidewalk repeats every 6 m too
Each one has a _far version (LOD1).
  python3 tools/buildings/tong_lau.py [name ...]      (needs `pip install bpy`), then tools/bake.py on the output"""
import bpy, math, os, random, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from street_shops import Side, Set, SHELF, V, block, flat, hx, jitter, material, occlude, pipe, ring_beam, room, shade, sides, special, sweep
PLASTER, PAINT, SLATE, BRICK = hx('d8ceb6'), hx('9fbb9b'), hx('77897f'), hx('a05f4a')
GATE, GATE_D, ROLL, IRON, PIPE = hx('3f6d60'), hx('2c4a44'), hx('62798a'), hx('566670'), hx('77827f')
CONC, CONC_D, DARK = hx('bab4a5'), hx('98938a'), hx('343a3b')

# ---- ground floor: body x +-3, so neighbours close up; columns at the front corners
HW, YF, YB, YW, EAVE, TOP = 3.0, -2.53, 2.53, -.4, 3.77, 4.0
SHOP, LOUVRE, DOOR = (-2.1, 0, 1.1, 2.9), (-2.0, 2.98, 1.0, 3.34), (1.5, 0, 2.4, 2.5)
def bricks(s, u0, u1, z1, o=.012):
    """bare brick at the foot of a pier, ragged on top"""
    if s.k.far: return s.rect(u0, 0, u1, z1, BRICK, o)
    s.rect(u0, 0, u1, z1 - .1, shade(BRICK, .6), o * .5); n = round(z1 / .1); w = .24
    for j in range(n):
        u = u0 - (j % 2) * w / 2
        while u < u1 - .01:
            a, b = max(u, u0), min(u + w, u1); u += w
            if b - a > .05 and not (j == n - 1 and random.random() < .45): s.rect(a + .006, j * .1 + .006, b - .006, j * .1 + .094, jitter(BRICK, .16), o)
def painted(s, u0, u1, z1, line, step=.5, drop=.28):
    """plaster with old paint above a ragged line"""
    n = 1 if s.k.far else max(1, round((u1 - u0) / step)); Z = [line + random.uniform(-drop, drop) * (n > 1) for _ in range(n + 1)]; p = s.p
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        s.k.face((p(a, 0), p(b, 0), p(b, Z[i + 1]), p(a, Z[i])), PLASTER); s.k.face((p(a, Z[i]), p(b, Z[i + 1]), p(b, z1), p(a, z1)), PAINT)
def patch(s, u, z, w, h, c, o=.012):
    """a place where the plaster came off"""
    if s.k.far: return
    n = 9; r = [random.uniform(.62, 1.1) for _ in range(n)]; s.k.face([s.p(u + w / 2 * q * math.cos(i * math.tau / n), z + h / 2 * q * math.sin(i * math.tau / n), o) for i, q in enumerate(r)], c)
def column(k, x, y):
    h = .23; block(k, x - h, y - h, 0, x + h, y + h, 3.05, PLASTER); block(k, x - h - .03, y - h - .03, 0, x + h + .03, y + h + .03, .5, SLATE, shade(SLATE, 1.15))
    block(k, x - h, y - h, 3.05, x + h, y + h, 3.32, PAINT)
    if k.far: block(k, x - h - .05, y - h - .05, 3.04, x + h + .05, y + h + .05, 3.24, BRICK); return
    block(k, x - h - .025, y - h - .025, 3.0, x + h + .025, y + h + .025, 3.08, shade(BRICK, .85), None, True); block(k, x - h - .055, y - h - .055, 3.08, x + h + .055, y + h + .055, 3.24, BRICK, shade(BRICK, 1.2), True)
    for s in (Side(k, (x, y - h, 0), (1, 0, 0)), Side(k, (x + h, y, 0), (0, 1, 0)), Side(k, (x - h, y, 0), (0, -1, 0))): patch(s, random.uniform(-.06, .06), random.uniform(.9, 2.3), .2, .5, shade(PLASTER, .86))
def junction(k, s, u, z): s.box(u - .1, z, u + .1, z + .3, 0, .11, PIPE); k.far or s.box(u - .075, z + .04, u + .075, z + .26, .11, .12, shade(PIPE, 1.2))

def ground(k):
    F, R, B, L = sides(k, HW, YW, YB)
    for s in (-1, 1): column(k, s * (HW - .23), YF + .23)
    # beams of the arcade, ceiling, rim of the roof
    b = .4; x = HW - b
    Side(k, (0, YF, 0), (1, 0, 0)).rect(-HW, 3.32, HW, EAVE, PAINT); Side(k, (0, YF + b, 0), (-1, 0, 0)).rect(-x, 3.32, x, 3.6, shade(PAINT, .9)); flat(k, -HW, YF, HW, YF + b, 3.32, shade(PAINT, .8), False)
    R.rect(YF, 3.32, YW, EAVE, PAINT); L.rect(-YW, 3.32, -YF, EAVE, PAINT)
    for s in (-1, 1): Side(k, (s * x, 0, 0), (0, -s, 0)).rect(*((-YW, 3.32, -YF - b, 3.6) if s > 0 else (YF + b, 3.32, YW, 3.6)), shade(PAINT, .9)); flat(k, min(s * x, s * HW), YF + b, max(s * x, s * HW), YW, 3.32, shade(PAINT, .8), False)
    flat(k, -x, YF + b, x, YW, 3.6, shade(PLASTER, .85), False)
    ring_beam(k, -3, -2.6, 3, 2.6, EAVE, TOP, .24, shade(PLASTER, 1.04), shade(PLASTER, 1.1)); flat(k, -2.8, -2.4, 2.8, 2.4, 3.93, shade(CONC, .95))
    # outer walls
    F.wall(-HW, 0, HW, 3.6, [SHOP, LOUVRE, DOOR], lambda z: PAINT if z >= SHOP[3] else PLASTER); F.reveal(SHOP, PLASTER, .2, False); F.reveal(DOOR, PLASTER, .2, False)
    painted(R, YW, YB, EAVE, 2.5); painted(L, -YB, -YW, EAVE, 2.5); painted(B, -HW, HW, EAVE, 2.3)
    for a, b in ((-HW, -2.1), (1.1, 1.5), (2.4, HW)): bricks(F, a, b, .6)
    bricks(R, YW, YW + .36, .6); bricks(L, -YW - .36, -YW, .6)
    for s, *q in ((R, 1.2, .75, 1.0, .9), (R, .55, 2.0, .5, .4), (R, 2.1, 1.75, .5, .6), (L, -1.6, 1.0, 1.1, .8), (L, -.7, 1.8, .5, .6), (B, -1.9, .7, .9, .7), (B, 2.3, 1.5, .6, .9)): patch(s, *q, shade(PLASTER, .84))
    for s, *q in ((R, 1.75, 2.95, .5, .3), (L, -2.0, 3.1, .6, .3), (B, .3, 3.0, .7, .3)): patch(s, *q, shade(PLASTER, .97))
    # shop: dark room, half open folding gate, canvas over the roller box, louvre
    y0 = YW + .2; room(k, -2.65, y0, 1.25, 2.35, .01, 3.0, hx('857d6c'), hx('6d675c')); flat(k, SHOP[0], YW, SHOP[2], y0, .01, hx('8b857a'))
    Side(k, (0, y0, 0), (-1, 0, 0)).wall(-1.25, .01, 2.65, 3.0, [(-SHOP[2], 0, -SHOP[0], 2.9)], hx('5d574b'))
    block(k, -1.9, .9, 0, .3, 1.5, .95, hx('7c5a3c'), hx('9a7450')); S = Side(k, (0, 2.35, 0), (1, 0, 0))
    for z in (.9, 1.45, 2.0) if not k.far else (): S.box(-2.3, z, .9, z + .04, 0, .34, hx('7c5a3c'), 'b')
    if not k.far:
        for i in range(11): u = -2.2 + i * .28; z = (.94, 1.49, 2.04)[i % 3]; S.box(u, z, u + .22, z + random.uniform(.18, .34), .06, .28, random.choice([hx('a8563f'), hx('c9b27a'), hx('5f7f78'), hx('b7ae9a')]), 'bd')
    G = Side(k, (0, YW + .1, 0), (1, 0, 0)); gh = 2.46
    G.box(-2.1, gh, 1.1, 2.9, -.05, .02, DARK); G.box(-2.1, 0, 1.1, .03, -.03, .03, IRON)
    for u0, u1, solid in ((-2.1, -.68, (-2.1, -1.45)), (-.22, 1.1, (.5, 1.1))):
        a, b = solid
        if k.far: G.rect(u0, .03, u1, gh, shade(GATE, .75)); continue
        n = round((b - a) / .11)
        for i in range(n):                                       # leaves folded flat against the jamb
            p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; m = (p + q) / 2
            k.face((G.p(p, .03, -.03), G.p(m, .03, .03), G.p(m, gh, .03), G.p(p, gh, -.03)), GATE); k.face((G.p(m, .03, .03), G.p(q, .03, -.03), G.p(q, gh, -.03), G.p(m, gh, .03)), shade(GATE, .62))
        a, b = (b, u1) if a == u0 else (u0, a); n = round((b - a) / .125)
        for i in range(n + 1): u = a + (b - a) * i / n; G.box(u - .012, .03, u + .012, gh, -.02, .014, GATE_D, 'btd')
        for i in range(n):
            p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; w = .011
            for j in range(6):
                z = .08 + j * .39
                for c, d in (((p, z), (q, z + .36)), ((p, z + .36), (q, z))): k.face((G.p(c[0], c[1] - w), G.p(d[0], d[1] - w), G.p(d[0], d[1] + w), G.p(c[0], c[1] + w)), GATE)
    F.striped(-2.2, 1.2, [(2.9, .01), (2.86, .22), (2.47, .34)], [ROLL] if k.far else [ROLL, shade(ROLL, .9)], 3.4 if k.far else .34, .1, False)
    F.rect(*LOUVRE, shade(DARK, .8), -.08 if not k.far else .01)
    if not k.far:
        F.reveal(LOUVRE, PAINT, .08)
        for i in range(4): z = 2.99 + i * .088; k.face((F.p(-2, z, .01), F.p(1, z, .01), F.p(1, z + .06, -.06), F.p(-2, z + .06, -.06)), shade(ROLL, .7))
    # stair door: barred gate, the first steps behind it
    x0, x1, y1 = 1.38, 2.55, 2.3; room(k, x0, y0, x1, y1, .01, 3.0, hx('a39b85'), hx('7d786c')); flat(k, DOOR[0], YW, DOOR[2], y0, .01, hx('8b857a'))
    Side(k, (0, y0, 0), (-1, 0, 0)).wall(-x1, .01, -x0, 3.0, [(-DOOR[2], 0, -DOOR[0], DOOR[3])], hx('6d675c'))
    for i in range(0 if k.far else 7): block(k, x0, .35 + i * .28, i * .18, x1, .35 + (i + 1) * .28 if i < 6 else y1, (i + 1) * .18, shade(CONC, .8), CONC)
    D = Side(k, (0, YW + .1, 0), (1, 0, 0)); u0, _, u1, h = DOOR
    for a, b in ((u0, u0 + .05), (u1 - .05, u1)): D.box(a, 0, b, h, -.03, .03, GATE_D, 'btd')
    for z in (.03, .85, 2.02, h - .06): D.box(u0 + .05, z, u1 - .05, z + .06, -.025, .025, GATE_D, 'lr')
    if k.far: D.rect(u0, 0, u1, h, shade(GATE_D, .8), .0)
    else:
        D.box(u0 + .05, .09, u1 - .05, .85, -.012, .012, GATE, 'blrtd')
        for i in range(7): u = u0 + .05 + (u1 - u0 - .1) * (i + 1) / 8; D.box(u - .01, .91, u + .01, 2.02, -.01, .012, GATE_D, 'td'); D.box(u - .01, 2.08, u + .01, h - .06, -.01, .012, GATE_D, 'btd')
        D.box(u0 + .08, 1.0, u0 + .2, 1.2, .01, .05, PIPE, 'b')
    F.box(1.62, 2.68, 2.28, 2.90, 0, .04, IRON); k.split('sign_door', (0, 0, 0), lambda: F.sheet(1.645, 2.705, 2.255, 2.875, .048), 'sign_face')
    # meters, letter boxes, wiring
    F.box(1.17, 1.45, 1.43, 1.9, 0, .12, PIPE)
    junction(k, R, .15, 1.45); junction(k, R, .55, 1.45)
    r = .03; pipe(k, R, [(YW + .02, 2.95, .05), (.02, 2.95, .05), (.15, 2.82, .05), (.15, 1.75, .05)], r, PIPE); pipe(k, R, [(.55, 1.75, .05), (.55, 2.75, .05), (.68, 2.88, .05), (YB, 2.88, .05)], r, PIPE)
    if k.far: return
    F.rect(1.2, 1.7, 1.4, 1.86, DARK, .126); F.rect(1.2, 1.49, 1.4, 1.64, shade(PIPE, 1.25), .126)
    pipe(k, F, [(1.24, 1.9, .05), (1.24, 3.05, .05), (1.34, 3.15, .05), (HW - .02, 3.15, .05)], .025, PIPE); pipe(k, F, [(1.36, 1.9, .04), (1.36, 2.9, .04), (1.44, 3.0, .04), (HW - .02, 3.0, .04)], .02, PIPE); junction(k, F, 1.3, 2.3)
    pipe(k, R, [(.15, 1.45, .05), (.2, 1.3, .05), (.5, 1.3, .05), (.55, 1.45, .05)], r, PIPE)
    for u in (.95, 1.55, 2.15): R.box(u - .02, 2.83, u + .02, 2.93, 0, .09, shade(PIPE, .7))
    F.box(-2.72, 1.3, -2.38, 1.72, 0, .09, hx('9a4a3a')); F.rect(-2.69, 1.53, -2.41, 1.57, DARK, .096)
    # back: door, barred window, downpipe
    B.box(-1.9, 0, -1.0, 2.1, 0, .03, IRON); B.rect(-1.84, .02, -1.06, 2.04, shade(GATE, .8), .035); B.box(-1.18, .98, -1.12, 1.1, .03, .08, PIPE); B.box(-2.0, 2.2, -.9, 2.26, 0, .4, CONC)
    B.box(.5, 1.25, 1.5, 2.05, 0, .04, IRON); B.rect(.55, 1.3, 1.45, 2.0, shade(DARK, .8), .045); [B.box(.5 + i * .2, 1.25, .52 + i * .2, 2.05, .08, .1, IRON, '') for i in range(6)]; [B.box(.5, z, 1.52, z + .025, .05, .08, IRON, 'b') for z in (1.3, 1.97)]
    pipe(k, B, [(2.65, EAVE, .07), (2.65, .03, .07)], .05, PIPE); pipe(k, L, [(.1, EAVE, .07), (.1, .03, .07)], .045, PIPE)

def sidewalk(k):
    """kerbed pavement: the street edge slopes down"""
    x, y, yk, h = 3.0, 3.1, -3.35, .15; q = lambda *a: V(a); c = shade(CONC, .82); nx, ny = (1, 1) if k.far else (7, 7); g = .01
    k.face((q(-x, yk - .18, -h), q(x, yk - .18, -h), q(x, yk - .1, -.03), q(-x, yk - .1, -.03)), shade(CONC_D, .8)); k.face((q(-x, yk - .1, -.03), q(x, yk - .1, -.03), q(x, yk, -.004), q(-x, yk, -.004)), CONC_D)
    k.face((q(x, y, -h), q(-x, y, -h), q(-x, y, -.004), q(x, y, -.004)), shade(c, .8)); flat(k, -x, yk, x, y, -.004, c)
    for s in (-1, 1): P = (q(s * x, yk - .18, -h), q(s * x, y, -h), q(s * x, y, -.004), q(s * x, yk, -.004), q(s * x, yk - .1, -.03)); k.face(P[::s], shade(c, .8))
    for i in range(nx):
        for j in range(ny): flat(k, -x + 2 * x * i / nx + g, yk + (y - yk) * j / ny + g, -x + 2 * x * (i + 1) / nx - g, yk + (y - yk) * (j + 1) / ny - g, 0, jitter(CONC, .06))
    for x0, y0 in () if k.far else ((-1.9, -3.2), (1.5, -3.1)):   # drain covers
        flat(k, x0, y0, x0 + .5, y0 + .32, .004, DARK); [flat(k, x0 + .03, y0 + .03 + i * .07, x0 + .47, y0 + .065 + i * .07, .008, IRON) for i in range(4)]

# ---- stair: lower flight in the right lane, upper flight in the left lane
N1, N2, RISE, GO = 13, 9, 4.0 / 22, .28
Y0, Y3, GAP, LANE = -2.25, 2.25, .05, 1.4
Y1 = Y0 + (N1 - 1) * GO; Y2 = Y1 - (N2 - 1) * GO; ZL = N1 * RISE; PITCH = RISE / GO; T_L, T_T = .2, .2
def flight(k, x0, x1, y0, d, z0, n, waist, zmin):
    """n risers from (y0, z0) going d; the last riser belongs to the slab. Underside follows the pitch"""
    R, L = Side(k, (x1, 0, 0), (0, 1, 0)), Side(k, (x0, 0, 0), (0, -1, 0)); Y = lambda t: y0 + d * t; low = lambda t: max(zmin, z0 + PITCH * t - waist)
    def cheek(ts, top, c):
        P = [(Y(t), low(t)) for t in ts] + [(Y(ts[-1]), top[1]), (Y(ts[0]), top[0])]
        if d < 0: P = P[::-1]
        k.face([R.p(*p) for p in P], c); k.face([L.p(-a, b) for a, b in P[::-1]], c)
    def under(t0, t1): P = [V((x0, Y(t0), low(t0))), V((x0, Y(t1), low(t1))), V((x1, Y(t1), low(t1))), V((x1, Y(t0), low(t0)))]; k.face(P[::d], shade(CONC_D, .9))
    u = sorted((x0 * d, x1 * d)); knee = (zmin - z0 + waist) / PITCH; run = (n - 1) * GO
    if k.far:                                                    # a ramp through the middle of the steps
        m = RISE * .6; k.face([V((a, Y(t), z0 + PITCH * t + (m if t else RISE * .5))) for a, t in ((u[0] * d, 0), (u[1] * d, 0), (u[1] * d, run), (u[0] * d, run))], CONC)
        k.face([V((a, Y(0), b)) for a, b in ((u[0] * d, low(0)), (u[1] * d, low(0)), (u[1] * d, z0 + RISE * .5), (u[0] * d, z0 + RISE * .5))], CONC_D)
        ts = [0, run] if knee <= 0 else [0, knee, run]; cheek(ts, (z0 + RISE * .5, z0 + PITCH * run + m), CONC_D); [under(a, b) for a, b in zip(ts, ts[1:]) if low(b) > zmin]; return
    for i in range(n):
        t, z = i * GO, z0 + i * RISE; f = Side(k, (0, Y(t), 0), (d, 0, 0)); f.rect(u[0], z, u[1], z + RISE, shade(jitter(CONC_D, .05), 1.06))
        if i == n - 1: break
        q = [V((a * d, Y(t + b), z + RISE)) for a, b in ((u[0], 0), (u[1], 0), (u[1], GO), (u[0], GO))]; k.face(q, jitter(CONC, .05))
        n0 = [V((a * d, Y(t + b), z + RISE + .003)) for a, b in ((u[0], 0), (u[1], 0), (u[1], .045), (u[0], .045))]; k.face(n0, shade(CONC, .72))      # worn nosing
        cheek([t, knee, t + GO] if t < knee < t + GO else [t, t + GO], (z + RISE, z + RISE), CONC_D)
        if low(t + GO) > zmin: under(max(t, knee), t + GO)
def wedge(k, x0, x1, y, d, z, zlow):
    """where the sloping underside runs out below a slab"""
    e = (z - zlow) / PITCH
    if e < .01: return
    a, b, c = (y, zlow), (y + d * e, z), (y, z); k.face([V((x0, *a)), V((x0, *b)), V((x1, *b)), V((x1, *a))][::d], shade(CONC_D, .9))
    for x, s in ((x0, -1), (x1, 1)): k.face([V((x, *p)) for p in (a, b, c)][::s * d], CONC_D)
def rail(k, x, pts, n, feet=None, h=.95, axis='y'):
    """handrail through pts = [(y, z floor)...], n bars per piece; feet(y) = height the bar stands on"""
    P = lambda a, z: V((x, a, z)) if axis == 'y' else V((a, x, z)); side = (1, 0, 0) if axis == 'y' else (0, 1, 0)
    sweep(k, [P(a, z + h) for a, z in pts], .03, IRON, 3 if k.far else 5, side, True)
    if not k.far and feet is None: sweep(k, [P(a, z + .1) for a, z in pts], .014, IRON, 3, side)
    for (a, z), (b, w), m in zip(pts, pts[1:], n):
        m = max(2, round(m / 3)) if k.far else m
        for i in range(m):
            t = (i + .5) / m; u, v = a + (b - a) * t, z + (w - z) * t; k.tube(P(u, feet(u) if feet else v), P(u, v + h), .018 if k.far else .011, .018 if k.far else .011, IRON, 3, False)
def post(k, x, y, z, h=.98): r = .024; block(k, x - r, y - r, z, x + r, y + r, z + h, IRON)

def stair(k):
    r0, r1, l0, l1 = GAP, GAP + LANE, -GAP - LANE, -GAP; un = ZL - T_L; ut = 4.0 - T_T
    flight(k, r0, r1, Y0, 1, 0, N1, .17, 0); flight(k, l0, l1, Y1, -1, ZL, N2, T_L, -1)
    block(k, l0, Y1, un, r1, Y3, ZL, CONC_D, jitter(CONC, .03), True); wedge(k, r0, r1, Y1, 1, un, PITCH * (Y1 - Y0) - .17)
    block(k, l0, Y0, ut, l1, Y2, 4.0, CONC_D, CONC, True); wedge(k, l0, l1, Y2, -1, ut, ZL + PITCH * (Y1 - Y2) - T_L)
    # wall round the turn
    t, h = .12, 3.72; c = shade(PLASTER, .98); block(k, l0, Y3 - t, ZL, l1, Y3, h, c, CONC); block(k, l0, Y1, ZL, l0 + t, Y3 - t, h, c, CONC)
    for s, *q in ((Side(k, (0, Y3 - t, 0), (1, 0, 0)), -.7, 2.9, .5, .4), (Side(k, (0, Y3, 0), (-1, 0, 0)), .8, 3.0, .6, .5), (Side(k, (l0, 0, 0), (0, -1, 0)), -1.7, 3.1, .5, .5)): patch(s, *q, shade(PLASTER, .84))
    # railings. nose = line through the edges of the steps
    low = lambda y: RISE * min(N1 - 1, int((y - Y0) / GO + 1e-6) + 1); up = lambda y: ZL + RISE * min(N2 - 1, int((Y1 - y) / GO + 1e-6) + 1); e = .05
    a, b = (Y0 + .04, RISE), (Y1, ZL); c, d = (Y1, ZL + RISE * .35), (Y2, 4.0); ro, ri = r1 - e, r0 + e; yb = Y3 - e
    rail(k, ro, [a, b], [24], low); rail(k, ri, [a, b], [24], low); rail(k, ro, [b, (yb, ZL)], [8]); rail(k, yb, [(ro, ZL), (l1, ZL)], [11], axis='x')
    rail(k, l1 - e, [c, d], [16], up); rail(k, l0 + e, [c, d], [16], up)
    for x, y, z in ((ro, a[0], RISE), (ri, a[0], RISE), (ro, Y1, ZL), (ri, Y1, ZL), (ro, yb, ZL), (l1 - e, Y1, ZL), (l1 - e, Y2, 4.0), (l0 + e, Y2, 4.0)): post(k, x, y, z, 1.28 if (x, y) == (l1 - e, Y1) else .98)
def stair_pad(k):
    block(k, -2.05, -2.85, -.15, 2.05, 2.85, -.004 if not k.far else 0, shade(CONC_D, .9), CONC)
    if not k.far:
        for i in range(3):
            for j in range(4): g = .008; flat(k, -2.05 + i * 4.1 / 3 + g, -2.85 + j * 1.425 + g, -2.05 + (i + 1) * 4.1 / 3 - g, -2.85 + (j + 1) * 1.425 - g, 0, jitter(CONC, .05))

# ---- output
SHADOW = dict(ground=(), sidewalk=(ground,), stair=(), stair_pad=(stair,))
def draw(f, far): random.seed(7); k = Set(far); f(k); return k
def build(f, far):
    bpy.ops.wm.read_factory_settings(use_empty=True); k = draw(f, far); v, p = [], []
    for bm in [k.bm] + [draw(g, far).bm for g in SHADOW[f.__name__]]:
        n = len(v); bm.verts.index_update(); v += [x.co.copy() for x in bm.verts]; p += [[n + x.index for x in y.verts] for y in bm.faces]
    if not SHADOW[f.__name__]: n = len(v); v += [V((a, b, -.001)) for a, b in ((-20, -20), (20, -20), (20, 20), (-20, 20))]; p.append([n, n + 1, n + 2, n + 3])
    occlude(k.bm, BVHTree.FromPolygons(v, p), .55, 1.3); name = 'tong_lau_' + f.__name__; tris = 0
    for node, bm, main in [(name, k.bm, 'tong_lau_paint')] + [(a, b, d) for a, b, c, d in k.nodes]:
        bm.normal_update(); me = bpy.data.meshes.new(node); bm.to_mesh(me); bm.free()
        if main == 'sign_face': m = special(main); me.color_attributes.remove(me.color_attributes['Color'])
        else: m = material(main, False); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .85
        me.materials.append(m); o = bpy.data.objects.new(node, me); bpy.context.scene.collection.objects.link(o); me.calc_loop_triangles(); tris += len(me.loop_triangles)
    out = os.path.join(SHELF, 'buildings'); os.makedirs(out, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + ('_far' if far else '') + '.glb'), export_format='GLB'); print('STATS', name, 'far' if far else '', tris)

THINGS = {f.__name__: f for f in (ground, sidewalk, stair, stair_pad)}
if __name__ == '__main__':
    for n, f in THINGS.items():
        if sys.argv[1:] and n not in sys.argv[1:]: continue
        for far in (False, True): build(f, far)
