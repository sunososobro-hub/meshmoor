"""A big sport motorcycle of our own design (no maker copied, no text, no marks), and the same machine as its rider sees it.
  vehicles/sportbike{,_mid,_far}.glb   nodes: body, handlebar > wheel_front, wheel_rear, brake_light
  vehicles/moto_cockpit.glb            nodes: body, handlebar, tach_bar, digit_100, digit_10, digit_1
  python3 tools/vehicles/bikes/sportbike.py [sportbike] [moto_cockpit]     then python3 tools/sockets.py: it adds `view_driver` to moto_cockpit
Both stand in one frame: metres, y up, nose to +z, origin on the ground, the rider's left is +x, grips and steering axis where
moto_fp.py put them (the gloved hands fit both). Wheelbase 1.40, seat .80, rake 24 degrees, trail .10."""
import math, os, sys, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bike_kit import Kit, ROOT, V, basis, smooth, turn, unit

RAKE = math.radians(24); PIVOT = V(0, .93, .50); DOWN = V(0, -math.cos(RAKE), math.sin(RAKE)); AHEAD = V(0, math.sin(RAKE), math.cos(RAKE))
FRONT, REAR = V(0, .300, .815), V(0, .315, -.585); GRIP = V(.245, .945, .42)
FORK = PIVOT + AHEAD * .032                                     # the middle between the legs, level with the pivot
leg = lambda s, y: V(s * .103, 0, 0) + FORK + DOWN * ((FORK[1] - y) / math.cos(RAKE))
PAINT, ACCENT = '#62676d', '#c04a1a'
BLACK, GREY, STEEL, DARK = '#1e1f22', '#66696d', '#b6b8ba', '#2c2e31'
MATS = {'Paint': dict(col=PAINT, metal=.45, rough=.32), 'Accent': dict(col=ACCENT, metal=.25, rough=.38), 'Trim': dict(sheet=True), 'Mirror': dict(col='#b9c4cc', metal=1, rough=.05),
        'LampHead': dict(col='#eef3f6', rough=.12, emissive=(.55, .6, .65)), 'LampTurn': dict(col='#d9820f', rough=.2, emissive=(.10, .045, .0)), 'LampTail': dict(col='#8e0d0b', rough=.18, emissive=(.16, .004, .002)),
        'Glass': dict(col='#4a555c', rough=.06, alpha=.42)}

# ---------------------------------------------------------------- what both files show
def cowl(k):
    """the nose: bands that run from the rear of the left side round the front"""
    rim = [(.158, .838, .44), (.176, .858, .56), (.163, .873, .68), (.118, .885, .785), (.062, .889, .845), (0, .890, .862)]
    brow = [(.206, .800, .42), (.233, .818, .56), (.218, .828, .70), (.160, .836, .822), (.075, .834, .915), (0, .830, .946)]
    low = [(.222, .742, .41), (.247, .748, .56), (.226, .752, .70), (.166, .768, .812), (.072, .783, .898), (0, .790, .925)]
    cheek = [(.222, .655, .40), (.240, .658, .55), (.210, .678, .69), (.146, .706, .785), (.066, .732, .852), (0, .742, .872)]
    chin = [(.196, .600, .40), (.214, .594, .52), (.182, .628, .65), (.118, .668, .742), (.054, .700, .808), (0, .712, .828)]
    k.skin([rim, brow, low, cheek, chin], 'Paint', sym=True, skip=[(1, 3), (2, 4)], crease_r={1: .75, 3: .55}, crease_c={3: .25}, out=(0, .74, .55))
    # a thin line of colour along the brow
    edge = smooth(brow[:4], (8, 4, 2)[k.level])
    for s in (1, -1):
        up, dn = edge * [s, 1, 1] + [s * .0022, -.002, .001], edge * [s, 1, 1] + [s * .0042, -.013, .001]
        k.skin([up, dn], 'Accent', sub=0, thick=0, out=(0, .74, .55))
    # lamps: a dark pocket behind the opening, a bright blade on top, a lens below
    for s in (1, -1):
        q = [V(*p) * [s, 1, 1] for p in (brow[3], brow[4], low[4], low[3])]; back = V(-s * .004, 0, -.030)
        inner = [q[0] * .96 + q[2] * .04, q[1] * .96 + q[3] * .04, q[2] * .96 + q[0] * .04, q[3] * .96 + q[1] * .04]
        k.skin([[inner[0], inner[1]], [inner[0] + back, inner[1] + back], [inner[3] + back, inner[2] + back], [inner[3], inner[2]]], 'Trim', sub=0, thick=0, tile='gloss', col='#08090a', out=(0, .9, 1.2))
        m = lambda a, b: (q[0] * (1 - a) + q[1] * a) * (1 - b) + (q[3] * (1 - a) + q[2] * a) * b
        blade = [m(a, .16) + back * .25 for a in np.linspace(.04, .93, 7)]
        k.tube(blade, [.0045] * 5 + [.004, .002], '#ffffff', mat='LampHead', sides=6)
        if k.level < 2:
            for a, r in ((.34, .0165), (.66, .0150)):
                c = m(a, .58) + back * .9; f = unit(V(s * .18, -.02, 1)); k.lathe([(r * 1.18, 0), (r * 1.18, .016), (r, .018), (r, .012)], c, f, 18, '#8d9195', 'metal'); k.lathe([(r, .010), (r * .8, .017), (r * .45, .021), (0, .0225)], c, f, 16, mat='LampHead')
        else: k.skin([[m(.1, .4) + back * .3, m(.9, .4) + back * .3], [m(.1, .8) + back * .3, m(.9, .8) + back * .3]], 'LampHead', sub=0, thick=0)
    # the air intake under the nose
    a = V(.070, .776, .880), V(.064, .738, .842)
    k.skin([[a[0], a[0] * [-1, 1, 1]], [a[1], a[1] * [-1, 1, 1]]], 'Trim', sub=0, thick=0, tile='mesh', col='#3a3c3f', out=(0, .76, .5))

def lining(k):
    """dark inside of the nose, under the screen and round the dash"""
    row = lambda *p: p
    k.skin([row((.156, .836, .44), (.145, .800, .45), (0, .790, .46)), row((.173, .856, .56), (.140, .822, .56), (0, .812, .57)), row((.160, .871, .68), (.120, .846, .69), (0, .840, .70)),
            row((.116, .883, .783), (.080, .868, .77), (0, .866, .77)), row((.060, .887, .843), (.040, .882, .83), (0, .882, .83))], 'Trim', sym=True, thick=0, sub=2 if k.level == 0 else 0, tile='plastic', col=BLACK, out=(0, .5, .6))

def screen(k):
    base = np.array([(.156, .864, .69), (.110, .882, .788), (.056, .888, .846), (0, .889, .864)])
    top = np.array([(.100, 1.030, .595), (.082, 1.078, .625), (.045, 1.100, .650), (0, 1.106, .660)])
    mid = (base + top) / 2 + [[.006, .010, .012], [.004, .016, .020], [.002, .020, .026], [0, .021, .028]]
    k.skin([base, mid, top], 'Glass', sym=True, thick=0, sub=(3, 1, 0)[k.level] if not k.fine else 3, out=(0, .9, .3))
    full = lambda a: np.vstack([a, a[:-1][::-1] * [-1, 1, 1]])
    if k.level < 2:
        k.tube(full(top), .0032, BLACK, 'gloss', 6, 4); k.tube(smooth(np.vstack([base[0], mid[0], top[0]]), 3), .0032, BLACK, 'gloss', 6); k.tube(smooth(np.vstack([base[0], mid[0], top[0]]), 3) * [-1, 1, 1], .0032, BLACK, 'gloss', 6)
        for s in (1, -1):
            for i, p in enumerate((base[0] * .8 + base[1] * .2, base[1] * .5 + base[2] * .5)): k.bolt(p * [s, 1, 1] + [0, .008, .004], (s * .6, .7, .4), .0055, .004, '#2a2b2d')

