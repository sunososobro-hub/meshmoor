"""Regression tests for the A2 admission bake."""
import tempfile
from pathlib import Path
import unittest
import bake
from test_material_optimizer import fixture
from optimizer.finalize_a2 import bake_aligned, verify

class Admission(unittest.TestCase):
    def test_pack_keeps_uv_and_positions(self):
        g,b=fixture()
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'a.glb'; z=Path(d)/'z.glb'; zz=Path(d)/'zz.glb'
            a.write_bytes(bake.encode(g,b))
            self.assertEqual(bake_aligned(a,z),2);verify(a,z)
            h,c=bake.parse(z)
            self.assertIn('KHR_mesh_quantization',h['extensionsRequired'])
            for m in h['meshes']:
                i=m['primitives'][0]['attributes']['NORMAL'];acc=h['accessors'][i]
                self.assertEqual(acc['componentType'],5120)
                self.assertEqual(h['bufferViews'][acc['bufferView']]['byteStride'],4)
            self.assertEqual(bake_aligned(z,zz),0);verify(z,zz)
            self.assertEqual(zz.read_bytes(),z.read_bytes())
    def test_animated_rejected(self):
        g,b=fixture();g['animations']=[{}]
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'a.glb';z=Path(d)/'z.glb';a.write_bytes(bake.encode(g,b))
            with self.assertRaises(ValueError):bake_aligned(a,z)
            self.assertFalse(z.exists())
if __name__=='__main__':unittest.main()
