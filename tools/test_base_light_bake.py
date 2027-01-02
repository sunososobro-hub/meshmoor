"""The whole tool on a small scene: what it writes into the glb, that the shape stays, that copies of one mesh get places of their own, that moving things are left out."""
import json, os, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + '/tools')
try: import numpy as np, PIL
except ImportError: np = None
if np is not None: import light_bake as lb; from base import glb

def scene(path):
    """a floor, two copies of a box standing on it and a door, each corner its own"""
    data, views, acc = bytearray(), [], []
    def put(v, kind, comp): data.extend(b'\0' * (-len(data) % 4)); views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': v.nbytes}); data.extend(v.tobytes()); acc.append({'bufferView': len(views) - 1, 'componentType': comp, 'count': len(v), 'type': kind, 'min': v.min(0).tolist(), 'max': v.max(0).tolist()}); return len(acc) - 1
    def mesh(c, r, sides): 
        P, N, I = [], [], []
        for a, s in sides:
            n = np.eye(3)[a] * s; u = np.roll(n, 1); v = np.cross(n, u); q = [(n + i * u + k * v) * r + c for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; b = len(P); P += q; N += [n] * 4; I += [b, b + 1, b + 2, b, b + 2, b + 3]
        return {'primitives': [{'attributes': {'POSITION': put(np.array(P, '<f4'), 'VEC3', 5126), 'NORMAL': put(np.array(N, '<f4'), 'VEC3', 5126)}, 'indices': put(np.array(I, '<u2')[:, None], 'SCALAR', 5123), 'material': 0}]}
    box = [(a, s) for a in range(3) for s in (-1, 1) if (a, s) != (1, -1)]
    meshes = [mesh([0, 0, 0], np.array([2, 1e-9, 2]), [(1, 1)]), mesh([0, .5, 0], np.array([.3, .5, .3]), box)]
    glb.save(path, {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0, 1, 2, 3]}], 'materials': [{'name': 'M', 'pbrMetallicRoughness': {'baseColorFactor': [.5, .5, .5, 1]}}], 'meshes': meshes,
        'nodes': [{'name': 'floor', 'mesh': 0}, {'name': 'a', 'mesh': 1, 'translation': [-1, 0, 0]}, {'name': 'b', 'mesh': 1, 'translation': [1, 0, 0], 'scale': [1, .5, 1]}, {'name': 'door_1', 'mesh': 1, 'translation': [0, 3, 0]}], 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(data)}]}, bytes(data))

@unittest.skipIf(np is None, 'numpy and pillow')
class Whole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory(); scene(cls.dir.name + '/raw.glb')
        cls.job = {'in': 'raw.glb', 'out': 'out.glb', 'size': 24, 'samples': 6, 'sky_samples': 6, 'soft': 2, 'bounces': 2, 'skip': ['door*'], 'sets': {'day': {'sky': {k: (1, 1, 1) for k in ('top', 'horizon', 'below')}, 'lights': [{'kind': 'sun', 'to': (0, 1, 0), 'intensity': 2}]}, 'dark': {}}}
        cls.tell, cls.E = lb.bake(cls.job, cls.dir.name, say=lambda *a: None); cls.j, cls.b = glb.load(cls.dir.name + '/out.glb'); cls.raw = glb.load(cls.dir.name + '/raw.glb')
    @classmethod
    def tearDownClass(cls): cls.dir.cleanup()
    def corners(self, j, b, m): p = j['meshes'][m]['primitives'][0]; return lb.real(j, b, p['attributes']['POSITION'])[lb.read(j, b, p['indices'])[:, 0]]
    def test_the_file_says_what_is_in_it(self):
        d = self.j['scenes'][0]['extras']['bakedLight']; self.assertEqual(d['size'], 24); self.assertEqual(set(d['sets']), {'day', 'dark'}); self.assertEqual(d['sets']['day']['file'], 'out_day.webp')
        from PIL import Image; im = Image.open(self.dir.name + '/out_day.webp'); self.assertEqual(im.size, (24, 24)); im.close(); self.assertAlmostEqual(d['sets']['day']['scale'], float(self.E['day'].max()), delta=.3); self.assertEqual(self.E['dark'].max(), 0)
    def test_the_shape_stays(self):
        for m in (0, 1): np.testing.assert_array_equal(self.corners(*self.raw, m), self.corners(self.j, self.b, m))
    def test_copies_have_places_of_their_own_and_a_door_none(self):
        r = {n['name']: n['extras']['baked'] for n in self.j['nodes']}; self.assertEqual(r['door_1'], 0); a, b = np.array(r['a']), np.array(r['b']); np.testing.assert_allclose(a[:2], b[:2]); self.assertTrue((abs(a[2:] - b[2:]) >= a[:2] - 1e-6).any(), (a, b))
        for v in (a, b): self.assertTrue((v[:2] + v[2:] <= 1 + 1e-6).all())
    def test_the_top_of_a_box_is_in_the_sun_and_its_foot_is_not(self):
        # read as a game would: the second UV times the node's place
        p = self.j['meshes'][1]['primitives'][0]; uv = lb.real(self.j, self.b, p['attributes']['TEXCOORD_1']); N = lb.real(self.j, self.b, p['attributes']['NORMAL']); r = next(n['extras']['baked'] for n in self.j['nodes'] if n['name'] == 'a'); e = self.E['day'][..., 0]
        at = lambda k: (lambda q: e[int(q[1] * 24), int(q[0] * 24)])(uv[k].mean(0) * r[:2] + r[2:]); self.assertGreater(at(N[:, 1] > .9), 2); self.assertLess(at(N[:, 0] > .9), 1.5)
    def test_mistakes_are_named(self):
        for more, word in (({'sise': 5}, 'sise'), ({'out': 'raw.glb'}, 'write over'), ({'sets': {'day': {'lights': [{'kind': 'laser'}]}}}, 'laser'), ({'size': 4}, 'do not fit')): self.assertRaisesRegex(SystemExit, word, lb.bake, {**self.job, **more}, self.dir.name, lambda *a: None)

if __name__ == '__main__': unittest.main()
