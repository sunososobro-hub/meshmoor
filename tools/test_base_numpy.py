import math, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try: import numpy as np, scipy
except ImportError: np = None                             # a machine without them can still run the other tests
if np: from base import baking, paint, shape

@unittest.skipIf(np is None, 'needs numpy and scipy')
class Paint(unittest.TestCase):
    def test_noise_repeats_with_the_seed_and_has_spread_one(self):
        a, b = (paint.noise(np.random.default_rng(3), 64, 96, (2, 5)) for _ in 'ab')
        self.assertTrue((a == b).all()); self.assertEqual(a.shape, (64, 96)); self.assertAlmostEqual(a.std(), 1, 6)
    def test_noise_joins_up_at_the_edges(self):
        a = paint.noise(np.random.default_rng(3), 64, 64, 6); self.assertLess(abs(a[0] - a[-1]).max(), .6)
    def test_step(self):
        self.assertEqual([float(paint.step(1, 3, x)) for x in (0, 1, 2, 3, 9)], [0, 0, .5, 1, 1]); self.assertEqual(float(paint.step(3, 1, 0)), 1)
    def test_a_flat_height_points_up_and_a_slope_leans_away(self):
        self.assertTrue((paint.normals(np.zeros((4, 4)), 1.) == [0, 0, 1]).all())
        n = paint.normals(np.tile(np.arange(4.), (4, 1)), 1.)[2, 2]; np.testing.assert_allclose(n, [-math.sqrt(.5), 0, math.sqrt(.5)])
    def test_colour_there_and_back(self):
        c = np.linspace(0, 1, 33); np.testing.assert_allclose(paint.to_srgb(paint.to_linear(c)), c, atol=1e-6); self.assertAlmostEqual(float(paint.to_linear(np.array(.5))), .214041, 5)

@unittest.skipIf(np is None, 'needs numpy and scipy')
class Shape(unittest.TestCase):
    AX = np.array([[1., 0, 0], [0, 0, 1.]]) if np else None
    def circle(self, a): return np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    def test_ring_orders_loose_points_and_sees_the_hole(self):
        a = np.linspace(0, 2 * np.pi, 24, endpoint=False); np.random.default_rng(0).shuffle(a)
        Q, shut = shape.ring(self.circle(a), np.zeros(3), self.AX); self.assertTrue(shut); self.assertTrue((Q[0] == Q[-1]).all()); self.assertLess(np.linalg.norm(np.diff(Q, axis=0), axis=1).max(), .3)
        Q, shut = shape.ring(self.circle(a[a < 4]), np.zeros(3), self.AX); self.assertFalse(shut); self.assertLess(np.linalg.norm(np.diff(Q, axis=0), axis=1).max(), .3)
    def test_even(self):
        Q, L = shape.even(np.array([[0., 0, 0], [1, 0, 0], [4, 0, 0]]), 5); self.assertEqual(L, 4); np.testing.assert_allclose(Q[:, 0], [0, 1, 2, 3, 4])
    def test_relax_keeps_open_ends_and_closed_seams(self):
        Q = np.random.default_rng(1).random((9, 3)); R = shape.relax(Q, False); self.assertTrue((R[[0, -1]] == Q[[0, -1]]).all())
        Q[-1] = Q[0]; R = shape.relax(Q, True); self.assertTrue((R[0] == R[-1]).all())
    def test_a_tube_faces_out(self):
        c = self.circle(np.linspace(0, 2 * np.pi, 13)); V, N, F = shape.sheet(np.stack([c, c + [0, 1, 0]]), np.array([0, .5, 0])); N, F = shape.facing(V, N, F)
        g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); m = V[F].mean(1) * [1, 0, 1]
        self.assertEqual(len(F), 24); self.assertTrue(((g * m).sum(1) > 0).all()); np.testing.assert_allclose(N[0], N[12], atol=1e-9)
    def test_faces_without_area_are_dropped(self):
        V = np.array([[0., 0, 0], [1, 0, 0], [0, 1, 0], [2, 0, 0]]); N, F = shape.facing(V, np.tile([0., 0, -1], (4, 1)), np.array([[0, 1, 2], [0, 1, 3]])); self.assertEqual(F.tolist(), [[2, 1, 0]])

@unittest.skipIf(np is None, 'needs numpy and scipy')
class Baking(unittest.TestCase):
    def test_hemisphere(self):
        D = baking.hemisphere(64); np.testing.assert_allclose(np.linalg.norm(D, axis=1), 1); self.assertTrue((D[:, 2] > 0).all()); self.assertLess(np.abs(D[:, :2].mean(0)).max(), .03)
    def test_pixels_come_top_row_first(self):
        class Image:
            size = (3, 2)
            class pixels:
                @staticmethod
                def foreach_get(A): A[:] = np.arange(24)
        A = baking.pixels(Image); self.assertEqual(A.shape, (2, 3, 4)); self.assertEqual(A[0, 0, 0], 12); self.assertEqual(A[1, 0, 0], 0)
    def test_bgr8(self): self.assertEqual(baking.bgr8(np.array([[[0., .5, 2]]])).tolist(), [[[255, 128, 0]]])

if __name__ == '__main__': unittest.main()
