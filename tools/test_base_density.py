"""Pixels per metre (#583). Every test that lets a good surface through has a twin that must be caught."""
import contextlib, csv, io, json, math, os, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import glb
try: import numpy as np
except ImportError: np = None
if np is not None:
    from base import density
    import density_check
try: from PIL import Image
except ImportError: Image = None

F = [[0, 1, 2], [0, 2, 3]]
def plane(w=1., h=1., u=1., v=1., y=0., at=(0., 0.)):
    """standing w x h metres, the picture laid u times across and v times up"""
    P = np.array([[0, y, 0], [w, y, 0], [w, y + h, 0], [0, y + h, 0]], float); return P, np.array([[0, 0], [u, 0], [u, v], [0, v]], float) + at
def turn(P, a):
    c, s = math.cos(a), math.sin(a); return P @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, s, c], [0, -c, s]])

@unittest.skipIf(np is None, 'needs numpy')
class Triangles(unittest.TestCase):
    def close(self, got, *want):
        for g, w in zip(got, want): np.testing.assert_allclose(g, w, rtol=1e-6)
    def test_a_plane_of_known_size(self):
        self.close(density.triangles(*plane(), F, (1024, 1024)), [.5, .5], [1024] * 2, [1024] * 2); self.close(density.triangles(*plane(2, 2), F, (1024, 1024)), [2, 2], [512] * 2, [512] * 2)
        self.close(density.triangles(*plane(2, 1), F, (1024, 512)), [1, 1], [512] * 2, [512] * 2)                # a picture that is not square
    def test_pulled_one_way_only(self):
        for p in (plane(4, 1), plane(1, 4), plane(1, 1, u=.25), plane(1, 1, v=.25)): self.close(density.triangles(*p, F, (1024, 1024))[1:], [256] * 2, [1024] * 2)
    def test_however_it_is_turned(self):
        P, U = plane(4, 1); c, s = math.cos(.7), math.sin(.7); self.close(density.triangles(turn(P, .4), U @ [[c, -s], [s, c]], F, (1024, 1024)), [2, 2], [256] * 2, [1024] * 2)
        self.close(density.triangles(P, U, [[2, 0, 1], [3, 0, 2]], (1024, 1024))[1:], [256] * 2, [1024] * 2)
    def test_pulled_along_the_diagonal(self):
        """the edges have the same scale, only the matrix sees it"""
        P = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], float); U = np.array([[0, 0], [1, .6], [.6, 1]]); _, low, high = density.triangles(P, U, [[0, 1, 2]], (100, 100)); self.close((low, high), [40], [160])
    def test_no_area_says_nothing(self):
        P, U = plane(); a, low, high = density.triangles(P, U, [[0, 1, 1], [0, 1, 2]], (64, 64)); self.assertTrue(np.isnan(low[0]) and np.isnan(high[0]) and a[0] == 0); self.assertEqual(low[1], 64)
    def test_within_reach(self):
        P, _ = plane(1, 10); self.assertAlmostEqual(float((density.within(P[:, 1], F, 3) * 5).sum()), 3); self.close([density.within(P[:, 1], F, 10)], [1, 1]); self.close([density.within(P[:, 1], F, 0)], [0, 0])
    def test_normals(self): self.close([density.normals(plane()[0], [[0, 1, 2], [2, 1, 0], [0, 0, 0]])], [[0, 0, 1], [0, 0, -1], [0, 0, 0]])