def dash(k):
    """a wide flat instrument in a bevelled frame; the lit face is `screen`"""
    t = math.radians(-32); R = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]); c = V(0, .955, .615)     # its local -z looks at the rider
    at = lambda x, y, z: c + R @ V(x, y, z)
    shape = [(-.088, -.030), (-.074, -.048), (.074, -.048), (.088, -.030), (.088, .030), (.070, .049), (-.070, .049), (-.088, .030)]
    k.plate(shape, at, .026, .004, 0, BLACK, 'plastic'); k.box(at(0, 0, .030), (.12, .06, .022), R, .008, BLACK, 'plastic')
    frame = [(x * .965, y * .945) for x, y in shape]; hole = [(x * .84, y * .76) for x, y in shape]
    k.plate(frame, lambda u, v, w: at(u, v, -.0045 + w), .0065, .0018, 0, '#101113', 'gloss', holes=[hole] if not k.level else ())
    k.plate([(x * .86, y * .78) for x, y in shape], lambda u, v, w: at(u, v, -.0015 + w), .001, 0, mat='Trim' if not k.fine else 'screen', tile='gloss', col='#0c1216')
    for s in (1, -1): k.tube([at(s * .05, -.02, .035), (s * .062, .885, .665), (s * .070, .852, .700)], .0075, BLACK, 'plastic', 6, 3)
    for s in (1, -1): k.bolt(at(s * .079, .030, -.004), R @ V(0, 0, -1), .0038, .003, '#3a3c3f')
    return at, R

def mirrors(k):
    for s in (1, -1):
        k.tube([(s * .148, .862, .655), (s * .200, .915, .655), (s * .262, .985, .645), (s * .302, 1.016, .637)], [.014, .0095, .0085, .009], BLACK, 'plastic', 8, 3, flat=1.5 if k.level == 0 else 1)
        k.box((s * .152, .860, .655), (.040, .012, .05), turn((0, 0, 1), s * .9), .004, BLACK, 'plastic')
        if k.level == 0:
            for d in (.014, -.014): k.bolt(V(s * .158, .868, .655 + d), (s * .75, .65, 0), .0045, .004, '#3a3c3f')
        hexa = [(-.072, .002), (-.056, .029), (-.010, .039), (.046, .036), (.078, .008), (.062, -.022), (.015, -.033), (-.045, -.030)]
        ring = lambda q, z: [(s * (.335 + u * q), 1.030 + v * q, z + u * .12) for u, v in hexa]
        k.skin([ring(.95, .6045), ring(1., .606), ring(1.0, .616), ring(.88, .638), ring(.45, .655), ring(.01, .659)], 'Paint', closed_c=True, thick=0, sub=(2 if k.fine else 1) if k.level == 0 else 0, crease_r={0: 1, 1: .9}, crease_c={0: .8, 4: .8, 2: .3}, out=(s * .335, 1.03, .62))
        k.skin([ring(.95, .6045), ring(.90, .6075)], 'Trim', closed_c=True, thick=0, sub=1 if k.level == 0 else 0, tile='plastic', col=BLACK, out=(s * .335, 1.03, .9))
        q = smooth(ring(.91, .6070), 3 if k.level == 0 else 1, True); k.add(q, [tuple(range(len(q)))], 'Mirror', closed=False, out=(s * .335, 1.03, .9))

def tank(k):
    st = [(-.100, (.074, .752), (.088, .778), (.104, .812), (.086, .838), (.044, .849), (0, .852)), (-.040, (.100, .715), (.108, .758), (.130, .816), (.112, .862), (.056, .882), (0, .887)),
          (.050, (.120, .690), (.122, .742), (.156, .820), (.144, .882), (.076, .916), (0, .921)), (.150, (.144, .682), (.148, .742), (.194, .828), (.176, .890), (.096, .926), (0, .932)),
          (.260, (.166, .692), (.182, .752), (.214, .830), (.186, .886), (.102, .915), (0, .922)), (.350, (.162, .716), (.184, .772), (.204, .830), (.164, .872), (.090, .892), (0, .896)), (.425, (.134, .746), (.150, .786), (.158, .822), (.126, .850), (.070, .864), (0, .868))]
    rows = [[(x, y, z) for x, y in r] for z, *r in st]; rows.append([(x * .93, y - .030, .440) for x, y, z in rows[-1]])
    k.skin(rows, 'Paint', sym=True, thick=0, crease_c={2: .9, 3: .2}, crease_r={6: .4}, sub=2 + k.fine, out=(0, .76, .2))
    # filler cap: ring, lid, lock, screws
    c, n = V(0, .9235, .172), unit(V(0, 1, .02))
    k.lathe([(.049, -.006), (.049, .002), (.046, .005), (.036, .005), (.035, .003), (0, .003)], c, n, 32, '#8f9295', 'metal')
    k.lathe([(.0335, .003), (.0325, .0065), (.029, .0075), (0, .0078)], c, n, 28, '#3c3e42', 'anodised')
    if k.level == 0:
        for i in range(6): a = i * math.pi / 3 + .3; k.bolt(c + n * .0045 + V(.0405 * math.cos(a), 0, .0405 * math.sin(a)), n, .0034, .0025, '#c6c8ca')
        k.box(c + n * .0095 + V(0, 0, -.012), (.020, .004, .012), None, .0015, '#26282b', 'anodised'); k.lathe([(.0055, .006), (.0055, .0092), (0, .0092)], c + V(0, 0, .010), n, 12, '#c0c2c4', 'metal')
        # knee pads and a protector of rough rubber
    pad = [(x, z) for x, z in ((.030, -.030), (.040, .02), (.033, .085), (.014, .105), (0, .108))]
    if k.level < 2:
        y = lambda x, z: np.interp(z, [-.06, -.04, .05, .15], [.868, .882, .920, .932]) - x * x * (2.2 if z > 0 else 1.9) + .0035
        k.skin([[(x * f, y(x * f, z), z) for f in (1, .5, 0)] for x, z in ((.022, -.048), (.040, -.010), (.044, .040), (.030, .088), (.012, .106))], 'Trim', sym=True, thick=0, sub=1, tile='grip', col='#1a1b1d', out=(0, .7, .05))

def steering(k):
    """everything that turns with the bars above the lower clamp; the fork below is added for the whole bike"""
    for s in (1, -1):
        a, b = leg(s, .735), leg(s, .945); k.tube([a, b], .0265, '#a08a5c', 'anodised', 20); cap = unit(-DOWN)
        k.lathe([(.0265, 0), (.0265, .004), (.0245, .006), (.019, .006), (.019, .004), (0, .004)], b, cap, 24, '#26282b', 'anodised'); k.lathe([(.0125, .004), (.0125, .010), (.011, .0115), (.005, .0115), (.005, .008), (0, .008)], b, cap, 6 if k.level == 0 else 5, '#b9481c', 'anodised')
        if k.level == 0: k.lathe([(.0272, 0), (.0272, .005)], b - cap * .014, cap, 20, STEEL, 'metal')
    # top clamp: a waisted plate with lightening pockets, split at the legs, pinch bolts
    o = PIVOT + AHEAD * .006; X, Z = V(1, 0, 0), AHEAD; up = -DOWN; at = lambda u, v, w: o + X * u + Z * v + up * (w - .018)
    half = [(0, -.030), (.030, -.028), (.052, -.012), (.082, -.010), (.112, -.014), (.138, .004), (.144, .026), (.136, .050), (.112, .063), (.086, .060), (.066, .044), (.036, .038), (.018, .046), (0, .048)]
    poly = half + [(-u, v) for u, v in half[1:-1][::-1]]; circle = lambda u, v, r, n=14: [(u + r * math.cos(a), v + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, False)]
    k.plate(poly, at, .020, .0025, 3 if k.fine else 0, '#3b3d41', 'anodised', holes=[[(s * u, v) for u, v in ((.040, -.004), (.062, .008), (.064, .024), (.044, .024), (.032, .012))] for s in (1, -1)])
    k.lathe([(.022, .002), (.022, .008), (.019, .011), (.010, .011), (.010, .004), (0, .004)], o + up * .0, up, 24, STEEL, 'metal'); k.lathe([(.0165, .010), (.0165, .018), (.0145, .020), (.0085, .020), (.0085, .010)], o, up, 6, '#c4c6c8', 'metal')
    for s in (1, -1):
        k.bolt(at(s * .122, -.012, .010), -Z, .0055, .006); k.bolt(at(s * .100, -.0115, .010), -Z, .0055, .006)
    if k.level < 2:      # ignition lock
        k.box(at(0, .060, -.022), (.036, .030, .030), np.stack([X, up, Z], 1), .008, BLACK, 'plastic'); k.lathe([(.0155, 0), (.0155, .006), (.012, .009), (.006, .009), (.006, .006), (0, .006)], at(0, .060, -.007), up, 20, STEEL, 'metal')
        # lower clamp
        k.plate([(u * .95, v * .9) for u, v in poly], lambda u, v, w: at(u, v, w) + DOWN * .165, .026, .003, 0, '#3b3d41', 'cast')
    for s in (1, -1): bar(k, s)

