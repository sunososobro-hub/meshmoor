"""Offline LOD invariants. Synthetic data only, no Node installation required."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

import bake
from mesh_optimizer import stats
from optimizer import levels
from test_mesh_optimizer import fixture


class LodTests(unittest.TestCase):
    def test_support_face_and_uv(self):
        pos = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 10]], dtype='<f4')
        attrs = {'POSITION': 0, 'TEXCOORD_0': 1}
        job = levels.job({'accessors': [{}, {'normalized': True}]},
                         {0: pos, 1: np.full((4, 2), 65535, dtype='<u2'),
                          2: np.array([[0], [1], [2], [1], [2], [3]])},
                         {'attributes': attrs, 'indices': 2})
        self.assertEqual(job['locks'], [1]*4)
        self.assertEqual(job['attributes'], [[1., 1.]]*4)

    def test_shared_positions_compact_as_union(self):
        p = {'attributes': {'POSITION': 0}, 'indices': 1, 'material': 0}
        g = {'buffers': [{}], 'bufferViews': [{'byteLength': 3}],
             'images': [{'bufferView': 0}],
             'accessors': [{'componentType': 5126, 'type': 'VEC3', 'min': [], 'max': []},
                           {'componentType': 5123, 'type': 'SCALAR'}],
             'meshes': [{'primitives': [p, dict(deepcopy(p), material=1)]}]}
        arrays = {0: np.arange(15, dtype='<f4').reshape(5, 3), 1: np.array([], dtype='<u2')}
        blob = levels.repack(g, b'abc', arrays, [[0, 1, 3], [4, 3, 1]])
        with TemporaryDirectory() as td:
            path = Path(td)/'shared.glb'
            path.write_bytes(blob)
            g, b = bake.parse(path)
        self.assertEqual(b[:3], b'abc')
        self.assertEqual(g['accessors'][0]['count'], 4)
        self.assertEqual(g['accessors'][0]['max'], [12, 13, 14])
        a, c = g['meshes'][0]['primitives']
        self.assertEqual(a['attributes'], c['attributes'])
        self.assertEqual(c['material'], 1)
        self.assertEqual(bake.read_acc(g, b, c['indices'])[0], [(3,), (2,), (1,)])

    def test_non_improving_level_reuses_previous(self):
        with TemporaryDirectory(dir='.') as td:
            base = Path(td).resolve().relative_to(Path.cwd())
            src = base/'sample.glb'
            src.write_bytes(fixture())
            g, _ = bake.parse(src)
            m = stats(g, len(fixture()))
            options = [(b'mid', dict(m, triangles=3)), (b'far', dict(m, triangles=4))]
            with patch.object(levels, 'options_for', return_value=options):
                result = levels.generate(src, base/'out', None, levels.LEVELS)
            self.assertEqual(result['fallback'], ['far'])
            self.assertEqual((base/'out'/src.with_name('sample_far.glb')).read_bytes(), b'mid')
            self.assertEqual((base/'out'/src).read_bytes(), src.read_bytes())
            with self.assertRaises(SystemExit):
                levels.batch(base/'out', [src], src)
            with self.assertRaises(SystemExit):
                levels.batch(base/'more', [base/'out'/src.with_name('sample_mid.glb')], src)


if __name__ == '__main__':
    unittest.main()