@unittest.skipIf(np is None, 'needs numpy')
class Pieces(unittest.TestCase):
    def many(self, *parts):
        P, U, T = [], [], []
        for p, u in parts: T += (np.array(F) + 4 * len(P)).tolist(); P.append(p); U.append(u)
        return np.concatenate(P), np.concatenate(U), np.array(T)
    def test_bark_and_leaves_are_two_regions(self):
        P, U, T = self.many(plane(u=.05, v=3), plane(u=.05, v=1), plane(u=.2, v=.2, at=(.5, .5)), plane(u=.2, v=.2, at=(.5, .5)), plane(u=.1, v=.1, at=(.55, .55))); g = density.regions(U, T)
        self.assertEqual(len(set(g)), 2); self.assertEqual(len(set(g[:4])), 1); self.assertEqual(len(set(g[4:])), 1)
    def test_neighbours_in_an_atlas_stay_apart(self):
        P, U, T = self.many(plane(u=.1, v=2), plane(u=.1, v=2, at=(.105, 0)), plane(u=.1, v=2, at=(.21, 0))); self.assertEqual(len(set(density.regions(U, T))), 3)
    def test_the_second_copy_of_a_tile_is_the_same_piece(self):
        P, U, T = self.many(plane(u=.3, v=.3, at=(.1, .1)), plane(u=.3, v=.3, at=(5.1, -3.9))); self.assertEqual(len(set(density.islands(U, T))), 2); self.assertEqual(len(set(density.regions(U, T))), 1)
    def test_islands_hang_together_by_their_corners(self):
        U = np.array([[i / 50, j] for i in range(51) for j in (0, .5)]); T = [[2 * i, 2 * i + 2, 2 * i + 1] for i in range(50)] + [[2 * i + 1, 2 * i + 2, 2 * i + 3] for i in range(50)]
        self.assertEqual(len(set(density.islands(U, T))), 1); self.assertEqual(len(set(density.islands(U, T[:20] + T[30:50]))), 2)
    def dead(self, P, U, T=F, size=(1024, 1024)):
        _, low, high = density.triangles(P, U, T, size); g = density.islands(U, T); return density.broken(low, high, g, density.boxes(U, T, g), size).tolist()
    def test_points_and_lines_are_broken_and_not_pulled(self):
        self.assertEqual(self.dead(*plane()), [False] * 2)
        for u, v in ((0, 0), (1, 0), (0, 1), (1e-6, 1e-6), (1, 1e-5)): self.assertEqual(self.dead(*plane(u=u, v=v)), [True] * 2, (u, v))
        P, U = plane(); self.assertEqual(self.dead(P, U * [1, 1] @ [[1, 1], [0, 0]]), [True] * 2)                    # a line across the picture
    def test_a_strong_pull_is_not_broken(self): self.assertEqual(self.dead(*plane(u=.02)), [False] * 2)
    def test_small_triangles_of_a_whole_island_are_fine(self):
        n = 300; U = np.array([[i / n, j] for i in range(n + 1) for j in (0, .5)]); T = [[2 * i, 2 * i + 2, 2 * i + 1] for i in range(n)]; P = np.c_[U, np.zeros(len(U))]; self.assertFalse(any(self.dead(P, U, T, (200, 200))))
    def test_by_area_and_not_by_the_mean(self):
        low = np.array([2000., 50.]); t = density.tell(low, np.ones(2), [95, 5]); self.assertEqual((t['low'], t['bad']), (2000, .05)); t = density.tell(low, np.ones(2), [85, 15]); self.assertEqual((t['low'], t['worst'], t['bad']), (2000, 50, .15)); self.assertGreater(t['octaves'], 0)
        self.assertEqual(density.tell(low, np.array([1., 3.]), [1, 0])['bad'], 0); self.assertEqual(density.tell(np.array([900.]), np.array([3.]), [1])['bad'], 1); self.assertIsNone(density.tell(low, low, [0, 0]))
    def test_octaves(self): np.testing.assert_allclose(density.octaves(np.array([512, 256, 64, 512]), np.array([1, 1, 1, 8]), 256, 2), [0, 0, 2, 2])

def rough(n=512, seed=2, one_way=False):
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)); f[0, 0] = 1; a = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(n, n))) / f).real; a = np.clip((a / a.std() + 3) / 6 * 255, 0, 255)
    return np.repeat((np.repeat(a[:1], n, 0) if one_way else a)[..., None], 3, 2).astype(np.uint8)
