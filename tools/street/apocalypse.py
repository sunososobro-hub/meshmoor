"""Ruined-city street pieces, natural colours, no text, no logo: styles/modern/realistic/street|vehicles/wrecks|props/.
  python3 tools/street/apocalypse.py [name ...] [--tex]      needs numpy, scipy, pillow
Metres, +y up, front +z, lowest point y = 0; pieces that hang on a wall have their back at z = 0.
Writes the models, the shared picture (with --tex or when missing) and their lines in styles/modern/realistic/index.json."""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitbash import *

V = lambda *a: np.array(a, float)
TEX = os.path.join(REAL, 'tex/debris_c.jpg')

def section(z, w, y0, y1, e=3.0, n=16, x=0.):
    """one squarish-round ring across the z axis"""
    out = []
    for k in range(n):
        t = 2 * math.pi * k / n; c, s = math.cos(t), math.sin(t); r = (abs(c) ** e + abs(s) ** e) ** (-1 / e)
        out.append((x + w * r * c, (y0 + y1) / 2 + (y1 - y0) / 2 * r * s, z))
    return out
def loft(m, secs, col, tile='paint', e=3.0, gloss=False, x=0.): m.rings([section(z, w, a, b, e, x=x) for z, w, a, b in secs], col, tile, gloss=gloss)

def torus(m, c, R, r, col, tile='rubber', k=22, j=8, axis='x'):
    P = []
    for i in range(k + 1):
        a = 2 * math.pi * i / k; ring = []
        for q in range(j):
            b = 2 * math.pi * q / j; rr = R + r * math.cos(b); d = (r * .8 * math.sin(b), rr * math.cos(a), rr * math.sin(a))
            ring.append(V(*c) + (V(*d) if axis == 'x' else V(d[1], d[0], d[2])))
        P.append(ring)
    m.rings(P, col, tile, (False, False))

def wheel(m, z, burnt):
    if not burnt: torus(m, (0, .235, z), .178, .058, '#262626')
    torus(m, (0, .235, z), .128, .022, '#8a8c8c' if not burnt else '#6e5648', 'steel' if not burnt else 'rust')
    for a in range(6):
        t = a * math.pi / 3; m.tube([(0, .235, z), (0, .235 + .125 * math.cos(t), z + .125 * math.sin(t))], .014, '#77797a' if not burnt else '#5d4a3e', 'steel' if not burnt else 'rust', 5)
    m.tube([(-.07, .235, z), (.07, .235, z)], .04, '#55585a', 'steel', 10)

def scooter_upright(m, burnt):
    body, dark, tile = ('#d9d8d2', '#2b2c2e', 'paint') if not burnt else ('#8d6248', '#2a2320', 'rust')
    wheel(m, .63, burnt); wheel(m, -.6, burnt)
    # tail and side covers
    loft(m, [(-.93, .045, .6, .7), (-.82, .12, .5, .77), (-.6, .19, .42, .76), (-.3, .2, .27, .71), (-.06, .17, .24, .66), (.02, .1, .26, .5)], body, tile, 3.2)
    if not burnt:
        loft(m, [(-.78, .08, .755, .80), (-.62, .14, .745, .835), (-.3, .13, .70, .80), (-.08, .09, .655, .775), (.0, .04, .65, .72)], '#1d1e20', 'rubber', 2.4)
        for s in (-1, 1): loft(m, [(-.72, .006, .55, .59), (-.4, .008, .48, .57), (-.12, .006, .38, .44)], '#3a3c40', 'plastic', x=s * .2)
        m.box((0, .66, -.925), (.14, .07, .04), '#8e1d17', 'flat', gloss=True)
    else:
        for z in (-.7, -.45, -.2): m.tube([(-.13, .72, z), (.13, .72, z)], .012, '#4d3b30', 'rust', 5)
        for s in (-1, 1): m.tube([(s * .13, .72, -.8), (s * .12, .72, -.15), (s * .08, .42, .05)], .016, '#4d3b30', 'rust', 6)
    # floor, belly, leg shield, nose
    loft(m, [(-.08, .17, .2, .3), (.14, .2, .2, .285), (.4, .19, .21, .3)], body, tile, 5)
    m.box((0, .295, .16), (.3, .02, .42), dark, 'rubber')
    for s in (-1, 1):
        ring = lambda y, z, w: [(s * (w - .012), y, z - .02), (s * w, y, z + .02), (s * .02, y, z + .085), (s * .02, y, z + .03)]
        m.rings([ring(.22, .38, .17), ring(.5, .44, .22), ring(.76, .44, .21), ring(.93, .42, .12)], body, tile, smooth=False)
    loft(m, [(.4, .04, .24, .86), (.44, .045, .26, .9)], dark, 'plastic', 4)
    loft(m, [(.46, .04, .55, .86), (.53, .07, .6, .84), (.56, .03, .66, .8)], body, tile)
    # fender, forks, bar, lamp, mirrors
    P = [[(x, .235 + (.285 - .03 * (x / .09) ** 2) * math.cos(a), .63 + (.285 - .03 * (x / .09) ** 2) * math.sin(a)) for a in np.linspace(-.85, 1.15, 10)] for x in (-.09, -.045, 0, .045, .09)]
    m.rings([list(r) for r in zip(*P)], body, tile, (False, False), closed=False)
    for s in (-1, 1): m.tube([(s * .085, .235, .63), (s * .075, .55, .55), (s * .03, .88, .45)], .025, '#6f7274' if not burnt else '#59463a', 'steel' if not burnt else 'rust')
    m.tube([(0, .82, .45), (0, 1.0, .40)], .04, dark, 'plastic')
    if not burnt:
        loft(m, [(.30, .09, .95, 1.04), (.4, .15, .93, 1.08), (.5, .11, .93, 1.05), (.54, .06, .96, 1.02)], body, tile, 2.6)
        loft(m, [(.535, .065, .955, 1.025), (.56, .045, .97, 1.01)], '#e8e6d8', 'flat', 2.2, True)
    m.tube([(-.36, .99, .37), (-.14, 1.01, .39), (.14, 1.01, .39), (.36, .99, .37)], .018, '#55585a', 'steel')
    for s in (-1, 1):
        m.tube([(s * .26, .995, .378), (s * .37, .99, .368)], .027, '#1c1c1d', 'rubber')
        m.tube([(s * .17, 1.01, .39), (s * .25, 1.14, .36)], .008, '#44474a', 'steel', 5)
        if not burnt or s > 0: loft(m, [(.34, .06, 1.12, 1.19), (.365, .05, 1.125, 1.185)], dark, 'plastic', 2.2, x=s * .27)
    # engine, muffler, stand
    m.box((0, .27, -.34), (.17, .16, .32), '#4a4c4e', 'steel', bev=.04)
    m.tube([(-.08, .28, -.3), (-.09, .25, -.6)], .04, '#3c3e40', 'steel')
    m.tube([(.15, .2, -.2), (.19, .27, -.45), (.2, .33, -.62)], .022, '#6b5446', 'rust')
    m.tube([(.2, .32, -.55), (.21, .37, -.9)], [.065, .075], '#55575a' if not burnt else '#5e4434', 'steel' if not burnt else 'rust', 12)
    m.box((0, .8, -.92), (.02, .1, .02), '#222222', 'plastic'); 
    if not burnt: m.box((0, .5, -.95), (.19, .13, .012), '#dcdcd4', 'flat')

def scooter(burnt):
    m = Kit(3); scooter_upright(m, burnt); n = m.mark()
    m.move(0, rot('z', 79 if not burnt else -81)); m.ground(0)
    for i in range(14):                                       # broken plastic lying round it
        x, z = m.rng.uniform(-1.1, 1.1), m.rng.uniform(-1, 1); shard(m, (x, 0, z), m.rng.uniform(.03, .09), '#c9c8c2' if not burnt else '#332a26', 'paint' if not burnt else 'rust', .008)
    return m

def shard(m, c, r, col, tile, h=.006, gloss=False):
    k = int(m.rng.integers(3, 6)); a = np.sort(m.rng.uniform(0, 2 * math.pi, k)); a = np.arange(k) * 2 * math.pi / k + m.rng.uniform(-.5, .5, k) + m.rng.uniform(0, 6)
    rr = m.rng.uniform(.5, 1.3, k) * r; top = [V(c[0] + rr[i] * math.cos(a[i]), c[1] + h + m.rng.uniform(0, r * .15), c[2] + rr[i] * math.sin(a[i])) for i in range(k)]
    m.poly(top[::-1], col, tile, gloss)
    for i in range(k):
        j = (i + 1) % k; m.poly([top[i], top[j], (top[j][0], c[1], top[j][2]), (top[i][0], c[1], top[i][2])], col, tile, gloss)

def spot(m, R): a, d = m.rng.uniform(0, 2 * math.pi), R * m.rng.uniform(0, 1) ** .7; return V(d * math.cos(a), 0, d * math.sin(a))

def brick(m, c, sz, col, tile, tumble=True):
    R = rot('y', m.rng.uniform(0, 180))
    if tumble and m.rng.random() < .35: R = R @ rot('z', m.rng.uniform(-35, 35)) @ rot('x', m.rng.uniform(-30, 30))
    n = m.mark(); h = V(*sz) / 2
    pts = [V(sx, sy, sz_) * h * m.rng.uniform(.72, 1.05, 3) for sx in (-1, 1) for sy in (-1, 1) for sz_ in (-1, 1)]
    m.hull([R @ p for p in pts], col, tile); m.ground(n, c[1]); m.move(n, t=(c[0], 0, c[2]))

def litter_bricks():
    m = Kit(11)
    for i in range(46):
        k = m.rng.random(); big = 1.5 if i < 5 else 1
        if k < .4: brick(m, spot(m, 1.15), (.2 * big, .07, .1 * big), m.rng.choice(['#9c5a44', '#8a4f3d', '#a96a50']), 'brick')
        else: brick(m, spot(m, 1.15), tuple(m.rng.uniform(.05, .2, 3) * (big, .6, big)), m.rng.choice(['#9a968d', '#807c74', '#b0ada4']), 'concrete')
    for i in range(130): p = spot(m, 1.3); brick(m, p, tuple(m.rng.uniform(.015, .045, 3)), m.rng.choice(['#8d887f', '#7a6f62', '#9c5a44']), 'concrete')
    for i in range(5): p = spot(m, .8) + V(0, .02, 0); a = m.rng.uniform(0, 6); m.tube([p, p + V(.25 * math.cos(a), .03, .25 * math.sin(a)), p + V(.45 * math.cos(a + .4), .01, .45 * math.sin(a + .4))], .007, '#77503a', 'rust', 5)
    return m

