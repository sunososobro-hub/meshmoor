"""Building-site clutter (GH #499), original procedural models, metres, origin on the ground in the middle, front = -y here (+z in the GLB).
One vertex-coloured material each, no lettering. Shares Kit and save() with tools/buildings/bamboo_scaffold.py
  python3 tools/props/construction/site_props.py [name ...]      (needs `pip install bpy`), then tools/bake.py on the output"""
import bpy, math, os, random, sys
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'buildings'))
from bamboo_scaffold import Kit, REAL, WOOD, save

GREY, DARK, STEEL, RUST = (.30, .30, .29), (.03, .03, .035), (.33, .35, .37), (.24, .085, .035)
PAPER, BRICK, RED, WHITE, YELLOW, BLUE = (.50, .44, .34), (.42, .115, .055), (.62, .045, .025), (.78, .78, .74), (.72, .36, .02), (.03, .13, .30)
shade = lambda c, v: tuple(x * v for x in c)

def turned(k, start, rot=0, at=(0, 0, 0), axis='Z'):
    """rotate, then move, everything added since `start` vertices"""
    k.bm.verts.ensure_lookup_table(); m = Matrix.Translation(at) @ Matrix.Rotation(rot, 4, axis)
    for v in k.bm.verts[start:]: v.co = m @ v.co

def loft(k, rings, color, caps=True):
    """closed skin through rings of equal length; color may be a list, one per band"""
    for i, (A, B) in enumerate(zip(rings, rings[1:])):
        c = color[i] if isinstance(color, list) else color
        for j in range(len(A)): k.face((A[j], A[(j + 1) % len(A)], B[(j + 1) % len(A)], B[j]), c)
    if caps: k.face(rings[0][::-1], color[0] if isinstance(color, list) else color); k.face(rings[-1], color[-1] if isinstance(color, list) else color)

def rect(x, y, z, cut=0):
    """rectangle of half sizes x, y; cut > 0 trims the corners"""
    if not cut: return [Vector(p) for p in ((-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))]
    return [Vector((a, b, z)) for a, b in ((-x + cut, -y), (x - cut, -y), (x, -y + cut), (x, y - cut), (x - cut, y), (-x + cut, y), (-x, y - cut), (-x, -y + cut))]

def bearers(k, xs, length, h=.08, w=.08):
    for x in xs: k.box((x, 0, h / 2), (w, length, h), WOOD[1])

def pipe(k, pts, r, color, sides=6):
    for a, b in zip(pts, pts[1:]): k.tube(a, b, r, r, color, sides)

def bamboo_bundle(k):
    bearers(k, (-.95, .95), .62)
    for row, n in enumerate((6, 5, 4)):
        for i in range(n):
            e = random.uniform(-.09, .09); y = (i - (n - 1) / 2) * .088; z = .08 + .045 + row * .076
            a, b = (-1.5 + e, y, z), (1.5 + e, y, z)
            k.pole(a, b, .04, 4) if i % 2 else k.pole(b, a, .04, 4)
    for x in (-.6, .6):
        P = [(-.27, .085), (.27, .085), (.275, .135), (.19, .32), (-.19, .32), (-.275, .135)]
        loft(k, [[Vector((x + d, y, z)) for y, z in P] for d in (-.03, .03)], DARK, False)

def bag(k, at, rot):
    s = len(k.bm.verts); c = shade(PAPER, random.uniform(.88, 1.1)); l, w, h = .29, .19, .125
    sec = lambda x, kw, kh: [Vector((x, y * w * kw, h / 2 + z * h / 2 * kh)) for y, z in ((-1, -.25), (-.72, -1), (.72, -1), (1, -.25), (1, .25), (.72, 1), (-.72, 1), (-1, .25))]
    loft(k, [sec(-l, .9, .3), sec(-l + .05, 1, .92), sec(-.09, 1, 1), sec(.09, 1, 1), sec(l - .05, 1, .92), sec(l, .9, .3)], [c, c, shade(BLUE, 2), c, c])
    turned(k, s, rot, at)

