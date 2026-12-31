import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try: import numpy as np
except ImportError: np = None                             # a machine without it can still run the other tests
if np: from base import glb, lowpoly, mesh

@unittest.skipIf(np is None, 'needs numpy')
class LowPoly(unittest.TestCase):
    def test_kit_keeps_one_mesh_per_part_and_colour(self):
        K = lowpoly.Kit(); K.tube(('body', 1), [(0, 0, 0), (0, 1, 0)], .1); K.blob(('body', 2), (0, 0, 0), .5)
        self.assertEqual(sorted(K.m), [('body', 1), ('body', 2)]); self.assertIsInstance(K.m[('body', 1)], mesh.Mesh)
    def test_a_saved_box_is_a_whole_glb_that_read_understands(self):
        m = mesh.Mesh(); m.box((0, 0, 0), (1, 2, 3))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'b.glb'); m.save(p, 'b'); j = lowpoly.read(p); self.assertEqual(j, glb.load(p)[0])
        self.assertEqual(j['accessors'][0]['count'], 24); self.assertEqual(j['accessors'][0]['max'], [.5, 1, 1.5])
    def test_weld_joins_only_corners_with_nearly_the_same_normal(self):
        v = np.array([[0, 0, 0, 0, 1, 0, 0, 0], [0, 0, 0, 0, 1, 0, 1, 1], [0, 0, 0, 1, 0, 0, 0, 0]], np.float32)
        out, i = lowpoly.weld(v, np.array([0, 1, 2])); self.assertEqual(len(out), 2); self.assertEqual(list(i), [0, 0, 1])

if __name__ == '__main__': unittest.main()
