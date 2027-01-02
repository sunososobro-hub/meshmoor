"""The pixel check (#516, #584). Every test that lets a good picture through has a twin that must be caught."""
import contextlib, csv, io, json, os, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import glb
try: import numpy as np
except ImportError: np = None
if np is not None:
    from base import pixels
    import pixel_check
try: from PIL import Image
except ImportError: Image = None
N = 128

def noise(seed=1, blur=6., n=N):
    """soft noise 0..1 that joins up at every edge"""
    f = np.fft.fftfreq(n); a = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(n, n))) * np.exp(-(f[:, None] ** 2 + f ** 2) * 20 * blur ** 2)).real
    return (a - a.min()) / np.ptp(a)
def rgb(a, lo=60, hi=200): return np.repeat((lo + a * (hi - lo))[..., None], 3, 2)
def bricks(n=N, joint=2):
    """4 rows of 2 bricks, every brick its own shade, dark joints; one joint runs along the seam itself"""
    y, x = np.mgrid[:n, :n]; h, w = n // 4, n // 2; row = y // h; u = (x + row % 2 * w // 2) % n; a = 150 + np.random.default_rng(3).integers(-25, 25, (4, 2))[row, u // w] + noise(4) * 10
    a[(y % h < joint) | (u % w < joint)] = 45; return np.repeat(a[..., None], 3, 2)
def planks(n=N): a = 120 + noise(5, 2) * 30; a[:, np.arange(n) % 16 == 0] = 20; return np.repeat(a[..., None], 3, 2)
def one(*c): return np.tile(np.array(c, np.uint8), (N, N, 1))
def found(a, *k, **kw): return [(v, kind) for v, kind, _ in pixels.check(a, *k, **kw)]

@unittest.skipIf(np is None, 'needs numpy')
class Flat(unittest.TestCase):
    def test_one_colour_is_caught(self):
        for c in ((0, 0, 0), (128, 128, 128), (45, 6, 7)): self.assertEqual(found(one(*c)), [('bad', 'flat')], c)
        self.assertEqual(found(np.full((N, N), .5)), [('bad', 'flat')])                                          # grey, and somebody who passes 0..1
    def test_what_a_codec_adds_and_a_few_stray_pixels_do_not_hide_it(self):
        a = one(90, 80, 70).astype(float) + np.random.default_rng(0).integers(-1, 2, (N, N, 3)); a[0, :4] = 255; self.assertEqual(found(a), [('bad', 'flat')])
    def test_a_quiet_picture_passes(self):
        self.assertEqual(found(rgb(noise(), 100, 112)), []); self.assertEqual(found(one(9, 9, 9) + (np.arange(N) < 3)[:, None, None] * 60), [])      # faint; a small detail on one colour
    def test_white_and_cut_out_are_for_a_person(self):
        self.assertEqual(found(one(255, 255, 255)), [('look', 'flat')]); a = np.concatenate([one(20, 30, 40), one(0)], 2); self.assertEqual(found(a), [('bad', 'flat')])
        a[:, ::2, 3] = 255; self.assertEqual(found(a), [('look', 'flat')])
    def test_a_flat_normal_is_allowed_only_when_it_points_up(self):
        self.assertEqual(found(one(128, 127, 255), 'normal'), [('look', 'flat')]); self.assertEqual(found(one(128, 128, 255), 'normal'), [('look', 'flat')])
        for c in ((0, 0, 0), (188, 188, 255), (128, 128, 128)): self.assertEqual(found(one(*c), 'normal'), [('bad', 'flat')], c)                # not baked; baked as colour; height
        self.assertEqual(found(rgb(noise()), 'normal'), [])
    def test_orm_by_channel(self):
        a = rgb(noise()); self.assertEqual(found(a, 'orm'), []); a[..., 2] = 0
        self.assertEqual([x[::2] for x in pixels.check(a, 'orm')], [('look', '金屬 固定 0')]); self.assertEqual(found(one(255, 217, 0), 'orm'), [('look', 'flat')]); self.assertEqual(found(one(0, 0, 0), 'orm'), [('bad', 'flat')])
        a = rgb(noise()); a[..., 0] = 0; self.assertEqual(found(a, 'roughmetal'), []); self.assertEqual(found(a, 'occlusion'), [('look', 'flat')])      # red only matters when it is used
    def test_unknown_role(self):
        with self.assertRaises(ValueError): pixels.flat(one(1, 2, 3), 'colour')