def litter_glass():
    """a smashed window: lengths of aluminium frame still holding teeth of glass, a broken bottle, splinters around"""
    m = Kit(12); AL = '#9ba0a1'
    def pane(pts, y, col):                                       # one thin piece of glass with a bright broken edge
        c = sum(pts) / len(pts); top = [p + V(0, y, 0) for p in pts]; mid = c + V(0, y, 0)
        for i in range(len(pts)):
            j = (i + 1) % len(pts); a, b = top[i], top[j]; ia, ib = a + (mid - a) * .12, b + (mid - b) * .12
            t = [mid, ib, ia]; s = [ia, ib, b, a]
            if np.cross(t[1] - t[0], t[2] - t[0])[1] < 0: t = t[::-1]; s = s[::-1]
            m.tri(t, col, 'flat', None, True); m.poly(s, '#e4f0ee', 'flat', True)
    def frame(c, yaw, L, other):
        R = rot('y', yaw); at = lambda x, y, z: c + R @ V(x, y, z)
        for x, z, w, d, a in ((0, 0, L, .045, 0), (-L / 2 + .02, other / 2, .045, other, 0)):
            m.box(at(x, .011, z), (w, .022, d), AL, 'steel', R); m.box(at(x, .025, z), (w * .97 if w > d else .014, .006, .014 if w > d else d * .97), '#3a3d3e', 'rubber', R, bev=.001)
        x = -L / 2 + .06
        while x < L / 2 - .08:                                    # teeth of glass still in the groove
            w = m.rng.uniform(.06, .14); h = m.rng.uniform(.05, .24)
            pane([at(x, 0, .02), at(min(x + w, L / 2), 0, .02), at(x + w * m.rng.uniform(.15, .9), 0, .02 + h)], .018, m.rng.choice(['#a9c6c4', '#93b4b2']))
            x += w + m.rng.uniform(.005, .03)
        m.tube([at(L / 2, .011, 0), at(L / 2 + .06, .015, .02)], [.011, .006], AL, 'steel', 5)        # torn end
    frame(V(-.22, 0, -.36), 14, .72, .42); frame(V(.38, 0, .34), 196, .5, .24)
    for i in range(9):                                            # big pieces that fell flat
        p = spot(m, .72); n = int(m.rng.integers(3, 6)); a = np.sort(m.rng.uniform(0, 2 * math.pi, n)) if i % 2 else np.arange(n) * 2 * math.pi / n + m.rng.uniform(0, 6)
        r = m.rng.uniform(.05, .13); pane([p + V(math.cos(t), 0, math.sin(t)) * r * m.rng.uniform(.4, 1.3) for t in a], .006 + i * .0006, m.rng.choice(['#b9d2d2', '#9dbcbc', '#c9dcda']))
    for i in range(96):
        p = spot(m, 1.02); shard(m, p, m.rng.choice([.012, .02, .032, .05], p=[.4, .32, .2, .08]), m.rng.choice(['#b9d2d2', '#9dbcbc', '#d8e6e4', '#86a89c']), 'flat', .004, True)
    BR = '#6b4420'                                                # what is left of a bottle: its neck and curved brown pieces
    d = V(.8, 0, .6); p = V(-.3, .014, .3); m.tube([p, p + d * .02, p + d * .07, p + d * .078, p + d * .095], [.014, .013, .012, .014, .014], BR, 'flat', 10, False, True)
    for i in range(14):
        q = p - d * .05 + spot(m, .13) * V(1, 0, 1) - V(0, .014, 0); pane([q + V(math.cos(t), 0, math.sin(t)) * m.rng.uniform(.012, .045) for t in (0.3, 2.2, 4.4)], .005, BR)
    A = np.concatenate([f[0] for f in m.F]); lo, hi = A.min(0), A.max(0); to0, to1 = V(-0.919, 0, -1.023), V(0.95, 0.028, 1.038); k = (to1 - to0) / (hi - lo)       # same outline as before
    for i, (p, n, tl, c, g) in enumerate(m.F):
        nn = n / k; m.F[i] = ((p - lo) * k + to0, nn / np.linalg.norm(nn, axis=1)[:, None], tl, c, g)
    return m

def sheet(m, p, w, d, col, tile, lift, yaw):
    """a crumpled flat sheet"""
    R = rot('y', yaw); G = [[p + R @ V((i / 3 - .5) * w, .004 + abs(m.rng.normal(0, lift)) * (1 + .8 * (abs(i - 1.5) > 1 and abs(j - 1.5) > 1)), (j / 3 - .5) * d) for i in range(4)] for j in range(4)]
    for j in range(3):
        for i in range(3):
            q = [G[j][i], G[j + 1][i], G[j + 1][i + 1], G[j][i + 1]]; m.tri([q[0], q[1], q[2]], col, tile); m.tri([q[0], q[2], q[3]], col, tile)

def litter_paper():
    """newspapers folded and blown open, leaflets, balled paper, flattened cartons and crushed cups"""
    m = Kit(13)
    def laid(p, yaw, w, d, col, tile='paper', fold=.03, curl=.0, printing=0):
        ph = m.rng.uniform(0, 6, 2); R = rot('y', yaw); sx = 1 if m.rng.random() < .5 else -1
        def P(u, v, up=0.):                                    # u, v in -.5..(.5): creased down the middle, one corner lifted
            y = .004 + p[1] + fold * max(0., 1 - abs(u) * 3.2) + curl * max(0., sx * u + v - .45) / .55 + .004 * math.sin(u * 9 + ph[0]) * math.sin(v * 8 + ph[1])
            return p * V(1, 0, 1) + R @ V(u * w, 0, v * d) + V(0, max(.001, y) + up, 0)
        def patch(u0, v0, u1, v1, c, t, up):
            us = sorted({u0, u1, *[x for x in (-.31, 0, .31) if u0 < x < u1]}); vs = [v0, (v0 + v1) / 2, v1] if v1 - v0 > .5 else [v0, v1]
            for a, b in zip(us, us[1:]):
                for e, f in zip(vs, vs[1:]):
                    q = [P(a, e, up), P(a, f, up), P(b, f, up), P(b, e, up)]; m.tri([q[0], q[1], q[2]], c, t); m.tri([q[0], q[2], q[3]], c, t)
        patch(-.5, -.5, .5, .5, col, tile, 0)
        if printing == 1:                                       # a newspaper page: masthead band, a photo, columns of print
            patch(-.45, -.45, .45, -.33, '#3c3d3b', 'flat', .0025)
            side = m.rng.choice([-1, 1]); photo = m.rng.choice(['#6f7670', '#7a6a58', '#566274', '#8a5048'])
            patch(*((-.45, -.27, -.04, .06) if side < 0 else (.04, -.27, .45, .06)), photo, 'flat', .0025)
            for c in range(3):
                x = -.45 + c * .315; top = .11 if (c < 1.5) == (side < 0) else -.27
                for k in range(3):
                    y0 = top + k * (.45 - top) / 3; patch(x, y0, x + .27, y0 + (.45 - top) / 3 - .06, '#8f8e86', 'paper', .0025)
        elif printing == 2:                                     # a leaflet: colour block and two bars
            patch(-.4, -.42, .4, -.02, m.rng.choice(['#b0473c', '#d0a23a', '#3f7a6a', '#44618c']), 'flat', .0025)
            for y0 in (.12, .26): patch(-.36, y0, m.rng.uniform(.1, .38), y0 + .06, '#55564f', 'flat', .0025)
    for i in range(8): laid(spot(m, 1.2) + V(0, m.rng.uniform(0, .008), 0), m.rng.uniform(0, 360), .52, .38, m.rng.choice(['#d8d5c8', '#cbc7b6', '#c2b999']), fold=m.rng.uniform(.01, .035), curl=m.rng.uniform(0, .04), printing=1)
    for i in range(9): laid(spot(m, 1.3) + V(0, m.rng.uniform(0, .01), 0), m.rng.uniform(0, 360), .148, .21, m.rng.choice(['#e6e3d8', '#e8d9a0', '#d9e0da']), fold=0, curl=.03, printing=2)
    for i in range(8): laid(spot(m, 1.35), m.rng.uniform(0, 360), .21, .297, m.rng.choice(['#dddbd0', '#cfccbd']), fold=m.rng.uniform(0, .02), curl=.035)
    for i in range(5):                                          # flattened cartons with their flaps
        p = spot(m, 1.05) + V(0, .006, 0); a = m.rng.uniform(0, 360); R = rot('y', a); w, d = m.rng.uniform(.26, .42), m.rng.uniform(.2, .3); c = m.rng.choice(['#a5865c', '#96764e'])
        m.box(p, (w, .012, d), c, 'cardboard', R, bev=.003)
        for s in (-1, 1): m.box(p + R @ V(0, .004, s * (d / 2 + .045)), (w * .96, .006, .085), '#b09266', 'cardboard', R @ rot('x', -s * 9), bev=.001)
        m.box(p + V(0, .0075, 0), (w * .98, .002, .045), '#c3ad7e', 'flat', R, bev=.0005)                              # packing tape
    for i in range(5):                                          # crushed paper cups
        p = spot(m, 1.15); a = m.rng.uniform(0, 6); d = V(math.cos(a), 0, math.sin(a)) * .05; p = p + V(0, .03, 0)
        m.tube([p - d, p, p + d], [.021, .022, .033], '#e5e2d8', 'paper', 8, cap=False)
        m.tube([p + d * .55, p + d * .7], [.0315, .032], m.rng.choice(['#a2463a', '#3c6a58']), 'paper', 8, cap=False)
        m.tube([p - d, p - d * .96], [.021, .021], '#c9c6ba', 'paper', 8)
    for i in range(9): blob(m, spot(m, 1.2), .033 * m.rng.uniform(.8, 1.5), .026, m.rng.choice(['#d4d1c5', '#e2e0d6']), 'paper', .45, 8, 4)
    A = np.concatenate([f[0] for f in m.F]); lo, hi = A.min(0), A.max(0); to0, to1 = V(-1.205, 0, -1.455), V(1.257, 0.0706, 1.239); k = (to1 - to0) / (hi - lo)       # same outline as before
    for i, (p, n, tl, c, g) in enumerate(m.F):
        nn = n / k; m.F[i] = ((p - lo) * k + to0, nn / np.linalg.norm(nn, axis=1)[:, None], tl, c, g)
    return m