def bar(k, s):
    """one clip-on: clamp round the leg, tube, grip, end weight, switches, lever and its pot, hoses. s > 0: clutch side (left)"""
    g = GRIP * [s, 1, 1]; X = V(s, 0, 0); up = -DOWN; c = leg(s, .908); inner = c + X * .030 - AHEAD * .004; B = basis(up, AHEAD)
    k.lathe([(.0285, -.014), (.0365, -.014), (.0365, .014), (.0285, .014)], c, up, 24, '#3b3d41', 'cast'); k.box(c - AHEAD * .038, (.022, .026, .020), np.stack([V(1, 0, 0), up, AHEAD], 1), .003, '#3b3d41', 'cast')
    for d in (.0065, -.0065): k.bolt(c - AHEAD * .038 + X * .011 + up * d, X, .004, .004)
    d = unit(g - inner); end = V(1, 0, 0) * s
    a, b = g - [s * .052, 0, -.004], g + [s * .062, 0, -.006]; w = unit(b - a)
    k.tube([inner - d * .012, inner + d * .02, a, a + w * .01], [.0150, .0125, .0112, .0112], '#3b3d41', 'anodised', 14, 3); k.tube([a, b], .0112, '#3b3d41', 'anodised', 8)
    # the grip: ribs of rubber between two collars
    L = np.linalg.norm(b - a); prof = [(.0165, 0), (.0250, .001), (.0250, .004), (.0190, .007), (.0182, .012), (.0186, L * .5), (.0182, L - .010), (.0198, L - .004), (.0190, L), (.0112, L)]
    k.lathe(prof, a, w, 20, '#1d1d1f', 'grip', uv=(4, [0, .02, .06, .1, .15, .5, .85, .9, .95, 1]))
    k.lathe([(.0160, 0), (.0190, .002), (.0190, .016), (.0165, .020), (.0060, .020), (.0060, .016), (0, .016)], b + w * .001, w, 20, STEEL, 'metal')
    if k.fine:
        k.lathe([(.0192, .008), (.0176, .009), (.0176, .011), (.0192, .012)], b + w * .001, w, 20, GREY, 'metal')
    # switch housing: two clamped halves, buttons
    h = a - w * .024; F = np.stack([w * s, unit(np.cross(AHEAD, w * s)), unit(np.cross(w * s, np.cross(AHEAD, w * s)))], 1); at = lambda x, y, z: h + F @ V(s * x, y, z)
    k.box(at(0, .0125, 0), (.040, .025, .042), F, .007, BLACK, 'plastic', seg=3 if k.fine else 2); k.box(at(0, -.0130, .001), (.039, .024, .040), F, .007, '#212225', 'plastic', seg=3 if k.fine else 2)
    if k.level == 0:
        face = F @ V(0, 0, -1); top = F @ V(0, 1, 0)
        if s > 0:       # left: dip, indicator slider, horn
            k.box(at(-.006, .017, -.0215), (.015, .010, .006), F, .002, '#55585c', 'plastic'); k.box(at(-.002, .0015, -.0225), (.020, .009, .006), F, .002, '#33353a', 'plastic'); k.box(at(-.002, .0015, -.0265), (.007, .006, .006), F, .0018, '#8a8d90', 'plastic')
            k.lathe([(.0078, 0), (.0078, .004), (.0066, .0055), (0, .0058)], at(-.002, -.0135, -.019), face, 16, '#3c3e42', 'plastic')
        else:           # right: kill switch in colour, starter
            k.box(at(-.003, .013, -.0220), (.019, .013, .007), F, .002, '#2c2e31', 'plastic'); k.box(at(-.003, .0150, -.0265), (.012, .008, .005), F, .0018, mat='Accent')
            k.lathe([(.0078, 0), (.0078, .004), (.0066, .0055), (0, .0058)], at(-.002, -.0115, -.019), face, 16, '#55585c', 'plastic')
        for x in (-.012, .012): k.bolt(at(x, -.025, .002), -top, .0032, .003, '#8a8d90')
        k.tube([at(-.012, -.018, .016), at(-.030, -.040, .040), (s * .100, .835, .560), (s * .075, .800, .600)], .0042, '#161719', 'plastic', 6, 4)
    # lever: clamp, pivot, blade with a ball at its end (path as before: the gloves reach it)
    p = at(-.004, .004, .030); k.box(p - F @ V(0, 0, .006), (.026, .026, .020), F, .004, '#2c2e31', 'anodised')
    L = [g + [-s * .070, .004, .034], g + [-s * .046, .002, .062], g + [-s * .012, -.001, .0745], g + [s * .028, -.004, .0755], g + [s * .062, -.006, .068], g + [s * .078, -.007, .064]]
    k.tube(L, [.0085, .0072, .0062, .0058, .0056, .0060], '#33353a', 'anodised', 10, 4, flat=1.0, up=(0, 1, 0))
    k.box(L[0] + V(0, .002, -.006), (.022, .018, .022), None, .005, '#33353a', 'anodised'); k.lathe([(.0066, -.012), (.0066, .0125), (.0045, .0145), (0, .0145)], L[0] + V(-s * .002, .002, -.002), (0, 1, 0), 14, STEEL, 'metal')
    if k.level < 2: k.lathe([(0, -.008), (.0060, -.005), (.0080, 0), (.0060, .005), (0, .008)], L[-1], (1, 0, 0), 12, '#33353a', 'anodised')
    if k.fine:          # span adjuster
        k.lathe([(.0075, 0), (.0075, .006), (.006, .008), (0, .008)], g + [-s * .050, .003, .070], (0, 0, 1), 10, '#b9481c', 'anodised')
    # master cylinder, its pot on a bracket, the hose down to the fork
    m = at(-.012, .010, .040); q = unit(V(-s * .30, .05, 1.)); k.tube([m - q * .016, m + q * .030], .0100, '#2c2e31', 'anodised', 14); k.lathe([(.0075, 0), (.0075, .010), (0, .010)], m + q * .030, q, 6, STEEL, 'metal')
    pot = V(s * .158, .972, .535); k.tube([m + V(0, .008, .010), pot + V(0, -.004, 0)], .0048, '#2c2e31', 'anodised', 8)
    r = .0205 if s < 0 else .0165
    k.lathe([(0, -.004), (r * .7, -.004), (r, .000), (r * 1.02, .026), (r * .98, .028)], pot, (0, 1, 0), 24, '#a7a79c', 'plastic'); k.lathe([(r * 1.10, .026), (r * 1.14, .028), (r * 1.14, .037), (r * 1.04, .040), (0, .0405)], pot, (0, 1, 0), 24, BLACK, 'plastic')
    if k.fine:
        for a_ in np.arange(0, 2 * math.pi, math.pi / 8): k.box(pot + V(r * 1.14 * math.cos(a_), .0325, r * 1.14 * math.sin(a_)), (.003, .008, .003), turn((0, 1, 0), -a_), .001, BLACK, 'plastic')
        k.lathe([(r * 1.035, .009), (r * 1.035, .0105)], pot, (0, 1, 0), 24, '#55564f', 'plastic')
    k.tube([pot + V(0, -.003, 0), pot + V(s * .010, -.020, -.004), m + V(0, .010, -.002)], .0036, '#161719', 'plastic', 6, 3)
    top = m + q * .038; k.lathe([(.0085, -.004), (.0085, .004)], top, (0, 1, 0), 10, '#b9481c', 'anodised')
    low = leg(s * (.40 if s < 0 else .2), .74) + AHEAD * .03
    k.tube([top, top + V(-s * .012, .004, .030), top + V(-s * .045, -.040, .058), low + V(0, .05, .02), low], .0046, '#1f2022', 'metal' if s < 0 else 'plastic', 8, 5)
    if k.fine:
        for i in (0, 1): k.lathe([(.0060, 0), (.0060, .012), (.0052, .014)], top + unit(V(-s * .012, .004, .030)) * (.002 + .016 * i * 0), unit(V(-s * .012, .004, .030)), 8, STEEL, 'metal')

