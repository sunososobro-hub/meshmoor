"""The blur gate (#586). Every change that is let through has a twin that must be red."""
import contextlib, io, json, os, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import glb
try:
    import numpy as np
    from PIL import Image
    import density_gate
except ImportError: np = None

def picture(size):
    b = io.BytesIO(); Image.fromarray(np.random.default_rng(1).integers(0, 255, (size, size, 3), np.uint8)).save(b, 'PNG'); return b.getvalue()

def soft_picture(size):
    """a quarter of the size, blown up: the file says more than it holds"""
    b = io.BytesIO(); Image.open(io.BytesIO(picture(size // 4))).resize((size, size), Image.BICUBIC).save(b, 'PNG'); return b.getvalue()

def model(*materials, size=256, paint=picture):
    """materials: (name, metres wide, metres high[, UV repeats]); each is one standing wall with the same picture"""
    png = glb.pad(paint(size)); data = png; views = [{'buffer': 0, 'byteOffset': 0, 'byteLength': len(png)}]; acc, prims, mats = [], [], []
    def add(a, kind, comp):
        nonlocal data
        views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': a.nbytes}); data += glb.pad(a.tobytes())
        acc.append({'bufferView': len(views) - 1, 'componentType': comp, 'count': len(a), 'type': kind}); return len(acc) - 1
    for i, (name, w, h, *rep) in enumerate(materials):
        u = rep[0] if rep else 1
        P = add(np.array([[0, 0, i], [w, 0, i], [w, h, i], [0, h, i]], '<f4'), 'VEC3', 5126); T = add(np.array([[0, 0], [u, 0], [u, u], [0, u]], '<f4'), 'VEC2', 5126)
        F = add(np.array([0, 1, 2, 0, 2, 3], '<u2'), 'SCALAR', 5123)
        prims.append({'attributes': {'POSITION': P, 'TEXCOORD_0': T}, 'indices': F, 'material': i}); mats.append({'name': name, 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}}})
    j = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}], 'meshes': [{'primitives': prims}], 'materials': mats,
         'textures': [{'source': 0}], 'images': [{'bufferView': 0, 'mimeType': 'image/png'}], 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(data)}]}
    return glb.pack(j, data)

SHARP, BLUR = ('wall', .5, .5), ('wall', 2, 2)          # 256 px on half a metre = 512 px/m, on two metres = 128
A, B = 'styles/x/a.glb', 'styles/x/b.glb'