def cement_bags(k):
    for y in (-.4, 0, .4): k.box((0, y, .05), (1.2, .1, .1), WOOD[1])
    for i in range(6): k.box((-.53 + i * .212, 0, .111), (.14, .95, .022), WOOD[i % 3])
    for lay in range(4):
        z = .122 + lay * .118
        spots = [(-.3, -.2, 0), (.3, -.2, 0), (-.3, .2, 0), (.3, .2, 0)] if lay % 2 == 0 else [(-.4, 0, 90), (0, 0, 90), (.4, 0, 90)]
        for x, y, r in spots[:2 if lay == 3 else 4]: bag(k, (x + random.uniform(-.015, .015), y + random.uniform(-.015, .015), z), math.radians(r + random.uniform(-4, 4)))

def brick_stack(k):
    L, B, T = .215, .1, .065
    bearers(k, (-.3, .3), .48, .07)
    for c in range(7):
        z = .07 + T / 2 + c * (T + .004); flat = c % 2 == 0
        cells = [(-.327 + i * .218, -.164 + j * .109, L, B) for i in range(4) for j in range(4)] if flat else [(-.382 + i * .109, -.109 + j * .218, B, L) for i in range(8) for j in range(2)]
        for n, (x, y, a, b) in enumerate(cells):
            if c == 6 and n not in (0, 1, 2, 4, 5, 9): continue
            s = len(k.bm.verts); k.box((0, 0, 0), (a, b, T), shade(BRICK, random.uniform(.78, 1.2))); turned(k, s, random.uniform(-.03, .03), (x, y, z))

def wheelbarrow(k):
    # the wheel leads at -y, the grips trail at +y
    out = [rect(.17, .2, .30, .05), rect(.31, .38, .62, .07)]; inn = [rect(.29, .36, .62, .07), rect(.155, .185, .325, .05)]
    for q in (out, inn):
        for r in q:
            for v in r: v.y += -.12
    for q in (out, inn):
        for v in q[0] if q is inn else q[1]: v.z += (.06 if v.y < -.3 else 0)
    loft(k, [*out, *inn], [GREEN_TRAY, shade(GREEN_TRAY, 1.3), shade(GREEN_TRAY, .7)])
    for s in (-1, 1):
        pipe(k, [(s * .06, -.66, .19), (s * .15, -.2, .285), (s * .27, .45, .50), (s * .28, .68, .53)], .017, STEEL)
        k.tube((s * .28, .58, .517), (s * .28, .72, .535), .024, .024, DARK)
        pipe(k, [(s * .2, .14, .385), (s * .24, .24, .012), (s * .24, .1, .012), (s * .17, -.06, .31)], .014, STEEL)
    wheel(k, (0, -.66, .19), .19, .075)
    k.tube((-.075, -.66, .19), (.075, -.66, .19), .014, .014, STEEL)
GREEN_TRAY = (.03, .17, .08)

def wheel(k, c, r, w, sides=12):
    ring = lambda x, q: [Vector((c[0] + x, c[1] + q * math.cos(i * math.tau / sides), c[2] + q * math.sin(i * math.tau / sides))) for i in range(sides)]
    loft(k, [ring(-w * .25, r * .3), ring(-w * .35, r * .66), ring(-w / 2, r * .74), ring(-w / 2, r * .93), ring(-w * .2, r), ring(w * .2, r), ring(w / 2, r * .93), ring(w / 2, r * .74), ring(w * .35, r * .66), ring(w * .25, r * .3)],
         [YELLOW, DARK, DARK, DARK, DARK, DARK, DARK, DARK, YELLOW])