# ---------------------------------------------------------------- the rest of the bike
def side_panel(k, s, whole=True):
    rows = [[(.182, .716, .770), (.240, .724, .640), (.250, .735, .490), (.238, .746, .340), (.204, .750, .205)], [(.194, .628, .690), (.262, .642, .590), (.260, .650, .450), (.246, .664, .330), (.212, .678, .205)],
            [(.196, .530, .605), (.262, .544, .525), (.250, .556, .420), (.238, .570, .330), (.210, .588, .225)], [(.184, .425, .525), (.240, .438, .470), (.228, .446, .400), (.218, .458, .340), (.196, .476, .258)],
            [(.160, .300, .445), (.190, .306, .410), (.186, .314, .370), (.180, .322, .332), (.164, .334, .285)]]
    R = np.array(rows if whole else rows[:3]) * [s, 1, 1]
    k.skin(R, 'Paint', skip=[(1, 2), (2, 2)] if whole else [(1, 2)], mats={(i, 0): 'Accent' for i in range(1, 4 if whole else 2)}, crease_r={1: .3}, crease_c={1: .8}, out=(0, .55, .35))
    # louvres in the vent
    if k.level < 2:
        for i in range(3):
            y = .618 - i * .030; k.box((s * .236, y, .385), (.004, .030, .100), turn((0, 0, 1), s * .7) @ turn((1, 0, 0), -.12), .001, BLACK, 'plastic')
    if k.level == 0 and whole:
        for p, n in (((.2435, .728, .55), (1, .25, .2)), ((.229, .742, .30), (1, .3, -.2)), ((.184, .325, .355), (1, -.2, 0))): k.bolt(V(s * p[0], p[1], p[2]), (s * n[0], n[1], n[2]), .0065, .003, '#2a2b2d')

def belly(k):
    rows = [[(.150, .300, z), (.158 * w, .250, z), (.120 * w, .178 + d, z), (0, .160 + d, z)] for z, w, d in ((-.06, .86, .03), (.05, .98, .006), (.17, 1.03, 0), (.29, 1.0, .012), (.372, .86, .05))]
    rows[-1] = [(.122, .305, .372), (.112, .280, .390), (.070, .252, .405), (0, .246, .410)]
    k.skin(rows, 'Paint', sym=True, mats={(i, 0): 'Accent' for i in range(4)}, crease_c={1: .6, 2: .3}, out=(0, .4, .15))

def frame(k):
    """two cast spars from the steering head to the swingarm pivot, and the rear frame"""
    for s in (1, -1):
        P = [((.046, .815, .470), .030, .105), ((.118, .785, .385), .032, .110), ((.172, .705, .255), .032, .100), ((.180, .600, .110), .032, .094), ((.160, .480, -.010), .034, .098), ((.142, .375, -.065), .034, .090)]
        C = np.array([p[0] for p in P]) * [s, 1, 1]; rows = []
        for i, (c, w, h) in enumerate(P):
            d = unit(C[min(i + 1, 5)] - C[max(i - 1, 0)]); out = unit(np.cross(d, (0, 1, 0)) if abs(d[1]) < .95 else V(s, 0, 0)); out = out * (1 if out[0] * s > 0 else -1); nrm = unit(np.cross(out, d)); h2 = h / 2
            rows.append([C[i] + out * a * w / 2 + nrm * b * h2 for a, b in ((1, .55), (.55, 1), (-1, 1), (-1, -1), (.55, -1), (1, -.55), (.72, 0))])
        k.skin(rows, 'Trim', closed_c=True, thick=0, crease_c={0: .5, 1: .6, 2: 1, 3: 1, 4: .6, 5: .5}, crease_r={0: 1, 5: 1}, tile='cast', col='#a4a7ab', out=(s * .1, .6, .2))
        k.lathe([(.034, -.006), (.034, .010), (.030, .014), (.017, .014), (.017, .008), (0, .008)], (s * .160, .400, -.055), (s, 0, 0), 24, '#a4a7ab', 'cast'); k.lathe([(.015, .006), (.015, .018), (.008, .018), (.008, .010), (0, .010)], (s * .160, .400, -.055), (s, 0, 0), 6, STEEL, 'metal')
        for p in ((.1895, .655, .175), (.1965, .575, .085)): k.bolt(V(s * p[0], p[1], p[2]), (s, .1, 0), .010, .006)
        k.tube([(s * .140, .640, .03), (s * .112, .715, -.16), (s * .098, .770, -.40), (s * .070, .835, -.70)], .0135, '#222427', 'anodised', 8, 2); k.tube([(s * .150, .500, -.035), (s * .118, .625, -.20), (s * .098, .765, -.41)], .0120, '#222427', 'anodised', 8, 2)
    k.lathe([(.034, -.085), (.034, .095)], PIVOT + DOWN * .11, -DOWN, 20, '#a4a7ab', 'cast')
    k.box((0, .690, .10), (.24, .13, .34), turn((1, 0, 0), -.10), .02, '#141517', 'plastic')          # airbox and what hides under the tank
    k.box((0, .655, -.175), (.155, .10, .22), turn((1, 0, 0), .32), .02, '#141517', 'plastic')

def engine(k):
    t = -math.radians(28); R = turn((1, 0, 0), -t); up = R @ V(0, 1, 0); fw = R @ V(0, 0, 1); iron = '#5d6064'
    k.box((0, .330, .115), (.300, .170, .330), turn((1, 0, 0), -.06), .030, iron, 'cast'); k.box((0, .245, .120), (.215, .070, .250), None, .018, iron, 'cast'); k.box((0, .435, -.005), (.270, .110, .170), turn((1, 0, 0), .2), .03, iron, 'cast')
    o = V(0, .415, .185); k.box(o + up * .055, (.335, .120, .135), R, .010, iron, 'cast'); k.box(o + up * .150, (.350, .085, .165), R, .016, '#74777b', 'cast'); k.box(o + up * .215, (.325, .050, .150), R, .020, '#1f2023', 'dark')
    if k.level == 0:
        for i in range(5): k.box(o + up * (.018 + i * .017), (.343, .005, .143), R, .001, iron, 'cast')
        for s in (1, -1):
            for z in (-.055, .055): k.bolt(o + up * .150 + fw * z + V(s * .175, .0, 0), (s, 0, 0), .007, .005)
            for z in (-.04, .04): k.bolt(o + up * .220 + fw * z + V(s * .163, .0, 0), (s, 0, 0), .006, .005)
    # covers. left: generator, sprocket; right: clutch, timing
    def cover(c, s, r, h, n, dome=.3, col=iron, inner='#7b7e82'):
        k.lathe([(r, -.03), (r, h * .45), (r * .965, h * .62), (r * .80, h * .66), (r * .74, h), (r * dome, h * 1.06), (0, h * 1.06)], c, (s, 0, 0), 36, col, 'cast')
        if k.level < 2: k.lathe([(r * .60, h * 1.03), (r * .60, h * 1.14), (r * .55, h * 1.20), (0, h * 1.20)], c, (s, 0, 0), 28, inner, 'anodised')
        for i in range(n): a = 2 * math.pi * i / n + .2; k.bolt(V(*c) + V(s * h * .60, r * .885 * math.sin(a), r * .885 * math.cos(a)), (s, 0, 0), .0055, .005)
    cover((.150, .335, .205), 1, .078, .042, 8); cover((-.150, .350, .055), -1, .094, .050, 9, .2); cover((-.150, .325, .225), -1, .052, .030, 5); cover((.140, .395, -.020), 1, .062, .030, 5)
    if k.level == 0:
        k.lathe([(.013, 0), (.013, .012), (.010, .014), (0, .014)], (-.165, .415, .165), (-1, 0, 0), 10, '#b9481c', 'anodised'); k.lathe([(.012, 0), (.012, .003), (0, .003)], (-.1620, .290, .140), (-1, 0, 0), 16, '#77807a', 'gloss')
    k.lathe([(.036, 0), (.036, .060), (.032, .068), (0, .070)], (.02, .300, .275), (0, -.15, 1), 20, '#17181a', 'gloss')
    # radiator with its tanks, hoses
    Q = turn((1, 0, 0), .20); c = V(0, .500, .437); k.box(c, (.300, .250, .028), Q, .002, '#26282a', 'fins', seg=1)
    for s in (1, -1):
        k.box(c + V(s * .160, 0, 0), (.026, .262, .036), Q, .008, '#3a3c40', 'cast'); k.tube([c + V(s * .158, (.10 if s > 0 else -.10), -.01), c + V(s * .165, (.09 if s > 0 else -.08), -.055), V(s * .150, .515 if s > 0 else .400, .300)], .0155, '#17181a', 'plastic', 10, 3)
    k.box((0, .330, .418), (.20, .075, .022), turn((1, 0, 0), .35), .002, '#26282a', 'fins', seg=1)