@unittest.skipIf(np is None, 'needs numpy')
class Seam(unittest.TestCase):
    def test_what_joins_up_passes(self):
        for name, a in (('noise', rgb(noise())), ('grain', rgb(noise(2, .5))), ('bricks', bricks()), ('planks', planks()), ('smooth', rgb(noise(6, 20), 100, 110))): self.assertEqual(found(a, wrap='xy'), [], name)
    def test_a_cut_is_caught_in_its_own_direction(self):
        a = rgb(noise()); k = N * 3 // 5
        self.assertEqual(found(a[:, :k], wrap='xy'), [('bad', 'seam')]); self.assertGreater(pixels.seam(a[:, :k], 'x'), pixels.SEAM); self.assertLess(pixels.seam(a[:, :k], 'y'), pixels.SEAM_LOOK)
        self.assertGreater(pixels.seam(a[:k], 'y'), pixels.SEAM); self.assertEqual(found(a[:k], wrap='x'), []); self.assertEqual(found(a[:k]), [])       # not asked: an atlas
    def test_a_change_of_tone_under_grain_is_caught(self):
        a = np.random.default_rng(1).normal(0, 30, (512, 512)) + np.linspace(90, 150, 512); self.assertEqual(found(rgb(a, 0, 1), wrap='xy'), [('bad', 'seam')])
        a = bricks(); a[:, -N // 3:] += 60; a = np.roll(a, N // 3, 1)[:, :N - 3]; self.assertEqual(found(a, wrap='x'), []); a = bricks(); a[:, -4:] = 255; self.assertEqual(found(a[:, :-2] * 1., wrap='x'), [])   # known to get through: as strong as a joint
    def test_steps_nobody_can_see_do_not_count(self):
        a = np.full((N, N), 100.) + np.linspace(0, 3, N); self.assertEqual(found(rgb(a, 0, 1), 'data', 'xy')[1:], [])
    def test_hidden_pixels_do_not_count(self):
        a = np.concatenate([rgb(noise()), np.full((N, N, 1), 255.)], 2)[:, :77]; self.assertGreater(pixels.seam(a), pixels.SEAM); a[:, :9, 3] = a[:, -9:, 3] = 0; self.assertLess(pixels.seam(a), pixels.SEAM_LOOK)
    def test_require(self):
        a = rgb(noise()); self.assertIs(pixels.require(a, wrap='xy'), a); pixels.require(one(128, 128, 255), 'normal', 'xy')
        for bad, kw in ((one(5, 5, 5), {}), (a[:, :77], {'wrap': 'x'})):
            with self.assertRaisesRegex(ValueError, 'pavement'): pixels.require(bad, name='pavement', **kw)

def rough(n=512, seed=2, fall=1.):
    """a picture with something at every size, like a photo of stone: the finer, the fainter"""
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)); f[0, 0] = 1; a = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(n, n))) / f ** fall).real
    return rgb(np.clip((a / a.std() + 3) / 6, 0, 1), 0, 255)
