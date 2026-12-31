#!/usr/bin/env python3
"""Red column (near, _mid, _far), second round (#394), low-poly. python3 tools/buildings/temple/column.py
Same two nodes, materials and box as before (tools/props/temple/temple_more.py made the first round and still does the writing): Mesh_0 is the stone, Mesh_1 the red paint. The files are baked at the end."""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../props/temple'))
import temple_more
sys.path.append(os.path.join(HERE, '../..'))
from base.lowpoly import Kit, V, bar, cos, frustum, pi, polar, sin
S, R = ('Mesh_0', 0), ('Mesh_1', 0)

def leaves(K, y0, y1, r0, r1, n, up, swell=.03, lift=0):
    """ring of n pointed petals with a ridge in the middle, lying on a cone of 2n sides (r0 at y0, r1 at y1); up: 1 = tips at the top"""
    r = lambda t: r0 + (r1 - r0) * t; y = lambda t: y0 + (y1 - y0) * t
    for k in range(n):
        a = 2 * pi * k / n; w = pi / n; T = (lambda t: t) if up > 0 else (lambda t: 1 - t)
        p = lambda x, t, z: polar(r(T(t)) * cos(w / 2) / cos(w * abs(x) - w / 2) + z, a + w * x, y(T(t)))
        rib = [p(0, 0, swell), p(0, .5, swell * 1.2), p(0, 1, lift - .002)]
        for s in (-1, 1):
            e = [p(s * .97, 0, .001 + lift), p(s * .95, .5, .001 + lift), p(s * .66, .82, .001 + lift)]
            for f in ([rib[0], rib[1], e[1], e[0]], [rib[1], e[2], e[1]], [rib[1], rib[2], e[2]]): K.face(S, f, polar(1, a, 0), 12)

def block(K, key, x, z, y0, y1, h):
    """bearing block: the lower half draws in, the upper half is square"""
    m = y0 + (y1 - y0) * .5; frustum(K, key, (x, z), y0, m, h * .72, h); frustum(K, key, (x, z), m, y1, h, h)

def column(q):
    K = Kit(); n = (24, 12, 8)[q]; L = lambda key, p, m=n, c=35: K(*key).lathe(p, m, crease=c, caps=False)
    r = lambda y: .28 - .03 * max(0, (y - 1.4) / 3.1) ** 1.6                                     # straight below, drawn in towards the top
    L(R, [(r(y), y) for y in ((.38, 1.6, 2.8, 3.7, 4.5), (.38, 2.0, 3.4, 4.5), (.38, 4.5))[q]], n, 60)
    # ---- stone foot: eight-sided slab, lotus petals turned down, drum, collar
    k = .412
    if q < 2: L(S, [(k, 0), (k, .07), (k - .025, .095), (.3, .095)], 8, 20)
    else: L(S, [(k, 0), (k, .09), (.36, .1)], 8, 20)
    if q == 0:
        L(R, [(.36, .09), (.325, .24)], 24, 60); leaves(K, .098, .238, .3585, .3255, 12, -1, .026, .003)      # painted red between the petals
        L(S, [(.34, .222), (.366, .25), (.368, .3), (.34, .345), (.3, .36)], c=80); L(S, [(.3, .355), (.32, .366), (.32, .4), (.28, .412)], c=20)
    elif q == 1: L(S, [(.385, .095), (.34, .205), (.358, .27), (.31, .345), (.318, .4), (.284, .5)])
    else: L(S, [(.385, .1), (.33, .4), (.284, .5)])
    # ---- carved bands on the shaft
    if q == 0:
        leaves(K, .41, .56, .2803, .2803, 12, 1, .016); leaves(K, 4.13, 4.29, r(4.13) + .0005, r(4.29) + .0005, 12, -1, .016)
        L(S, [(.25, 4.283), (.277, 4.292), (.277, 4.348), (.25, 4.358)], c=20)
    else: L(S, [(r(4.16) + .002, 4.16), (.266, 4.28), (.276, 4.285), (.276, 4.35), (.24, 4.362)] if q == 1 else [(r(4.16) + .002, 4.16), (.278, 4.28), (.276, 4.36), (.24, 4.362)])
    # ---- round cushion and the big bearing block
    L(R, [(r(4.43), 4.43), (.288, 4.46), (.298, 4.49), (.284, 4.52), (.16, 4.528)] if q == 0 else [(r(4.43), 4.43), (.298, 4.5), (.16, 4.525)], n, 80)
    frustum(K, R, (0, 0), 4.495, 4.585, .165, .262); frustum(K, R, (0, 0), 4.585, 4.65, .262, .262, True)
    # ---- crossed arms, small stone-coloured blocks on their ends, cap
    e, y0, y1 = .375, 4.63, 4.79
    P = [(-e, y1), (-e, y1 - .05), (-.35, y1 - .1), (-.30, y0 + .02), (-.23, y0), (.23, y0), (.30, y0 + .02), (.35, y1 - .1), (e, y1 - .05), (e, y1)] if q == 0 else [(-e, y1), (-e, y1 - .06), (-.27, y0), (.27, y0), (e, y1 - .06), (e, y1)]
    for a in (0, 1): bar(K, R, P, .062, a)
    if q < 2:
        for x, z in ((.31, 0), (-.31, 0), (0, .31), (0, -.31)): block(K, S, x, z, y1, 4.905, .083)
        block(K, S, 0, 0, y1, 4.905, .13)
    else:
        for x, z in ((.31, 0), (-.31, 0), (0, .31), (0, -.31), (0, 0)): frustum(K, S, (x, z), y1, 4.905, .065, .085)
    if q == 0: frustum(K, R, (0, 0), 4.9, 4.93, .37, .4, False, True); frustum(K, R, (0, 0), 4.93, 5, .4, .4, True)
    else: frustum(K, R, (0, 0), 4.9, 5, .4, .4, True, True)
    return K

if __name__ == '__main__':
    for q, name in enumerate(('column', 'column_mid', 'column_far')):
        temple_more.save(column(q), name); subprocess.run([sys.executable, os.path.join(HERE, '../../bake.py'), os.path.join(temple_more.DIR, name + '.glb')], check=True, stdout=subprocess.DEVNULL)