def water_barrier(k):
    # 1.2 m section; the tongue on +x goes into the slot on -x of the next, so repeat every 1.2 m
    L = .595; prof = [(.235, 0), (.235, .17), (.2, .22), (.13, .52), (.13, .58), (.118, .585), (.112, .70), (.124, .705), (.124, .80), (.085, .85)]
    R = [rect(L if z < .8 else L - .03, y, z, .03) for y, z in prof]
    loft(k, R, [RED, shade(RED, .8), RED, RED, WHITE, WHITE, WHITE, RED, shade(RED, 1.15)])
    for x in (-.3, .3):
        for s in (-1, 1): k.box((x, s * .231, .06), (.2, .014, .09), DARK)                                 # fork pockets
        for s in (-1, 1):                                                                                   # moulded ribs on the slope
            k.face([(x - .05, s * .204, .235), (x + .05, s * .204, .235), (x + .04, s * .158, .47), (x - .04, s * .158, .47)], shade(RED, .62))
    k.tube((-.3, 0, .845), (-.3, 0, .885), .05, .045, DARK, 8); k.tube((.3, 0, .845), (.3, 0, .885), .05, .045, DARK, 8)
    k.box((.61, 0, .40), (.05, .07, .5), shade(RED, .7)); k.box((-.592, 0, .40), (.01, .09, .54), DARK)

def mixer(k):
    for s in (-1, 1):
        pipe(k, [(s * .30, -.38, .03), (s * .30, 0, .78), (s * .30, .42, .2)], .024, YELLOW)
        pipe(k, [(s * .30, -.38, .03), (s * .30, .42, .2)], .02, YELLOW)
    pipe(k, [(-.30, -.38, .03), (.30, -.38, .03)], .024, YELLOW); pipe(k, [(-.42, .42, .2), (.42, .42, .2)], .018, STEEL)
    for s in (-1, 1): wheel(k, (s * .40, .42, .2), .2, .08)
    s0 = len(k.bm.verts)
    ring = lambda z, r: [Vector((r * math.cos(i * math.tau / 12), r * math.sin(i * math.tau / 12), z)) for i in range(12)]
    D = (.55, .22, .02)
    loft(k, [ring(-.36, .17), ring(-.30, .25), ring(-.04, .285), ring(.0, .305), ring(.05, .305), ring(.09, .285), ring(.38, .175), ring(.42, .185), ring(.42, .165), ring(.36, .16), ring(.05, .25), ring(-.28, .2)],
         [YELLOW, YELLOW, YELLOW, DARK, DARK, YELLOW, shade(YELLOW, 1.2), YELLOW, GREY, GREY, shade(GREY, .8)])
    for i in range(3):
        a = i * math.tau / 3; u = Vector((math.cos(a), math.sin(a), 0)); k.tube(u * .24 + Vector((0, 0, -.2)), u * .13 + Vector((0, 0, .25)), .014, .014, STEEL, 4)
    turned(k, s0, math.radians(38), (0, -.02, .80), 'X')
    k.tube((-.33, 0, .78), (-.27, 0, .78), .05, .05, STEEL, 8); k.tube((.27, 0, .78), (.33, 0, .78), .05, .05, STEEL, 8)
    k.box((.43, .05, .72), (.2, .3, .3), BLUE); k.box((.535, .05, .72), (.012, .2, .18), DARK)
    wr = [Vector((-.40, .17 * math.cos(i * math.tau / 12), .78 + .17 * math.sin(i * math.tau / 12))) for i in range(13)]; pipe(k, wr, .012, DARK, 4)
    k.tube((-.40, -.17, .78), (-.40, .17, .78), .012, .012, DARK, 4); k.tube((-.40, 0, .78), (-.30, 0, .78), .016, .016, STEEL)