def enlarged(a, x=1, y=1):
    """shrunk to 1/x wide and 1/y high, then back to its old size"""
    for k, ax in ((y, 0), (x, 1)):
        if k > 1:
            n = a.shape[ax]; b = np.moveaxis(a, ax, 0); b = b.reshape(n // k, k, -1).mean(1); at = (np.arange(n) + .5) / k - .5; i = np.floor(at).astype(int); t = (at - i)[:, None]; g = lambda d: b[np.clip(i + d, 0, n // k - 1)]
            b = g(0) * (1 - t) + g(1) * t; a = np.moveaxis(b.reshape(n, *np.moveaxis(a, ax, 0).shape[1:]), 0, ax)
    return a
def grain(a, s): return np.clip(a + np.random.default_rng(7).normal(0, s, a.shape[:2])[..., None], 0, 255)
def soft(a, role='baseColor', **kw): return [v for v, _ in pixels.blur(pixels.sharpness(a, role), **kw)]

@unittest.skipIf(np is None, 'needs numpy')
class Blur(unittest.TestCase):
    def test_a_sharp_picture_passes_and_the_same_one_enlarged_is_caught(self):
        for fall in (.6, 1., 1.3):
            a = rough(fall=fall); self.assertEqual(soft(a), [], fall); self.assertEqual(soft(enlarged(a, 4, 4)), ['bad'], fall); self.assertEqual(soft(enlarged(a, 8, 8)), ['bad'], fall)
    def test_how_big_it_really_is(self):
        a = rough()
        for k, lo, hi in ((1, .9, 1), (2, .4, .7), (4, .2, .34)):
            for v in pixels.real(pixels.sharpness(enlarged(a, k, k))): self.assertTrue(lo <= v <= hi, (k, v))
    def test_one_direction(self):
        for x, y, zh in ((4, 1, '橫向'), (1, 4, '直向')):
            z = pixels.sharpness(enlarged(rough(), x, y)); got = pixels.blur(z); self.assertEqual([v for v, _ in got], ['look']); self.assertIn('只糊一個方向', got[0][1])
            r = pixels.real(z); self.assertLessEqual(r[x == 1], .34, zh); self.assertGreater(r[x != 1], .6, zh)
    def test_grain_is_not_detail(self):
        for s, want in ((2, 'bad'), (4, 'bad'), (8, 'look')): self.assertEqual(soft(grain(enlarged(rough(), 4, 4), s)), [want], s); self.assertEqual(soft(grain(rough(), s)), [], s)
    def test_speckles_are_detail(self):
        a = rgb(noise(1, 12, 512), 80, 180); self.assertEqual(soft(a), ['bad']); i = np.random.default_rng(1).integers(0, 512, (2, 2500)); a[i[0], i[1]] = 235; self.assertEqual(soft(a), [])
    def test_plain_surfaces_are_left_alone(self):
        n = 512; slope = np.linspace(60, 200, n)[None, :, None] * np.ones((n, 1, 3))
        for name, a in (('one colour', np.full((n, n, 3), 90.)), ('a slope', slope), ('faint clouds', rgb(noise(3, 30, n), 100, 108)), ('grain on one colour', grain(np.full((n, n, 3), 90.), 5))):
            self.assertEqual(soft(a), [], name); self.assertEqual(pixels.real(pixels.sharpness(a)), [None, None], name)
    def test_smooth_tiles_with_crisp_joints_pass_wherever_the_joints_are(self):
        for off in (0, 17, 32, 63):
            a = rgb(noise(3, 30, 512), 140, 190); i = (np.arange(512) + off) % 128 < 3; a[i] = a[:, i] = 60; self.assertEqual(soft(a), [], off)
    def test_one_soft_cell_of_an_atlas(self):
        a = np.zeros((1024, 1024, 3)); b = rough()
        for y in (0, 512):
            for x in (0, 512): a[y:y + 512, x:x + 512] = b
        self.assertEqual(soft(a), []); a[512:, 512:] = enlarged(b, 4, 4); (v, why), = pixels.blur(pixels.sharpness(a)); self.assertEqual(v, 'look'); self.assertIn('局部糊', why)
        x, y = eval(why[why.index('('):]); self.assertTrue(512 <= x <= 576 and 512 <= y <= 576, why); self.assertGreater(pixels.real(pixels.sharpness(a)[:8])[0], .9)
    def test_when_a_person_decides(self):
        a = enlarged(rough(), 4, 4); self.assertEqual(soft(a, sure=False), ['look']); self.assertEqual(soft(a[:128, :128]), ['look']); self.assertEqual(soft(a[:60, :60]), []); self.assertEqual(soft(a[:64]), ['look'])
        b = a.copy(); b[:, :150] = rough()[:, :150]; (v, why), = pixels.blur(pixels.sharpness(b)); self.assertEqual(v, 'look'); self.assertIn('也有清楚的地方', why)
    def test_only_what_is_used_counts(self):
        a = enlarged(rough(), 4, 4); b = a.copy(); b[..., 0] = rough()[..., 0]; self.assertEqual(soft(b, 'orm'), []); self.assertEqual(soft(b, 'roughmetal'), ['bad'])       # red is not read there
        c = np.concatenate([rough(), np.full((512, 512, 1), 255.)], 2); c[:, :256, 3] = 0; c[:, 256:, :3] = a[:, 256:]; self.assertEqual(soft(c), ['bad']); c[..., 3] = 0; self.assertEqual(soft(c), [])
    def test_shrinking_by_hand_says_the_same(self):
        """the waves against plain shrinking and enlarging: what really holds a quarter loses next to nothing, and next to nothing is what blur() goes by"""
        lost = lambda a: float(np.sqrt(((a - enlarged(a, 4, 4)) ** 2).mean()) / a.std()); a = rough(); self.assertGreater(lost(a), 2 * lost(enlarged(a, 4, 4)))

def model(images, slots, uri=None):
    """a glb with these pictures; slots: {material key: image number}"""
    blob = b''; V = []; I = []
    for d in images: V.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d)}); I.append({'bufferView': len(V) - 1, 'mimeType': 'image/png'}); blob = glb.pad(blob + d)
    if uri: I.append({'uri': uri})
    m = {'pbrMetallicRoughness': {}}
    for k, i in slots.items(): (m['pbrMetallicRoughness'] if k in ('baseColorTexture', 'metallicRoughnessTexture') else m)[k] = {'index': i}
    return glb.pack({'asset': {'version': '2.0'}, 'images': I, 'textures': [{'source': i} for i in range(len(I))], 'materials': [m], 'bufferViews': V, 'buffers': [{'byteLength': len(blob)}]}, blob)