def exhaust(k):
    t = math.radians(28); col = '#d8d6d0'
    for i, x in enumerate((.126, .042, -.042, -.126)):
        P = [(x, .548, .318), (x, .535, .372), (x * .97, .470, .402), (x * .88, .370, .398), (x * .66, .268, .345), (x * .46, .222, .240), (x * .33 - .012, .208, .130)]
        n = (20, 11, 5)[k.level]; c = smooth(P, 6); c = c[np.linspace(0, len(c) - 1, n).round().astype(int)]; r = .0185; sides = (9, 6, 4)[k.level]; u = np.linspace(0, 1, n); v, f, U = [], [], []; B = None
        for a in range(n):
            d = unit(c[min(a + 1, n - 1)] - c[max(a - 1, 0)]); X = unit(np.cross((1, 0, 0), d)); Y = np.cross(d, X)
            v += [c[a] + r * (X * math.cos(q) + Y * math.sin(q)) for q in 2 * math.pi * np.arange(sides) / sides]
        for a in range(n - 1):
            for q in range(sides): w = (q + 1) % sides; f.append((a * sides + q, a * sides + w, a * sides + sides + w, a * sides + sides + q)); U.append(((u[a], q / sides), (u[a], (q + 1) / sides), (u[a + 1], (q + 1) / sides), (u[a + 1], q / sides)))
        k.add(v, f, 'Trim', 'pipe', col, uv=U, sharp=60)
        k.lathe([(.027, -.008), (.027, .006), (.020, .009)], P[0], (0, -.25, 1), 14, '#55585c', 'cast')
    k.tube([(-.012, .208, .140), (-.016, .205, .08), (-.040, .205, .00), (-.095, .225, -.085), (-.150, .275, -.185), (-.183, .335, -.285), (-.190, .360, -.330)], [.042, .040, .030, .027, .027, .029, .036], '#a9a59d', 'metal', 16, 4)
    # silencer: three sided with round corners, a dark end, a plate that keeps the heat off the boot
    a, b = V(-.192, .366, -.325), V(-.212, .560, -.700); d = unit(b - a); X = unit(V(1, 0, 0) - d * d[0]); Y = np.cross(d, X) * -1; Y = Y if Y[1] > 0 else -Y
    tri = [(.046, .018), (.036, .050), (0, .064), (-.036, .050), (-.050, .016), (-.034, -.038), (0, -.050), (.034, -.038)]; L = np.linalg.norm(b - a)
    ring = lambda q, l: [a + d * l + (X * u + Y * v) * q for u, v in tri]
    k.skin([ring(.60, -.004), ring(.74, .012), ring(.95, .070), ring(1.02, .16), ring(1.02, L * .80)], 'Trim', closed_c=True, thick=0, crease_r={4: 1}, tile='metal', col='#8d8f90', out=a + d * .2)
    k.skin([ring(1.03, L * .795), ring(1.05, L * .81), ring(1.03, L * .93), ring(.92, L), ring(.66, L + .004), ring(.60, L - .012), ring(.10, L - .016)], 'Trim', closed_c=True, thick=0, crease_r={0: 1, 4: .7}, tile='dark', col='#202124', out=a + d * L * .9)
    k.lathe([(.0165, .0), (.0165, .018), (.0195, .018), (.0195, .0)], a + d * (L - .012) + Y * .012, d, 20, '#a9a59d', 'metal')
    if k.level < 2:
        sh = [[a + d * l + X * u * 1.16 + Y * v * 1.16 for u, v in ((-.030, .052), (-.050, .030), (-.050, .000), (-.038, -.024))] for l in (.09, .15, .22, .29)]; k.skin(sh, 'Trim', tile='dark', col='#17181a', thick=.002, sub=1, out=a + d * .2 + X * .1)
        if k.level == 0:
            for l in (.11, .27): k.bolt(a + d * l - X * .0575 + Y * .012, -X, .005, .004)
    k.tube([b - d * .12 + Y * .05, (-.150, .690, -.530), (-.104, .770, -.470)], .0085, '#222427', 'anodised', 8); 

def swingarm(k):
    for s in (1, -1):
        C = [(s * .112, .405, -.045), (s * .122, .408, -.16), (s * .134, .388, -.32), (s * .136, .345, -.47), (s * .132, .315, -.60)]; H = [.085, .092, .078, .058, .060]; rows = []
        for c, h in zip(C, H): rows.append([V(*c) + V(s * a * .017, b * h / 2, 0) for a, b in ((1, .6), (.4, 1), (-1, 1), (-1, -1), (.4, -1), (1, -.6))])
        k.skin(rows, 'Trim', closed_c=True, thick=0, crease_c={i: .6 for i in range(6)}, crease_r={0: 1, 4: 1}, tile='cast', col='#a4a7ab', out=(s * .1, .36, -.3))
        k.box((s * .133, .315, -.612), (.040, .066, .100), None, .006, '#55585c', 'metal'); k.lathe([(.019, 0), (.019, .010), (.010, .010), (.010, .004), (0, .004)], (s * .152, .315, -.585), (s, 0, 0), 6, STEEL, 'metal'); k.bolt(V(s * .133, .315, -.663), (0, 0, -1), .006, .016)
        if k.level < 2: k.tube([(s * .138, .290, -.640), (s * .150, .262, -.655)], .010, '#b9481c', 'anodised', 8)
    k.box((0, .412, -.150), (.235, .075, .085), None, .018, '#a4a7ab', 'cast')
    # the shock: coil round a damper, its pot
    a, b = V(0, .350, -.120), V(0, .640, -.060); d = unit(b - a); B = basis(d)
    k.tube([a, b], .014, STEEL, 'metal', 10); k.tube([a + d * .15, b], .023, '#26282b', 'anodised', 12)
    if k.level < 2:
        n = 6; m = (60, 24)[k.level]; k.tube([a + d * (.035 + .20 * i / m) + .035 * (B[:, 0] * math.cos(2 * math.pi * n * i / m) + B[:, 1] * math.sin(2 * math.pi * n * i / m)) for i in range(m + 1)], .0058, mat='Accent', sides=5 if k.level == 0 else 3, caps=False)
    # chain: a strip round both sprockets, on the left
    x = .105; r1, r2 = .037, .103; c1, c2 = V(x, .395, -.020), REAR + [x, 0, 0]; dz = c2 - c1; L = math.hypot(dz[1], dz[2]); base = math.atan2(dz[1], dz[2]); off = math.acos((r1 - r2) / L); pts = []
    arc = lambda c, r, a0, a1, n: [c + V(0, r * math.sin(a), r * math.cos(a)) for a in np.linspace(a0, a1, n)]
    top1, top2 = (c1 + V(0, r1 * math.sin(base + q * off), r1 * math.cos(base + q * off)) for q in (1, -1)); q = 1 if top1[1] > top2[1] else -1
    A0 = base + q * off; n1, n2 = (8, 5, 3)[k.level], (22, 10, 5)[k.level]
    pts = arc(c2, r2, A0, base - q * off, n2)                                # round the rear one
    pts += arc(c1, r1, base - q * off, A0 - q * 2 * math.pi, n1)             # and back round the front one
    P = np.array(pts); m = len(P); seg = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1); cum = np.concatenate([[0], np.cumsum(seg)]); pitch = .0318; v, f, U = [], [], []
    # cut the long straight runs so that the link picture can repeat
    Q, W = [], []
    for i in range(m):
        cells = max(1, int(round(seg[i] / pitch))) if k.level == 0 else 1
        for c in range(cells): Q.append((P[i] + (P[(i + 1) % m] - P[i]) * c / cells, P[i] + (P[(i + 1) % m] - P[i]) * (c + 1) / cells))
    mid = P.mean(0)
    for a, b in Q:
        d = unit(b - a); nrm = np.cross((1, 0, 0), d); i = len(v); h = .0085
        v += [a + nrm * h + V(.008, 0, 0), b + nrm * h + V(.008, 0, 0), b - nrm * h + V(.008, 0, 0), a - nrm * h + V(.008, 0, 0), a + nrm * h - V(.008, 0, 0), b + nrm * h - V(.008, 0, 0), b - nrm * h - V(.008, 0, 0), a - nrm * h - V(.008, 0, 0)]
        side = ((0, 1), (1, 1), (1, 0), (0, 0)); edge = ((0, .55), (1, .55), (1, .45), (0, .45))
        f += [(i, i + 1, i + 2, i + 3), (i + 5, i + 4, i + 7, i + 6), (i + 4, i + 5, i + 1, i), (i + 3, i + 2, i + 6, i + 7)]; U += [side, side, edge, edge]
    k.add(v, f, 'Trim', 'chain', '#8f8d86', uv=U, closed=False, out=mid, sharp=30)
    if k.level < 2:
        k.skin([[(x + .016, .470, -.17), (x - .012, .478, -.17)], [(x + .018, .462, -.34), (x - .012, .470, -.34)], [(x + .018, .442, -.50), (x - .012, .452, -.50)], [(x + .016, .428, -.58), (x - .010, .436, -.58)]], 'Trim', thick=.002, sub=1, tile='plastic', col=BLACK, out=(x, .2, -.3))
    # hugger over the rear tyre
    k.skin([[V(u * .105, 0, 0) + REAR + V(0, (.338 - .05 * u * u) * math.sin(a), (.338 - .05 * u * u) * math.cos(a)) for u in (1, .8, 0, -.8, -1)] for a in np.linspace(.18, 1.75, 6)], 'Trim', tile='plastic', col=BLACK, sub=1, thick=.0025, out=REAR)
    # rear caliper, above the disc on the right
    k.box((-.108, .408, -.545), (.040, .050, .075), turn((1, 0, 0), .35), .010, '#26282b', 'anodised'); k.tube([(-.118, .43, -.52), (-.145, .44, -.36), (-.145, .45, -.15), (-.16, .44, -.10)], .0042, '#17181a', 'plastic', 6, 3)

