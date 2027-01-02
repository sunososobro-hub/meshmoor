"""Repeats by real size (#585)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try: import numpy as np
except ImportError: np = None
if np is not None: from base import density, pixels, wrap
try: import scipy
except ImportError: scipy = None

def stem(R, H, sides, width, height, atlas=2048, x0=.1, px=384):
    """a round stem laid out the way the scripts do it: (P, UV, F)"""
    n, m = wrap.tube(2 * np.pi * R, width, height, sides, px); col = wrap.columns(sides, n); P = np.array([[R * np.cos(2 * np.pi * k / sides), y, R * np.sin(2 * np.pi * k / sides)] for y in (0, H) for k, _, _ in col]); U = np.array([[x0 + width / atlas * u, y / m + s * wrap.STEP] for y in (0, H) for _, u, s in col]); c = len(col)
    return P, U, np.array([t for a, b in wrap.quads(sides, n) for t in ((a, b, a + c), (b, b + c, a + c))])

@unittest.skipIf(np is None, 'needs numpy')
class Repeats(unittest.TestCase):
    def test_walls(self): self.assertEqual(wrap.times(4, 1024, 512), 2); self.assertEqual(wrap.times(1, 1024, 512), .5); self.assertEqual(wrap.times(5, 1024, 512, 1), 3); self.assertEqual(wrap.times(.1, 1024, 512, 1), 1); self.assertEqual(wrap.times(5, 1024, 512, 2), 4); self.assertEqual(wrap.times(4, 1024, 512, 1), 2)
    def test_strips(self):
        self.assertEqual([wrap.strips(a, 128, 12, 384) for a in (.3, 1, 1.5, 2, 9)], [2, 4, 6, 6, 12]); self.assertEqual(wrap.strips(1, 128, 3), 0)
    def test_a_stem_is_as_sharp_as_promised(self):
        for R, sides in ((.05, 4), (.12, 8), (.25, 8), (.5, 16)):
            a, low, high = density.triangles(*stem(R, 5, sides, 128, 2048), (2048, 2048)); self.assertGreater(low.min(), 380, R); self.assertLess((high / low).max(), 1.7, R); self.assertEqual(len(a), sides * 2)
    def test_too_few_sides_still_give_the_best_there_is(self):
        a, low, high = density.triangles(*stem(1.2, 5, 12, 128, 2048), (2048, 2048)); self.assertAlmostEqual(low.min(), 128 / (2 * 1.2 * np.sin(np.pi / 12)), 0); self.assertLess((high / low).max(), 1.6)
    def test_a_twig(self):
        part, long = wrap.twig(.1, 128, 2048, 2); self.assertLess(part, .2); self.assertGreaterEqual(2048 / long, 383); self.assertLess(2 * 128 * part / .1 / (2048 / long), 1.6)        # thin: a part of the strip, marks as large as on a thick one
        self.assertEqual(wrap.twig(.3, 128, 2048, 6)[1], 6); self.assertLess(wrap.twig(.3, 128, 2048, 12)[1], 6); self.assertEqual(wrap.twig(2, 128, 2048, 2)[0], 1)
    def test_it_closes(self):
        for sides, n in ((12, 4), (8, 8), (4, 2)):
            c = wrap.columns(sides, n); self.assertEqual(len(c), sides + n); self.assertEqual((c[0][0], c[-1][0]), (0, sides)); self.assertEqual(len(wrap.quads(sides, n)), sides); self.assertEqual(n * wrap.STEP % 1, 0)
            for a, b in wrap.quads(sides, n): self.assertEqual(c[b][0] - c[a][0], 1); self.assertEqual(c[a][2], c[b][2])
    def test_it_stays_in_its_strip(self): U = stem(.3, 5, 8, 128, 2048)[1]; self.assertAlmostEqual(U[:, 0].min(), .1); self.assertAlmostEqual(U[:, 0].max(), .1 + 128 / 2048)

@unittest.skipIf(np is None or scipy is None, 'needs numpy and scipy')
class Pictures(unittest.TestCase):
    def joined(self, a):
        """two strips side by side, the second moved by STEP: where they meet must look like any other place, and so must top and bottom"""
        h, w = a.shape[0], a.shape[1] // 2; s = a[:, :w]; both = np.concatenate([s, np.roll(s, -h // 2, 0)], 1); d = np.abs(np.diff(both, axis=1)).mean(0); return d[w - 1] / np.median(d), pixels.seam(np.repeat(s[..., None], 3, 2) * 255, 'y')
    def test_joins(self):
        r = np.random.default_rng(1).random((64, 32))
        for name, a in (('noise', wrap.noise(256, 48, 3, 2)), ('long marks', wrap.noise(256, 48, 4, 2, stretch=8)), ('cells', wrap.cells(256, 48, 3, 9, 5)[0]), ('joins', wrap.joins(r))):
            x, y = self.joined(a); self.assertLess(x, 1.7, name); self.assertLess(y, pixels.SEAM_LOOK, name); np.testing.assert_allclose(np.roll(np.roll(a, a.shape[1] // 2, 1), a.shape[0] // 2, 0), a, atol=1e-6)
        a = np.random.default_rng(2).random((256, 96)).cumsum(1); self.assertGreater(self.joined(a)[0], 1.7)
    def test_cut(self): a = wrap.noise(64, 16, 1, 1); c = wrap.cut(a, 4); self.assertEqual(c.shape, (64, 24)); np.testing.assert_array_equal(c[:, 4:20], a[:, :16]); np.testing.assert_array_equal(c[:, 20:], a[:, 16:20]); np.testing.assert_array_equal(c[:, :4], a[:, -4:])

if __name__ == '__main__': unittest.main()
