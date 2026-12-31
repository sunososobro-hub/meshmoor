"""Banana clump (香蕉), second round. Replaces `banana` in tropics.py.
  python3 tools/nature/plants/banana.py <folder with the old files>      needs numpy
Vertex colours only. One plan of plants and leaves for all three levels; each side is stretched to the outer box of the old file, the origin stays."""
import json, math, os, random, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coast import A, OUT, Part, UP, around, unit
from countryside import box
from tropics import C, save, stem

DEEP, LEAF, LIGHT, RIB = C(.022, .115, .016), C(.055, .215, .028), C(.13, .34, .045), C(.33, .46, .13)
DRY, DRYRIB, FRUIT, PURPLE = C(.20, .125, .05), C(.34, .25, .12), C(.42, .44, .045), C(.17, .012, .05)

def width(t):
    """a paddle: bare stalk, quickly wide, long even middle, blunt tip"""
    return 0 if t < .13 else min(1, (t - .13) / .16) ** .6 * min(1, (1.0 - t) / .22) ** .55

def leaf(p, base, a, L, w, rise, droop, fold, m, torn, rnd, tone=1, dry=False, rib=True):
    """two half blades on a bowed midrib, slit into strips from the edge; every strip hangs a little differently. Seen from both sides"""
    d = around(a); side = unit(np.cross(d, UP)); at = lambda t: base + d * L * (t - .18 * droop * t ** 3) + UP * L * (rise * math.sin(t * math.pi * .62) - droop * t * t)
    c0, c1, c2 = (DRYRIB * .8, DRY, DRY * .7) if dry else (LIGHT * tone, LEAF * tone, DEEP * tone * 1.25); T = [.13] + [.13 + .87 * (i / m) ** .92 for i in range(1, m + 1)]
    for s in (1, -1):
        f, b = p.group(), p.group()
        if m == 2:                                       # far: three faces a side, widest where the real leaf is
            e = lambda t, k: at(t) + side * s * w * k + UP * w * k * fold
            for P, K in (((at(.13), e(.36, 1), at(.6)), (c0, c1, c0)), ((at(.6), e(.36, 1), e(.8, .88)), (c0, c1, c2)), ((at(.6), e(.8, .88), at(1)), (c0, c2, c1))):
                if s < 0: P, K = P[::-1], K[::-1]
                p.tri(*P, f, K); p.tri(*P[::-1], b, [x * .72 for x in K[::-1]])
            continue
        for i in range(m):
            t0, t1 = T[i], T[i + 1]; r0, r1 = at(t0), at(t1); cut = torn * rnd.uniform(.3, 1) if i else 0; lean = (r1 - r0) * .35
            w0, w1 = width(t0 + (t1 - t0) * .12 if i else t0 + .03), width(min(t1, .985) if i < m - 1 else .93); h = fold + rnd.uniform(-.16, .1) * (torn > 0)
            e0 = r0 + (r1 - r0) * cut * .4 + side * s * w * w0 + UP * w * w0 * h + lean * .5; e1 = r1 + side * s * w * w1 + UP * w * w1 * h + lean * (.5 if i < m - 1 else -.3); k = 1.12 if i % 2 else .88
            Q, K = ([r0, e0, e1, r1], [c0, c1 * k, c2 * k if i % 2 else c1 * k, c0]) if i < m - 1 else ([r0, e0, e1, at(1)], [c0, c1 * k, c1, c1])
            if s < 0: Q, K = Q[::-1], K[::-1]
            p.quad(*Q, f, K); p.quad(Q[0], Q[3], Q[2], Q[1], b, [x * .72 for x in (K[0], K[3], K[2], K[1])])
    n = 2 if rib else 1; P = [at(t) - UP * .012 for t in np.linspace(0, .9 if rib else .16, n + 1)]
    stem(p, P if rib else [P[0], P[-1]], [L * .024 * (1 - .8 * i / n) for i in range(n + 1)] if rib else [L * .026, L * .016], 3, [(DRYRIB if dry else RIB) * (1 if i else .7) for i in range(len(P) if rib else 2)])

# (x, z, height of the stem, leaves, size of a leaf)
PLANTS = [(0, 0, 2.05, 8, 1.62), (.62, .34, 1.25, 5, 1.12), (-.42, .50, .62, 3, .74)]