def blob(m, c, r, h, col, tile, rough=.2, k=9, j=6, gloss=False, flat=.35, smooth=False):
    """a lumpy sack sitting on the ground: flat below, slumped"""
    P = []; ph = m.rng.uniform(0, 6, 4)
    for i in range(j + 1):
        t = -math.pi / 2 + math.pi * i / j; y = max(math.sin(t), -flat); y = (y + flat) / (1 + flat) * h * 2; w = math.cos(t) * r * (1.08 - .2 * i / j)
        P.append([V(c[0] + w * math.cos(a) * (1 + rough * math.sin(3 * a + ph[0] + i * 2.1) * math.sin(a * 2 + ph[1] + i)) + 1e-3 * math.cos(a), c[1] + y * (1 + rough * .4 * math.sin(a * 2 + ph[2] + i)), c[2] + w * math.sin(a) * (1 + rough * math.sin(4 * a + ph[3] + i * 1.3)) + 1e-3 * math.sin(a)) for a in np.arange(k) * 2 * math.pi / k])
    m.rings(P, col, tile, gloss=gloss, smooth=smooth)

def trash_bag(m, c, r):
    col = m.rng.choice(['#26282a', '#1d1e20', '#303235']); blob(m, c, r, r * .78, col, 'plastic', .2, 16, 10, True, smooth=True)
    top = V(*c) + V(m.rng.uniform(-.04, .04), r * 1.3, m.rng.uniform(-.04, .04))
    m.tube([top - V(0, .1 * r, 0), top + V(0, r * .1, 0)], [r * .2, r * .07], col, 'plastic', 8, gloss=True)
    for s in (-1, 1): m.tube([top + V(0, r * .07, 0), top + V(s * r * .14, r * .24, m.rng.uniform(-.05, .05)), top + V(s * r * .28, r * .2, 0)], [r * .06, r * .045, .008], col, 'plastic', 6, gloss=True)

def trash_bags():
    """tied rubbish bags, creased and slumped: pleats gathering into a knotted neck with two ears, tins and bottles spilt in front"""
    m = Kit(14); K = 17
    def bag(x, y, z, r, h, col, lean=(0., 0.), gloss=True):
        ph = m.rng.uniform(0, 6, 3); pl = int(m.rng.integers(5, 7)); P = []
        # (height, radius, pleat depth, random creasing)
        prof = ((0, .72, 0, .03), (.04, 1.0, .02, .07), (.2, 1.13, .03, .10), (.42, 1.04, .05, .12), (.62, .86, .09, .11), (.79, .6, .17, .08), (.9, .3, .30, .05), (.98, .12, .3, 0), (1.04, .10, .1, 0), (1.11, .19, .5, .06))
        for i, (t, w, d, j) in enumerate(prof):
            ring = []
            for k in range(K):
                a = k * 2 * math.pi / K + .12 * i * (t > .7)
                f = 1 + d * (2 * abs(math.sin(pl * a / 2 + ph[0])) - 1) + j * m.rng.normal(0, 1) + .08 * math.sin(2 * a + ph[1]) * (t < .7)
                lift = (0 if i == 0 else m.rng.normal(0, j * .22) * h) + .06 * h * math.sin(3 * a + ph[2]) * (.2 < t < .9)
                e = np.clip(t, 0, 1) ** 2
                ring.append(V(x + lean[0] * e + r * w * f * math.cos(a), y + max(0, t * h + lift), z + lean[1] * e + r * w * f * math.sin(a)))
            P.append(ring)
        m.rings(P, col, 'plastic', (True, False), gloss=gloss)
        top = V(x + lean[0], y + h * 1.04, z + lean[1])
        m.tube([top - V(0, .02, 0), top + V(0, .025, 0)], r * .13, col, 'plastic', 7, gloss=True)     # the knot
        a = m.rng.uniform(0, 6)
        for s in (-1, 1):                                                                             # the two tied-off corners
            u = V(math.cos(a), 0, math.sin(a)) * s; v = V(-u[2], 0, u[0]); base = top + V(0, .03, 0)
            mid = base + u * r * .2 + V(0, r * m.rng.uniform(.14, .24), 0); tip = base + u * r * m.rng.uniform(.34, .48) + V(0, r * m.rng.uniform(.04, .26), 0)
            m.tri([base - v * r * .09, base + v * r * .09, mid + v * r * .11], col, 'plastic', gloss=True); m.tri([base - v * r * .09, mid + v * r * .11, mid - v * r * .1], col, 'plastic', gloss=True)
            m.tri([mid - v * r * .1, mid + v * r * .11, tip], col, 'plastic', gloss=True)
    BK = ('#232527', '#1b1c1e', '#2e3133')
    bag(-.46, 0, -.02, .34, .62, BK[0], (.05, .03))
    bag(.18, 0, -.16, .39, .72, BK[1], (-.06, -.02))
    bag(.66, 0, .2, .27, .42, '#39577a', (.09, .03))                       # a blue bag
    bag(-.04, 0, .34, .25, .34, BK[2], (-.05, .1))
    bag(-.16, .42, -.1, .27, .4, BK[2], (.12, .07))
    bag(.44, .4, .1, .21, .3, '#c9cbc4', (.11, .04), False)                # a white shop bag of rubbish
    bag(-.79, 0, .32, .2, .27, BK[1], (-.1, .06))
    # what fell out of the torn one: tins, bottles, peel, paper
    for x, z, a, col in ((.36, .52, .3, '#8f2f2a'), (.5, .46, 2.1, '#a9adaf'), (-.45, .5, 1.2, '#a9adaf'), (.23, .6, 4.0, '#2f6b4f')):
        d = V(math.cos(a), 0, math.sin(a)) * .055; p = V(x, .034, z); m.tube([p - d, p + d], .033, col, 'steel', 8)
    for x, z, a in ((.56, .58, 2.7), (-.3, .57, .4)):
        d = V(math.cos(a), 0, math.sin(a)); p = V(x, .036, z); m.tube([p - d * .1, p + d * .03, p + d * .07, p + d * .12], [.035, .035, .014, .014], '#7f9a94', 'plastic', 8, gloss=True)
    for i in range(14): p = spot(m, .25) * V(1.4, 1, .6) + V(.3, 0, .5); shard(m, p, m.rng.uniform(.015, .04), m.rng.choice(['#8a6a33', '#6f7440', '#b8a98a', '#5b4636']), 'flat', .006)
    for i in range(9): sheet(m, spot(m, 1.0) * V(1.1, 1, .7) + V(0, 0, .15), .18, .24, m.rng.choice(['#c9c6b8', '#c9c6b8', '#a5865c']), 'paper', .02, m.rng.uniform(0, 360))
    # same outline as before
    A = np.concatenate([f[0] for f in m.F]); lo, hi = A.min(0), A.max(0); to0, to1 = V(-1.033, 0, -.56), V(.96, .935, .667); k = (to1 - to0) / (hi - lo)
    for i, (p, n, tl, c, g) in enumerate(m.F):
        nn = n / k; m.F[i] = ((p - lo) * k + to0, nn / np.linalg.norm(nn, axis=1)[:, None], tl, c, g)
    return m

def dumpster():
    m = Kit(15); G, G2, D = '#3f5f50', '#345044', '#222628'
    W, Zf, Zb = .95, .55, -.55
    def side(y, w, zf, zb): return [V(-w, y, zf), V(w, y, zf), V(w, y, zb), V(-w, y, zb)]
    low, high = side(.22, W - .07, Zf - .09, Zb + .03), side(1.2, W, Zf, Zb)
    for i in range(4): j = (i + 1) % 4; m.poly([low[i], low[j], high[j], high[i]], G, 'paint')
    m.poly(low[::-1], G2, 'paint')
    for i in range(4):                                        # rim
        j = (i + 1) % 4; m.tube([high[i], high[j]], .032, G2, 'paint', 6)
    for x in (-.62, -.2, .22, .64): m.box((x, .69, Zf - .033), (.07, .9, .05), G2, 'paint', rot('x', 5.3))
    for s in (-1, 1):
        for y in (.5, .98): m.box((s * (W - .02 - (1.2 - y) * .07), y, 0), (.05, .09, 1.0), G2, 'paint')
        m.tube([(s * (W + .06), .98, -.22), (s * (W + .06), .98, .22)], .03, D, 'steel')
    # two lids, one shut and one half open
    for s, a in ((-1, 6), (1, -34)):
        n = m.mark(); m.box((s * .485, .03, .57), (.93, .045, 1.16), '#26292b', 'plastic', bev=.02)
        for z in (.2, .5, .8, 1.02): m.box((s * .485, .062, z), (.82, .022, .07), '#2c3032', 'plastic')
        m.move(n, rot('x', a), (0, 1.22, -.56))
    for i in range(6): trash_bag(m, (m.rng.uniform(.15, .7), .93, m.rng.uniform(-.25, .2)), .22)
    for x in (-.74, .74):
        for z in (-.4, .36):
            m.tube([(x - .035, .09, z), (x + .035, .09, z)], .09, '#1e1f20', 'rubber', 12); m.box((x, .19, z), (.12, .07, .14), '#55585a', 'steel')
    return m

