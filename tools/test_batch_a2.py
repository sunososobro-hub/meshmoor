"""Regression coverage for batch A2 safety gates."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from copy import deepcopy

import bake
from test_material_optimizer import fixture
sys.path.insert(0,str(Path(__file__).resolve().parent/'optimizer'))
from batch_a2 import verify_batches, strip_layout, STATIC, INTERACTIVE
import material_optimizer as a2

class A2Batch(unittest.TestCase):
    def test_corner_check_rejects_changed_uv(self):
        g,b=fixture()
        with TemporaryDirectory() as tmp:
            a=Path(tmp)/'source.glb';z=Path(tmp)/'target.glb'
            a.write_bytes(bake.encode(g,b))
            r=a2.process(a,z,True);self.assertEqual(r['status'],'candidate')
            h,c=bake.parse(z)
            verify_batches(g,b,h,c,r['batches'])
            p=h['meshes'][0]['primitives'][0]
            acc=h['accessors'][p['attributes']['TEXCOORD_0']]
            start=h['bufferViews'][acc['bufferView']].get('byteOffset',0)
            c=bytearray(c);c[start:start+4]=bytes([0,0,128,63])
            with self.assertRaises(AssertionError):verify_batches(g,b,h,c,r['batches'])

    def test_layout_does_not_hide_material_change(self):
        g,b=fixture();h=deepcopy(g)
        h['bufferViews'][0]['byteOffset']=999;h['buffers'][0]['byteLength']+=999
        self.assertEqual(strip_layout(g),strip_layout(h))
        h['materials'][0]['name']='replaced'
        self.assertNotEqual(strip_layout(g),strip_layout(h))

    def test_static_list_excludes_movable_categories(self):
        self.assertEqual(len(STATIC),9)
        for s in STATIC:self.assertNotIn(Path(s).parts[3],INTERACTIVE)

if __name__=='__main__':unittest.main()