def tail(k):
    rows = [[(.082, .690, -.15), (.124, .706, -.15), (.140, .750, -.17), (.120, .768, -.19), (.096, .772, -.19)], [(.082, .722, -.34), (.122, .742, -.34), (.148, .800, -.36), (.130, .828, -.38), (.108, .834, -.38)], [(.072, .776, -.53), (.106, .798, -.53), (.138, .858, -.55), (.120, .904, -.57), (.086, .920, -.57)],
            [(.054, .842, -.70), (.080, .862, -.70), (.108, .910, -.73), (.094, .948, -.75), (.060, .960, -.75)], [(.034, .910, -.84), (.050, .922, -.845), (.070, .946, -.875), (.060, .974, -.885), (.034, .984, -.885)]]
    for s in (1, -1): k.skin(np.array(rows) * [s, 1, 1], 'Paint', mats={(0, 1): 'Accent', (1, 1): 'Accent'}, crease_c={2: .75}, out=(0, .80, -.5))
    k.skin([[(.034, .910, -.84), (0, .908, -.84)], [(.054, .842, -.70), (0, .838, -.70)], [(.072, .776, -.53), (0, .772, -.53)], [(.082, .722, -.34), (0, .718, -.34)], [(.082, .690, -.15), (0, .685, -.15)]], 'Trim', sym=True, sub=1 if k.level == 0 else 0, thick=0, tile='plastic', col=BLACK, out=(0, 1, -.5))
    k.skin([[(.062, .959, -.735), (0, .966, -.735)], [(.048, .973, -.82), (0, .979, -.82)], [(.034, .984, -.885), (0, .988, -.890)]], 'Paint', sym=True, sub=1 if k.level == 0 else 0, thick=0, out=(0, .7, -.8))
    # seat: rider, step, passenger
    k.skin([[(.070, .775, -.070), (.066, .812, -.066), (0, .822, -.062)], [(.108, .768, -.14), (.100, .797, -.14), (0, .805, -.14)], [(.148, .772, -.25), (.134, .803, -.25), (0, .800, -.25)], [(.148, .806, -.35), (.136, .834, -.35), (0, .822, -.35)], [(.126, .852, -.405), (.116, .874, -.40), (0, .868, -.40)], [(.105, .890, -.430), (.096, .912, -.425), (0, .914, -.423)]], 'Trim', sym=True, crease_c={1: .35}, thick=0, tile='seat', col='#1c1c1e', out=(0, .6, -.25))
    k.skin([[(.090, .880, -.425), (.086, .918, -.425), (0, .923, -.423)], [(.102, .896, -.48), (.092, .934, -.48), (0, .943, -.48)], [(.096, .922, -.60), (.084, .956, -.60), (0, .966, -.60)], [(.072, .946, -.70), (.062, .971, -.70), (0, .979, -.70)], [(.054, .952, -.745), (.046, .968, -.745), (0, .973, -.748)]], 'Trim', sym=True, crease_c={1: .5}, thick=0, tile='seat', col='#1c1c1e', out=(0, .7, -.6))
    # plate carrier, blank plate, its lamp, reflector, indicators
    k.skin([[(.045, .895, -.80), (0, .897, -.80)], [(.034, .800, -.855), (0, .802, -.855)], [(.050, .710, -.905), (0, .712, -.905)], [(.050, .600, -.935), (0, .602, -.935)]], 'Trim', sym=True, thick=.008, sub=1, tile='plastic', col=BLACK, out=(0, .7, -.5))
    R = turn((1, 0, 0), .22); k.box((0, .652, -.932), (.190, .120, .004), R, .0015, '#d9d9d2', 'gloss'); k.box((0, .734, -.915), (.060, .018, .030), R, .005, BLACK, 'plastic'); k.box((0, .580, -.943), (.060, .020, .006), R, .002, '#8e0d0b', 'gloss')
    for s in (1, -1):
        k.tube([(s * .030, .806, -.850), (s * .088, .814, -.854)], .0062, BLACK, 'plastic', 8); arrow(k, V(s * .112, .815, -.856), s, -1)
        k.tube([(s * .232, .700, .600), (s * .262, .703, .598)], .0062, BLACK, 'plastic', 8); arrow(k, V(s * .285, .704, .598), s, 1)
    k.on('brake_light', (0, .948, -.885))
    k.skin([[(0.058, 0.958, -0.872), (0.04, 0.965, -0.89), (0, 0.969, -0.898)], [(0.064, 0.948, -0.872), (0.044, 0.949, -0.896), (0, 0.949, -0.906)], [(0.048, 0.933, -0.864), (0.034, 0.932, -0.878), (0, 0.932, -0.886)]], 'LampTail', sym=True, sub=2 if k.level == 0 else 0, thick=0, crease_r={1: .6}, out=(0, 0.946, -0.77)); k.on('body')
    k.skin([[(0.066, 0.948, -0.874), (0.046, 0.9495, -0.8975), (0, 0.9495, -0.9075)], [(0.065, 0.945, -0.873), (0.045, 0.9455, -0.8962), (0, 0.9455, -0.9062)]], 'Trim', sym=True, sub=1 if k.level == 0 else 0, thick=0, tile='gloss', col='#0c0c0d', out=(0, 0.946, -0.77))

def arrow(k, c, s, face):
    """an indicator: a slim pod, lens to the front (+1) or the rear (-1)"""
    R = turn((0, 1, 0), -s * face * .15); k.box(c, (.056, .020, .022), R, .006, BLACK, 'plastic'); k.box(c + R @ V(0, 0, face * .010), (.048, .014, .008), R, .003, mat='LampTurn')

def rearsets(k):
    for s in (1, -1):
        k.plate([(-.15, .395), (-.135, .455), (-.175, .470), (-.235, .435), (-.255, .400), (-.215, .375)], lambda u, v, w: V(s * (.158 + w), v, u), .010, .002, 0, '#3b3d41', 'anodised', holes=[[(-.185, .440), (-.215, .425), (-.195, .410)]] if k.level == 0 else ())
        k.tube([(s * .165, .415, -.215), (s * .178, .415, -.215)], .010, STEEL, 'metal', 8); k.tube([(s * .176, .415, -.215), (s * .250, .417, -.217)], [.0100, .0115], '#8b8e91', 'grip', 10)
        k.skin([[(s * .161, .425, -.195), (s * .160, .465, -.175), (s * .152, .530, -.200)], [(s * .161, .405, -.262), (s * .160, .440, -.280), (s * .152, .520, -.275)]], 'Trim', thick=.003, sub=1, tile='dark', col='#17181a', out=(0, .46, -.25))
        k.tube([(s * .172, .405, -.19), (s * .186, .375, -.11), (s * .188, .372, -.065)], .0062, '#8b8e91', 'metal', 8, 3); k.tube([(s * .184, .372, -.065), (s * .222, .372, -.065)], .0085, '#202124', 'grip', 8)
        k.tube([(s * .108, .690, -.300), (s * .140, .600, -.380), (s * .150, .560, -.400)], .0085, '#222427', 'anodised', 8); k.tube([(s * .148, .560, -.400), (s * .198, .562, -.405)], .0095, '#202124', 'grip', 8)
    k.tube([(.120, .235, .02), (.160, .215, -.10), (.166, .225, -.22), (.172, .232, -.26)], .0095, '#1f2022', 'dark', 8, 2)            # side stand, folded

