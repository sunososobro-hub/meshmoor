"""What stands on a Taiwanese sidewalk: a street lamp, a transformer cabinet, a pair of post boxes, a traffic cone. Low-poly, vertex colours, no text and no brand.
  python3 tools/props/street/roadside.py        needs numpy; writes the files and their lines in index.json. Then python3 tools/catalog.py --update and photos (tools/shots.mjs)
Same frame as build.py: metres, ground at y = 0, one mesh, one primitive, one material `paint`. Fronts face +z; the lamp stands at the origin and its arm reaches to +z, over the road. No power: its glass is dark.
Colours stay flat inside a triangle: one game looks them up in a palette by vertex."""
import json, os, sys
import numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'street')]     # build.py stays in tools/street
import build
from build import CONCRETE
from furniture import Kit, V, sin, cos, pi

ZINC, ZINC2, GLASS, BLACK = '#99a09f', '#868d8d', '#c4c3b2', '#2a2b2c'
IRON, SHADE, PLATE = '#565c5d', '#70797a', '#c9a63a'

class Kit(Kit):
    def bevel(s, a, b, y0, y1, col):
        """square slope between two half widths, and its flat top"""
        q = lambda w, y: [V(x * w, y, z * w) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; A, B = q(a, y0), q(b, y1)
        for i in range(4): j = (i + 1) % 4; s.face([A[i], A[j], B[j], B[i]], col, 20, A[i] + A[j])
        s.face(B, col, 20, (0, 1, 0))

def street_lamp():                      # galvanised, 8 m: a tapered post bolted to its foot, an arm that bends out over the lane, a lamp with a shade and a lens of its own
    m = Kit(); n = 10; r = lambda y: .118 - .0088 * y
    m.block(-.26, -.5, -.26, .26, .0, .26, CONCRETE, 'yY'); m.bevel(.26, .225, 0, .04, CONCRETE)
    m.block(-.19, .04, -.19, .19, .066, .19, ZINC2, 'y')                                                            # flange, four nuts on their studs, four ribs
    for a in range(4):
        t = pi / 4 + a * pi / 2; x, z = .212 * cos(t), .212 * sin(t); m.lathe([(.027, .066), (.027, .094)], 5, IRON, (x, 0, z), crease=20, turn=a); m.lathe([(.014, .094), (0, .135)], 3, ZINC, (x, 0, z), crease=20)
        d = V(cos(a * pi / 2), 0, sin(a * pi / 2)); e = V(-d[2], 0, d[0]) * .007; y = lambda h: V(0, h, 0)
        q = [d * .1 + y(.066), d * .182 + y(.066), d * .182 + y(.085), d * .1 + y(.25)]
        for g in (1, -1): m.face([p + e * g for p in q], ZINC2, 20, e * g)
        m.face([q[2] - e, q[2] + e, q[3] + e, q[3] - e], ZINC2, 20, d + y(.5))
    m.lathe([(r(0), .066), (r(6.98), 6.98)], n, ZINC, crease=60, cap=False)
    f = r(.8) + .004; m.block(-.058, .58, .06, .058, 1.06, f, IRON, 'z'); m.block(-.046, .595, .06, .046, 1.045, f + .012, ZINC2, 'z'); m.lathe([(.012, 0), (.012, .009)], 4, IRON, (0, .97, f + .012), (0, 0, 1), crease=20)     # the door of the fuse box: dark gap round it, its key hole
    b = r(1.95) + .004; m.flat([(-.05, 1.86), (.05, 1.86), (.05, 2.02), (-.05, 2.02)], -b, PLATE, True)                       # number plate towards the sidewalk, blank
    m.lathe([(.058, 6.88, ZINC2), (.082, 6.9, ZINC2), (.082, 7.12, ZINC2), (.05, 7.16, ZINC2)], 7, ZINC2, crease=40, cap=False)      # sleeve where the arm is pushed on, and its clamp screw
    m.block(.07, 6.985, -.016, .102, 7.025, .016, IRON, 'x')
    P = [V(0, 7.1, 0), V(0, 7.4, .03), V(0, 7.64, .14), V(0, 7.83, .33), V(0, 7.96, .6), V(0, 8.035, .95), V(0, 8.065, 1.5)]; R = [.054, .052, .05, .047, .044, .041, .038]; ring = []; k = 6; e = len(P) - 1
    for i, p in enumerate(P):
        d = P[min(i + 1, e)] - P[max(i - 1, 0)]; d = d / np.linalg.norm(d); u = V(1, 0, 0); v = np.cross(d, u); ring.append([p + R[i] * (cos(2 * pi * j / k) * u + sin(2 * pi * j / k) * v) for j in range(k)])
    for i in range(e):
        for j in range(k): q = [ring[i][j], ring[i][(j + 1) % k], ring[i + 1][(j + 1) % k], ring[i + 1][j]]; m.face(q, ZINC, 70, sum(q) / 4 - (P[i] + P[i + 1]) / 2)
    # the lamp: a shade that swells from the collar and drops to a nose; below it a rim, and a lens set into the rim
    W = [(1.34, .054, 8.018, 8.118), (1.5, .068, 8.014, 8.14), (1.68, .15, 8.0, 8.19), (1.93, .17, 8.0, 8.195), (2.13, .122, 8.0, 8.145), (2.2, .055, 8.004, 8.07)]
    rim = lambda q: [V(x * q[1], y, q[0]) for x, y in ((-1, q[2]), (-.93, q[2] + (q[3] - q[2]) * .5), (-.42, q[3]), (.42, q[3]), (.93, q[2] + (q[3] - q[2]) * .5), (1, q[2]))]
    H = [rim(q) for q in W]; c = V(0, 8.05, 0)
    for i, (A, B) in enumerate(zip(H, H[1:])):
        for j in range(5): q = [A[j], A[j + 1], B[j + 1], B[j]]; mid = sum(q) / 4; m.face(q, SHADE if i else IRON, 50, (mid - c) * V(1, 1, 0) + V(0, .02 if j in (1, 2, 3) else 0, 0))
    m.face(H[0], IRON, 20, (0, 0, -1)); m.face(H[-1], SHADE, 20, (0, 0, 1))
    for A, B in zip(H, H[1:]): m.face([A[0], A[-1], B[-1], B[0]], IRON, 20, (0, -1, 0))
    L = lambda s, y: [V(s * .125 * sin(a) * (.92 if abs(cos(a)) > .5 else 1), y, 1.9 + s * .21 * cos(a)) for a in (2 * pi * i / 8 for i in range(8))]; A, B = L(1, 7.997), L(.74, 7.945)
    for i in range(8): j = (i + 1) % 8; q = [A[i], A[j], B[j], B[i]]; m.face(q, GLASS, 60, sum(q) / 4 - V(0, 8.05, 1.9))
    m.face(B, GLASS, 60, (0, -1, 0)); m.lathe([(.03, 8.185, IRON), (.026, 8.235, SHADE)], 5, IRON, (0, 0, 1.78), crease=20)                     # the switch that feels daylight
    return m

def transformer_box():                  # the grey-green cabinets of the power company: two pairs of doors, louvres, a pitched lid, a concrete foot
    m = Kit(); G, G2, LID, DARK = '#7f8f7c', '#75856f', '#8b9a87', '#4b574a'; w, h, d = .8, 1.38, .42
    m.block(-w - .07, -.3, -d - .07, w + .07, .14, d + .07, CONCRETE, 'y'); m.block(-w, .14, -d, w, h, d, G, 'yY')
    a, e = h, h + .07; A = [V(x * (w + .04), a, z * (d + .04)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; B = [V(x * (w - .02), e, z * (d - .06)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.face(B, LID, 20, (0, 1, 0)); m.face(A, DARK, 20, (0, -1, 0))
    for i in range(4): j = (i + 1) % 4; q = [A[i], A[j], B[j], B[i]]; m.face(q, LID, 20, sum(q) / 4 - V(0, a - .2, 0))
    for s in (1, -1):                                                                                              # the same doors in front and behind
        side = 'z' if s > 0 else 'Z'; Z = lambda f, g: (min(s * f, s * g), max(s * f, s * g))
        for k in range(4):
            x = -w + .03 + k * (2 * w - .06) / 4; x1 = x + (2 * w - .06) / 4 - .015; z = Z(d, d + .016)
            m.block(x, .2, z[0], x1, h - .05, z[1], G2 if k % 2 else LID, side)
            for i in range(4):
                for y in (.3, h - .4): z = Z(d + .016, d + .026); m.block(x + .06, y + i * .055, z[0], x1 - .06, y + .022 + i * .055, z[1], DARK, side)
        for x in (-w / 2 - .008, w / 2 - .008): z = Z(d + .016, d + .045); m.block(x - .035, .72, z[0], x - .01, .86, z[1], BLACK, side)
    q = [(.1, .64), (.3, .64), (.2, .81)]; m.flat(q, d + .02, '#d9b52a'); m.flat([(.1925, .675), (.2075, .675), (.216, .74), (.185, .74)], d + .023, BLACK)      # warning triangle
    return m

def mailbox_pair():                     # green for ordinary, red for fast mail, side by side on one foot. No emblem
    m = Kit(); m.block(-.62, -.2, -.24, .62, .1, .24, CONCRETE, 'y')
    for x, col, deep in ((-.3, '#2c6e4c', '#1f5138'), (.3, '#b5352b', '#86251e')):
        w, d = .25, .2; m.block(x - .17, .1, -.13, x + .17, .32, .13, deep, 'yY'); m.block(x - w, .32, -d, x + w, 1.22, d, col, 'Y')
        arc = [(w * cos(t), 1.22 + .16 * sin(t)) for t in (pi * i / 8 for i in range(9))]                          # round top
        for z in (d, -d): m.face([V(x + a, b, z) for a, b in arc], col, 20, (0, 0, z))
        for (a, b), (c, e) in zip(arc, arc[1:]): m.face([V(x + a, b, d), V(x + c, e, d), V(x + c, e, -d), V(x + a, b, -d)], col, 60, (a + c, b + e - 2.44, 0))
        m.block(x - .17, 1.1, d, x + .17, 1.18, d + .035, deep, 'z'); m.block(x - .14, 1.115, d + .035, x + .14, 1.14, d + .037, BLACK, 'z')      # slot under a lip
        m.block(x - .18, .42, d, x + .18, .8, d + .012, deep, 'z'); m.block(x - .17, .43, d + .012, x + .17, .79, d + .018, col, 'z'); m.block(x + .12, .6, d + .018, x + .145, .64, d + .03, ZINC, 'z')
        m.block(x - .12, .88, d, x + .12, 1.03, d + .006, '#dcdad0', 'z')                                          # plate with the hours, nothing legible
    return m

def traffic_cone():                     # keeps a parking space free
    m = Kit(); O, W = '#d9562b', '#e4e2da'; m.block(-.19, 0, -.19, .19, .03, .19, '#b5451f', 'y'); r = lambda y: .13 - .155 * y
    m.lathe([(r(.03) + .008, .03, O), (r(.26), .26, W), (r(.4), .4, O), (r(.5), .5, W), (r(.6), .6, O), (r(.7), .7)], 12, O, crease=60); return m

if __name__ == '__main__':
    F = os.path.join(build.OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); items = ix['categories']['street']['items']
    for f, zh in ((street_lamp, '路燈'), (transformer_box, '變電箱'), (mailbox_pair, '郵筒（一對）'), (traffic_cone, '交通錐')): items[f.__name__] = {'zh': zh, **f().save('street', f.__name__)}; print(items[f.__name__])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
