"""Offline A4 acceptance and non-overwrite tests."""
from copy import deepcopy
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import bake
import lod_audit as audit
from optimizer import accept
from test_mesh_optimizer import fixture


GOOD = dict(iou=1, mae=0, pixels=90, holes=0)


def metrics(n):
    return dict(triangles=n, draw_triangles=n, file_bytes=n*100, geometry_bytes=n*90,
                calls=2, vertices=n*2, primitives=2)


class AuditTests(unittest.TestCase):
    def test_rig_alpha_and_local_only(self):
        for mode in ('MASK', 'BLEND'):
            doc = dict(materials=[dict(alphaMode=mode)], nodes=[dict(skin=0)])
            self.assertIn('alpha', accept.flags(doc))
            self.assertIn('rig or animation', accept.flags(doc))
        for uri in ('https://example.org/file.jpg', '../../outside.png', '/etc/file.png'):
            with self.assertRaises(accept.Reject):
                accept.textures(dict(images=[dict(uri=uri)]), Path('styles/a.glb'))

    def test_damaged_container_is_not_promoted(self):
        with TemporaryDirectory() as td:
            src = Path(td)/'test.glb'
            src.write_bytes(fixture()[:-6])
            _, row = audit.prepare((src, None, None, None))
            self.assertTrue(all(row[n]['status'] == 'error' for n in audit.NAMES))
            self.assertEqual(src.read_bytes(), fixture()[:-6])

    def test_geometry_and_node_contract(self):
        with TemporaryDirectory() as td:
            path = Path(td)/'test.glb'
            path.write_bytes(fixture())
            g, binary = bake.parse(path)
        source = g, binary
        accept.check(source, source)
        other = deepcopy(g)
        other['nodes'][0]['translation'][1] += 1
        with self.assertRaisesRegex(accept.Reject, 'nodes'):
            accept.check(source, (other, binary))
        for index, message in [(0, 'collapsed'), (15, 'invalid geometry')]:
            raw = bytearray(binary)
            struct.pack_into('<H', raw, 182, index)
            with self.assertRaisesRegex(accept.Reject, message):
                accept.check(source, (g, raw))

    def test_worst_view_and_empty_projections(self):
        reason = accept.visual_reason
        self.assertIsNone(reason('far', [GOOD]*5 + [dict(GOOD, iou=.95)]))
        for change, result in [({'holes': 1}, 'new interior gap'), ({'iou': .95}, 'silhouette'),
                               ({'mae': .05}, 'colour error')]:
            self.assertEqual(reason('mid', [GOOD]*5 + [dict(GOOD, **change)]), result)
        self.assertEqual(reason('mid', [GOOD]*2 + [dict(GOOD, pixels=0)]*4), 'insufficient views')

    def test_cross_level_gain_and_render_failure(self):
        self.assertFalse(accept.gain(metrics(9), dict(metrics(5), calls=3)))
        self.assertFalse(accept.gain(metrics(9), dict(metrics(5), geometry_bytes=900)))
        for existing, missing in [('mid', 'far'), ('far', 'mid')]:
            row = {'near': metrics(10), existing: dict(status='existing', metrics=metrics(6)),
                   missing: dict(status='pending', metrics=metrics(6))}
            audit.decide(row, {missing: [GOOD]*6})
            self.assertEqual(row[missing]['status'], 'reject')
            self.assertEqual(row[existing]['status'], 'existing')
        row = dict(near=metrics(10), mid=dict(status='pending'), far=dict(status='pending'))
        audit.decide(row, {'error': 'texture unavailable'})
        self.assertTrue(all(row[n]['status'] == 'error' for n in audit.NAMES))

    def test_no_overwrite_including_partial_pairs(self):
        with TemporaryDirectory(dir='.') as td:
            root = Path(td).resolve().relative_to(Path.cwd())
            src = root/'test.glb'
            src.write_bytes(fixture())
            mid, far = (audit.sibling(src, k) for k in audit.NAMES)
            mid.write_bytes(b'existing')
            far.write_bytes(b'existing')
            self.assertEqual(audit.inspect(src, root/'work', None, {}),
                             {n: {'status': 'existing'} for n in audit.NAMES})
            far.unlink()
            work, out = root/'work', root/'out'
            (work/far).parent.mkdir(parents=True)
            (work/far).write_bytes(b'new')
            row = dict(near=metrics(10), mid=dict(status='existing', metrics=metrics(6)),
                       far=dict(status='pending', metrics=metrics(5)))
            group = [(src, row)]
            with patch.object(audit, 'render', return_value={str(src): dict(far=[GOOD]*6)}):
                audit.review(group, work, out, None, None)
            self.assertEqual((out/'accepted'/far).read_bytes(), b'new')
            with self.assertRaises(FileExistsError):
                audit.review(group, work, out, None, None)
            self.assertFalse(far.exists())
            self.assertEqual(mid.read_bytes(), b'existing')
            self.assertEqual(src.read_bytes(), fixture())


if __name__ == '__main__':
    unittest.main()