def sign_fallen():
    """a direction sign knocked flat: creased board with one corner curled up, showing its ribbed aluminium back; kinked post still on its torn-out footing"""
    m = Kit(16); G = '#1f6b4a'; W = '#dfe2da'; AL = '#a3a8a9'; ST = '#9a9fa2'; RU = '#7a4d35'
    X, Z = 1.2, .6
    nx, nz = .6, -.8                                      # the corner past this crease line is folded back over the face
    def P(x, z, d=0.):
        y = .022 * math.sin(x * 2.1 + .6) * math.sin(z * 2.7) - .045 * math.exp(-((x + .35) ** 2 + (z - .1) ** 2) / .07)
        t = nx * x + nz * z - .74; a = 0.; u = t
        if t > 0:
            r = .045; a = min(t / r, 2.93); u = r * math.sin(a) + (t - r * a) * math.cos(a); y += r * (1 - math.cos(a)) + (t - r * a) * math.sin(a)
        k = u - t - d * math.sin(a)
        return V(x + nx * k, y + d * math.cos(a), z + nz * k)
    cuts = [-9.] + [.045 * 2.93 * i / 6 for i in range(7)] + [9.]     # the sheet is cut along the fold's own lines, so the bend is clean
    def clip(poly, lo, hi):
        for sign, lim in ((1, lo), (-1, hi)):
            out = []
            for i, a in enumerate(poly):
                b = poly[(i + 1) % len(poly)]; da = sign * (nx * a[0] + nz * a[1] - .74 - lim); db = sign * (nx * b[0] + nz * b[1] - .74 - lim)
                if da >= 0: out.append(a)
                if da * db < 0: out.append(a + (b - a) * (da / (da - db)))
            poly = out
        return poly
    def patch(c, d, col, tile='paint', gloss=False, down=False):
        """four (x, z) corners laid on the bent board, cut fine enough to follow it"""
        c = [np.array(q, float) for q in c]
        nu = max(1, math.ceil(max(np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[2] - c[3])) / .34)); nv = max(1, math.ceil(max(np.linalg.norm(c[3] - c[0]), np.linalg.norm(c[2] - c[1])) / .34))
        g = lambda u, v: (c[0] * (1 - u) + c[1] * u) * (1 - v) + (c[3] * (1 - u) + c[2] * u) * v
        for i in range(nu):
            for j in range(nv):
                q = [g(i / nu, j / nv), g((i + 1) / nu, j / nv), g((i + 1) / nu, (j + 1) / nv), g(i / nu, (j + 1) / nv)]
                for lo, hi in zip(cuts, cuts[1:]):
                    piece = clip(q, lo, hi)
                    for k in range(1, len(piece) - 1):
                        t = (piece[0], piece[k], piece[k + 1])
                        up = (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) - (t[1][0] - t[0][0]) * (t[2][1] - t[0][1])
                        if abs(up) < 1e-7: continue
                        if (up < 0) != down: t = t[::-1]
                        m.tri([P(*v, d) for v in t], col, tile, None, gloss)
    n = m.mark()
    xs = [-X, -.9, -.6, -.3, 0, .3, .6, .9, X]; zs = [-Z, -.3, 0, .3, Z]
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            x0, x1, z0, z1 = xs[i], xs[i + 1], zs[j], zs[j + 1]; col = G if (i, j) != (2, 2) else '#2d5f48'
            patch(((x0, z0), (x1, z0), (x1, z1), (x0, z1)), .012, col); patch(((x0, z0), (x1, z0), (x1, z1), (x0, z1)), -.012, AL, 'steel', down=True)
    for a, b, k in ((xs, -Z, 'x'), (xs, Z, 'x'), (zs, -X, 'z'), (zs, X, 'z')):
        e = lambda u: (u, b) if k == 'x' else (b, u)
        for u, w in zip(a, a[1:]):
            p0, p1 = np.array(e(u), float), np.array(e(w), float); s0, s1 = (nx * q[0] + nz * q[1] - .74 for q in (p0, p1))
            ts = [0, 1] + [(c - s0) / (s1 - s0) for c in cuts[1:-1] if abs(s1 - s0) > 1e-9 and 0 < (c - s0) / (s1 - s0) < 1]
            for t0, t1 in zip(sorted(ts), sorted(ts)[1:]):
                p, q = p0 + (p1 - p0) * t0, p0 + (p1 - p0) * t1
                m.poly([P(*p, .012), P(*q, .012), P(*q, -.012), P(*p, -.012)], AL, 'steel')
    def stripe(x0, z0, x1, z1, col=W, d=.016): patch(((x0, z0), (x1, z0), (x1, z1), (x0, z1)), d, col)
    for z in (-.55, .515): stripe(-1.15, z, 1.15, z + .035)
    for x in (-1.15, 1.115): stripe(x, -.515, x + .035, .515)
    stripe(-.98, -.055, -.66, .055); patch(((-.68, -.17), (-.43, 0), (-.43, 0), (-.68, .17)), .016, W)                        # arrow
    for x, z, w in ((-.2, -.31, .58), (.48, -.31, .4), (-.2, .09, .72), (.62, .09, .24)): stripe(x, z, x + w, z + .15, '#c3cdc3')
    for x, z, w in ((-.2, -.11, .46), (-.2, .29, .5)): stripe(x, z, x + w, z + .05, '#9fb8a6')                               # smaller lines under them
    patch(((-.95, -.4), (-.68, -.4), (-.71, -.22), (-.92, -.22)), .016, W); patch(((-.92, -.375), (-.71, -.375), (-.74, -.245), (-.89, -.245)), .019, '#2b4f8a')   # road shield
    for k in range(9):                                                                                                        # scrapes down to metal
        x, z, a, l = m.rng.uniform(-.9, .8), m.rng.uniform(-.4, .4), m.rng.normal(.35, .12), m.rng.uniform(.1, .3); e = (x + l * math.cos(a), z + l * math.sin(a))
        patch(((x, z), e, (e[0], e[1] + .009), (x, z + .009)), .0195, '#8d9391' if k % 3 else RU, 'steel')
    for x in (-1.08, 1.08):
        for z in (-.47, .47): m.tube([P(x, z, .01), P(x, z, .026)], .018, ST, 'steel', 6)
    for z in (-.33, .33):                                                                                                     # back ribs, following the fold
        m.tube([P(x, z, -.038) for x in np.linspace(-1.12, 1.12, 17)], .024, '#777d80', 'steel', 4)
    R = rot('y', -12) @ rot('z', 1.5) @ rot('x', -3.5); m.move(n, R, (-.72, .1, .09))
    # the post: round steel, kinked where it was hit, under the board and out to the footing it tore up
    path = [V(-.95, .075, .52), V(-.1, .07, .47), V(.75, .07, .42), V(1.25, .068, .33), V(1.5, .066, .17), V(2.05, .085, .2), V(2.82, .14, .33)]
    m.tube(path, [.062] * len(path), ST, 'steel', 12)
    for i in (3, 4): m.tube([path[i] - (path[i + 1] - path[i - 1]) * .09, path[i] + (path[i + 1] - path[i - 1]) * .09], .066, RU, 'rust', 12, cap=False)   # rust where the paint cracked
    for x, z in ((-.55, .495), (.2, .455)):
        m.tube([(x - .035, .07, z), (x + .035, .07, z)], .08, '#6f7578', 'steel', 12)
        m.box((x, .09, z - .09), (.07, .03, .14), '#6f7578', 'steel')
    d = path[-1] - path[-2]; d /= np.linalg.norm(d); e = path[-1]
    m.tube([e - d * .02, e + d * .025], .125, '#70757a', 'steel', 10)                                                          # base plate
    k = len(m.F); m.tube([e + d * .025, e + d * .16, e + d * .29], [.155, .17, .135], '#a5a197', 'concrete', 9)                 # plug of concrete
    for i in range(4):
        a = i * math.pi / 2 + .5; s = V(0, math.cos(a), math.sin(a)); p = e + s * .09
        m.tube([p - d * .02, p - d * .085], .013, RU, 'rust', 5)
        q = e + d * .29 + s * .08; m.tube([q, q + d * .07 + s * .02, q + d * .1 + s * .06], .009, RU, 'rust', 4)
    for i in range(9): blob(m, e + V(m.rng.uniform(.02, .2), 0, m.rng.uniform(-.3, .34)) * V(1, 0, 1), m.rng.uniform(.035, .075), m.rng.uniform(.012, .028), '#5e5142', 'concrete', .35, 6, 3)
    for i in range(12): p = spot(m, .38) + V(2.7, 0, .42); brick(m, p, tuple(m.rng.uniform(.03, .1, 3)), m.rng.choice(['#8a867e', '#77726a', '#3b3d3e']), 'concrete')
    for i in range(7): shard(m, V(m.rng.uniform(.3, 1.6), 0, m.rng.uniform(-.55, .2)), m.rng.uniform(.012, .03), m.rng.choice([W, G, AL]), 'paint', .004, False)
    low = min(f[0][:, 1].min() for f in m.F); m.move(0, t=(0, -.01 - low, 0))
    return m

def pole_fallen():
    """a concrete power pole lying along +x from its broken stump at x = 0, wires trailing"""
    m = Kit(17); C = '#aaa69c'
    m.tube([(0, -.02, 0), (0, .45, 0)], [.19, .185], C, 'concrete', 14)
    for i in range(7): a = i * .9; p = V(.13 * math.cos(a), .42, .13 * math.sin(a)); m.tube([p, p + V(.04 * math.cos(a) + .1, m.rng.uniform(.1, .28), .04 * math.sin(a))], .009, '#70503c', 'rust', 5)
    A, B = V(.55, .2, .05), V(8.4, .5, .15); at = lambda f: A + (B - A) * f; r = lambda f: .185 - .075 * f
    m.tube([at(f) for f in np.linspace(0, 1, 9)], [r(f) for f in np.linspace(0, 1, 9)], C, 'concrete', 14)
    for i in range(6): m.tube([at(.03 + i * .027), at(.03 + (i + 1) * .027)], r(.03 + i * .027) + .008, '#2a2b2c' if i % 2 else '#c99a1e', 'paint', 14, cap=False)
    for f in (.93, .83):
        c = at(f) + V(0, 0, 0); ends = [c + V(0, -.36 * (1 if f > .9 else .9), -1.0), c + V(0, .42, 1.0)]
        m.tube(ends, .045, '#7c8285', 'steel', 6)
        for t in (.08, .3, .7, .92): p = ends[0] + (ends[1] - ends[0]) * t; m.tube([p, p + V(.02, .15, 0)], [.045, .03], '#70402e', 'flat', 8, gloss=True)
    m.tube([at(.68) + V(0, -.1, 0), at(.68) + V(0, .55, .05)], .23, '#8f9694', 'paint', 14)
    for k, (z0, z1, x1) in enumerate(((-.9, -1.7, 2.5), (-.45, -.9, 3.6), (.5, 1.3, 1.8), (.9, 2.0, 4.2))):
        f = .93 if k % 2 == 0 else .83; s = at(f) + V(0, .1 + .25 * (z0 > 0) - .25 * (z0 < 0), z0)
        path = [s, s + V(-.3, -.1, (z1 - z0) * .15), V(s[0] - 1.0, .03, (z0 + z1) / 2), V(x1 + 1.3, .02, z1 + math.sin(k * 2) * .5), V(x1 + .6, .015, z1 * .8), V(x1, .015, z1 + .3), V(x1 - .6, .015, z1)]
        dense = []
        for i in range(len(path) - 1):
            p0, p1, p2, p3 = path[max(i - 1, 0)], path[i], path[i + 1], path[min(i + 2, len(path) - 1)]
            for t in np.linspace(0, 1, 7)[:-1]:
                q = .5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3); q[1] = max(q[1], .015); dense.append(q)
        m.tube(dense + [path[-1]], .014, '#242526', 'rubber', 5)
    for i in range(16): brick(m, spot(m, .7) + V(.3, 0, 0), tuple(m.rng.uniform(.04, .15, 3)), '#98948a', 'concrete')
    return m