def lower_fork(k):
    for s in (1, -1):
        up = -DOWN; k.tube([leg(s, .735), leg(s, .655)], .0245, '#a08a5c', 'anodised', 18); k.lathe([(.0265, 0), (.0265, .018), (.024, .022)], leg(s, .648), up, 18, '#17181a', 'plastic'); k.tube([leg(s, .655), leg(s, .400)], .0210, '#d9dadb', 'metal', 16)
        foot = leg(s, .300); k.box(leg(s, .372), (.050, .120, .052), basis(AHEAD, up), .012, '#3b3d41', 'cast', taper=(.9, .8)); k.lathe([(.031, -.022), (.031, .020), (.027, .024), (.014, .024), (.014, .018), (0, .018)], foot, (s, 0, 0), 20, '#3b3d41', 'cast')
        # caliper on the rear of the leg
        c = FRONT + V(s * .070, .118, -.118); Q = turn((1, 0, 0), math.radians(-45)); k.box(c, (.052, .060, .112), Q, .014, '#b9481c' if k.level < 2 else '#8a3a1c', 'anodised', seg=3); k.box(c, (.020, .068, .070), Q, .003, '#1d1e20', 'dark')
        if k.level == 0:
            for d in (-.028, .028):
                for e in (.016, -.016): k.lathe([(.0115, 0), (.0115, .004), (.009, .005), (0, .005)], c + Q @ V(s * .026, e, d), (s, 0, 0), 8, '#55585c', 'metal')
        k.box((leg(s, .372) + c) / 2 + V(s * .008, 0, 0), (.018, .05, .07), Q, .004, '#3b3d41', 'cast')
        k.tube([c + Q @ V(-s * .01, .03, -.02), leg(s, .52) + V(-s * .035, 0, -.02), leg(s, .66) + V(-s * .03, 0, .02), V(0, .735, .60)], .0042, '#17181a', 'plastic', 6, 4)
    # mudguard
    n = (10, 7, 4)[k.level]; rows = []
    for a in np.linspace(.86, 2.72, 7):
        w = np.interp(a, [.86, 1.25, 2.0, 2.72], [.036, .066, .070, .050]); rows.append([FRONT + V(u * w, 0, 0) + V(0, math.sin(a), math.cos(a)) * (.318 - q) for u, q in ((1, .048), (1.0, .022), (.62, .004), (0, 0))])
    k.skin(rows, 'Paint', sym=True, crease_c={1: .5}, thick=.0025, out=FRONT)
    for s in (1, -1): k.skin([[FRONT + V(s * .070, .225, -.02), FRONT + V(s * .070, .205, -.105)], [FRONT + V(s * .084, .165, -.005), FRONT + V(s * .084, .150, -.085)], [FRONT + V(s * .090, .110, -.02), FRONT + V(s * .090, .100, -.065)]], 'Trim', thick=.003, sub=1, tile='plastic', col=BLACK, out=FRONT)

def wheel(k, c, r, w, rear):
    """tyre with a round crown, cast rim with five forked spokes, discs"""
    h = w / 2; rr = .2159; X = (1, 0, 0); hr = (.066 if rear else .046)
    ang = np.linspace(-1, 1, (13, 7, 5)[k.level]); crown = [(r - (1 - math.cos(a * 1.12)) * h * .78, h * math.sin(a * 1.12) / math.sin(1.12)) for a in ang]
    tyre(k, c, crown, ang)
    for s in (1, -1):
        e = crown[-1] if s > 0 else crown[0]; side = [e, (r * .5 + rr * .5 + .004, s * h * .985), (rr + .012, s * (hr + .010)), (rr + .002, s * (hr + .004))]
        strip(k, c, side, '#1e1e20', 'sidewall', 8)
    # rim: lips, well
    well = .030 if not rear else .036
    k.lathe([(rr + .004, hr + .006), (rr - .004, hr + .006), (rr - .012, hr - .002), (rr - .020, hr * .55), (rr - well, hr * .35), (rr - well, -hr * .35), (rr - .020, -hr * .55), (rr - .012, -hr + .002), (rr - .004, -hr - .006), (rr + .004, -hr - .006)], c, X, 48, '#36383c', 'rim', closed=True)
    for s in (1, -1): strip(k, c, [(rr - .0035, s * (hr + .0066)), (rr + .0045, s * (hr + .0066))], None, None, 1, mat='Accent')
    hub = .056 if rear else .044; k.lathe([(.020, -hub), (.034, -hub), (.040, -hub * .6), (.046, 0), (.040, hub * .6), (.034, hub), (.020, hub)], c, X, 24, '#36383c', 'rim', closed=True)
    for i in range(5):
        for q in (-1, 1):
            a = 2 * math.pi * i / 5 + (.3 if rear else 0); dir_ = lambda t: V(0, math.sin(a + t), math.cos(a + t)); tip = q * .235
            P = [c + dir_(q * .16) * .034, c + dir_(q * .12) * .090, c + dir_(q * .165) * .145, c + dir_(tip) * (rr - .022)]
            if k.level == 2: 
                if q > 0: k.tube([c + dir_(0) * .03, c + dir_(0) * (rr - .02)], .018, '#36383c', 'rim', 4, caps=False, flat=.8)
                continue
            rows = []
            for p, wd, th in zip(P, (.020, .0135, .0120, .0150), (hub * .62, .019, .016, hr * .42)):
                rad = unit(p - c); tan = np.cross(X, rad); rows.append([p + V(x * th, 0, 0) + tan * y * wd for x, y in ((1, .45), (.45, 1), (-.45, 1), (-1, .45), (-1, -.45), (-.45, -1), (.45, -1), (1, -.45))])
            k.skin(rows, 'Trim', closed_c=True, thick=0, sub=1 if k.level == 0 else 0, tile='rim', col='#36383c', out=(P[1] + P[2]) / 2)
    # discs
    def disc(x, ro, ri, t):
        prof = [(ri, x + t), (ro, x + t), (ro, x - t), (ri, x - t)]; k.lathe(prof, c, X, 48, '#c2c3c4', 'disc', uv=(12 if ro > .13 else 9, [0, 1, 1, 0, 0]) if k.level < 2 else None, closed=True)
    if rear:
        disc(-.105, .110, .070, .0025); k.lathe([(.072, .003), (.072, -.003), (.030, -.004), (.030, .004)], c + V(-.103, 0, 0), X, 20, '#26282b', 'dark', closed=True); k.tube([c + V(-.1, 0, 0), c + V(-.05, 0, 0)], .028, '#36383c', 'rim', 12)
        k.lathe([(.1015, .003), (.1015, -.003), (.040, -.003), (.040, .003)], c + V(.105, 0, 0), X, 42, '#8f8d86', 'metal', closed=True); k.tube([c + V(.1, 0, 0), c + V(.05, 0, 0)], .036, '#36383c', 'rim', 12)
    else:
        for s in (1, -1):
            disc(s * .0655, .155, .118, .0024); k.lathe([(.121, .002), (.121, -.002), (.108, -.0025), (.050, -.007), (.030, -.007), (.030, .004), (.050, .004), (.108, .0015)], c + V(s * .0655, 0, 0), (s, 0, 0), 30, '#2c2e31', 'anodised', closed=True)
            if k.level == 0:
                for i in range(10): a = 2 * math.pi * i / 10; k.lathe([(.0075, -.0036), (.0075, .0036), (.004, .0042), (0, .0042)], c + V(s * .0655, .1195 * math.sin(a), .1195 * math.cos(a)), (s, 0, 0), 6, '#b0b2b4', 'metal')
    k.tube([c - V(.075 if not rear else .10, 0, 0), c + V(.075 if not rear else .10, 0, 0)], .0125, STEEL, 'metal', 10)
    if k.level == 0: a = 2.2; k.tube([c + V(0, math.sin(a), math.cos(a)) * (rr - .030), c + V(.012, math.sin(a) * (rr - .060), math.cos(a) * (rr - .060))], .0035, '#17181a', 'plastic', 6)

def strip(k, c, prof, col, tile, rep, mat='Trim'):
    """an open ring, seen from outside"""
    seg = (56, 28, 14)[k.level]; m = len(prof); v, f, U = [], [], []
    for i in range(seg): a = 2 * math.pi * i / seg; v += [c + V(x, r * math.sin(a), r * math.cos(a)) for r, x in prof]
    for i in range(seg):
        j = (i + 1) % seg; per = seg / max(1, rep); u0 = (i % per) / per
        for q in range(m - 1): f.append((i * m + q, j * m + q, j * m + q + 1, i * m + q + 1)); U.append(((u0, q / (m - 1)), (u0 + 1 / per, q / (m - 1)), (u0 + 1 / per, (q + 1) / (m - 1)), (u0, (q + 1) / (m - 1))))
    k.add(v, f, mat, tile or 'plastic', col or '#ffffff', uv=U, closed=False, out=c, sharp=60)