def banana(q):
    p = Part(); n = (7, 5, 4)[q]
    for i, (x, z, h, leaves, L) in enumerate(PLANTS):
        rnd = random.Random(20 + i); foot = A(x, 0, z); lean = A(x, 0, z) * .10 + A(.03, 0, 0); top = foot + lean + UP * h; r = .155 * (h / 2.05) ** .55; g0, g1 = C(.10, .15, .035), C(.17, .29, .06)
        H = [0, .33, .35, .64, .66, 1] if q == 0 else [0, .34, 1] if q == 1 else [0, 1]                       # old sheaths end in brown rims
        K = [C(.06, .05, .022), g0 * 1.2, C(.14, .085, .035), g1, C(.15, .11, .04), g1 * 1.1] if q == 0 else [C(.07, .06, .025), g0, g1] if q == 1 else [g0 * .7, g1]
        stem(p, [foot + lean * t + UP * h * t for t in H], [r * (1.22 if t == 0 else 1.05 - .5 * t) * (1.05 if q == 0 and j in (2, 4) else 1) for j, t in enumerate(H)], n if h > 1 else max(3, n - 1), K)
        for k in range(leaves):
            if q == 2 and (i, k) in ((0, 3), (1, 2), (2, 2)): rnd.random(); continue
            u = k / max(1, leaves - 1); a = k * 2.4 + i * 1.3 + .5; m = ((5, 4, 2), (4, 3, 2), (3, 2, 2))[i][q]   # k = 0 is the oldest leaf
            leaf(p, top - UP * .10 * (1 - u), a, L * (1.0 - .10 * abs(u - .5)), L * .215, .38 + .62 * u, .72 - .52 * u, -.28 + .62 * u, m, .75 if q < 2 else 0, rnd, .86 + .34 * u, rib=q == 0 or q == 1 and i == 0)
        if h > 1:                                        # dead leaves folded down along the stem
            for k in range((3, 2, 1)[q] if i == 0 else (1, 1, 0)[q]): leaf(p, top - UP * .16, 1.9 + k * 2.2 + i, L * .70, L * .10, .05, 1.35, -.7, (3, 2, 2)[q], .9, rnd, dry=True, rib=False)
    # the bunch: a bowed stalk, hands of fruit in tiers turning up, the purple bud below
    top = A(.05, 2.0, .02); d = around(1.15); S = [top, top + d * .34 + UP * .10, top + d * .52 - UP * .22, top + d * .54 - UP * .92]
    stem(p, S if q < 2 else [S[0], S[1], S[3]], [.045, .04, .032, .02] if q < 2 else [.045, .04, .02], (5, 3, 3)[q], [C(.14, .22, .05)] * (4 if q < 2 else 3))
    tiers = (4, 3, 1)[q]
    for j in range(tiers):
        c = S[2] - UP * (.02 + .50 * j / max(1, tiers - 1)) + d * .01; r = (.155 - .055 * j / tiers); f = (6, 5, 5)[q]; col = FRUIT * (1.08 - .12 * j)
        if q == 0:
            for k in range(f): o = around(k * 2 * math.pi / f + j * .45); stem(p, [c + o * .03, c + o * r + UP * .0, c + o * r * 1.12 + UP * .105], [.026, .032, .010], 3, [C(.2, .27, .04), col, col * .62])
        else:                                            # one crown of fruit: a cup with a toothed rim
            g = p.group(); hgt = .13 if q == 1 else .52; R0 = [c - UP * (.03 if q == 1 else .46) + around(2 * math.pi * k / f + j) * r * (.55 if q == 1 else .5) for k in range(f)]; R1 = [c + UP * (hgt * .75 if q == 1 else .10) + around(2 * math.pi * k / f + j) * r * (1.25 if q == 1 else 1.15) for k in range(f)]
            for k in range(f): o = (k + 1) % f; p.quad(R0[k], R0[o], R1[o], R1[k], g, [col * .6, col * .6, col, col], around(2 * math.pi * (k + .5) / f + j)); p.tri(R1[k], R1[o], c + UP * (.03 if q == 1 else .14), g, [col * 1.1, col * 1.1, col * .6], UP)
    e = S[3]; stem(p, [e + UP * .05, e - UP * .07, e - UP * .27], [.022, .082, .004], (7, 4, 4)[q], [PURPLE * .8, PURPLE * 1.3, PURPLE * .7])
    return p

def fit(p, lo, hi):
    X = np.array([v for P, _, _ in p.t for v in P]); a, b = X.min(0), X.max(0); up = hi / b; dn = np.where(a < -1e-6, lo / np.where(a < -1e-6, a, 1), 1)
    p.t = [([np.where(v > 0, v * up, v * dn) for v in P], g, c) for P, g, c in p.t]; return up.round(3), dn.round(3)

if __name__ == '__main__':
    path = os.path.join(OUT, '../index.json'); text = open(path).read(); index = json.loads(text)
    for q, tail in enumerate(('', '_mid', '_far')):
        p = banana(q); print('stretch', *fit(p, *box(f'{sys.argv[1]}/banana{tail}.glb')), end=' '); tris, size = save('banana' + tail, p)
        if q == 0: index['categories']['nature']['items']['banana'].update(tris=tris, size=size)
    open(path, 'w').write(json.dumps(index, ensure_ascii=False, indent=1) + ('\n' if text.endswith('\n') else ''))
