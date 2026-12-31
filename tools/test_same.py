import os, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import same
from base import glb

def pack(j, b=b'\1\2\3\4'): return glb.pack(j, b)

class Differs(unittest.TestCase):
    def test_generator_only(self): self.assertIsNone(same.differs(pack({'asset': {'generator': 'a'}}), pack({'asset': {'generator': 'b'}}), 'x.glb'))
    def test_json(self): self.assertEqual(same.differs(pack({'nodes': [1]}), pack({'nodes': [2]}), 'x.glb'), 'nodes')
    def test_binary(self): self.assertIn('binary', same.differs(pack({}), pack({}, b'\1\2\3\5'), 'x.glb'))
    def test_cut_short(self): self.assertIn('unreadable', same.differs(pack({}), pack({})[:-2], 'x.glb'))
    def test_files(self): self.assertEqual(set(same.compare({'a': b'1', 'b': b'1', 'c': b'1'}, {'a': b'1', 'b': b'2', 'd': b'1'})), {'b', 'c', 'd'})

class WholeRun(unittest.TestCase):
    """a small repository whose script writes one file"""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.old = os.getcwd(); os.chdir(self.t.name); os.mkdir('tools')
        self.g('init', '-q', '-b', 'main'); self.g('config', 'user.email', 'a@b'); self.g('config', 'user.name', 'a')
        self.commit("open('out.txt', 'w').write('1')"); self.g('tag', 'base')
    def tearDown(self): os.chdir(self.old); self.t.cleanup()
    def g(self, *a): subprocess.run(['git', *a], check=True, capture_output=True)
    def commit(self, code):
        with open('tools/make.py', 'w') as f: f.write(code)
        self.g('add', '-A'); self.g('commit', '-qm', 'x')
    def judge(self): return same.main(['--base', 'base', '--', sys.executable, 'tools/make.py'])
    def test_same(self): self.commit("v = '1'\nopen('out.txt', 'w').write(v)"); self.assertEqual(self.judge(), 0)
    def test_different(self): self.commit("open('out.txt', 'w').write('2')"); self.assertEqual(self.judge(), 1)
    def test_crash(self): self.commit('raise SystemExit(3)'); self.assertEqual(self.judge(), 2)
    def test_writes_nothing(self): self.commit('pass'); self.g('tag', '-f', 'base'); self.assertEqual(self.judge(), 2)
    def test_random_base(self): self.commit("import os\nopen('out.txt', 'wb').write(os.urandom(8))"); self.g('tag', '-f', 'base'); self.assertEqual(self.judge(), 2)

if __name__ == '__main__': unittest.main()
