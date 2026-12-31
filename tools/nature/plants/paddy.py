"""Rice for the middle and far distance (the near file stays as countryside.py makes it):
  python3 tools/nature/plants/paddy.py <folder with the old files>      needs numpy
Sixteen clumps per 2 x 2 m patch, on the same spots in both files. Every clump is closed, so its faces need no second side and the count goes into leaves.
Vertex colours only; stretched to the outer box of the old files. Normals lean to the sky, so a field is lit evenly from every side."""
import math, os, random, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coast import A, OUT, Part, UP, around, unit
from countryside import box, fit, two
from tropics import C, save

LOW, LEAF, TIP, GOLD = C(.022, .060, .012), C(.085, .235, .026), C(.20, .37, .055), C(.60, .40, .065)
SPOTS = [(i, j, -.75 + .5 * i, -.75 + .5 * j) for i in range(4) for j in range(4)]

class Field(Part):
    def build(self):
        V, I = super().build(); N = V[:, 3:6] * .55 + UP * .8; V[:, 3:6] = N / np.linalg.norm(N, axis=1)[:, None]; return V, I

def tuft(p, c, n, rnd):
    """one clump: spikes all round a common foot, every leaf a folded V, closed inside so it never shows a hole"""
    g, inner = p.group(), p.group(); a0 = rnd.uniform(0, 6.28); tone = rnd.uniform(.88, 1.12); low = c + UP * .02; mid = c + UP * .27; T, N = [], []
    for k in range(n):
        a = a0 + 2 * math.pi * k / n + rnd.uniform(-.2, .2); b = a0 + 2 * math.pi * (k + .5) / n; up = k % 2 == 0
        T.append((c + around(a) * (rnd.uniform(.12, .2) if up else rnd.uniform(.25, .33)) + UP * (rnd.uniform(.54, .62) if up else rnd.uniform(.36, .47)), (TIP if up else TIP * .8 + GOLD * .1) * tone)); N.append(c + around(b) * .095 + UP * .23)
    for k in range(n):
        t, col = T[k]; l, r = N[k - 1], N[k]; o = t - mid
        p.tri(low, l, t, g, [LOW, LEAF * .6 * tone, col], o * A(1, 0, 1)); p.tri(low, t, r, g, [LOW, col, LEAF * .6 * tone], o * A(1, 0, 1))
        p.tri(mid, l, t, inner, [LEAF * .55, LEAF * .75, col], UP); p.tri(mid, t, r, inner, [LEAF * .55, col, LEAF * .75], UP)
    return [t for t, _ in T]

def rice_mid():
    rnd, p = random.Random(7), Field()
    for i, j, x, z in SPOTS:
        c = A(x + rnd.uniform(-.05, .05), 0, z + rnd.uniform(-.05, .05)); T = tuft(p, c, 5, rnd)
        for k in range(2 if (i + 2 * j) % 5 < 3 and i + j else 1):  # ears: a string of grain bowed over from the tip of a tall leaf
            t = T[k * 2] - UP * .035; d = unit((t - c) * A(1, 0, 1)); d = unit(d + unit(np.cross(d, UP)) * rnd.uniform(-.9, .9)); s = unit(np.cross(d, UP)) * .024; g = GOLD * rnd.uniform(.85, 1.12)
            two(p, [t, t + d * .075 + UP * .02 + s, t + d * .165 - UP * rnd.uniform(.17, .23), t + d * .06 - UP * .02 - s], [LEAF * .8 + g * .3, g, g * 1.1, g * .8], .85)
    return p

def rice_far():
    """the same clumps with three broad leaves and a lid; one tip in three is gold and hangs, for the ears"""
    rnd, p = random.Random(7), Field()
    for i, j, x, z in SPOTS:
        c = A(x + rnd.uniform(-.05, .05), 0, z + rnd.uniform(-.05, .05)); g = p.group(); a0 = rnd.uniform(0, 6.28); tone = rnd.uniform(.88, 1.12)
        N = [c + around(a0 + 2.094 * (k + .5)) * .15 + UP * .33 for k in range(3)]; F = c
        for k in range(3):
            ear = k == 0; t = c + around(a0 + 2.094 * k + rnd.uniform(-.25, .25)) * ((.24, .16, .27)[k]) + UP * ((.50, .61, .46)[k] + rnd.uniform(-.03, .03)); K = GOLD * .9 if ear else TIP * tone; o = around(a0 + 2.094 * k)
            for P in ((F, N[k - 1], t), (F, t, N[k])): p.tri(*P, g, [LOW * 1.5 if v is F else K if v is t else LEAF * .8 * tone for v in P], o)
        p.tri(*N, None, [LEAF * .6] * 3, UP)
    return p

if __name__ == '__main__':
    for name, f in (('rice_patch_mid', rice_mid), ('rice_patch_far', rice_far)):
        p = f(); print('stretch', fit(p, *box(f'{sys.argv[1]}/{name}.glb'), False).round(3), end=' '); save(name, p)
