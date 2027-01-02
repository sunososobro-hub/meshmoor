"""python3 -m unittest discover -s tools -p 'test_third_party.py'   the gate of third-party/ (#556) turns red when it should. Made-up files in a temporary folder, nothing of it stays in the library"""
import json, os, shutil, struct, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'tools/r2')]
import third_party as tp, upload

MIT = 'MIT License\n\nCopyright (c) 2025 Jane Example\n\nPermission is hereby granted, free of charge, to any person\nobtaining a copy ...\n\nTHE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND\n'
SOURCE = {'作者': 'Jane Example', '版權行': 'Copyright (c) 2025 Jane Example', '網址': 'https://example.com/bricks', 'commit': 'a' * 40, '授權': 'MIT', '改了什麼': '縮成 1024 px', '要顯示的名字': 'Bricks by Jane Example (MIT)'}
D = 'third-party/jane-bricks'

def glb(*uris):
    j = json.dumps({'images': [{'uri': u} for u in uris]}).encode(); j += b' ' * (-len(j) % 4)
    return struct.pack('<4sII', b'glTF', 2, 20 + len(j)) + struct.pack('<I4s', len(j), b'JSON') + j

class Case(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.root)
        self.write('third-party/README.md', 'rules'); self.write('base/a.webp', b'cc0 picture'); self.write('tools/r2/moved.json', '[]')
        self.write(f'{D}/brick.webp', b'their picture'); self.write(f'{D}/LICENSE', MIT); self.source()
    def write(self, path, data):
        p = Path(self.root, path); p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data if isinstance(data, bytes) else data.encode())
    def source(self, **change):
        f = {**SOURCE, **change}; self.write(f'{D}/SOURCE.md', '# Jane 的磚牆\n\n' + ''.join(f'- {k}：{v}\n' for k, v in f.items() if v is not None)); self.catalog()
    def catalog(self, **change):
        cc0 = {'path': 'base', 'license': tp.CC0, 'credit': ''}
        self.write('catalog.json', json.dumps({'shelves': {'base': cc0, 'jane': {**tp.shelf(self.root, D), **change}}}))
    def red(self, *words):
        bad = tp.check(self.root); self.assertTrue(bad)
        for w in words: self.assertIn(w, '\n'.join(bad))
    def green(self): self.assertEqual(tp.check(self.root), [])

class Papers(Case):
    def test_good_is_green(self): self.green()
    def test_no_folder_is_green(self):
        shutil.rmtree(self.root + '/third-party'); self.write('catalog.json', json.dumps({'shelves': {}})); self.green()
    def test_a_missing_paper_is_red(self):
        for p in tp.PAPERS:
            with self.subTest(p):
                keep = Path(self.root, D, p).read_bytes()
                os.remove(f'{self.root}/{D}/{p}'); self.red(f'缺 {p}')
                self.write(f'{D}/{p}', ' \n'); self.red(f'缺 {p}'); self.write(f'{D}/{p}', keep)
    def test_every_field_is_needed(self):
        for k in tp.FIELDS:
            for v in (None, ''):
                with self.subTest(k, v=v): self.source(**{k: v}); self.red(f'缺「{k}」')
    def test_a_field_given_twice_is_red(self):
        p = Path(self.root, D, 'SOURCE.md'); p.write_text(p.read_text(encoding='utf8') + '- 授權：MIT\n', encoding='utf8'); self.red('寫了兩次')
    def test_a_vague_source_is_red(self):
        self.source(網址='網路上找的'); self.red('不是網址'); self.source(commit='main'); self.red('40 碼'); self.source(commit='2026-12-31'); self.green()
    def test_licences_we_do_not_take_are_red(self):
        for n in ('CC BY-SA 4.0', 'CC BY-NC 4.0', 'CC BY-ND 4.0', 'CC BY 3.0', 'GPL-3.0', 'LGPL-2.1', 'AGPL-3.0', 'MIT OR GPL-3.0', 'CC0 1.0', 'paid', 'unknown'):
            with self.subTest(n): self.source(授權=n); self.red(f'不收 {n}')
    def test_the_text_must_be_the_licence_it_says(self):
        for t in ('GNU GENERAL PUBLIC LICENSE\nVersion 3', 'GNU LESSER GENERAL PUBLIC LICENSE', 'Attribution-ShareAlike 4.0 International', 'Attribution-NonCommercial 4.0 International', 'Attribution–NoDerivatives 4.0 International'):
            with self.subTest(t): self.write(f'{D}/LICENSE', MIT + t); self.red('不收的授權')
        self.write(f'{D}/LICENSE', 'MIT, see the web'); self.red('不是 MIT 的全文')
        self.write(f'{D}/LICENSE', MIT.replace('Jane', 'John')); self.red('找不到 SOURCE.md 寫的版權行')
    def test_a_second_licence_inside_is_red(self):
        for n in ('COPYING', 'sub/LICENSE', 'LICENSE-GPL.txt', 'license.txt'):
            with self.subTest(n): self.write(f'{D}/{n}', 'x'); self.red('一個來源只有一份 LICENSE'); os.remove(f'{self.root}/{D}/{n}')
        self.write(f'{D}/license_plate.glb', glb()); self.green()
    def test_a_loose_file_is_red(self): self.write('third-party/brick.webp', b'x'); self.red('放進來源的資料夾')