def rail(m, a, b, h=1.0, col='#7a7f82', tile='steel', every=.9, r=.03):
    a, b = V(*a), V(*b); L = np.linalg.norm(b - a); n = max(1, round(L / every))
    for i in range(n + 1): p = a + (b - a) * i / n; m.tube([p, p + V(0, h, 0)], r, col, tile, 6)
    for y in (h, h * .55): m.tube([a + V(0, y, 0), b + V(0, y, 0)], r * 1.1, col, tile, 6)

def footbridge():
    """a covered road footbridge: deck along x (clear span 16 m, 4.6 m under it), one stair down at each end towards +z"""
    m = Kit(18); C, P, R = '#a9a59b', '#7f9390', '#647a78'
    H, L, w = 5.1, 9.2, 1.15
    m.box((0, H - .12, 0), (2 * L, .2, 2 * w), C, 'concrete')
    m.box((0, H - .012, 0), (2 * L - .1, .03, 2 * w - .2), '#77756e', 'asphalt', bev=.002)
    for z in (-w, w): m.box((0, H - .33, z * .97), (2 * L, .5, .16), P, 'paint', bev=.03)
    for x in np.arange(-L + .6, L, 1.55): m.box((x, H - .33, w), (.07, .46, .05), R, 'paint')
    for z in (-w + .06, w - .06):
        a, b = (-L + 1.9 if z > 0 else -L, H, z), (L - 1.9 if z > 0 else L, H, z); rail(m, a, b, 1.1, R, 'paint', 1.0, .035)
        m.box(((a[0] + b[0]) / 2, H + .4, z), (b[0] - a[0], .7, .03), P, 'ribbed')
    for x in np.arange(-L + .1, L, 3.0):
        for z in (-w + .06, w - .06): m.tube([(x, H + 1.0, z), (x, H + 2.35, z)], .045, R, 'paint', 8)
    n = 0
    for x0, x1 in ((-L, -3.2), (-3.2, 2.9), (2.9, L)):          # roof sheets, the middle one torn and sagging
        k = m.mark(); m.box(((x0 + x1) / 2, H + 2.42, 0), (x1 - x0 - .06, .07, 2 * w + .3), '#8d9a98' if n != 1 else '#83705f', 'ribbed' if n != 1 else 'rust')
        if n == 1: m.move(k, t=(0, -H - 2.42, 0)); m.move(k, rot('z', -5) @ rot('x', 7), (0, H + 2.2, 0))
        n += 1
    for x in (-L + 1.9 + 1.2, L - 1.9 - 1.2):
        m.tube([(x, 0, 0), (x, H - .5, 0)], .3, C, 'concrete', 16); m.box((x, H - .42, 0), (.9, .36, 2 * w + .1), C, 'concrete', bev=.05)
        m.tube([(x, 0, 0), (x, .5, 0)], .32, '#c99a1e', 'paint', 16)
    steps, run = 26, 8.4
    for s in (-1, 1):
        x = s * (L - .9)
        for i in range(steps):
            y = H * (steps - i) / (steps + 1); z = w + run * (i + .5) / steps; m.box((x, y - .06, z), (1.7, .12, run / steps + .04), C, 'concrete')
        for e in (-.9, .9):
            a, b = V(x + e, H - .25, w), V(x + e, .2, w + run - .2)
            d = b - a; ang = math.degrees(math.atan2(-d[1], d[2])); m.box((a + b) / 2, (.1, .42, np.linalg.norm(d)), P, 'paint', rot('x', ang))
            top, bot = V(x + e, H, w), V(x + e, H / (steps + 1), w + run)
            for i in range(9): p = top + (bot - top) * i / 8; m.tube([p, p + V(0, 1.05, 0)], .03, R, 'paint', 6)
            for h in (1.05, .6): m.tube([top + V(0, h, 0), bot + V(0, h, 0)], .034, R, 'paint', 6)
        rail(m, (x - .9, H, -w + .06), (x + .9, H, -w + .06), 1.1, R, 'paint', .9, .035)
        m.tube([(x, 0, w + run * .55), (x, H * .42, w + run * .55)], .14, C, 'concrete', 12)
    return m

def fire_escape():
    """iron fire escape on a wall (back at z = 0): three landings 3 m apart with stairs between, a drop ladder below"""
    m = Kit(19); I, J = '#2f3132', '#4a3a30'
    W, D, H = 3.0, 1.05, 3.0
    for k in range(3):
        y = 3.0 + k * H
        for x in np.arange(-W / 2 + .04, W / 2, .13): 
            if k == 2 or not (-1.2 < x < 1.2): m.box((x, y, D / 2), (.04, .03, D), I, 'rust', bev=.003)
        for x in np.arange(-W / 2 + .04, W / 2, .13):
            if k < 2 and -1.2 < x < 1.2: m.box((x, y, .24), (.04, .03, .46), I, 'rust', bev=.003)
        for z in (.03, D, .48 if k < 2 else .5): m.box((0, y - .02, z), (W, .07, .05), I, 'rust')
        for x in (-W / 2, W / 2):
            m.box((x, y - .02, D / 2), (.05, .07, D), I, 'rust'); m.tube([(x, y - .75, .03), (x, y - .05, D - .08)], .024, I, 'rust', 6); m.box((x, y - .4, .02), (.09, .9, .04), J, 'rust')
        rail(m, (-W / 2, y, D), (W / 2, y, D), 1.0, I, 'rust', .25 if False else .3, .014)
        for x in (-W / 2, W / 2): rail(m, (x, y, .04), (x, y, D), 1.0, I, 'rust', .34, .014)
        if k < 2:                                             # stair to the next landing
            s = 1 if k % 2 == 0 else -1; a, b = V(-1.15 * s, y, .75), V(1.0 * s, y + H, .75)
            for e in (-.26, .26):
                m.tube([a + V(0, 0, e), b + V(0, 0, e)], .032, I, 'rust', 6); m.tube([a + V(0, .9, e), b + V(0, .9, e)], .018, I, 'rust', 6)
                for f in (.0, .33, .66, 1): p = a + (b - a) * f + V(0, 0, e); m.tube([p, p + V(0, .9, 0)], .014, I, 'rust', 5)
            for i in range(1, 14): p = a + (b - a) * i / 14; m.box(p, (.2, .025, .54), I, 'rust', bev=.003)
    for x in (.7, 1.12): m.tube([(x, .9, D + .05), (x, 3.9, D + .05)], .022, I, 'rust', 6)
    for y in np.arange(1.05, 3.0, .28): m.tube([(.7, y, D + .05), (1.12, y, D + .05)], .013, I, 'rust', 5)
    return m

def pouch(m, c, size, col, tile='canvas', R=None):
    R = np.eye(3) if R is None else R; m.box(c, size, col, tile, R, bev=min(size) * .3)
    m.box(V(*c) + R @ V(0, size[1] * .3, size[2] * .5), (size[0] * 1.03, size[1] * .28, .02), col, tile, R, bev=.008)

def military_backpack():
    """about 0.52 m tall; the straps and back panel face -z, the pockets +z"""
    m = Kit(20); A, B, S = '#77735a', '#69654e', '#55533f'
    loft_y = [(0, .13, .08), (.02, .155, .1), (.12, .17, .115), (.32, .165, .11), (.44, .15, .09), (.5, .10, .06), (.52, .05, .03)]
    def ring(y, w, d, n=18):
        return [V(w * math.copysign(abs(math.cos(t)) ** .55, math.cos(t)), y + .006 * math.sin(5 * t + y * 30), d * math.copysign(abs(math.sin(t)) ** .55, math.sin(t))) for t in np.arange(n) * 2 * math.pi / n]
    m.rings([ring(*r) for r in loft_y], A, 'canvas')
    pouch(m, (0, .12, .135), (.25, .17, .075), A); pouch(m, (0, .32, .128), (.22, .16, .05), B)
    for s in (-1, 1): pouch(m, (s * .2, .15, .0), (.075, .22, .14), B)
    m.box((0, .465, .055), (.25, .05, .11), B, 'canvas', rot('x', 28), bev=.02)
    for i in range(3):                                        # webbing rows
        for z, y0, w in ((.175, .075 + i * .045, .24),): m.box((0, y0, z), (w, .018, .008), S, 'canvas', bev=.002)
    for y in (.29, .345): m.box((0, y, .157), (.2, .017, .008), S, 'canvas', bev=.002)
    for s in (-1, 1):
        m.tube([(s * .085, .50, .05), (s * .09, .4, .14), (s * .09, .22, .185), (s * .09, .06, .175)], .009, S, 'canvas', 6)
        for y, z in ((.24, .19), (.4, .148)): m.box((s * .09, y, z), (.04, .03, .02), '#2a2b26', 'plastic')
        P = [(s * .06, .485, -.075), (s * .085, .44, -.15), (s * .1, .3, -.17), (s * .115, .16, -.15), (s * .14, .05, -.1)]
        m.rings([[V(*p) + V(dx, 0, dz) for dx, dz in ((-.028, -.012), (.028, -.012), (.028, .012), (-.028, .012))] for p in P], S, 'canvas', smooth=False)
        for y in (.13, .36): m.box((s * .166, y, .06), (.02, .026, .13), S, 'canvas')
    m.tube([(-.05, .5, -.05), (-.035, .56, -.05), (.035, .56, -.05), (.05, .5, -.05)], .011, S, 'canvas', 8)
    m.box((0, .25, -.112), (.22, .34, .03), S, 'canvas', bev=.014)
    return m

