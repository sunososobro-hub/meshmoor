"""Parts that hang on any outer wall, in the look of the townhouse (透天厝) parts: balcony, window trims, rain pipe.
  python3 tools/buildings/townhouse/wall_addons.py [name ...]        needs numpy. Writes near, _mid and _far, bakes them, and updates index.json
Origin like the windows and window cages: on the face of the wall (z = 0, faces +z), at the bottom middle of the opening the part belongs to. Nothing is behind z = 0 except the
reveal of a window trim, and sides that lie on the wall are left out. Every level is drawn by the same function (lv 0 near, 1 mid, 2 far), so outlines and sockets agree."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(os.path.dirname(HERE))]
import build as B
from build import Mesh, DEEP, F, OUT, KIND, STEEL, TRIM, WHITE, cells, cloth, grime, noise, pipe, runs, shirt, split, weather
from bake import bake
B.MATS['metal'] = (.75, .65)            # as in the files of this folder after #361
SUF = ('', '_mid', '_far'); SOFFIT, TILE, BLOCK = '#dedacf', '#9a5f4a', '#d3cdbd'

def tube(m, mat, a, b, w, col, h=None, sides=(0, 1, 2, 3)):
    """square bar without ends"""
    a, b = np.array(a, float), np.array(b, float); x, y = m.frame(a, b); h = h or w; c = [x * i * w / 2 + y * j * h / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in sides: j = (i + 1) % 4; m.quad(mat, a + c[i], a + c[j], b + c[j], b + c[i], col, c[i] + c[j])

# ---- balcony: y = 0 is the foot of the sliding door, the floor lies 2 cm lower, as in front_balcony
A, Z, T, FLOOR, LOW, TOP, CAP, RAIL = 1.47, 1.15, .12, -.02, -.17, .76, .82, 1.08          # half width, how far out, thickness of the low wall, floor, underside, top of the low wall, top of its coping, rail
def balcony(lv=0):
    m = Mesh(); g = (-1.2, .2, 1.2, .6); z, i = Z - T, A - T
    # low wall: tiles outside and inside, a row of pierced cement blocks in the front
    m.shade = G = grime([(-A, A, TOP)], low=LOW, foot=.16, s=8, rough=.1); hole = lambda u, v: None if lv < 2 and g[0] < u < g[2] and g[1] < v < g[3] else DEEP
    U = [-A, g[0], g[2], A] if lv else split([-A, g[0], g[2], A], .8); V = [LOW + .1, TOP] if lv == 2 else [LOW + .1, g[1], g[3], TOP]
    cells(m, 'tint', 'z+', Z, [-A, A] if lv == 2 else U, V, hole, (0, 0, 1))
    for x in (-1, 1): cells(m, 'tint', 'x+' if x > 0 else 'x-', x * A, [0, Z] if lv else [0, Z / 2, Z], [LOW + .1, TOP] if lv else [LOW + .1, .2, TOP], lambda u, v: DEEP, (x, 0, 0))
    m.shade = lambda p, n: (.8 - .1 * noise(p[0] * 2, p[1] * 2)) * (1 - .25 * (p[1] < .05))
    cells(m, 'tint', 'z-', z, [-i, i] if lv == 2 else [-i, g[0], g[2], i], [FLOOR, TOP] if lv == 2 else [FLOOR, g[1], g[3], TOP], lambda u, v: hole(u, v) and WHITE, (0, 0, -1))
    for x in (-1, 1): cells(m, 'tint', 'x-' if x > 0 else 'x+', x * i, [0, z], [FLOOR, TOP], lambda u, v: WHITE, (-x, 0, 0))
    # floor: red quarry tiles, darker along the walls; underside: painted, damp spots, a drip groove near the edge
    m.shade = lambda p, n: (1 - .22 * (p[2] > z - .1) - .16 * (abs(p[0]) > i - .1)) * (.92 + .14 * noise(p[0] * 2, p[2] * 3, 2)); X, Y = ([-i, i], [0, z]) if lv else ([-i, -.9, .2, .9, i], [0, .7, z])
    for p, q in zip(X, X[1:]):
        for c, d in zip(Y, Y[1:]): m.quad('body', (p, FLOOR, c), (q, FLOOR, c), (q, FLOOR, d), (p, FLOOR, d), TILE, (0, 1, 0))
    o, e = A + .03, Z + .03; m.shade = lambda p, n: (.95 - .75 * max(0, noise(p[0] * 2.3 + 1, p[2] * 2.9, 4) - .48)) * (1 - .2 * (p[2] < .05)); X, Y = ([-o, o], [0, e]) if lv else ([-o, -.9, -.45, .3, 1., o], [0, .35, .8, e])
    for p, q in zip(X, X[1:]):
        for c, d in zip(Y, Y[1:]): m.quad('body', (p, LOW, c), (q, LOW, c), (q, LOW, d), (p, LOW, d), SOFFIT, (0, -1, 0))
    if lv < 2:
        m.shade = None; y = LOW - .002; m.quad('body', (-o + .07, y, e - .09), (o - .07, y, e - .09), (o - .07, y, e - .065), (-o + .07, y, e - .065), '#5f5c54', (0, -1, 0))
        for x in (-1, 1): m.quad('body', (x * (o - .09), y, 0), (x * (o - .065), y, 0), (x * (o - .065), y, e - .09), (x * (o - .09), y, e - .09), '#5f5c54', (0, -1, 0))
    # edge of the slab: a cement band that stands out 3 cm, its top slopes back to the tiles
    m.shade = weather(7, .4); b, t = LOW + .1, LOW + .14
    for p, q in zip(*(lambda X: (X, X[1:]))([-o, o] if lv else split([-o, o], .8))): m.quad('body', (p, LOW, e), (q, LOW, e), (q, b, e), (p, b, e), TRIM, (0, 0, 1)); lv < 2 and m.quad('body', (p, b, e), (q, b, e), (q * A / o, t, Z), (p * A / o, t, Z), TRIM, (0, 1, .5))
    for x in (-1, 1): m.quad('body', (x * o, LOW, 0), (x * o, LOW, e), (x * o, b, e), (x * o, b, 0), TRIM, (x, 0, 0)); lv < 2 and m.quad('body', (x * o, b, 0), (x * o, b, e), (x * A, t, Z), (x * A, t, 0), TRIM, (x * .5, 1, 0))
    # coping
    m.shade = weather(5); c = TOP - .02; m.box('body', -o, c, z - .03, o, CAP, e, TRIM, '' if lv < 2 else 'kb')
    for x in (-1, 1): p, q = sorted((x * o, x * (i - .03))); m.box('body', p, c, 0, q, CAP, z - .03, TRIM, 'kf' + ('b' if lv == 2 else ''))
    blocks(m, g, lv)
    # steel rail on the coping, down the sides to the wall
    m.shade = None; r, z1 = A - T / 2, Z - T / 2; k = (5, 4, 3)[lv]
    for p, q in (((-r, RAIL, z1), (r, RAIL, z1)), ((-r, RAIL, 0), (-r, RAIL, z1)), ((r, RAIL, 0), (r, RAIL, z1))):
        m.rod('metal', p, q, .03, STEEL, k=k, caps=lv == 0 and p[0] != q[0])
        if lv < 2: d = np.array([0, .13, 0]); tube(m, 'metal', np.array(p) - d, np.array(q) - d, .025, STEEL)
    for x in np.linspace(-r, r, (7, 7, 4)[lv]): m.box('metal', x - .017, CAP, z1 - .017, x + .017, RAIL - .015, z1 + .017, STEEL, 'bt' if lv < 2 else 'btlrk')
    for x in (-r, r):
        for y in ((.06, .57), (.57,), ())[lv]: m.box('metal', x - .017, CAP, y - .017, x + .017, RAIL - .015, y + .017, STEEL, 'bt')
    drying(m, lv)
    if lv < 2:                          # drain spout through the foot of the low wall, rain streaks
        m.rod('body', (-1.02, .03, Z), (-1.02, .0, Z + .1), .028, '#c4c0b2', k=6 if lv == 0 else 4, caps=False); m.shade = None; m.quad('body', *[(-1.02 + .02 * u, .002 + .02 * v, Z + .088) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], '#2c2b28', (0, 0, 1))
        runs(m, 'tint', DEEP, G, (0, 0, 1), lambda u, y: (u, y, Z + .004), [(-1.33, .06, TOP - .02, .0, .5), (1.36, .05, TOP - .02, .12, .46)] + ([(.35, .05, .2, -.03, .45), (-.62, .04, .2, -.02, .4)] if lv == 0 else []))
    m.sockets = {'door_balcony': [[0, 0, 0]], 'ac': [[-i, round(FLOOR + .36, 2), .54, 90]]}; return m

def blocks(m, g, lv):
    """pierced blocks (花磚), the same as in front_balcony: squares of 40 cm, each with a diamond between its corners"""
    m.shade = None; n = 6; k = (g[2] - g[0]) / n; f = Z - .02; cy = (g[1] + g[3]) / 2
    if lv == 2:                         # painted on: a dark panel, pale diamonds on it, dark again inside
        q = Z + .004; gap = '#5d6462'; m.quad('body', (g[0], g[1], q), (g[2], g[1], q), (g[2], g[3], q), (g[0], g[3], q), gap, (0, 0, 1))
        for i in range(n):
            c = g[0] + (i + .5) * k
            for r, d, col in ((.2, .004, BLOCK), (.145, .008, gap)): m.quad('body', *[(c + u * r, cy + v * r, q + d) for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1))], col, (0, 0, 1))
        return
    for y, s in ((g[1], 1), (g[3], -1)): m.quad('body', (g[0], y, Z), (g[2], y, Z), (g[2], y, Z - T), (g[0], y, Z - T), '#a8a294', (0, s, 0))
    for i in range(n + 1):
        x = g[0] + i * k; a, b = max(g[0], x - .022), min(g[2], x + .022)
        for q, s in ((f, 1), (Z - T + .02, -1))[:2 - lv]: m.quad('body', (a, g[1], q), (b, g[1], q), (b, g[3], q), (a, g[3], q), BLOCK, (0, 0, s))
        [m.quad('body', (u, g[1], f), (u, g[3], f), (u, g[3], Z - T + .02), (u, g[1], Z - T + .02), '#a8a294', (s, 0, 0)) for u, s in ((a, -1), (b, 1)) if g[0] < u < g[2]]
    for x, s in ((g[0], 1), (g[2], -1)): m.quad('body', (x, g[1], Z), (x, g[3], Z), (x, g[3], f), (x, g[1], f), '#a8a294', (s, 0, 0))
    for i in range(n):
        c = np.array([g[0] + (i + .5) * k, cy]); Q = [c + v for v in np.array([[k / 2, 0], [0, .2], [-k / 2, 0], [0, -.2]])]
        for p, q in zip(Q, Q[1:] + Q[:1]):
            i0, i1 = c + (p - c) * .76, c + (q - c) * .76; v = c - (p + q) / 2
            for d, s in ((f - .01, 1), (Z - T + .03, -1))[:2 - lv]: m.quad('body', (*p, d), (*q, d), (*i1, d), (*i0, d), BLOCK, (0, 0, s))
            m.quad('body', (*i0, f - .01), (*i1, f - .01), (*i1, Z - T + .03), (*i0, Z - T + .03), '#978f80', (v[0], v[1], 0))

def drying(m, lv):
    """drying rod on two brackets that are screwed to the wall, one shirt and one towel"""
    m.shade = None; y, z, x1 = 2.33, .62, 1.36
    for x in (-x1, x1):
        if lv < 2: tube(m, 'metal', (x, y - .025, 0), (x, y - .025, z + .05), .024, STEEL); tube(m, 'metal', (x, y - .3, .0), (x, y - .03, z - .18), .018, STEEL)
        if lv == 0: m.box('metal', x - .03, y - .34, 0, x + .03, y + .02, .008, '#9aa0a2', 'k')
    m.rod('metal', (-x1 - .05, y, z), (x1 + .05, y, z), .016, STEEL, k=(4, 3, 3)[lv], caps=False); h = y - .03
    if lv == 0:
        shirt(m, .28, h, z, None, ((0, .42), (.42, .56), (.56, 1)), ('#7f93a3', '#e4e0d2', '#7f93a3'))
        cloth(m, .86, h, z, [(-.22, .01, -.68), (-.11, .01, -.7), (0, .01, -.68), (.11, .01, -.7), (.22, .01, -.68)], None, ((0, .7), (.7, .8), (.8, 1)), ('#ddd6c4', '#b9786c', '#ddd6c4'))
    elif lv == 1:
        for t in (-1, 1): q = [(.28 + t * u, h + v, z + t * u * .25) for u, v in ((.19, -.1), (.33, -.3), (.24, -.37), (.19, -.27))]; m.quad('body', *q, '#7f93a3', (0, 0, 1)); m.quad('body', *[(a, b, c - .006) for a, b, c in q], '#7f93a3', (0, 0, -1))
        cloth(m, .28, h, z, [(-.2, -.08, -.66), (.2, -.08, -.66)], None, ((0, .42), (.42, .56), (.56, 1)), ('#7f93a3', '#e4e0d2', '#7f93a3')); cloth(m, .86, h, z, [(-.22, .01, -.68), (0, .01, -.69), (.22, .01, -.68)], None, ((0, .7), (.7, 1)), ('#ddd6c4', '#c9a99b'))
    else: cloth(m, .28, h, z, [(-.22, -.07, -.64), (.22, -.07, -.64)], '#8795a0'); cloth(m, .86, h, z, [(-.22, .01, -.68), (.22, .01, -.68)], '#d3c6b6')

# ---- window trims: a raised cement frame with a sill and a small drip edge over it, as around the windows of front_wide and front_two. y = 0 is the bottom of the opening
def window_trim(w, lv, wide, s, h=1.4, out=.055, back=-.082):
    """w x h: the opening; wide: width of the frame. The reveal comes with it, 2 mm inside the opening, back to the frame of the window"""
    m = Mesh(); a, o, e = w / 2 - .002, w / 2 + wide, w / 2 + .11; t, H = h - .002, h + wide; y = -.012          # the frame stands in the slope of the sill
    old = weather(s, .34); dirt = m.shade = lambda p, n: old(p, n) * (1 - .26 * math.exp(-max(0, p[1]) / .12) * (abs(n[1]) < .5) - .24 * (p[2] < -.05) - .16 * (p[1] > H - .01) - .14 * (p[1] < -.09))
    q = lambda n, *p: m.quad('body', *p, TRIM, n); cut = lambda u, v, d: [u, v] if lv else split([u, v], d)
    for x in (-1, 1):
        V = cut(y, t, .5)
        for c, d in zip(V, V[1:]):
            q((0, 0, 1), (x * a, c, out), (x * o, c, out), (x * o, d if d < t else H, out), (x * a, d, out)); q((-x, 0, 0), (x * a, c, out), (x * a, d, out), (x * a, d, back), (x * a, c, back))
        q((x, 0, 0), (x * o, y, 0), (x * o, y, out), (x * o, H, out), (x * o, H, 0))
    U = cut(-a, a, .7)
    for i, (c, d) in enumerate(zip(U, U[1:])): q((0, 0, 1), (c, t, out), (d, t, out), (o if d == a else d, H, out), (-o if c == -a else c, H, out)); q((0, -1, 0), (c, t, out), (d, t, out), (d, t, back), (c, t, back))
    # drip edge on top of the frame: stands out 4 cm more, slopes to the street
    f, g, b, r = o + .02, .095, H - .03, .045; U = cut(-f, f, .7)
    for c, d in zip(U, U[1:]): q((0, 0, 1), (c, b, g), (d, b, g), (d, b + r, g), (c, b + r, g)); q((0, 1, .3), (c, b + r, g), (d, b + r, g), (d, b + r + .035, 0), (c, b + r + .035, 0))
    if lv < 2: q((0, -1, 0), (-f, b, out), (f, b, out), (f, b, g), (-f, b, g)); [q((x, 0, 0), (x * f, b, 0), (x * f, b, g), (x * f, b + r, g), (x * f, b + r + .035, 0)) for x in (-1, 1)]
    # sill: the top runs from the window to the front edge, a drip groove below
    z, top, low = .13, -.036, -.1; U = cut(-e, e, .6)
    for c, d in zip(U, U[1:]): q((0, 0, 1), (c, low, z), (d, low, z), (d, top, z), (c, top, z)); q((0, 1, .2), (c, top, z), (d, top, z), (d, .002, 0), (c, .002, 0))
    q((0, 1, 0), (-a, .002, 0), (a, .002, 0), (a, .002, back), (-a, .002, back)); lv < 2 and q((0, -1, 0), (-e, low, 0), (e, low, 0), (e, low, z), (-e, low, z)); lv < 2 and [q((x, 0, 0), (x * e, low, 0), (x * e, low, z), (x * e, top, z), (x * e, .002, 0)) for x in (-1, 1)]
    if lv == 0:                         # drip groove, and dark streaks where the rain leaves the window and the drip edge
        m.shade = None; m.quad('body', (-e + .03, low - .002, z - .035), (e - .03, low - .002, z - .035), (e - .03, low - .002, z - .02), (-e + .03, low - .002, z - .02), '#4c4a44', (0, -1, 0))
        runs(m, 'body', TRIM, dirt, (0, 0, 1), lambda u, v: (u, v, z + .002), [(u, .05, top, low, k) for u, k in ((-w / 2 + .05, .42), (w * .21, .3), (w / 2 - .04, .46))])
        runs(m, 'body', TRIM, dirt, (0, 0, 1), lambda u, v: (u, v, out + .002), [(-o + .035, .03, b, .5, .36), (o - .03, .028, b, .75, .4), (-w * .17, .06, b, t + .004, .3)])
    return m
def window_trim_wide(lv=0): return window_trim(2.4, lv, .09, 3)
def window_trim_half(lv=0): return window_trim(1.2, lv, .07, 6)

# ---- rain pipe: one floor (3.3 m) of it. y = 0 is the floor line, x = 0 the middle of the thick pipe; put the next one at `up`
def drain_pipe(lv=0):
    """grey plastic pipe with the floor drain running into it, a thin cable duct beside it, both under the same straps. The collar at the foot takes the pipe below, so stacked floors show no seam"""
    m = Mesh(); z, r, k = .1, .05, (7, 6, 4)[lv]; C, D, J = '#d2cebf', '#b9b8ae', '#c0bbab'
    old = lambda p: .8 + .2 * noise(p[1], p[0] * 3, 3); joints = (0, .3); m.shade = lambda p, n: old(p) * (1 - .22 * sum(math.exp(-abs(p[1] - y) / .1) for y in joints) - .12 * (n[2] < -.2))
    Y = (0, F) if lv == 2 else (0, .5, 1.9, F)
    for a, b in zip(Y, Y[1:]): m.rod('body', (0, a, z), (0, b, z), r, C, k=k, caps=False)
    def collar(a, b, q=.011):           # a sleeve: bevelled at both ends, so nothing is open
        if lv == 2: m.rod('body', (0, a, z), (0, b, z), r + q, J, k=k, caps=False); return
        e = .012; [m.rod('body', (0, c, z), (0, d, z), r + u, J, r + v, k=k, caps=False) for c, d, u, v in ((a - e, a, 0, q), (a, b, q, q), (b, b + e, q, 0))]
    collar(.012, .12); collar(.24, .46, .009)
    if lv == 0: R = [(r * .96 * math.cos(t), .001, z + r * .96 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)]; [m.quad('body', (0, .001, z), *R[i:i + 3], '#45443f', (0, -1, 0)) for i in range(0, 6, 2)]          # the lowest one ends open: dark inside
    # floor drain: out of the wall, an elbow, down into the thick pipe at 45 degrees
    m.shade = lambda p, n: old(p) * (1 - .3 * math.exp(-max(0, p[2]) / .04)); P = [(.36, .72, 0), (.36, .72, z), (.03, .37, z)]
    if lv == 2: [m.rod('body', a, b, .034, C, k=4, caps=False) for a, b in zip(P, P[1:])]
    else: pipe(m, 'body', P, .036, C, k=6 - lv, bend=(.07, .05)[lv], end=False)
    if lv == 0: m.rod('body', (.36, .72, 0), (.36, .72, .012), .056, J, .05, k=7); m.rod('body', (.185, .534, z), (.13, .476, z), .044, J, k=6)          # cover ring at the wall, sleeve of the branch
    # cable duct
    x = -.13; m.shade = lambda p, n: .85 + .2 * noise(p[1] * 1.3, 2, 5); m.rod('body', (x, 0, .035), (x, F, .035), .016, D, k=(5, 4, 3)[lv], caps=False)
    if lv < 2: m.rod('body', (x, 0, .035), (x, .07, .035), .021, '#a3a298', k=(5, 4)[lv], caps=lv == 0)
    # straps: flat iron screwed to the wall, rust below
    m.shade = None; G = '#99958a'
    for y in (.95, 2.65):
        if lv == 2: m.quad('body', (-.17, y, z + r + .008), (.075, y, z + r + .008), (.075, y + .04, z + r + .008), (-.17, y + .04, z + r + .008), G, (0, 0, 1)); continue
        L = [(-.175, .006), (-.155, .058), (-.1, .058), (-.06, z + .03), (-.034, z + r + .006), (.034, z + r + .006), (.06, z + .03), (.066, .006), (.11, .006)] if lv == 0 else [(-.175, .006), (-.155, .058), (-.1, .058), (-.05, z + r + .006), (.05, z + r + .006), (.066, .006), (.11, .006)]
        for (a, c), (b, d) in zip(L, L[1:]):
            n = np.array([c - d, 0, b - a]); m.quad('body', (a, y, c), (b, y, d), (b, y + .04, d), (a, y + .04, c), G, n)
            if lv == 0: [m.quad('body', (a, h, c), (b, h, d), (b, h, max(0, d - .03)), (a, h, max(0, c - .03)), '#7f7c72', (0, t, 0)) for h, t in ((y, -1), (y + .04, 1))]
        if lv == 0: m.box('body', .083, y + .012, .006, .099, y + .028, .012, '#7d5a45', 'kb')
    if lv == 0: m.sockets = {'up': [[0, F, 0]]}
    return m

PARTS = [(balcony, '陽台（單獨掛）', 'walls', 'wall_tile'),
         (window_trim_wide, '窗框凸邊（大窗）', 'windows', None), (window_trim_half, '窗框凸邊（小窗）', 'windows', None),
         (drain_pipe, '外牆水管（一層樓，可往上接）', 'utilities', None)]
if __name__ == '__main__':
    f = os.path.join(OUT, 'index.json'); raw = open(f, encoding='utf8').read(); ix = json.loads(raw); items = ix['categories'][KIND]['items']
    for fn, zh, sub, tex in PARTS:
        n = fn.__name__
        if sys.argv[1:] and n not in sys.argv[1:]: continue
        for lv, s in enumerate(SUF):
            r = fn(lv).save(n + s, sub); p = os.path.join(OUT, r['file']); bake(p, p); print(n + s, r['tris'], r['size'], os.path.getsize(p))
            if lv == 0: items[n] = {'zh': zh, **r, **({'tint_texture': f'base/textures/surface/{tex}_c.webp'} if tex else {})}
    open(f, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