def tyre(k, c, crown, ang):
    seg = (56, 28, 14)[k.level]; rep = (14, 14, 7)[k.level]; m = len(crown); v, f, U = [], [], []
    for i in range(seg): a = 2 * math.pi * i / seg; v += [c + V(x, r * math.sin(a), r * math.cos(a)) for r, x in crown]
    for i in range(seg):
        j = (i + 1) % seg; per = seg // rep; u0 = (i % per) / per; u1 = u0 + 1 / per
        for q in range(m - 1): a, b = (ang[q] + 1) / 2, (ang[q + 1] + 1) / 2; f.append((i * m + q, j * m + q, j * m + q + 1, i * m + q + 1)); U.append(((u0, a), (u1, a), (u1, b), (u0, b)))
    k.add(v, f, 'Trim', 'tread', '#232325', uv=U, closed=False, out=c, sharp=60)

SOCKETS = {'seat': [(0, .805, -.235)], 'seat_pillion': [(0, .966, -.60)], 'grip_l': [GRIP], 'grip_r': [GRIP * [-1, 1, 1]], 'peg_l': [(.215, .428, -.216)], 'peg_r': [(-.215, .428, -.216)],
           'steer_axis': [PIVOT, PIVOT + DOWN * .5], 'wheel_front': [FRONT, FRONT * [1, 0, 1]], 'wheel_rear': [REAR, REAR * [1, 0, 1]], 'exhaust': [(-.214, .575, -.715)], 'eye': [(0, 1.32, -.30)]}

FOLD = [{}, {'Accent': ('gloss', ACCENT), 'Mirror': ('metal', '#8d999f'), 'LampTurn': ('gloss', '#d9820f')}]
FOLD.append({**FOLD[1], 'LampHead': ('gloss', '#eef3f6'), 'Glass': ('gloss', '#3a4247')})

def sportbike(level):
    k = Kit(level); k.on('body', (0, 0, 0))
    cowl(k); lining(k); screen(k); dash(k); mirrors(k); tank(k); frame(k); engine(k); belly(k); exhaust(k); swingarm(k); tail(k); rearsets(k)
    for s in (1, -1): side_panel(k, s)
    k.on('handlebar', PIVOT); steering(k); lower_fork(k)
    k.on('wheel_front', FRONT, 'handlebar'); wheel(k, FRONT, .300, .120, False); k.on('wheel_rear', REAR); wheel(k, REAR, .315, .180, True)
    name = 'sportbike' + ('', '_mid', '_far')[level]
    return k.save(os.path.join(ROOT, 'styles/modern/realistic/vehicles', name + '.glb'), MATS, SOCKETS, (1024, 512, 256)[level], alone=('wheel_front', 'wheel_rear'), quality=(86, 82, 78)[level], fold=FOLD[level])

def digits():
    """0 to 9 and an empty cell, seven bars each, drawn by us"""
    w, h = 48, 80; im = Image.new('RGB', (w * 11, h), (3, 5, 6)); d = ImageDraw.Draw(im); t = 9; x0, x1, y0, y1 = 8, 40, 7, 73; ym = (y0 + y1) // 2; g = 2; c = (226, 242, 245)
    def flat(o, x, y): d.polygon([(o + x + g, y), (o + x + g + t / 2, y - t / 2), (o + x1 - g - t / 2, y - t / 2), (o + x1 - g, y), (o + x1 - g - t / 2, y + t / 2), (o + x + g + t / 2, y + t / 2)], fill=c)
    def up(o, x, a, b): d.polygon([(o + x, a + g), (o + x + t / 2, a + g + t / 2), (o + x + t / 2, b - g - t / 2), (o + x, b - g), (o + x - t / 2, b - g - t / 2), (o + x - t / 2, a + g + t / 2)], fill=c)
    for n, on in enumerate(('abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg')):
        o = n * w
        for q, f in dict(a=lambda: flat(o, x0, y0), g=lambda: flat(o, x0, ym), d=lambda: flat(o, x0, y1), f=lambda: up(o, x0, y0, ym), e=lambda: up(o, x0, ym, y1), b=lambda: up(o, x1, y0, ym), c=lambda: up(o, x1, ym, y1)).items():
            if q in on: f()
    return im

HIGH = {'paint': MATS['Paint'], 'plastic': dict(sheet=True), 'alu': dict(sheet=True), 'rubber': dict(sheet=True), 'accent': MATS['Accent'], 'glass': dict(MATS['Glass'], alpha=.26), 'mirror': MATS['Mirror'], 'screen': dict(col='#0a0f12', rough=.14, emissive=(.006, .010, .012), shade=0),
        'LampHead': MATS['LampHead'], 'GaugeLight': dict(col='#9fc3c9', rough=.5, emissive=(.25, .42, .45), shade=0), 'Needle': dict(col='#e8f6f8', rough=.5, emissive=(.75, .9, .95), shade=0), 'digits': dict(picture='digits', rough=.3, emissive=(1, 1, 1), shade=0)}

def moto_cockpit():
    k = Kit(0, 1); k.on('body', (0, 0, 0)); cowl(k); lining(k); screen(k); mirrors(k); tank(k); at, R = dash(k)
    for s in (1, -1): side_panel(k, s, False)
    k.box((0, .715, .22), (.22, .10, .40), None, .02, '#141517', 'plastic')
    quad = lambda x0, x1, y0, y1, z, mat, **kw: k.add([at(x0, y0, z), at(x1, y0, z), at(x1, y1, z), at(x0, y1, z)], [(0, 1, 2, 3)], mat, closed=False, out=at(0, 0, 1), **kw)     # x falls from the rider's left to his right
    L, W = .064, .128
    for i in range(13):         # rev scale: a long tick every second one, the last three in the warning colour
        x = L - W * i / 12; w = .0010 if i % 2 == 0 else .0006; quad(x + w, x - w, .0268, .0322 if i % 2 == 0 else .0300, -.0020, 'accent' if i > 9 else 'GaugeLight')
    quad(L, L - W * 9.5 / 12, .0110, .0120, -.0020, 'GaugeLight'); quad(L - W * 9.5 / 12, L - W, .0110, .0120, -.0020, 'accent')
    for i in range(6):          # fuel and heat, in steps
        y = -.0345 + i * .0062
        for x, n in ((-.050, 4), (.064, 3)): quad(x, x - .014, y, y + .0042, -.0020, 'GaugeLight' if i < n else 'plastic', col='#22282b', tile='gloss')
    for i in range(5):          # shift lamps in the frame, unlit
        k.lathe([(.0032, 0), (.0028, .0012), (0, .0016)], at((2 - i) * .012, .0415, -.0044), R @ V(0, 0, -1), 10, '#3a1410' if i > 2 else '#20311f', 'gloss')
    k.on('tach_bar', at(L, .0210, -.0026)); quad(L, L - W, .0135, .0258, -.0026, 'Needle'); k.scales = {'tach_bar': (.11, 1, 1)}
    for i, n in enumerate(('digit_100', 'digit_10', 'digit_1')):
        c = .0285 * (1 - i); k.on(n, at(c, -.0140, -.0024)); u = (10 if i < 2 else 0) / 11
        quad(c + .0132, c - .0132, -.0355, .0075, -.0024, 'digits', uv=[[(u + .002, .99), (u + 1 / 11 - .002, .99), (u + 1 / 11 - .002, .01), (u + .002, .01)]])
    k.on('handlebar', PIVOT); steering(k)
    for s in (1, -1): k.tube([leg(s, .735), leg(s, .500)], .0210, '#d9dadb', 'metal', 16)
    kind = lambda t: 'alu' if t in ('metal', 'cast', 'anodised', 'pipe', 'rim') else 'rubber' if t in ('grip', 'seat') else 'plastic'
    for p in k.parts: p['mat'] = kind(p['tile']) if p['mat'] == 'Trim' else p['mat'] if p['mat'] in HIGH else p['mat'].lower()
    return k.save(os.path.join(ROOT, 'styles/modern/realistic/vehicles/moto_cockpit.glb'), HIGH, {'steer_axis': SOCKETS['steer_axis'], 'eye': SOCKETS['eye']}, 1024, pictures={'digits': digits()},
                  extras={'tach_bar': {'move': 'scale x 0..1'}, **{n: {'cells': 11} for n in ('digit_100', 'digit_10', 'digit_1')}})

if __name__ == '__main__':
    want = sys.argv[1:] or ['sportbike', 'moto_cockpit']
    for w in want:
        if w == 'sportbike': [sportbike(i) for i in range(3)]
        elif w == 'moto_cockpit': moto_cockpit()
        elif w[-1] in '012': sportbike(int(w[-1]))