def soft(a, k): n = len(a); return np.asarray(Image.fromarray(a).resize((n // k, n // k), Image.BOX).resize((n, n), Image.BICUBIC))
def png(a): b = io.BytesIO(); Image.fromarray(a).save(b, 'png'); return b.getvalue()

def model(parts, pictures, material=None, node=None, uri=None, ref=None, short=False, uvset=0, extra=None):
    """a glb with one primitive per (P, UV) pair, all with one material; short: positions and UVs stored as normalized whole numbers"""
    blob = b''; V, A, prims = [], [], []
    def put(a, kind, **kw):
        nonlocal blob; d = a.tobytes(); V.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d)}); blob = glb.pad(blob + d); A.append({'bufferView': len(V) - 1, 'componentType': {'f': 5126, 'H': 5123, 'h': 5122}[a.dtype.char], 'count': len(a), 'type': kind, **kw}); return len(A) - 1
    for P, U in parts:
        p = put(np.round(P * 32767).astype('<i2'), 'VEC3', normalized=True) if short else put(P.astype('<f4'), 'VEC3'); u = put(np.round(U * 65535).astype('<u2'), 'VEC2', normalized=True) if short else put(U.astype('<f4'), 'VEC2')
        prims.append({'attributes': {'POSITION': p, f'TEXCOORD_{uvset}': u}, 'indices': put(np.array(F, '<u2').ravel(), 'SCALAR'), 'material': 0})
    I = []
    for d in pictures: V.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d)}); I.append({'bufferView': len(V) - 1, 'mimeType': 'image/png'}); blob = glb.pad(blob + d)
    if uri: I.append({'uri': uri})
    m = {'name': 'Wall', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0, **(ref or {})}} if I else {}, **(material or {})}
    return glb.pack({'asset': {'version': '2.0'}, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, **(node or {})}], 'meshes': [{'primitives': prims}], 'materials': [m], 'textures': [{'source': i} for i in range(len(I))], 'images': I, 'accessors': A, 'bufferViews': V, 'buffers': [{'byteLength': len(blob)}], **(extra or {})}, blob)

