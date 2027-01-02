"""The baker against light one can work out on paper, and the second UV: nothing overlaps, nothing is stretched. Runs without numba (slowly, so the scenes are tiny)."""
import math, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
try: import numpy as np
except ImportError: np = None
if np is not None: from base import lightmap as lm

def square(c, u, v):
    """two triangles; faces u x v"""
    c, u, v = (np.array(a, float) for a in (c, u, v)); a, b, d, e = c - u - v, c + u - v, c + u + v, c - u + v; return np.array([[a, b, d], [a, d, e]])
def cube(r, out=True):
    f = [square(n * r, np.roll(n, 1) * r, np.cross(n, np.roll(n, 1)) * r) for n in np.concatenate([np.eye(3), -np.eye(3)])]; P = np.concatenate(f); return P if out else P[:, ::-1]
NO_SKY = np.zeros(9); NO_LAMP = np.zeros((0, 19))
def lamp(kind, at=(0, 0, 0), way=(0, 1, 0), u=(0, 0, 0), v=(0, 0, 0), color=(1, 1, 1), r=0, edge=-1, full=-1): return np.array([[kind, *at, *way, *u, *v, *color, r, edge, full]], float)

@unittest.skipIf(np is None, 'numpy')
class Light(unittest.TestCase):
    def bake(self, P, sets, px=3, albedo=0., emits=None, shown=None, **o):
        """every square gets px x px texels, side by side"""
        n = len(P) // 2; W = np.full((len(P), 3, 2), -1.)
        for q in range(n if shown is None else shown): x = q * (px + 2) + 1.5; W[2 * q] = [[x, 1.5], [x + px - 1, 1.5], [x + px - 1, px + .5]]; W[2 * q + 1] = [[x, 1.5], [x + px - 1, px + .5], [x, px + .5]]
        N = np.repeat(lm.facing(P)[0][:, None], 3, 1); z = np.zeros(len(P), bool); o = {'samples': 64, 'sky_samples': 64, 'soft': 16, 'even': 0, 'edge': 0, **o}
        return lm.light(P, N, W, (px + 2, n * (px + 2)), np.full((len(P), 3), albedo), emits or {}, z, z, sets, **o)
    floor = staticmethod(lambda: square((0, 0, 0), (0, 0, 1), (1, 0, 0)))
    def test_a_sun_gives_its_strength_times_the_cosine(self):
        a = math.radians(60); E, _ = self.bake(self.floor(), {'d': (NO_SKY, lamp(lm.SUN, way=(math.sin(a), math.cos(a), 0), color=(3, 2, 1)))}); np.testing.assert_allclose(E['d'][2, 2], [1.5, 1, .5], rtol=1e-6)
    def test_a_sky_gives_an_open_floor_all_of_it(self):
        E, _ = self.bake(self.floor(), {'d': (np.array([.5] * 6 + [9] * 3), NO_LAMP)}); np.testing.assert_allclose(E['d'], .5, rtol=1e-6)
    def test_a_lamp_in_candela(self):
        E, _ = self.bake(self.floor(), {'d': (NO_SKY, lamp(lm.POINT, at=(0, 2, 0), color=(8, 8, 8)))}); self.assertAlmostEqual(E['d'][2, 2, 0], 2, delta=.01)
    def test_a_spot_is_dark_outside(self):
        L = lambda way: lamp(lm.SPOT, at=(0, 2, 0), way=way, color=(8, 8, 8), edge=.9, full=.95); self.assertAlmostEqual(self.bake(self.floor(), {'d': (NO_SKY, L((0, -1, 0)))})[0]['d'][2, 2, 0], 2, delta=.01); self.assertEqual(self.bake(self.floor(), {'d': (NO_SKY, L((1, 0, 0)))})[0]['d'].max(), 0)
    def test_a_panel_like_the_formula(self):
        # straight under the middle of a square panel: 4 times the corner formula
        a = .5 / 1.; k = a / math.sqrt(1 + a * a); want = 4 * .5 * 2 * k * math.atan(k); E, _ = self.bake(self.floor(), {'d': (NO_SKY, lamp(lm.PANEL, at=(0, 1, 0), way=(0, -1, 0), u=(.5, 0, 0), v=(0, 0, .5)))}, soft=400); self.assertAlmostEqual(E['d'][2, 2, 0], want, delta=want * .02)
    def test_light_goes_round_a_closed_box(self):
        # every wall glows with 1 and throws half back: 1 + 1/2 + 1/4 ... = 2, times pi
        P = cube(1, False); E, tell = self.bake(P, {'d': (NO_SKY, NO_LAMP)}, albedo=.5, emits={'d': np.ones((len(P), 3))}, bounces=30); np.testing.assert_allclose(E['d'], 2 * math.pi, rtol=.03); self.assertEqual(tell['buried'], 0)
    def test_a_roof_keeps_the_sun_and_sky_out(self):
        P = np.concatenate([self.floor(), square((0, .1, 0), (20, 0, 0), (0, 0, 20))]); E, _ = self.bake(P, {'d': (np.ones(9), lamp(lm.SUN, color=(3, 3, 3)))}, shown=1); self.assertLess(E['d'][2, 2].max(), .02)
    def test_a_lamp_with_a_size_has_a_soft_edge(self):
        half = square((-10, 1, 0), (10, 0, 0), (0, 0, 10)); P = np.concatenate([self.floor(), half]); got = [self.bake(P, {'d': (NO_SKY, lamp(lm.SUN, r=r))}, shown=1, px=9)[0]['d'][1:10, 5, 0] for r in (0, .4)]
        self.assertTrue(set(np.round(got[0], 6)) == {0, 1}, got[0]); self.assertEqual(((got[1] > .05) & (got[1] < .95)).sum(), 3)     # .8 m wide, a texel is .25 m
    def test_what_is_buried_takes_its_neighbours(self):
        P = np.concatenate([self.floor(), cube(.4) + [.9, 0, 0]]); E, tell = self.bake(P, {'d': (np.ones(9), NO_LAMP)}, shown=1, px=9); self.assertGreater(tell['buried'], 3); self.assertGreater(E['d'][1:10, 1:10].min(), .2)
    def test_the_same_twice(self):
        s = {'d': (np.ones(9), lamp(lm.SUN, r=.1))}; P = np.concatenate([self.floor(), cube(.2) + [0, .2, 0]]); np.testing.assert_array_equal(self.bake(P, s)[0]['d'], self.bake(P, s)[0]['d'])

@unittest.skipIf(np is None, 'numpy')
class SecondUV(unittest.TestCase):
    def test_a_cube_is_six_flat_pieces(self):
        P = cube(1); of, k = lm.charts(P); self.assertEqual(k, 6)
        for c in range(k): F = lm.flatten(P[of == c]); a, b = F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]; self.assertAlmostEqual(abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2, 4, places=6)
    def test_packed_things_do_not_overlap(self):
        s = np.random.default_rng(1).integers(1, 30, (200, 2)); at, h = lm.pack(s, 128); grid = np.zeros((h, 128), int)
        for (x, y), (w, d) in zip(at, s): self.assertLessEqual(x + w, 128); grid[y:y + d, x:x + w] += 1
        self.assertEqual(grid.max(), 1); self.assertGreater(grid.mean(), .8); self.assertEqual(lm.pack([[9, 1]], 8), (None, None))

if __name__ == '__main__': unittest.main()