class Inventory(Case):
    def test_an_empty_or_other_credit_is_red(self):
        self.catalog(credit=''); self.red('credit 是空的'); self.catalog(license='CC0 1.0'); self.red('和 SOURCE.md 不一樣')
    def test_a_source_without_a_shelf_and_a_shelf_without_a_source_are_red(self):
        self.write('catalog.json', json.dumps({'shelves': {}})); self.red(f'沒有 {D}'); self.catalog(path='third-party/gone'); self.red('third-party/gone 不是')
    def test_the_rest_stays_cc0(self):
        self.write('catalog.json', json.dumps({'shelves': {'jane': tp.shelf(self.root, D), 'base': {'path': 'base', 'license': 'MIT'}}})); self.red('授權只能是 CC0 1.0')
    def test_update_writes_the_shelf(self):
        """tools/catalog.py --update in a small library: first on a branch, then on main, then gone"""
        for p in ('tools/catalog.py', 'tools/third_party.py', 'tools/tree.py', 'tools/base/tags.py', 'docs/tree-rules.md'): self.write(p, Path(ROOT, p).read_bytes())
        for p in ('base/textures/x.webp', 'docs/shots/x'): self.write(p, 'x')
        for i in ('three-kingdoms', 'taiwan', 'modern'):
            for s in ('lowpoly', 'realistic'): self.write(f'styles/{i}/{s}/camp/{i}{s}.glb', i + s)
        self.write('README.md', ''); self.write(f'{D}/index.json', '{"categories":{}}')
        git = lambda *a: subprocess.run(['git', '-C', self.root, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], check=True, capture_output=True, text=True).stdout.strip()
        def run(*a):
            r = subprocess.run([sys.executable, self.root + '/tools/catalog.py', *a], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            return json.loads(Path(self.root, 'catalog.json').read_text(encoding='utf8'))['shelves']
        git('init', '-q'); git('add', 'base'); git('commit', '-qm', 'a'); git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.write('catalog.json', json.dumps({'shelves': {'base': {'path': 'base', 'ref': git('rev-parse', 'HEAD'), 'license': tp.CC0, 'credit': ''}}, 'tags': {}}))
        git('add', '-A'); git('commit', '-qm', 'b'); s = run('--update')['third-party-jane-bricks']
        self.assertEqual({k: s[k] for k in ('name_zh', 'path', 'license', 'credit', 'list', 'ref', 'models')}, {'name_zh': 'Jane 的磚牆', 'path': D, 'license': 'MIT', 'credit': SOURCE['要顯示的名字'], 'list': 'index.json', 'ref': git('rev-parse', 'HEAD'), 'models': 0})
        run(); self.green(); git('update-ref', 'refs/remotes/origin/main', 'HEAD'); run()
        shutil.rmtree(f'{self.root}/{D}'); self.assertEqual(list(run('--update')), ['base'])

class NotMixed(Case):
    def test_the_same_file_in_the_cc0_part_is_red(self): self.write('styles/x/brick.webp', b'their picture'); self.red('是同一個檔')
    def test_a_cc0_model_with_their_picture_is_red(self): self.write('styles/x/wall.glb', glb('../../third-party/jane-bricks/brick.webp')); self.red('整件要算 third-party/')
    def test_their_model_with_a_cc0_picture_is_green(self): self.write(f'{D}/wall.glb', glb('../../base/a.webp')); self.green()
    def test_a_link_from_the_cc0_part_is_red(self): os.symlink(f'../{D}', self.root + '/base/tex'); self.red('捷徑')
    def test_a_cc0_name_for_their_file_is_red(self): self.write('tools/r2/moved.json', json.dumps([[f'{D}/', 'base/bricks/']])); self.red('舊名字')
    def test_a_licence_that_is_a_link_is_red(self):
        os.remove(f'{self.root}/{D}/LICENSE'); self.write('x', MIT); os.symlink('../../x', f'{self.root}/{D}/LICENSE'); self.red('缺 LICENSE')

class Phone(Case):
    def made(self):
        made = {}
        for p in ('brick.webp', *tp.PAPERS):
            made[f'{D}/{p}'] = {'from': subprocess.run(['git', 'hash-object', f'{self.root}/{D}/{p}'], capture_output=True, text=True).stdout.strip(), 'file': f'phone/{D}/{p}'}
            self.write(f'phone/{D}/{p}', b'small' if p == 'brick.webp' else tp.paper(self.root, f'{D}/{p}'))
        self.write('phone/made.json', json.dumps(made))
    def test_papers_go_with_the_small_copies(self):
        self.write(f'phone/{D}/brick.webp', b'small'); self.red('沒有跟著手機版小檔'); self.made(); self.green()
        self.assertIn('手機版小檔', Path(self.root, 'phone', D, 'SOURCE.md').read_text(encoding='utf8'))
        self.write(f'phone/{D}/SOURCE.md', 'old'); self.red('SOURCE.md 沒有跟著')
    def test_phone_py_brings_them(self):
        try: import phone
        except ImportError: self.skipTest('needs Pillow')
        from PIL import Image
        Image.new('RGB', (1024, 1024)).save(f'{self.root}/{D}/brick.webp'); subprocess.run(['git', 'init', '-q', self.root], check=True); os.makedirs(self.root + '/phone')
        with mock.patch.object(phone, 'ROOT', self.root), mock.patch.object(phone, 'MADE', self.root + '/phone/made.json'), mock.patch('builtins.print'): phone.main([f'{D}/brick.webp'], False)
        self.assertEqual(list(json.loads(Path(self.root, 'phone/made.json').read_text())), [f'{D}/{p}' for p in ('brick.webp', *tp.PAPERS)]); self.green()

class Upload(Phone):
    def files(self):
        git = lambda *a: subprocess.run(['git', '-C', self.root, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], check=True, capture_output=True).stdout
        git('init', '-q'); git('add', '-A'); git('commit', '-qm', 'a')
        with mock.patch.object(upload, 'git', git), mock.patch.object(upload, 'MOVED', []): return upload.files_of('HEAD')
    def test_same_names_as_the_gate(self): self.assertEqual((upload.THIRD, upload.PAPERS), (tp.ZONE, tp.PAPERS))
    def test_the_papers_are_in_the_list(self):
        self.made(); L = self.files(); want = [f'{D}/{p}{s}' for p in ('brick.webp', *tp.PAPERS) for s in ('', '@phone')]
        self.assertEqual(sorted(p for p in L if p.startswith(D)), sorted(want)); self.assertIn('base/a.webp', L)
        for s in ('', '@phone'): self.assertRegex(L[f'{D}/LICENSE{s}'], r'^[0-9a-f]{40}\.txt$')
    def test_without_a_paper_nothing_of_the_source_goes_out(self):
        self.made(); os.remove(f'{self.root}/{D}/LICENSE'); L = self.files()
        self.assertEqual([p for p in L if p.startswith(D)], []); self.assertIn('base/a.webp', L)

class Library(unittest.TestCase):
    def test_the_library_is_green(self): self.assertEqual(tp.check(ROOT), [])
    def test_the_example_in_the_rules_is_right(self):
        text = Path(ROOT, 'third-party/README.md').read_text(encoding='utf8'); f = tp.fields(text[text.index('```markdown') + 11:])
        self.assertEqual([k for k in tp.FIELDS if not f.get(k)], []); self.assertEqual(f['名稱'], '範例貼圖'); self.assertIn(f['授權'], tp.TEXTS)
        for n in tp.TEXTS: self.assertIn(n, text)

if __name__ == '__main__': unittest.main()