def arm_bandage():
    """a gauze wrap with a blood patch towards +z, for an upper arm along y: inner radius 0.058 m, 0.11 m tall, centred on the axis"""
    m = Kit(21); n = 48
    at = lambda t, y, r: V(r * math.sin(t), y, r * math.cos(t))
    def band(y0, y1, col, amp, ph, r):                          # one slanting turn of gauze: a lifted lower edge, tucked at the top
        rows = []
        for k, (f, dr) in enumerate(((0, -.0016), (.04, .0012), (.5, .0006), (1, -.0004))):
            rows.append([at(t, float(np.clip(y0 + (y1 - y0) * f + amp * math.sin(t + ph) + .0009 * math.sin(7 * t + ph * 3) * (k < 2), .001, .115)), r + dr + .0004 * math.sin(5 * t + ph + k)) for t in np.arange(n) * 2 * math.pi / n])
        for row, (a, b) in enumerate(zip(rows, rows[1:])):
            for j in range(n):
                q = [a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]]; nn = [V(p[0], 0, p[2]) / math.hypot(p[0], p[2]) for p in q]
                for ix in ((0, 1, 2), (0, 2, 3)): m.tri([q[k] for k in ix], '#a29b8a' if row == 0 and amp else col, 'flat', [nn[k] for k in ix])
    band(0, .112, '#c9c2b1', 0, 0, .0605)                       # the layer underneath, so no gap shows the arm
    for i, (y, col) in enumerate(zip((.002, .022, .042, .062, .082), ('#d9d3c4', '#d2ccbc', '#ded8ca', '#cfc8b7', '#dbd5c6'))):
        band(y + .002, y + .032, col, .0045 if i % 2 else -.0038, .7 * i, .0627 + .0001 * i)
    def stain(u0, y0, r, col, lift, k=28, sq=1.):                # a soaked-through blot with a ragged edge, lying on the wrap (u = metres round the arm)
        ph = m.rng.uniform(0, 6, 3); a = np.arange(k) * 2 * math.pi / k
        rr = r * (1 + .22 * np.sin(2 * a + ph[0]) + .16 * np.sin(3 * a + ph[1]) + .1 * np.sin(7 * a + ph[2]) + m.rng.uniform(-.09, .09, k))
        def P(i, f): u = u0 + f * rr[i] * math.cos(a[i]); return at(u / lift, y0 + f * rr[i] * math.sin(a[i]) * sq, lift)
        c = at(u0 / lift, y0, lift); steps = (.34, .67, 1.) if r > .012 else (1.,)
        for i in range(k):
            j = (i + 1) % k; prev = None
            for f in steps:
                q = [c, P(i, f), P(j, f)] if prev is None else [P(i, prev), P(i, f), P(j, f), P(j, prev)]
                for ix in (((0, 1, 2),) if prev is None else ((0, 1, 2), (0, 2, 3))):
                    p = [q[t] for t in ix]; out = V(p[0][0], 0, p[0][2])
                    if np.cross(p[1] - p[0], p[2] - p[0]) @ out < 0: p = p[::-1]
                    m.tri(p, col, 'canvas', [V(v[0], 0, v[2]) / math.hypot(v[0], v[2]) for v in p])
                prev = f
    stain(.002, .056, .03, '#b08069', .0652, sq=.85)             # the pale rim where it has dried
    stain(.0, .058, .022, '#86291d', .0655, sq=.85); stain(.015, .046, .012, '#86291d', .0656); stain(-.017, .066, .01, '#86291d', .0657)
    stain(-.002, .058, .012, '#63110d', .0659); stain(.009, .051, .006, '#63110d', .066, 14)
    stain(.003, .033, .0055, '#86291d', .0655, 10, 2.4)          # a run downwards
    for u, y, r in ((.033, .07, .0035), (-.03, .04, .0028), (.026, .032, .002), (-.022, .083, .0022)): stain(u, y, r, '#86291d', .0655, 8)
    m.box((-.0525, .056, -.043), (.02, .016, .007), '#c4bda9', 'burlap', rot('y', 50))                        # the knot and its two ends
    m.tube([(-.052, .054, -.045), (-.062, .02, -.05), (-.058, -.024, -.05)], [.0042, .0036, .0022], '#cfc8b6', 'burlap', 5)
    m.tube([(-.052, .058, -.045), (-.065, .042, -.04), (-.068, .012, -.033)], [.004, .0032, .002], '#d6d0c0', 'burlap', 5)
    A = np.concatenate([f[0] for f in m.F]); lo, hi = A.min(0), A.max(0); to0, to1 = V(-.0658, 0, -.0647), V(.065, .1406, .0646); k = (to1 - to0) / (hi - lo)     # same outline as before
    for i, (p, nm, tl, c, g) in enumerate(m.F):
        nn = nm / k; m.F[i] = ((p - lo) * k + to0, nn / np.linalg.norm(nn, axis=1)[:, None], tl, c, g)
    return m

def glb_tris(path):
    """positions of another piece of ours, mesh by mesh"""
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bin_ = b[28 + n:]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]; w = {'SCALAR': 1, 'VEC3': 3}[a['type']]; off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0) or w * np.dtype(t).itemsize
        return np.array([np.frombuffer(bin_, t, w, off + k * st) for k in range(a['count'])])
    for nd in j['nodes']:
        if 'mesh' in nd:
            for p in j['meshes'][nd['mesh']]['primitives']: yield j['materials'][p['material']]['name'], (acc(p['attributes']['POSITION']) + nd.get('translation', [0, 0, 0]))[acc(p['indices']).ravel().reshape(-1, 3)]

def vending_machine():
    m = Kit(22); B, C, D, K = '#3f7089', '#d9d5c6', '#2a2d2f', '#8f9496'
    m.box((0, 1.0, -.06), (1.16, 1.8, .6), B, 'paint', bev=.03)                     # cabinet
    m.box((0, 1.935, .0), (1.22, .09, .78), '#39677f', 'paint', bev=.025)
    for x, w in ((-.545, .07), (.545, .07)): m.box((x, 1.0, .29), (w, 1.8, .12), B, 'paint', bev=.015)
    m.box((0, .15, .29), (1.03, .1, .12), B, 'paint'); m.box((0, 1.855, .29), (1.03, .09, .12), C, 'paint')
    # window: a lit niche with three shelves
    m.box((-.155, 1.42, .245), (.7, .78, .012), '#eef0ea', 'flat', bev=.002)
    for x in (-.515, .205): m.box((x, 1.42, .31), (.035, .82, .09), C, 'paint')
    m.box((-.155, 1.815, .31), (.75, .04, .09), C, 'paint'); m.box((-.155, 1.775, .30), (.66, .02, .03), '#ffffff', 'flat', gloss=True)
    cans = ['#b9bec2', '#b9bec2', '#b33a30', '#b33a30', '#3567a6', '#3f8a4c', '#d9802b', '#d9802b', '#b9bec2']
    for row, y in enumerate((1.585, 1.325, 1.065)):
        m.box((-.155, y - .012, .3), (.72, .024, .11), '#c9ccc9', 'steel'); m.box((-.155, y - .035, .357), (.72, .026, .008), '#e6e3d8', 'flat', bev=.001)
        for i in range(9):
            x = -.465 + i * .0775; col = cans[(i + row * 2) % 9]; m.box((x, y - .035, .363), (.028, .012, .004), '#3a3d40', 'flat', bev=.001)
            if row == 1:
                col = ['#cfe1e6', '#cfe1e6', '#3f8a4c', '#8a5a2e', '#c9a25c'][(i * 2 + 1) % 5]
                m.tube([(x, y, .3), (x, y + .12, .3), (x, y + .155, .3), (x, y + .18, .3)], [.029, .029, .012, .012], col, 'flat', 10, gloss=True); m.tube([(x, y + .178, .3), (x, y + .192, .3)], .014, '#3567a6', 'flat', 8); m.tube([(x, y + .045, .3), (x, y + .095, .3)], .0298, '#e8e4d6', 'flat', 10, cap=False)
            else: m.tube([(x, y, .3), (x, y + .145, .3), (x, y + .158, .3)], [.029, .029, .022], col, 'flat', 10, gloss=True)
    # coin column
    m.box((.37, 1.3, .345), (.25, 1.02, .03), C, 'paint'); m.box((.37, 1.3, .365), (.14, .5, .015), K, 'steel', bev=.02)
    m.box((.37, 1.47, .376), (.08, .06, .008), D, 'flat'); m.box((.39, 1.36, .376), (.012, .07, .01), D, 'flat'); m.tube([(.36, 1.24, .37), (.36, 1.24, .4)], .04, '#3a3d40', 'steel', 14); m.box((.36, 1.24, .402), (.015, .07, .012), '#b9bec2', 'steel'); m.box((.37, 1.12, .378), (.07, .03, .012), D, 'flat')
    # lower front
    m.box((0, .77, .31), (1.03, .46, .08), C, 'paint'); m.box((-.24, .83, .355), (.44, .22, .012), '#e8e5da', 'paint', bev=.03); m.box((.2, .8, .355), (.1, .09, .02), K, 'steel'); m.box((.2, .8, .366), (.06, .05, .006), D, 'flat')
    m.box((0, .37, .3), (1.03, .34, .07), B, 'paint'); m.box((-.1, .4, .338), (.64, .2, .012), D, 'plastic', bev=.02); m.box((-.1, .43, .355), (.58, .1, .025), K, 'steel', rot('x', -18)); m.box((.4, .42, .34), (.09, .09, .02), K, 'steel')
    m.box((0, .56, .33), (1.03, .03, .05), '#39677f', 'paint')
    for s in (-1, 1):
        for y in [1.45 + i * .04 for i in range(7)] + [.4 + i * .04 for i in range(7)]: m.box((s * .582, y, -.1), (.008, .014, .3), '#254454', 'flat', bev=.001)
        for z in (-.28, .26): m.tube([(s * .48, 0, z), (s * .48, .03, z), (s * .48, .11, z)], [.045, .025, .025], '#8a8d8f', 'steel', 10)
    return m

def bag_lump(m, c, size, col, yaw):
    """a filled sack: pinched ends, sagging middle"""
    R = rot('y', yaw); L, H, W = size; P = []
    for x, k in ((-.5, .25), (-.44, .75), (-.25, 1), (.05, .93), (.3, 1), (.45, .72), (.5, .2)):
        P.append([V(*c) + R @ V(x * L, H / 2 * k * math.copysign(abs(math.sin(t)) ** .6, math.sin(t)), W / 2 * (.55 + .45 * k) * math.copysign(abs(math.cos(t)) ** .7, math.cos(t))) for t in np.arange(12) * math.pi / 6])
    m.rings(P, col, 'burlap')