@unittest.skipIf(np is None or Image is None, 'needs numpy and pillow')
class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.sharp = png(rough()); cls.soft = png(soft(rough(), 4))
    def setUp(self): self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root = self.tmp.name
    def put(self, path, data):
        p = os.path.join(self.root, path); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f: f.write(data)
    def run_it(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()): code = density_check.main(['--root', self.root, *argv])
        return code, out.getvalue()
    def rows(self, data, path='styles/a/b/c/wall.glb', **o):
        self.put(path, data); o = {'px': 256., 'pull': 2., 'reach': 3., 'view': 10., 'scale': {}, **o}; return density_check.measure_all([path], density_check.Disk(self.root), {}, o)
    def one(self, *a, **k): r, = self.rows(*a, **k)[0]; return r
    def test_plain_case(self):
        r = self.one(model([plane()], [self.sharp])); self.assertEqual(r['state'], 'ok'); self.assertAlmostEqual(r['nominal'], 512, 0); self.assertAlmostEqual(r['near'], 1)
        r = self.one(model([plane(4, 4)], [self.sharp])); self.assertEqual(r['state'], 'bad'); self.assertAlmostEqual(r['nominal'], 128, 0); self.assertAlmostEqual(r['near'], 12)
    def test_pulled(self): r = self.one(model([plane(1, 1, v=3)], [self.sharp])); self.assertEqual(r['state'], 'bad'); self.assertAlmostEqual(r['pull'], 3, 1); self.assertGreaterEqual(r['low'], 256)
    def test_the_size_of_the_node_counts(self):
        r = self.one(model([plane()], [self.sharp], node={'scale': [4, 4, 4]})); self.assertAlmostEqual(r['nominal'], 128, 0)
        m = np.diag([4., 1, 1, 1]); m[0, 3] = 7; r = self.one(model([plane()], [self.sharp], node={'matrix': m.T.ravel().tolist()})); self.assertAlmostEqual(r['nominal'], 128, 0); self.assertAlmostEqual(r['pull'], 4, 1)
    def test_texture_transform(self):
        x = lambda **k: {'extensions': {'KHR_texture_transform': k}}
        self.assertAlmostEqual(self.one(model([plane(4, 4)], [self.sharp], ref=x(scale=[4, 4], offset=[.3, .1])))['nominal'], 512, 0); self.assertAlmostEqual(self.one(model([plane()], [self.sharp], ref=x(scale=[.25, 1], rotation=.5)))['nominal'], 128, 0)
    def test_second_uv_set(self):
        for ref in ({'texCoord': 1}, {'extensions': {'KHR_texture_transform': {'texCoord': 1}}}): self.assertAlmostEqual(self.one(model([plane(2, 2)], [self.sharp], ref=ref, uvset=1))['nominal'], 256, 0)
        self.assertEqual(self.one(model([plane()], [self.sharp], ref={'texCoord': 1}))['state'], 'uv')
    def test_whole_numbers(self): self.assertAlmostEqual(self.one(model([plane(.5, .5)], [self.sharp], short=True))['nominal'], 1024, -1)
    def test_collapsed_uvs_are_listed_apart(self):
        for u, v in ((0, 0), (1, 1e-5)): r = self.one(model([plane(u=u, v=v)], [self.sharp])); self.assertEqual(r['state'], 'uv', (u, v)); self.assertNotIn('pull', r)
        r = self.one(model([plane(), plane(.2, .2, u=0, v=0)], [self.sharp])); self.assertEqual(r['state'], 'ok'); self.assertAlmostEqual(r['pull_worst'], 1, 2); self.assertGreater(r['uv_broken'], 0)
    def test_what_the_picture_really_holds(self):
        r = self.one(model([plane()], [self.soft])); self.assertEqual(r['state'], 'bad'); self.assertAlmostEqual(r['nominal'], 512, 0); self.assertLess(r['low'], 200)
    def test_leaves_do_not_hide_the_bark(self):
        a = rough(); big = plane(3, 3, u=.1, v=1.); leaf = plane(.1, .1, u=.3, v=.3, at=(.5, .5)); rows, parts = self.rows(model([big, leaf], [png(a)])); self.assertEqual([p['part'][:2] for p in parts], ['u ', '其餘'])      # one leaf is not worth a line of its own
        rows, parts = self.rows(model([big, plane(3, 3.5, u=3.9, v=3.9, at=(.5, .5))], [png(a)])); self.assertEqual(rows[0]['state'], 'bad')
        leaves = plane(3, 2.9, u=.4, v=.4, at=(.5, .5)); leaves = (leaves[0] / 8, leaves[1]); bark = plane(.1, .1, u=.02, v=.1); rows, parts = self.rows(model([leaves, bark], [png(a)]))
        self.assertEqual({p['part'][:7]: p['state'] for p in parts}, {'u 0.50–': 'ok', 'u 0.00–': 'bad'}); self.assertEqual(rows[0]['state'], 'bad'); self.assertLess(rows[0]['bad'], .5); self.assertIn('u 0.00', rows[0]['worst_part'])
    def test_stripes_are_blurred_across_only(self):
        r = self.one(model([plane(1, 8, v=1)], [png(rough(one_way=True))])); self.assertEqual(r['state'], 'ok'); r = self.one(model([plane(8, 1)], [png(rough(one_way=True))])); self.assertEqual(r['state'], 'bad')
    def test_not_applicable(self):
        P = [plane(9, 9)]; plain = png(np.full((64, 64, 3), 90, np.uint8)); tex = {'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}}}
        for data, path in ((model(P, [self.sharp]), 'styles/a/b/c/x_far.glb'), (model(P, [self.sharp], {**tex, 'name': 'Billboard'}), 'styles/a/b/c/x.glb'), (model(P, []), 'styles/a/b/c/x.glb'), (model(P, [], {'emissiveFactor': [1, 1, 1]}), 'styles/a/b/c/x.glb'),
                           (model(P, [self.sharp], {**tex, 'emissiveFactor': [1, 1, 1]}), 'styles/a/b/c/x.glb'), (model(P, [plain]), 'styles/a/b/c/x.glb'), (model(P, [self.sharp]), 'styles/modern/realistic/nature/valley/forest_slope.glb')): self.assertEqual(self.one(data, path)['state'], 'na', path)
    def test_cannot_be_read(self):
        good = model([plane()], [self.sharp])
        for data in (good[:-9], model([plane()], [b'not a picture']), model([plane()], [], uri='gone.png', material={'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}}}), model([plane()], [self.sharp], extra={'extensionsRequired': ['KHR_draco_mesh_compression']})): self.assertEqual(self.one(data)['state'], 'unread')
    def test_outside_pictures_and_phones(self):
        half = png(np.asarray(Image.open(io.BytesIO(self.sharp)).resize((256, 256), Image.BOX))); tex = {'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}}}; m = model([plane()], [], tex, uri='../tex/a%20b.png')
        self.put('styles/a/b/tex/a b.png', self.sharp); r = self.one(m); self.assertAlmostEqual(r['nominal'], 512, 0); self.assertNotIn('phone_low', r)
        self.put('phone/styles/a/b/tex/a b.png', half); r = self.one(m); self.assertAlmostEqual(r['phone_low'], r['low'] / 2, 3); r = self.one(m, 'phone/styles/a/b/c/wall.glb'); self.assertAlmostEqual(r['nominal'], 256, 0)
        os.remove(os.path.join(self.root, 'phone/styles/a/b/tex/a b.png')); self.assertAlmostEqual(self.one(m, 'phone/styles/a/b/c/wall.glb')['nominal'], 512, 0)
    def test_scale_in_the_game(self):
        m = model([plane()], [self.sharp])
        for k in ('styles/a/b/c/wall.glb', 'wall.glb'): r = self.one(m, scale={k: 4}); self.assertAlmostEqual(r['nominal'], 128, 0); self.assertAlmostEqual(r['near'], 12)
    def test_what_nobody_gets_close_to(self):
        belly = plane(2, 2)[0][:, [0, 2, 1]] + [0, .3, 0]; U = plane(2, 2)[1]; r = self.one(model([plane(.1, .1, u=.1, v=.1), (belly[:, :], U)], [self.sharp])); up = self.one(model([plane(.1, .1, u=.1, v=.1), (belly[[3, 2, 1, 0]], U)], [self.sharp]))
        self.assertEqual(sorted(round(x['near'], 2) for x in (r, up)), [.01, 4.01]); r = self.one(model([plane(4, 4)], [self.sharp], node={'translation': [0, 9, 0]})); self.assertAlmostEqual(r['near'], 12)
    def test_order(self):
        for n, s in (('small', .9), ('big', 2.5), ('big_mid', 2.5), ('fine', .3)): self.put(f'styles/a/b/c/{n}.glb', model([plane(s, s, u=.3, v=.3)], [self.sharp]))
        self.put('styles/a/b/c/torn.glb', b'x'); self.put('styles/a/b/c/dot.glb', model([plane(u=0, v=0)], [self.sharp])); code, out = self.run_it('--report', self.root + '/out'); self.assertEqual(code, 1)
        with open(self.root + '/out/materials.csv', encoding='utf-8') as f: rows = {r['file'].split('/')[-1]: r for r in csv.DictReader(f)}
        self.assertEqual({k: r['state'] for k, r in rows.items()}, {'small.glb': 'bad', 'big.glb': 'bad', 'big_mid.glb': 'bad', 'fine.glb': 'ok', 'torn.glb': 'unread', 'dot.glb': 'uv'}); self.assertTrue(os.path.exists(self.root + '/out/regions.csv'))
        table = [l for l in out.splitlines() if l.startswith('| ') and '.glb' in l]; self.assertEqual([l.split('`')[1].split('/')[-1] for l in table], ['big.glb', 'small.glb']); self.assertIn('沒檢查：1 個模型', out)
    def test_exit_codes(self):
        p = lambda n: os.path.join(self.root, f'styles/{n}.glb'); self.put('styles/good.glb', model([plane()], [self.sharp])); self.put('styles/bad.glb', model([plane(9, 9)], [self.sharp])); self.put('styles/torn.glb', b'x')
        self.assertEqual([self.run_it(*a)[0] for a in ([p('good')], [p('good'), p('bad')], [p('good'), p('torn')], [p('bad'), '--dry-run'], [p('bad'), '--px', '50'], [p('gone')])], [0, 1, 2, 0, 0, 2])
        with self.assertRaises(SystemExit): self.run_it()
    def test_changed(self):
        git = lambda *a: subprocess.run(['git', '-C', self.root, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], check=True, capture_output=True, text=True).stdout.strip(); tex = {'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}}}
        self.put('styles/old.glb', model([plane(9, 9)], [self.sharp])); self.put('styles/out.glb', model([plane()], [], tex, uri='tex/a.png')); self.put('styles/tex/a.png', self.sharp); git('init', '-q'); git('add', '.'); git('commit', '-qm', 'x'); base = git('rev-parse', 'HEAD')
        self.assertEqual(self.run_it('--changed', '--base', base), (0, '0 個模型、0 個材質；沒給縮放表，一律當 1\n'))
        self.put('styles/old.glb', model([plane(9, 9)], [self.sharp], extra={'extras': 1})); self.assertEqual(self.run_it('--changed', '--base', base)[0], 0)                          # touched, no worse
        self.put('styles/tex/a.png', self.soft); code, out = self.run_it('--changed', '--base', base); self.assertEqual(code, 1); self.assertIn('out.glb', out); self.assertNotIn('old.glb', out)                # the picture changed, the model did not
        self.put('styles/old.glb', model([plane(12, 12)], [self.sharp])); self.assertIn('old.glb', self.run_it('--changed', '--base', base)[1])

if __name__ == '__main__': unittest.main()
