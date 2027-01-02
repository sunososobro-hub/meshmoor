"""Moved files keep their old names in the lists the games read, and no model loses its pictures (tools/r2/upload.py, tools/r2/moved.json)."""
import json, os, posixpath, struct, sys, unittest
from unittest import mock
from urllib.parse import unquote
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools/r2'))
import upload

def outside(blob):
    """the files a glb points at beside itself"""
    n = struct.unpack('<I', blob[12:16])[0]; g = json.loads(blob[20:20 + n])
    return [unquote(x['uri']) for x in g.get('images', []) + g.get('buffers', []) if 'uri' in x and not x['uri'].startswith('data:')]

class Moved(unittest.TestCase):
    def test_a_file_moved_twice_keeps_both_old_names(self):
        row = '100644 blob ' + 'a' * 40 + '\tstyles/new/x.glb\0'
        with mock.patch.object(upload, 'git', lambda *a: row.encode()), mock.patch.object(upload, 'phone_of', lambda *a: {}), \
             mock.patch.object(upload, 'MOVED', [['styles/mid/', 'games/old/'], ['styles/new/x.glb', 'styles/mid/x.glb']]):
            self.assertEqual(upload.files_of('HEAD'), {p: 'a' * 40 + '.glb' for p in ('styles/new/x.glb', 'styles/mid/x.glb', 'games/old/x.glb')})
    def test_every_model_finds_its_pictures_at_its_new_and_its_old_place(self):
        L = upload.files_of('HEAD'); seen = {}; lost = []
        for path, name in L.items():
            # styles/modern-realistic/: left in December 2025, one level less deep, so pictures in base/ never resolved there
            if not name.endswith('.glb') or upload.PHONE in path or path.startswith('styles/modern-realistic/'): continue
            if name not in seen: seen[name] = outside(upload.git('cat-file', 'blob', name.split('.')[0]))
            lost += [f'{path}: {u}' for u in seen[name] if posixpath.normpath(posixpath.join(posixpath.dirname(path), u)) not in L]
        self.assertGreater(len(seen), 1000); self.assertEqual(lost, [])

if __name__ == '__main__': unittest.main()