def barricade():
    m = Kit(23); C = '#aaa79e'
    prof = [(-.31, 0), (.31, 0), (.31, .08), (.15, .25), (.09, .92), (.07, .95), (-.07, .95), (-.09, .92), (-.15, .25), (-.31, .08)]   # (z, y)
    m.rings([[V(x, y, z - .35) for z, y in prof] for x in (-1.3, 1.3)], C, 'concrete', smooth=False)
    for x in (-.8, .8): m.tube([(x - .09, .94, -.35), (x - .06, 1.02, -.35), (x + .06, 1.02, -.35), (x + .09, .94, -.35)], .014, '#6f4f3c', 'rust', 8)
    def board(y, z, L=1.5, x=.2, tilt=0):
        h = .17; w = .045; n = 14; s = L / n
        m.box((x, y, z), (L, h, w), '#d8d4c8', 'wood', rot('z', tilt), bev=.008)
        R = rot('z', tilt)
        for i in range(0, n, 2):
            a = -L / 2 + i * s; pts = [(a, -h / 2), (a + s, -h / 2), (a + s + .1, h / 2), (a + .1, h / 2)]
            m.poly([V(x, y, z + w / 2 + .002) + R @ V(min(px, L / 2), py, 0) for px, py in pts], '#b2382a', 'paint')
    board(1.0, .16); board(.47, .2, tilt=1.2)
    for x in (-.45, .85):
        for z0 in (.42, -.08): m.box((x, .55, (z0 + .12) / 2), (.08, 1.14, .08), '#8a6e4f', 'wood', rot('x', math.degrees(math.atan2(.12 - z0, 1.1))))
        m.box((x, .3, .15), (.07, .07, .42), '#7b6144', 'wood')
    m.box((.2, .66, .1), (1.4, .07, .045), '#7b6144', 'wood', rot('z', 17)); m.box((.2, .66, .09), (1.4, .07, .045), '#86694a', 'wood', rot('z', -17))
    m.box((-.15, 1.12, .15), (.12, .08, .08), '#3a3b38', 'plastic'); m.tube([(-.15, 1.22, .13), (-.15, 1.22, .2)], .075, '#e59a1c', 'flat', 18, gloss=True); m.tube([(-.15, 1.22, .125), (-.15, 1.22, .19)], .088, '#3a3b38', 'plastic', 18, cap=False)
    for x, y, z, a in ((-1.15, .09, .12, 6), (-.62, .09, .14, -4), (-.9, .25, .12, 3), (-1.1, .09, .42, -14), (-.55, .09, .43, 9), (1.3, .09, .0, 80)):
        bag_lump(m, (x, y, z), (.52, .18, .3), m.rng.choice(['#a89470', '#98845f', '#b3a07c']), a)
    for i in range(30): brick(m, V(m.rng.uniform(-1.4, 1.4), 0, m.rng.uniform(-.1, .65)), tuple(m.rng.uniform(.02, .07, 3)), '#8d887f', 'concrete')
    return m

def crate(m, c, size, yaw=0, col='#83633f'):
    w, h, d = size; R = rot('y', yaw); c = V(*c) + V(0, h / 2, 0); n = m.mark()
    m.box((0, 0, 0), (w - .03, h - .03, d - .03), '#5c452c', 'wood')
    for z in (-d / 2, d / 2):
        for k in range(3): m.box((0, (k - 1) * h / 3, z * .97), (w - .02, h / 3 - .015, .025), col, 'wood', bev=.004)
        for x in (-w / 2 + .03, w / 2 - .03): m.box((x, 0, z), (.06, h, .03), '#6b5033', 'wood')
    for x in (-w / 2, w / 2):
        for k in range(3): m.box((x * .97, (k - 1) * h / 3, 0), (.025, h / 3 - .015, d - .02), col, 'wood', bev=.004)
        m.tube([(x * 1.02, .02, -.09), (x * 1.08, -.03, -.05), (x * 1.08, -.03, .05), (x * 1.02, .02, .09)], .01, '#3f3a33', 'steel', 6)
    for k in range(4): m.box((0, h / 2 - .008, (k - 1.5) * d / 4), (w, .024, d / 4 - .012), col, 'wood', bev=.004)
    m.move(n, R, c)

def case(m, c, size, col, yaw=0):
    w, h, d = size; n = m.mark(); dk = col
    m.box((0, h * .39, 0), (w - .02, h * .76, d - .02), col, 'plastic', bev=.035); m.box((0, h * .88, 0), (w, h * .22, d), col, 'plastic', bev=.035); m.box((0, h * .76, 0), (w - .06, .016, d - .06), '#2b2c2a', 'rubber')
    for x in (-w * .3, -w * .08, w * .08, w * .3): m.box((x, h * .38, d / 2 - .008), (.035, h * .7, .022), col, 'plastic')
    for x in (-w * .28, w * .28): m.box((x, h * .76, d / 2 + .006), (.07, h * .2, .022), '#34352f', 'plastic')
    m.box((0, h + .006, 0), (w * .7, .016, d * .6), col, 'plastic')
    m.move(n, rot('y', yaw), c)

def carton(m, c, size, yaw=0):
    w, h, d = size; n = m.mark()
    m.box((0, h / 2, 0), size, '#b08a58', 'cardboard', bev=.008); m.box((0, h + .001, 0), (.07, .004, d + .004), '#8c6c40', 'flat', bev=.001)
    for z in (-d / 2, d / 2): m.box((0, h - .06, z), (.07, .12, .004), '#8c6c40', 'flat', bev=.001)
    m.move(n, rot('y', yaw), c)

def jerrycan(m, c, col, yaw=0):
    n = m.mark(); m.box((0, .2, 0), (.3, .4, .16), col, 'plastic', bev=.05); m.box((-.03, .43, 0), (.16, .07, .09), col, 'plastic', bev=.025); m.tube([(.09, .4, 0), (.11, .47, 0)], .028, '#2b2c2a', 'plastic', 10)
    for z in (-.082, .082): m.box((0, .19, z), (.2, .24, .008), col, 'plastic', bev=.003)
    m.move(n, rot('y', yaw), c)

def can(m, c, r=.055, h=.17, col='#8d8f8a'):
    c = V(*c); m.tube([c, c + V(0, h, 0)], r, col, 'steel', 12)
    for y in (.008, h * .5, h - .008): m.tube([c + V(0, y - .006, 0), c + V(0, y + .006, 0)], r + .004, '#a6a8a3', 'steel', 12, cap=False)

def supply_stack():
    m = Kit(24); O, Tn, Bl = '#5c6444', '#9a8b6a', '#38638a'
    crate(m, (-.42, 0, -.45), (.75, .5, .5), 3); crate(m, (-.45, .5, -.47), (.7, .45, .48), -4); crate(m, (-.38, .95, -.45), (.66, .3, .45), 6)
    case(m, (.38, 0, -.45), (.78, .44, .5), O, -3); case(m, (.34, .46, -.45), (.74, .34, .48), O, 4); carton(m, (.3, .815, -.43), (.5, .38, .4), -8)
    case(m, (1.0, 0, -.25), (.56, .34, .45), Tn, -12); case(m, (.98, .355, -.27), (.52, .3, .4), Bl, -9); carton(m, (.95, .675, -.28), (.34, .27, .3), 10)
    case(m, (-1.02, 0, -.12), (.62, .42, .48), Tn, 14)
    b = V(-1.04, .44, -.1); m.tube([b, b + V(0, .36, 0)], [.15, .17], Bl, 'plastic', 20)
    for y in (.02, .33, .365): m.tube([b + V(0, y, 0), b + V(0, y + .018, 0)], .178 if y > .2 else .157, '#2f5678', 'plastic', 20, cap=False)
    m.tube([b + V(.17 * math.cos(a), .31 - .13 * math.sin(a), .17 * math.sin(a) * .3 + .14 * math.sin(a)) for a in np.linspace(0, math.pi, 9)], .007, '#8d8f8a', 'steel', 6)
    for x in (-.62, -.3, .02):                                # pallet under the front crates
        m.box((x, .03, .12), (.1, .06, .55), '#6b5033', 'wood')
    for z in (-.1, .06, .22, .36): m.box((-.3, .075, z), (.84, .025, .13), '#83633f', 'wood')
    crate(m, (-.3, .09, .12), (.72, .24, .46), -3); crate(m, (-.33, .33, .1), (.56, .34, .4), 5)
    for x, z in ((-.47, .13), (-.33, .08), (-.19, .14)): can(m, (x, .675, z))
    can(m, (-.33, .845, .08), .05, .13)
    crate(m, (.5, 0, .2), (.58, .34, .45), 8); jerrycan(m, (.33, .345, .2), Bl, 10); jerrycan(m, (.66, .345, .15), O, -14)
    case(m, (1.08, 0, .28), (.4, .24, .32), Tn, -20)
    for x, z, h in ((.08, .5, .17), (.19, .6, .13), (-.02, .63, .13)): can(m, (x, 0, z), .052, h)
    m.tube([(-1.05, .11, .5), (-.45, .11, .58)], .11, '#8a7c5e', 'canvas', 16)
    for t in (.22, .78): p = V(-1.05, .11, .5) + V(.6, 0, .08) * t; m.tube([p, p + V(.05, 0, .007)], .117, '#4c4636', 'canvas', 16, cap=False)
    return m

def chair(m, c, R, col):
    n = m.mark()
    for x in (-.19, .19):
        for z, h in ((-.19, .9), (.19, .45)): m.box((x, h / 2, z), (.045, h, .045), col, 'wood')
        m.box((x, .2, 0), (.03, .03, .36), col, 'wood')
    m.box((0, .45, 0), (.45, .045, .45), col, 'wood')
    for y in (.66, .82): m.box((0, y, -.19), (.4, .08, .025), col, 'wood')
    m.move(n, R); m.ground(n, c[1]); m.move(n, t=(c[0], 0, c[2]))

def table(m, c, R, col):
    n = m.mark(); m.box((0, .62, 0), (.85, .06, .55), col, 'wood')
    for x in (-.37, .37):
        for z in (-.22, .22): m.box((x, .3, z), (.06, .6, .06), col, 'wood')
    m.box((0, .54, .22), (.74, .1, .03), col, 'wood'); m.move(n, R); m.ground(n, c[1]); m.move(n, t=(c[0], 0, c[2]))