@unittest.skipIf(np is None, 'needs numpy and pillow')
class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = self.tmp.name; self.git('init', '-q')
        self.put(A, model(BLUR)); self.put('styles/x/other.glb', model(SHARP)); self.git('add', '-A'); self.git('commit', '-qm', 'base'); self.base = self.git('rev-parse', 'HEAD').strip()
    def tearDown(self): self.tmp.cleanup()
    def git(self, *a): return subprocess.run(['git', '-C', self.root, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], check=True, capture_output=True, text=True).stdout
    def put(self, path, data):
        p = os.path.join(self.root, path); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f: f.write(data)
    def red(self): return sorted((r['file'], density_gate.name(r)) for r, _ in density_gate.run(self.root, self.base)[0])
    def code(self, *a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): c = density_gate.main(['--root', self.root, '--base', self.base, *a])
        return c, out.getvalue()
    def test_new_blurred_model(self):
        self.put(B, model(BLUR)); self.assertEqual(self.red(), [(B, 'wall')]); c, text = self.code(); self.assertEqual(c, 1)
        for word in (B, 'wall', '128 px/m', '256', '多鋪', '登錄例外'): self.assertIn(word, text)
        self.assertEqual(self.code('--dry-run')[0], 0)
    def test_new_sharp_model(self): self.put(B, model(SHARP)); self.assertEqual((self.red(), self.code()[0]), ([], 0))
    def test_pulled(self): self.put(B, model(('wall', 1, .2))); self.assertEqual(self.red(), [(B, 'wall')]); self.assertIn('拉長 5.00 倍', self.code()[1])
    def test_measuring_error(self):
        self.put(B, model(('wall', 256 / 255.7, 256 / 255.7))); self.assertEqual(self.red(), [])
        self.put(B, model(('wall', 256 / 255, 256 / 255))); self.assertEqual(self.red(), [(B, 'wall')])
        self.put(B, model(('wall', 1, 1 / 2.04))); self.assertEqual(self.red(), [])
        self.put(B, model(('wall', 1, 1 / 2.2))); self.assertEqual(self.red(), [(B, 'wall')])
    def test_pulled_but_sharp_is_only_listed(self):
        self.put(B, model(('wall', .9, .3), size=512)); self.assertEqual(self.red(), []); c, text = self.code(); self.assertEqual(c, 0); self.assertIn('只是拉長', text)
        self.put(B, model(('wall', 1.8, .6), size=512)); self.assertEqual(self.red(), [(B, 'wall')])
        self.put(B, model(('wall', .9, .3), size=512)); self.assertEqual(self.code('--safe', '1000')[0], 1)
    def test_small_area_is_only_listed(self):
        self.put(B, model(('wall', .3, .3), size=32)); self.assertEqual(self.red(), []); c, text = self.code(); self.assertEqual(c, 0); self.assertIn('0.090 m²', text)
        self.assertEqual(self.code('--min-area', '0')[0], 1)
        self.put(B, model(('wall', .35, .35), size=32)); self.assertEqual(self.red(), [(B, 'wall')])
    def test_untouched_old_one(self): self.put(B, model(SHARP)); self.assertEqual(self.red(), [])
    def test_changed_but_no_worse(self): self.put(A, model(BLUR, ('new', .5, .5))); self.assertEqual(self.red(), [])
    def test_changed_and_blurrier(self): self.put(A, model(('wall', 4, 4))); self.assertEqual(self.red(), [(A, 'wall')])
    def test_smaller_picture(self): self.put(A, model(BLUR, size=128)); self.assertEqual(self.red(), [(A, 'wall')])
    def test_more_of_the_same_blur(self): self.put(A, model(BLUR, ('more', 2, 2))); self.assertEqual(len(self.red()), 1)
    def test_renamed_and_moved(self):
        os.makedirs(os.path.join(self.root, 'styles/y')); os.rename(os.path.join(self.root, A), os.path.join(self.root, 'styles/y/c.glb')); self.assertEqual(self.red(), [])
        self.put('styles/y/c.glb', model(('renamed', 4, 4))); self.assertEqual(self.red(), [('styles/y/c.glb', 'renamed')])
    def test_a_copy_is_new(self): self.put(B, model(BLUR)); self.assertEqual(self.red(), [(B, 'wall')])
    def test_split_material(self):
        self.put(A, model(('left', 2, 2), ('right', .5, .5))); self.assertEqual(self.red(), [])
        self.put(A, model(('left', 4, 4), ('right', .5, .5))); self.assertEqual(self.red(), [(A, 'left')])
    def test_soft_picture_is_only_listed(self):
        self.put(B, model(('wall', 1, 1), size=512, paint=soft_picture)); self.assertEqual(self.red(), []); c, text = self.code(); self.assertEqual(c, 0); self.assertIn('待看', text)
    def test_listing_never_stops_anything(self):
        self.base = 'f' * 40; self.assertEqual(self.code('--dry-run')[0], 0)
        with self.assertRaises(subprocess.CalledProcessError): self.code()
    def test_registered_exception(self):
        self.put(B, model(BLUR)); e = {'file': B, 'material': 'wall', 'why': '只在天花板'}
        self.assertIn(json.dumps(dict(e, why='')), self.code()[1])          # the red line hands over the entry to paste
        self.put('tools/pbr/blur_ok.json', json.dumps([e]).encode()); self.assertEqual((self.red(), self.code()[0]), ([], 0)); self.assertIn('只在天花板', self.code()[1])
        self.put('tools/pbr/blur_ok.json', json.dumps([dict(e, why=' ')]).encode()); self.assertEqual(self.red(), [(B, 'wall')])
    def test_far_and_phone_copies(self):
        for p in ('styles/x/b_far.glb', 'phone/styles/x/a.glb', 'styles/x/a_mid.glb'): self.put(p, model(('wall', 4, 4)))
        self.assertEqual(self.red(), [])

if __name__ == '__main__': unittest.main()