@unittest.skipIf(np is None, 'needs numpy')
class Files(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root = self.tmp.name
    def put(self, path, data):
        p = os.path.join(self.root, path); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f: f.write(data)
        return p
    def run_it(self, *a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): code = pixel_check.main(['--root', self.root, *a])
        return code, out.getvalue()
    def test_unreadable_is_never_a_pass(self):
        broken = self.put('styles/a_c.png', b'\x89PNG\r\n\x1a\nno'); ktx = self.put('styles/b_c.ktx2', b'\xabKTX 20\xbb\r\n\x1a\n'); bad = self.put('styles/c.glb', b'glTF'); lost = self.put('styles/d.glb', model([], {'baseColorTexture': 0}, 'gone.png'))
        for p in (broken, ktx, bad, lost, os.path.join(self.root, 'styles/none.png'), self.put('styles/e.txt', b'')):
            code, text = self.run_it(p); self.assertEqual(code, 2, p); self.assertIn('- 沒檢查：1', text, p)
    def test_the_rules_fit_the_library(self):
        with open(os.path.join(pixel_check.ROOT, 'tools/pbr/tiling.json')) as f: rules = json.load(f)
        with open(os.path.join(pixel_check.ROOT, 'tools/pbr/registry.json')) as f: shared = [p for s in json.load(f)['surfaces'] for p in s.get('textures', {})]
        for p in shared: self.assertTrue(pixel_check.tiling(rules, p), p)
        T = lambda p: pixel_check.tiling(rules, p)
        self.assertEqual([T('base/textures/ground/mud_1024_c.webp'), T('phone/base/textures/ground/mud_1024_c.webp'), T('base/textures/skin/skin_old.jpg'), T('styles/modern/realistic/tex/pool_c.jpg'), T('base/textures/railway/viaduct_parapet_1024_c.webp')], ['xy', 'xy', '', '', 'x'])
        have = [p for p in pixel_check.budget.assets(pixel_check.ROOT) if p.startswith('base/textures/')]
        for k in (*rules['not_tiled'], *rules['one_way']): self.assertTrue(any(p.startswith(k) for p in have), f'{k} names nothing')
    def plain(self):
        """pictures as bare numbers, so the way to them is tested on a machine without pillow (the CI) too"""
        was = pixel_check.decode; pixel_check.decode = lambda raw: np.load(io.BytesIO(raw)); self.addCleanup(setattr, pixel_check, 'decode', was)
        return lambda a: (lambda b: (np.save(b, np.clip(a, 0, 255).astype(np.uint8)), b.getvalue())[1])(io.BytesIO())
    def test_pictures_in_and_beside_a_glb(self):
        png = self.plain()
        good, dead, up = png(rgb(noise())), png(one(90, 80, 70)), png(one(128, 128, 255))
        code, text = self.run_it(self.put('styles/ok.glb', model([good, up], {'baseColorTexture': 0, 'normalTexture': 1}))); self.assertEqual(code, 0, text); self.assertIn('法線全平', text)
        code, text = self.run_it(self.put('styles/dead.glb', model([dead], {'baseColorTexture': 0}))); self.assertEqual(code, 1, text); self.assertIn('styles/dead.glb#0', text)
        self.put('styles/tex/x.img', dead); code, text = self.run_it(self.put('styles/out.glb', model([], {'baseColorTexture': 0}, 'tex/x.img'))); self.assertEqual(code, 1); self.assertIn('`styles/tex/x.img` baseColor', text)
        self.assertEqual(self.run_it('--dry-run', os.path.join(self.root, 'styles/dead.glb'))[0], 0)
        cut = png(rgb(noise())[:, :77]); self.assertEqual(self.run_it(self.put('styles/tex/wall_c.png', cut))[0], 0); code, text = self.run_it(self.put('base/textures/surface/wall_c.png', cut)); self.assertEqual(code, 1); self.assertIn('左右接縫', text)
    def test_only_what_changed(self):
        png = self.plain()
        git = lambda *a: subprocess.run(['git', '-C', self.root, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], check=True, capture_output=True)
        old, new = png(one(90, 80, 70)), png(one(10, 20, 30)); self.put('styles/a.glb', model([old], {'baseColorTexture': 0})); git('init', '-q'); git('add', '.'); git('commit', '-qm', 'a')
        self.assertEqual(self.run_it('--changed', '--base', 'HEAD')[0], 0); self.put('styles/a.glb', model([old, old], {'baseColorTexture': 0, 'emissiveTexture': 1}))
        self.assertNotIn('90,80,70', self.run_it('--changed', '--base', 'HEAD')[1].split('## 全平／')[0]); self.put('styles/a.glb', model([old, new], {'baseColorTexture': 0, 'normalTexture': 1}))
        code, text = self.run_it('--changed', '--base', 'HEAD'); self.assertEqual(code, 1); self.assertIn('#1', text); self.assertNotIn('#0', text)
    def test_blur_in_the_report(self):
        npy = self.plain(); a = rough(); bad = npy(enlarged(a, 4, 4)); self.put('styles/good_c.png', npy(a)); p = self.put('styles/x/soft_c.png', bad)
        code, text = self.run_it(p); self.assertEqual(code, 1); self.assertIn('- 糊：1', text); self.assertIn('只用到 33%', text)
        for q in ('base/textures/skin/a_c.png', 'base/textures/sky/a_c.png', 'styles/x/characters/a_c.png', 'styles/x/a_mask.png', 'styles/x/a_n.png'):
            code, text = self.run_it(self.put(q, bad)); self.assertEqual(code, 0, q); self.assertIn('- 糊，待看：1', text, q); os.remove(os.path.join(self.root, q))
        out = os.path.join(self.root, 'out'); self.assertEqual(self.run_it('--report', out)[0], 1)
        with open(os.path.join(out, 'images.csv'), encoding='utf-8') as f: T = {r['picture']: r for r in csv.DictReader(f)}
        g, s = T['styles/good_c.png'], T['styles/x/soft_c.png']; self.assertEqual((g['kind'], g['width']), ('ok', '512')); self.assertGreater(int(g['real_width']), 450); self.assertEqual((s['kind'], s['verdict'], s['real_width'], s['real_height']), ('blur', 'bad', '171', '171'))
        self.put('styles/x/characters/b_c.png', bad); self.assertEqual(self.run_it('--report', out)[0], 1)                       # the same picture on something that should be sharp
    def test_the_soft_list_names_something(self):
        with open(os.path.join(pixel_check.ROOT, 'tools/pbr/soft.json'), encoding='utf-8') as f: soft = json.load(f)
        have = list(pixel_check.budget.assets(pixel_check.ROOT))
        for k, why in soft.items(): self.assertTrue(why); self.assertTrue(any(pixel_check.fnmatch.fnmatchcase(p, k) for p in have), f'{k} names nothing')
    @unittest.skipIf(Image is None, 'needs pillow')
    def test_every_format_in_use(self):
        for kind, k in (('PNG', {}), ('JPEG', {}), ('WEBP', {}), ('WEBP', {'lossless': True})):
            for a, want in ((one(90, 80, 70), 1), (rgb(noise()), 0)):
                b = io.BytesIO(); Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(b, kind, **k); self.assertEqual(self.run_it(self.put('styles/x_c.png', b.getvalue()))[0], want, (kind, want))
        for im in (Image.new('L', (64, 64), 9), Image.new('P', (64, 64)), Image.new('LA', (64, 64), (9, 255)), Image.new('I;16', (64, 64), 9999)):
            b = io.BytesIO(); im.save(b, 'PNG'); self.assertEqual(self.run_it(self.put('styles/x_c.png', b.getvalue()))[0], 1, im.mode)
    @unittest.skipIf(Image is None, 'needs pillow')
    def test_real_surfaces_with_hard_edges_pass(self):
        self.root = pixel_check.ROOT
        for n in ('roof/tiles_c', 'paving/brick_pavers_1024_c', 'surface/wood_strips_1024_c', 'facade/brick_window_c'): code, text = self.run_it(os.path.join(self.root, f'base/textures/{n}.webp')); self.assertEqual(code, 0, text)

if __name__ == '__main__': unittest.main()