def chain(m, a, b, sag):
    a, b = V(*a), V(*b); n = int(np.linalg.norm(b - a) / .085)
    d = (b - a) / np.linalg.norm(b - a); side = np.cross(d, [0, 1, 0]); side /= np.linalg.norm(side)
    for i in range(n):
        f = (i + .5) / n; p = a + (b - a) * f - V(0, sag * 4 * f * (1 - f), 0); t = d - V(0, sag * 4 * (1 - 2 * f) / np.linalg.norm(b - a), 0); t /= np.linalg.norm(t)
        u = side if i % 2 else np.cross(side, t)
        m.tube([p + t * .06 * math.cos(q) + u * .03 * math.sin(q) for q in np.linspace(0, 2 * math.pi, 9)], .011, '#6a4a36', 'rust', 5, cap=False)

def sealed_shopfront():
    """a shop on the arcade, shut and barred: 3.8 m wide, front +z, the back wall at z = -0.9 (closed box, it can stand against a building)"""
    m = Kit(25); TL, C = '#c9bfa5', '#8f8a7e'
    m.box((0, .09, .1), (3.8, .18, 2.0), C, 'concrete'); m.box((0, .045, 1.2), (3.9, .09, .24), C, 'concrete')
    m.box((.8, .1, 1.25), (.9, .03, .42), '#a19c90', 'concrete', rot('x', 14))
    m.box((-1.4, .012, 1.42), (.7, .02, .14), '#3a3c3d', 'steel')
    for x in np.arange(-1.72, -1.1, .09): m.box((x, .025, 1.42), (.03, .012, .12), '#151515', 'flat', bev=.001)
    for x in (-1.66, 1.66):
        m.box((x, 1.77, .72), (.46, 3.18, .46), TL, 'tile', bev=.015); m.box((x, .34, .72), (.52, .32, .52), C, 'concrete'); m.box((x, 1.77, -.58), (.46, 3.18, .62), TL, 'tile')
    m.box((0, 3.62, .05), (3.95, .52, 2.02), TL, 'tile', bev=.015); m.box((0, 3.95, .06), (4.12, .16, 2.14), '#a7a294', 'concrete', bev=.03); m.box((0, 3.3, .72), (2.9, .14, .44), '#9a9588', 'concrete')
    m.box((0, 1.77, -.82), (2.9, 3.18, .16), '#6f6a60', 'concrete'); m.box((0, 2.96, -.45), (2.9, .5, .2), '#77726a', 'concrete')
    # our roller shutter, dented, as it is (scaled to the opening), with a ribbed sheet picture
    for mat, T3 in glb_tris(os.path.join(ROOT, 'styles/taiwan/lowpoly/house_parts/ground_floor/shutter_dented.glb')):
        for t in T3: m.tri(t * [.53, .99, 1] + [-.52, .18, -.28], '#7c7f7e' if mat == 'tint' else '#55585a', 'ribbed' if mat == 'tint' else 'rust')
    # side door, boarded
    m.box((.93, 1.47, -.34), (.92, 2.58, .09), '#6e5236', 'wood')
    for x in (.45, 1.41): m.box((x, 1.47, -.28), (.07, 2.62, .08), '#5a5d5e', 'steel')
    for y, a in ((.75, 4), (1.35, -7), (1.95, 24), (2.0, -27), (2.55, 3)): m.box((.93, y, -.24 + .02 * (a < 0)), (1.0, .17, .035), m.rng.choice(['#8a6b46', '#9a7a52', '#765937']), 'wood', rot('z', a))
    # furniture piled against the shutter
    wood = ['#6b4a2e', '#80603c', '#5a3d26', '#8d6c46']
    for x, z in ((-1.05, .1), (-.2, .12), (.42, .2)): table(m, (x, .18, z), rot('y', m.rng.uniform(-18, 18)), m.rng.choice(wood))
    crate(m, (-.65, .18, .42), (.55, .4, .42), 14); crate(m, (.95, .18, .3), (.5, .42, .4), -10); crate(m, (.1, .18, .5), (.45, .3, .36), -22)
    for x, y, z, a, b in ((-1.05, .82, .06, 0, 14), (-.35, .84, .1, 168, -6), (.4, .82, .1, 30, 98), (-.7, .58, .42, -40, -92), (.0, .46, .52, 15, 75), (.75, .6, .22, -20, 20), (-.15, 1.25, -.02, 60, 115), (-.95, 1.3, -.05, -15, -35), (.55, .18, .62, 110, -88), (-1.2, .18, .55, 25, 0)):
        chair(m, (x, y, z), rot('y', a) @ rot('z', b) @ rot('x', m.rng.uniform(-20, 20)), m.rng.choice(wood))
    for x, y, a in ((-.55, 1.15, 33), (.25, 1.0, -21)): m.box((x, y, .06), (1.1, .12, .04), '#80603c', 'wood', rot('z', a))
    for y in (1.02, .72): chain(m, (-1.42, y + .05, .93), (.05, y - .1, .9), .16); chain(m, (.05, y - .1, .9), (1.42, y, .93), .14)
    for x in (-1.43, 1.43):
        for y in (.74, 1.04): m.tube([(x + .06 * np.sign(x), y, .93), (x - .03 * np.sign(x), y, .93)], .03, '#55585a', 'steel', 8)
    # air conditioner on the left pillar, meter on the right, a drain pipe
    m.box((-1.68, 2.55, 1.13), (.72, .52, .32), '#cfccbf', 'paint', bev=.03)
    for r in (.19, .13, .07): torus(m, (-1.79, 2.55, 1.3), r, .008, '#3a3c3d', 'steel', 20, 5, 'z')
    m.tube([(-1.79, 2.55, 1.285), (-1.79, 2.55, 1.296)], .2, '#232425', 'flat', 20)
    for a in range(8): t = a * math.pi / 4; m.tube([(-1.79, 2.55, 1.305), (-1.79 + .2 * math.cos(t), 2.55 + .2 * math.sin(t), 1.305)], .006, '#6a6d6e', 'steel', 5)
    for x in (-1.95, -1.42): m.box((x, 2.26, 1.05), (.04, .04, .2), '#6b5446', 'rust')
    m.tube([(-1.35, 2.45, 1.1), (-1.38, 2.2, .97), (-1.4, .2, .96)], .016, '#8d8a80', 'plastic', 6)
    m.box((1.66, 1.65, .99), (.2, .3, .09), '#8d9294', 'steel', bev=.02); m.tube([(1.66, 1.69, 1.03), (1.66, 1.69, 1.05)], .06, '#d6dcda', 'flat', 16, gloss=True); m.tube([(1.66, 1.8, .99), (1.66, 3.3, .97)], .018, '#55585a', 'plastic', 8)
    for i in range(60): brick(m, V(m.rng.uniform(-1.3, 1.3), .18, m.rng.uniform(.3, 1.0)), tuple(m.rng.uniform(.02, .08, 3)), '#8a847a', 'concrete')
    return m

# name: (folder, zh, builder, options, note)
MODELS = {
 'scooter_fallen': ('vehicles/wrecks', '倒地機車', lambda: scooter(False), {}, '側倒、散落碎片'),
 'scooter_burnt': ('vehicles/wrecks', '燒毀機車', lambda: scooter(True), {'grime': .5}, '只剩鐵架和輪框'),
 'litter_bricks': ('street', '碎磚碎石', litter_bricks, {'grime': .25}, '約 2.6 m 一片，可轉向重複撒'),
 'litter_glass': ('street', '碎玻璃', litter_glass, {'grime': .1, 'ao': False}, '約 2 m 一片，可重複撒'),
 'litter_paper': ('street', '紙屑紙板', litter_paper, {'grime': .3}, '約 2.6 m 一片，可重複撒'),
 'dumpster': ('street', '子母車', dumpster, {}, '一蓋半開'),
 'trash_bags': ('street', '黑垃圾袋堆', trash_bags, {'grime': .2}, ''),
 'sign_fallen': ('street', '倒下的路牌', sign_fallen, {}, '綠底、無文字'),
 'pole_fallen': ('street', '倒下的電線桿', pole_fallen, {}, '斷樁在原點，桿往 +x，電線拖地'),
 'footbridge': ('street', '天橋', footbridge, {'mx': 2.2, 'grime': .4}, '橋面沿 x 長 18.4 m，橋下淨高 4.6 m，兩端樓梯往 +z'),
 'fire_escape': ('street', '鐵製防火梯', fire_escape, {'mx': 1.3}, '背面 z = 0 貼牆，三層平台'),
 'military_backpack': ('props', '軍用後背包', military_backpack, {'mx': .09, 'grime': .25}, '背帶朝 -z'),
 'arm_bandage': ('props', '手臂包紮帶', arm_bandage, {'ao': False, 'grime': .1, 'mx': .05}, '套上臂，內徑 11.6 cm'),
    'vending_machine': ('street', '飲料販賣機', vending_machine, {'mx': .25, 'grime': .22}, '無商標無文字'),
    'barricade': ('street', '路障', barricade, {'grime': .4}, '紐澤西護欄、拒馬、沙包；三角錐另用 traffic_cone'),
    'supply_stack': ('street', '物資箱堆', supply_stack, {'mx': .3, 'grime': .3}, ''),
    'sealed_shopfront': ('street', '封死店面', sealed_shopfront, {'mx': .55}, '騎樓店面，鐵捲門沿用 shutter_dented'),
}

def register(name, folder, zh, info, note):
    F = os.path.join(REAL, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    key, czh = {'vehicles/wrecks': ('wrecks', '毀損車輛'), 'street': ('street', '街道殘骸'), 'props': ('props', '道具')}[folder]
    cats = ix['categories']; key = next((k for k, c in cats.items() if c['zh'] == czh), key)
    I = cats.setdefault(key, {'zh': czh, 'items': {}})['items']; it = I.setdefault(name, {'zh': zh}); it.update(info); it.setdefault('parts', [])
    if note: it['note'] = note
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))

if __name__ == '__main__':
    want = [a for a in sys.argv[1:] if a != '--tex']
    if '--tex' in sys.argv or not os.path.exists(TEX): atlas(TEX)
    for name, (folder, zh, make, opt, note) in MODELS.items():
        if want and name not in want: continue
        info = make().save(folder, name, os.path.relpath(TEX, os.path.join(REAL, folder)).replace(os.sep, '/'), **opt); register(name, folder, zh, info, note)
