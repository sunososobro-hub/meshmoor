#!/usr/bin/env python3
"""Lighthouse, second round (#389), low-poly. python3 tools/buildings/lighthouse/lighthouse.py
Same nodes, material and box as before (tools/props/temple/temple_more.py made the first round and still does the writing); all colours are vertex colours. The file is baked at the end."""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../props/temple'))
import temple_more
sys.path.append(os.path.join(HERE, '../..'))
from base.lowpoly import Kit, V, cos, pi, polar, sin

W, R, RD, ST, SL, SD, DK, WD, WL, GD, GL, MT = 'f2eee4 b8322a 8f231d b6ae9f c6bfb1 968e80 2c3034 4a3422 65482f d9a441 3f5560 716858'.split()
Y = [1.2, 3, 4.8, 6.6, 8.2]
rr = lambda y: 1.0 + .35 * (1 - (min(max(y, 1.2), 8.2) - 1.2) / 7) ** 1.35                    # the wall draws in towards the top

def lighthouse():
    K = Kit(); N = 'body_1'; n = 16; k_ = lambda c: (N, c)
    L = lambda c, p, crease=30, m=n: K(*k_(c)).lathe(p, m, crease=crease, caps=False)
    side = lambda a: V(cos(a), 0, -sin(a)); front = lambda a: V(sin(a), 0, cos(a))

    # ---- foot: three courses of blocks, each turned half a block against the one below
    L(SD, [(1.7, 0), (1.7, .15), (1.54, .2)], 25)
    for i, (y0, y1, r0, r1) in enumerate(((.2, .5, 1.62, 1.575), (.5, .8, 1.57, 1.525), (.8, 1.07, 1.52, 1.48))):
        for k in range(n):
            a, b = (2 * pi * (k + j + i % 2 / 2) / n for j in (.012, .988)); c = (ST, SL, ST, SD, SL, ST, SD)[(k * 3 + i * 2) % 7]
            q = [[polar(r, t, y) for t in (a, b)] for r, y in ((r0, y0 + .015), (r1, y1 - .015))]
            K.face(k_(c), [q[0][0], q[0][1], q[1][1], q[1][0]], front((a + b) / 2), 15)
    L(MT, [(1.585, .19), (1.44, 1.09)], 60)                                                        # dark mortar behind the joints
    L(SL, [(1.46, 1.06), (1.55, 1.08), (1.55, 1.15), (1.34, 1.2)], 25)

    # ---- wall: four bands
    for i, c in enumerate((W, R, W, R)): L(c, [(rr(Y[i]), Y[i]), (rr(Y[i + 1]), Y[i + 1])], 60)

    out = lambda a, x, y, d, at: front(a) * (rr(at) + d) + side(a) * x + V(0, y, 0)
    arch = lambda w, y0, y1, e: [(-w, y0), (w, y0)] + [(w * cos(pi * t / e), y1 + w * sin(pi * t / e)) for t in range(e + 1)]
    def quad(c, a, x0, y0, x1, y1, d, at): K.face(k_(c), [out(a, x, y, d, at) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], front(a), 10)
    def opening(a, w, y0, y1, c, d, pane, dep, e, wide=1.36):
        F, G = ([out(a, x, y, d, y0) for x, y in arch(q, z, y1, e)[1:-1] + [(-q, y1), (-q, z)]] for q, z in ((w * wide, y0), (w, y0))); m = len(F); mid = sum(F) / m; o = front(a)
        for i in range(m - 1):
            K.face(k_(c), [F[i], F[i + 1], G[i + 1], G[i]], o, 20); K.face(k_(c), [F[i], F[i + 1], F[i + 1] - o * dep, F[i] - o * dep], (F[i] + F[i + 1]) / 2 - mid, 40)
            if pane == WD: K.face(k_(SD), [G[i], G[i + 1], G[i + 1] - o * .05, G[i] - o * .05], mid - (G[i] + G[i + 1]) / 2, 40)
        K.face(k_(pane), [p - o * (.05 if pane == WD else .012) for p in G], o, 10)
    def slab(c, a, x, y0, y1, d0, d1, at, drop=0):
        """sill or step on the wall: top, front, both ends"""
        q = lambda y, d: [out(a, s * x, y, d, at) for s in (-1, 1)]; A, B, C, D = q(y1, d0), q(y1 - drop, d1), q(y0, d1), q(y0, d0); o = front(a)
        for P, v in (([*A, *B[::-1]], V(0, 1, 0)), ([*B, *C[::-1]], o), ([A[0], B[0], C[0], D[0]], -side(a)), ([A[1], B[1], C[1], D[1]], side(a))): K.face(k_(c), P, v, 10)
    for a, y in ((0, 2.0), (0, 5.4), (pi / 2, 3.72), (-pi / 2, 3.72), (pi, 5.4)):
        c = ST if 1.2 < y < 3 or 4.8 < y < 6.6 else W; opening(a, .19, y, y + .46, c, .07, GL, .2, 4); slab(c, a, .3, y - .09, y, -.1, .13, y, .02)
        quad(W, a, -.016, y, .016, y + .64, .064, y); quad(W, a, -.19, y + .27, .19, y + .302, .065, y)

    # ---- door on the back: planks, strap hinges, step up from the side
    a = pi; opening(a, .42, 1.2, 2.2, SL, .11, WD, .25, 6, 1.3)
    for x in (-.27, 0, .27): quad(WL, a, x - .115, 1.22, x + .115, 2.2 + (.25 if x else .36), .064, 1.2)
    for y in (1.45, 2.05): quad(DK, a, -.4, y, .2, y + .06, .07, 1.2)
    K(*k_(GD)).box((.30, 1.75, -(rr(1.2) + .085)), (.07, .07, .05))
    key = [out(a, x, y, .16, 1.2) for x, y in ((-.075, 2.6), (.075, 2.6), (.11, 2.84), (-.11, 2.84))]; K.face(k_(ST), key, front(a), 10)      # keystone
    for i in range(4): p, q = key[i], key[(i + 1) % 4]; K.face(k_(ST), [p, q, q - front(a) * .2, p - front(a) * .2], (p + q) / 2 - sum(key) / 4, 10)
    zo, zi = -1.76, -1.2
    def block(x0, x1, y, c):
        for P, v in (([(x0, y, zo), (x1, y, zo), (x1, y, zi), (x0, y, zi)], (0, 1, 0)), ([(x0, 0, zo), (x1, 0, zo), (x1, y, zo), (x0, y, zo)], (0, 0, -1)), ([(x1, y - .24, zo), (x1, y, zo), (x1, y, zi), (x1, y - .24, zi)], (1, 0, 0))): K.face(k_(c), [V(*p) for p in P], v, 10)
    block(-.56, .56, 1.2, ST); K.face(k_(ST), [V(-.56, 0, zo), V(-.56, 1.2, zo), V(-.56, 1.2, zi), V(-.56, 0, zi)], (-1, 0, 0), 10)
    for i in range(4): block(.56 + .285 * i, .56 + .285 * (i + 1), .96 - .24 * i, SL if i % 2 else ST)
    for i in range(4): x, y = .56 + .285 * i, .96 - .24 * i; K.face(k_(SD), [V(x, 0, zi), V(x + .285, 0, zi), V(x + .285, y, zi), V(x, y, zi)], (0, 0, 1), 10)
    z = zo + .05; top = [V(-.5, 1.2, z), V(.56, 1.2, z), V(1.6, .24, z)]; up = V(0, .8, 0)
    for p in top: K.tube(k_(DK), [p, p + up], .025, 3, 30, False)
    K.tube(k_(DK), [p + up for p in top], .032, 4, 50, True); K.tube(k_(DK), [p + up * .5 for p in top], .018, 3, 50, False)

    # ---- gallery on a moulded cornice
    L(W, [(rr(7.98), 7.97), (1.07, 8.02), (1.07, 8.12), (1.14, 8.42)], 30)
    L(DK, [(1.0, 8.42), (1.42, 8.42), (1.45, 8.56), (.76, 8.56)], 30)
    for k in range(8):
        a = 2 * pi * (k + .5) / 8; p = [polar(1.03, a, 8.04), polar(1.37, a, 8.42), polar(1.03, a, 8.42)]; s = side(a) * .035
        for g in (1, -1): K.face(k_(DK), [v + s * g for v in p], s * g, 20)
        K.face(k_(DK), [p[0] + s, p[1] + s, p[1] - s, p[0] - s], V(sin(a), -1, cos(a)), 20)
    for k in range(12): a = 2 * pi * k / 12; K.tube(k_(DK), [polar(1.36, a, 8.55), polar(1.36, a, 9.28)], .028, 3, 30, False)
    for y, t in ((9.28, .036), (8.92, .02)): K.ring(k_(DK), (0, y, 0), (0, 1, 0), 1.36, t, 12, 3)

    # ---- lantern room and ribbed roof
    L(DK, [(.80, 8.56), (.79, 8.75), (.68, 8.76)]); K('light_1', 'ffe2a0').lathe([(.69, 8.68), (.69, 9.78)], n, crease=60, caps=False)
    for k in range(8): a = 2 * pi * k / 8; K.tube(k_(DK), [polar(.735, a, 8.74), polar(.735, a, 9.8)], .036, 3, 30, False)
    L(DK, [(.715, 9.235), (.715, 9.285)])
    L(DK, [(.68, 9.76), (.98, 9.79), (.96, 9.88)], 30)
    D = [(.95, 9.87), (.80, 10.11), (.50, 10.35), (.15, 10.47)]; L(R, D, 60)
    for k in range(8):
        a = 2 * pi * k / 8; rows = [[polar(r, a, y) + side(a) * s * w + V(0, h, 0) + front(a) * h * .7 for s, h in ((-1, -.01), (0, .035), (1, -.01))] for (r, y), w in zip(D, (.045, .042, .034, .022))]
        for u, v in zip(rows, rows[1:]):
            for j in (0, 1): K.face(k_(RD), [u[j], u[j + 1], v[j + 1], v[j]], front(a) + V(0, 1, 0) + side(a) * (j * 2 - 1), 25)
    L(W, [(.17, 10.44), (.17, 10.56), (.22, 10.585), (.13, 10.65), (0, 10.67)], 30, 6); L(GD, [(0, 10.65), (.075, 10.69), (.095, 10.75), (.07, 10.82), (0, 10.86)], 70, 6)
    K.tube(k_(DK), [(0, 10.84, 0), (0, 11.2, 0)], [.02, .008], 3, 60, False)
    return K

if __name__ == '__main__':
    temple_more.save(lighthouse(), 'lighthouse')
    subprocess.run([sys.executable, os.path.join(HERE, '../../bake.py'), os.path.join(temple_more.DIR, 'lighthouse.glb')], check=True)
