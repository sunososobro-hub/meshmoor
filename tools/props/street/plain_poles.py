"""Plain old concrete poles for a village or a country road (#578); written into the shelf by ../../street/build.py.
  python3 tools/street/build.py plain_pole plain_pole_transformer
The wires hang where they do on utility_pole: x = +-0.5, +-1 at y 9.01. Only the shaft leans, and it leans about that height, so its foot is off the middle."""
import math
import numpy as np
from build import CONCRETE, DARK, lin
from poles import Kit, V, mix, BROWN, CREAM, GALV, SHADE

OLD, RUST = '#a19d92', '#7d6a58'

def shaft(m, r0, r1, seed, far):
    """tapered, in a few pours, darker and greener at the foot, with the stains of rain under the arm"""
    Y = (-.8, .35, 1.4, 3.6, 6.4, 8.3, 9.35); C = ('#74745f', '#8b8878', OLD, mix(OLD, CONCRETE, .5), OLD, '#8c887d', OLD)
    if far: Y, C = (-.8, 1.5, 8.5, 9.35), ('#807e70', OLD, '#8f8b80', OLD)
    r = lambda y: r0 + (r1 - r0) * max(y, 0) / 9.35; k = len(m.p)
    m.lathe(0, 0, [(r(y), y, c) for y, c in zip(Y, C)] + [(.05, 9.42, OLD)], 5 if far else 8, top=True, turn=seed)
    for i in range(k, len(m.p)):                                                                                             # from one colour into the next, and every side a little lighter or darker
        x, y, z = m.p[i]; a = math.atan2(x, z); f = 1 if far else 1 + .1 * math.sin(a * 2 + seed * 5) + .05 * math.sin(a * 5 + seed * 11)
        m.c[i] = [min(1, f * float(np.interp(y, Y, [lin(c)[j] for c in C]))) for j in range(3)]
    return r

def arm(m, far):
    m.bar((-1.15, 8.75, 0), (1.15, 8.75, 0), .09, mix(SHADE, RUST, .45), ends='' if far else 'ab')
    for e in (-1, 1): m.rib((e * .7, 8.71, 0), (0, 8.2, 0), .045, RUST)
    for x in (-1, -.5, .5, 1):
        if far: m.lathe(x, 0, [(.06, 8.79, BROWN), (.03, 9.01, BROWN)], 3)
        else: m.lathe(x, 0, [(.045, 8.79, BROWN), (.08, 8.87, BROWN), (.03, 9.01, BROWN)], 4, top=True)

def done(m, lean):                       # lean: x and z for every metre
    # everything goes along, which is nothing at the height of the wires
    d = [(y - 9.01) for _, y, _ in m.p]; m.p = [V(p[0] + lean[0] * t, p[1], p[2] + lean[1] * t) for p, t in zip(m.p, d)]; return m

def plain(far=False):
    m = Kit(); r = shaft(m, .155, .095, .2, far); arm(m, far)
    m.rib((0, 7.55, -.09), (0, 7.55, .3), .05, RUST)                                                                        # an old bracket of the telephone line
    if not far:
        m.lathe(0, .28, [(.03, 7.57, CREAM), (.05, 7.63, CREAM), (.025, 7.7, CREAM)], 5, top=True)
        for i in range(5): y = 3.4 + i * .75; e = 1 if i % 2 else -1; m.rib((e * (r(y) - .01), y, 0), (e * (r(y) + .14), y, 0), .025, DARK)   # steps
        w, z = .085, r(2.1) + .012; m.face([(-w, 1.95, z), (w, 1.95, z), (w, 2.25, z), (-w, 2.25, z)], '#cfcbbd', V(0, 0, 1)); m.face([(-w * .6, 2.08, z + .003), (w * .6, 2.08, z + .003), (w * .6, 2.11, z + .003), (-w * .6, 2.11, z + .003)], '#6d6a60', V(0, 0, 1))
        m.lathe(0, 0, [(r(5.9) + .012, 5.86, RUST), (r(5.9) + .012, 5.92, RUST)], 8)
    return done(m, (.006, .019))

def transformer(far=False):
    m = Kit(); r = shaft(m, .185, .115, .7, far); arm(m, far)
    x, z = .44, .1; T = [(.15, 5.95, '#8b918c'), (.185, 6.01, GALV), (.185, 6.8, SHADE), (.215, 6.82, '#aeb3ac'), (.09, 6.94, GALV)]
    m.lathe(x, z, T if not far else [(.185, 5.95, GALV), (.185, 6.8, SHADE), (.09, 6.94, GALV)], 8 if not far else 5, top=True)
    m.bar((-.25, 5.9, z), (.75, 5.9, z), .09, RUST, ends='' if far else 'ab'); m.rib((.6, 5.86, z), (0, 5.45, .05), .05, RUST)
    if not far:
        for a in (-.9, 0, .9):
            d = V(math.sin(a), 0, math.cos(a)); s = V(d[2], 0, -d[0]) * .014; c = V(x, 0, z); lo, hi = V(0, 6.1, 0), V(0, 6.7, 0); q = c + d * .225
            for f in (1, -1): p = c + d * .16 + s * f; m.face([p + lo, q + s * f + lo, q + s * f + hi, p + hi], '#818782', s * f)
            m.face([q - s + lo, q + s + lo, q + s + hi, q - s + hi], '#a9afa8', d)
        for dx in (-.08, .08): m.lathe(x + dx, z, [(.045, 6.9, CREAM), (.02, 7.08, CREAM)], 4, top=True)
        m.rib((x + .08, 7.06, z), (.95, 7.5, .04), .02, DARK); m.rib((.95, 7.5, .04), (1, 8.8, 0), .02, DARK); m.rib((x - .08, 7.06, z), (.1, 7.4, .1), .02, DARK)
        for i in range(4): y = 3.3 + i * .6; e = 1 if i % 2 else -1; m.rib((e * (r(y) - .01), y, 0), (e * (r(y) + .14), y, 0), .025, DARK)
        k = r(2.1) + .012; m.face([(-.08, 1.95, k), (.08, 1.95, k), (.08, 2.25, k), (-.08, 2.25, k)], '#c9c5b6', V(0, 0, 1))
    return done(m, (-.008, -.014))

def plain_pole(): return plain()
def plain_pole_transformer(): return transformer()
plain_pole.far, plain_pole_transformer.far = lambda: plain(True), lambda: transformer(True)