def rebar(k):
    bearers(k, (-1, 0, 1), .5)
    for row, n in enumerate((9, 8, 6, 3)):
        for i in range(n):
            e = random.uniform(-.1, .1); y = (i - (n - 1) / 2) * .037 + random.uniform(-.004, .004); z = .098 + row * .031
            k.tube((-1.5 + e, y, z), (1.5 + e, y + random.uniform(-.012, .012), z), .0165, .0165, shade(RUST, random.uniform(.8, 1.35)), 5)
    for x in (-1.15, -.35, .45, 1.15):
        P = [(-.175, .08), (.175, .08), (.18, .11), (.075, .215), (-.075, .215), (-.18, .11)]
        loft(k, [[Vector((x + d, y, z)) for y, z in P] for d in (-.008, .008)], STEEL, False)

def rubble_skip(k):
    zs = lambda r, lean: [Vector((v.x, v.y, v.z)) for v in r]
    out = [rect(.72, .52, .10), rect(.95, .60, .86)]; inn = [rect(.91, .56, .86), rect(.80, .53, .5)]
    loft(k, [*out, *inn], [YELLOW, shade(YELLOW, 1.2), shade(YELLOW, .5)])
    for y in (-.62, .62): k.box((0, y, .84), (1.96, .05, .07), shade(YELLOW, .8))
    for x in (-.97, .97): k.box((x, 0, .84), (.05, 1.29, .07), shade(YELLOW, .8))
    for s in (-1, 1):
        for x in (-.5, 0, .5):
            k.face([(x - .035, s * .532, .10), (x + .035, s * .532, .10), (x + .04, s * .622, .81), (x - .04, s * .622, .81)], shade(YELLOW, .62))
        for x in (-.6, .6): k.tube((x, s * .60, .7), (x, s * .72, .7), .035, .035, STEEL, 6)
        k.box((s * .5, 0, .05), (.12, 1.0, .1), DARK)
    nx, ny = 7, 5; G = [[Vector((-.87 + 1.74 * i / nx, -.55 + 1.1 * j / ny, .70 + (0 if i in (0, nx) or j in (0, ny) else .14 + random.uniform(-.07, .09)))) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            for t in ((G[i][j], G[i + 1][j], G[i + 1][j + 1]), (G[i][j], G[i + 1][j + 1], G[i][j + 1])): k.face(t, shade(GREY, random.uniform(.75, 1.25)))
    for i in range(9):
        s = len(k.bm.verts); k.box((0, 0, 0), (random.uniform(.12, .26), random.uniform(.1, .16), random.uniform(.06, .12)), shade((BRICK, GREY, (.5, .48, .44))[i % 3], random.uniform(.8, 1.2)))
        turned(k, s, random.uniform(-.5, .5), (0, 0, 0), 'X'); turned(k, s, random.uniform(0, 3), (random.uniform(-.62, .62), random.uniform(-.33, .33), .86))
    s = len(k.bm.verts); k.box((0, 0, 0), (1.3, .1, .03), WOOD[2]); turned(k, s, math.radians(-24), (0, 0, 0), 'Y'); turned(k, s, .5, (.35, .05, 1.02))

def plywood_stack(k):
    bearers(k, (-.85, 0, .85), 1.15)
    z = .08
    for i in range(9):
        s = len(k.bm.verts); k.box((0, 0, 0), (2.44, 1.22, .027), shade(WOOD[i % 3] if i % 4 else (.50, .20, .07), random.uniform(.9, 1.15)))
        turned(k, s, random.uniform(-.012, .012) + (.07 if i == 8 else 0), (random.uniform(-.02, .02), random.uniform(-.02, .02), z + .0145)); z += .029

THINGS = (bamboo_bundle, cement_bags, brick_stack, wheelbarrow, water_barrier, mixer, rebar, rubble_skip, plywood_stack)
if __name__ == '__main__':
    for f in THINGS:
        if sys.argv[1:] and f.__name__ not in sys.argv[1:]: continue
        random.seed(11); bpy.ops.wm.read_factory_settings(use_empty=True); k = Kit(False, REAL); f(k); save(k, 'site_' + f.__name__, 'construction', 'paint')
