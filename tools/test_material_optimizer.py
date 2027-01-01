"""Run with python3 -m unittest discover -s tools -p test_material_optimizer.py."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import struct
import tempfile
import unittest

from PIL import Image, PngImagePlugin

import bake
from material_optimizer import batches, process, png_pack, supported


def fixture():
    data = bytearray()
    g = dict(asset={'version':'2.0'},scene=0,scenes=[dict(nodes=[0,1])],
             nodes=[],meshes=[],buffers=[{}],bufferViews=[],accessors=[],materials=[])

    def store(raw,kind,component=5126):
        i = len(g['bufferViews'])
        data.extend(bytes(-len(data)%4))
        g['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=len(raw)))
        g['accessors'].append(dict(bufferView=i,count=3,type=kind,componentType=component))
        data.extend(raw)
        return i

    for i in range(2):
        x = 2*i
        pos = store(struct.pack('<9f',x,0,0,x+1,0,0,x,1,0),'VEC3')
        g['accessors'][pos].update(min=[x,0,0],max=[x+1,1,0])
        normal = store(struct.pack('<9f',*([0,0,1]*3)),'VEC3')
        uv = store(struct.pack('<6f',0,0,2,0,0,1),'VEC2')
        ids = store(struct.pack('<3H',0,1,2),'SCALAR',5123)
        g['nodes'].append(dict(mesh=i,name=f'part{i}'))
        g['materials'].append(dict(name=f'tint{i}',pbrMetallicRoughness=dict(baseColorFactor=[i,0,1,1])))
        attrs = dict(POSITION=pos,NORMAL=normal,TEXCOORD_0=uv)
        g['meshes'].append(dict(primitives=[dict(material=i,attributes=attrs,indices=ids)]))
    g['buffers'][0]['byteLength'] = len(data)
    return g,data


class Materials(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.src = Path(temp.name)/'original.glb'
        self.dst = self.src.with_name('copy.glb')
        self.g,self.bin = fixture()
        self.src.write_bytes(bake.encode(self.g,self.bin))

    def test_static_opt_in(self):
        raw = self.src.read_bytes()
        self.assertEqual(process(self.src,self.dst)['status'],'original')
        self.assertFalse(self.dst.exists())
        r = process(self.src,self.dst,True)
        self.assertEqual(r['after']['primitives'],1)
        self.assertEqual(r['after']['geometry_bytes'],204)
        self.assertEqual(bake.tri_positions(self.src),bake.tri_positions(self.dst))
        self.assertEqual(self.src.read_bytes(),raw)
        g,b = bake.parse(self.dst)
        attrs = g['meshes'][0]['primitives'][0]['attributes']
        self.assertEqual(bake.read_acc(g,b,attrs['TEXCOORD_0'])[0],[(0,0),(2,0),(0,1)]*2)
        self.assertEqual(bake.read_acc(g,b,attrs['COLOR_0'])[0],
                         [(0,0,65535,65535)]*3+[(65535,0,65535,65535)]*3)
        with self.assertRaises(FileExistsError):
            process(self.src,self.dst,True)

    def test_unsafe(self):
        g = self.g
        for extra in (dict(animations=[{}]),dict(skins=[{}]),dict(extensionsUsed=['KHR_draco_mesh_compression'])):
            self.assertIsNotNone(supported(dict(g,**extra)))
        g['materials'][0]['alphaMode'] = 'BLEND'
        self.assertEqual(supported(g),'transparent')
        g['accessors'][0]['sparse'] = {}
        self.assertEqual(supported(g),'sparse')

    def test_material_and_node_boundaries(self):
        for key,value in [('roughnessFactor',0.7),('baseColorTexture',{'index':0})]:
            g = deepcopy(self.g)
            g['materials'][0]['pbrMetallicRoughness'][key] = value
            self.assertFalse(list(batches(g,True)))
        for change in (dict(translation=[1,0,0]),dict(mesh=1),dict(extras={'role':'door'})):
            g = deepcopy(self.g)
            g['nodes'][0].update(change)
            self.assertFalse(list(batches(g,True)))

    def test_default_same_material(self):
        g = self.g
        p = g['meshes'].pop()['primitives'][0]
        p['material'] = 0
        g['meshes'][0]['primitives'].append(p)
        del g['nodes'][1]['mesh']
        self.src.write_bytes(bake.encode(g,self.bin))
        self.assertEqual(process(self.src,self.dst)['after']['primitives'],1)
        after,_ = bake.parse(self.dst)
        self.assertEqual(after['nodes'],g['nodes'])
        self.assertEqual(after['materials'],g['materials'][:1])
        self.assertNotIn('extensionsRequired',after)

    def test_png(self):
        buf = BytesIO()
        im = Image.new('RGBA',(64,64),(2,7,8,57))
        meta = PngImagePlugin.PngInfo()
        meta.add_text('note','keep')
        im.save(buf,format='PNG',compress_level=0,pnginfo=meta)
        packed = png_pack(buf.getvalue())
        self.assertLess(len(packed),len(buf.getvalue()))
        with Image.open(BytesIO(packed)) as check:
            self.assertEqual(check.info['note'],'keep')
            self.assertEqual(check.tobytes(),im.tobytes())
        self.assertEqual(png_pack(b'other'),b'other')


if __name__ == '__main__':
    unittest.main()
