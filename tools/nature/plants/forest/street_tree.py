"""A tree for the sidewalk: 7 m, a straight bare trunk, the crown above people's heads. Three levels.
  python3 tools/nature/plants/forest/street_tree.py        then tools/bake.py on the three files and tools/catalog.py --update
Same picture, material (`Forest`) and vertex fields as the trees of the wood in trees.py, so a game draws it with them. Kept out of KINDS there: that list decides the places in the shared far picture.
  near  trunk, seven limbs, sprays that lie on the clumps with their lit side out, and darker ones inside      mid  fewer, larger sprays over a closed heart of leaves      far  a small heart and a few sprays"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trees import Mesh, V, UP, nz, limb, path, card, save, uv, OUT

H, CROWN, FOOT = 7.2, V(0, 4.9, 0), 2.55             # top, middle of the crown, lowest leaf
CELLS = ('broad_a', 'broad_b', 'small', 'broad_a')

def street_tree(level, seed=14):
    m = Mesh(); near = level == 0; r = np.random.default_rng(seed); B = [(CROWN + V(.05, .25, -.05), V(1.45, 1.55, 1.45))]
    for i in range(12):                              # clumps: three uneven tiers, the widest one low
        t = (i + .5) / 12; a = i * 2.39996 + r.uniform(-.35, .35); y = -.95 + 2.25 * t; q = 1.42 * math.sqrt(max(.06, 1 - (max(0, y + .35) / 1.95) ** 2)) * r.uniform(.84, 1.08); k = r.uniform(.72, .98) * (1.05 - .25 * t); B.append((CROWN + V(math.cos(a) * q, y, math.sin(a) * q), V(k, k * .82, k)))
    C, K = np.array([b[0] for b in B]), np.array([b[1] for b in B]); mid = CROWN + V(0, .1, 0)
    def skin(o):                                     # distance from the middle to the outside of the clumps
        t = np.linspace(.3, 3.2, 120)[:, None]; i = np.nonzero(np.linalg.norm((mid + o * t)[:, None] / K - C / K, axis=2).min(1) < 1)[0]; return float(t[i[-1], 0])
    # wood
    T = path((0, -.35, 0), UP, 6.2, 8, r, .018, .1); R = .118 * (1 - .82 * np.linspace(0, 1, 9) ** 1.15); R[0] *= 1.35; pick = [[0, 1, 2, 3, 4, 6, 8], [0, 1, 4, 7], [0, 1, 7]][level]; limb(m, T[pick], R[pick], (8, 5, 3)[level], 'broad', .80)
    at = lambda y: V(np.interp(y, T[:, 1], T[:, 0]), y, np.interp(y, T[:, 1], T[:, 2]))
    for i, j in enumerate((1, 2, 3, 4, 5, 6, 8)[:(7, 4, 0)[level]]):
        y = 2.35 + .26 * i; p = at(y); e = C[j] * .82 + CROWN * .18; w = .058 - .004 * i; q = (p + e) / 2 + UP * -.16 + r.normal(0, .05, 3); limb(m, np.array([p, q, e]), np.array([w, w * .7, .018]), (4, 3, 3)[level], 'broad', .62, float(i))
    top = CROWN[1] + 2.2
    def light(x, o, tint): d = np.linalg.norm(x - mid) / skin(nz(x - mid)); return np.clip((.20 + .74 * np.clip((d - .42) / .55, 0, 1) ** 1.25) * (.66 + .40 * np.clip((x[1] - FOOT) / (top - FOOT), 0, 1)) * 1.10 * tint, .12, 1)
    def ball(x, c, k): return nz(nz((x - mid) / V(1, .9, 1)) * .62 + nz((x - c) / k) * .45 + UP * .24)
    if level:                                        # the heart
        n, rings = ((8, (-.62, .02, .6)), (8, (-.42, .42)))[level - 1]; X, N, U, L, I = [], [], [], [], []; f = (.84, 1.0)[level - 1]
        for j, e in enumerate(rings):
            for i in range(n): a = 2 * math.pi * (i + .5 * (j % 2)) / n; o = nz(V(math.cos(a), e, math.sin(a))); X.append(mid + o * skin(o) * f); N.append(nz(o + UP * .25)); U.append(uv('broad_a', (.25, .17)[level - 1] + (.5, .66)[level - 1] * (i % 2), (.28, .80)[j % 2]))
        for o, v in ((UP, .5), (-UP, .5)): X.append(mid + o * skin(o) * f); N.append(nz(o + UP * .25)); U.append(uv('broad_a', .5, v))
        X = np.array(X); L = np.array([(.42 if level == 1 else .50) + .42 * np.clip((x[1] - FOOT) / (top - FOOT), 0, 1) ** .8 for x in X]); t, b = len(X) - 2, len(X) - 1
        for j in range(len(rings) - 1):
            for i in range(n): a, c, d, e = j * n + i, j * n + (i + 1) % n, (j + 1) * n + i, (j + 1) * n + (i + 1) % n; I += [(a, c, d), (c, e, d)] if j % 2 == 0 else [(a, c, e), (a, e, d)]
        for i in range(n): I += [(t, (len(rings) - 1) * n + i, (len(rings) - 1) * n + (i + 1) % n), (b, i, (i + 1) % n)]
        m.add(X, N, U, [(.5, .5)] * len(X), L, I)
    count, size = ((375, 1.02), (62, 1.45), (13, 1.55))[level]
    for z in range(count):
        g = np.random.default_rng((seed, level, z)); y = 1 - 2 * (z + .5) / count; a = z * 2.39996 + g.uniform(-.3, .3); w = math.sqrt(1 - y * y); o = nz(V(math.cos(a) * w, y, math.sin(a) * w) + g.normal(0, .07, 3)); inner = near and z % 5 == 2; d0 = skin(o)
        f = g.uniform(.42, .68) if inner else g.uniform(.80, 1.0) if near else g.uniform(.82, .94) if level == 1 else g.uniform(.84, .92); p = mid + o * d0 * f; i = np.linalg.norm((p - C) / K, axis=1).argmin(); c, k = C[i], K[i]; out = nz(nz((p - c) / k) * .8 + o)
        tang = nz(UP - out * out[1] + np.cross(out, UP) * g.uniform(-1, 1) + g.normal(0, .3, 3)); tang = nz(tang - out * (tang @ out)); d = nz(tang + out * (g.uniform(-.1, .5) if near else g.uniform(-.05, .2))); side = np.cross(d, out) + out * g.uniform(-.35, .35); h = size * g.uniform(.78, 1.18) * (.85 if y > .75 else 1); tint = g.uniform(.86, 1.12); cell = CELLS[g.integers(4)]; flip, ph = g.random() < .5, g.random()
        p = p - d * h * .5; low = min(p[1], (p + d * h)[1]); p = p + UP * max(0, FOOT - low)
        card(m, p, d, side, h * .96, h, cell, lambda x: ball(x, c, k), lambda x: light(x, o, tint), ph, flat=True, flip=flip, stiff=.45)
    return m

if __name__ == '__main__':
    for level, s in enumerate(('', '_mid', '_far')): m = street_tree(level); P = np.concatenate(m.P); save(m, 'street_tree' + s, f'{OUT}/street_tree{s}.glb'); print('street_tree' + s, m.tris(), 'triangles', np.round(np.ptp(P, 0), 2), 'top', round(float(P[:, 1].max()), 2))
