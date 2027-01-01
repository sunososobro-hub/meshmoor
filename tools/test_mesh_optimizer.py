"""python3 -m unittest discover -s tools -p test_mesh_optimizer.py"""
from collections import Counter
from pathlib import Path
import struct
import tempfile
import unittest

import bake
from mesh_optimizer import closed_boxes, skip_reason, enclosed, filter_faces, process


def tetrahedron():
    a, b, c, d = (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)
    return [(a, c, b), (a, b, d), (a, d, c), (b, c, d)]


def fixture():
    pos = [(0, 0, 0), (1, 0, 0), (0, 1, 0)] * 5
    binary = b''.join(struct.pack('<3f', *p) for p in pos)
    binary += struct.pack('<15H', *range(15))
    return bake.encode({
        'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
        'nodes': [{'mesh': 0, 'name': 'pivot', 'translation': [1, 2, 3]}],
        'meshes': [{'primitives': [{'attributes': {'POSITION': 0}, 'indices': 1}]}],
        'buffers': [{'byteLength': len(binary)}],
        'bufferViews': [{'buffer': 0, 'byteLength': 180},
                        {'buffer': 0, 'byteOffset': 180, 'byteLength': 30}],
        'accessors': [{'bufferView': 0, 'count': 15, 'type': 'VEC3', 'componentType': 5126,
                       'min': [0, 0, 0], 'max': [1, 1, 0]},
                      {'bufferView': 1, 'count': 15, 'type': 'SCALAR', 'componentType': 5123}],
    }, binary)


class Geometry(unittest.TestCase):
    def test_closed_convex_only(self):
        inside = ((.1, .1, .1), (.1, .2, .1), (.2, .1, .1))
        protruding = (*inside[:2], (.9, .9, .9))
        touching = (*inside[:2], (0, .2, .2))
        near = (*inside[:2], (.0001, .2, .2))
        shell = tetrahedron()
        self.assertEqual(enclosed(shell + [inside, protruding, touching, near], False).tolist(),
                         [False]*4 + [True, False, False, False])
        for unsafe in (shell[:-1], [t[::-1] for t in shell], shell + shell[:1]):
            self.assertFalse(enclosed(unsafe + [inside], False).any())

    def test_box_requires_complete_diagonals_and_winding(self):
        faces = []
        for axis in range(3):
            for side in range(2):
                def corner(u, v):
                    p = [side, u, v]
                    return tuple(p[-axis:] + p[:-axis])
                a, b, c, d = corner(0, 0), corner(1, 0), corner(1, 1), corner(0, 1)
                faces.extend([(a, b, c), (a, c, d)] if side else [(a, c, b), (a, d, c)])
        self.assertEqual(list(closed_boxes(faces)), [((0, 0, 0), (1, 1, 1))])
        self.assertFalse(list(closed_boxes(faces[:-1] + faces[-2:-1])))
        self.assertFalse(list(closed_boxes(faces[:-1] + [faces[-1][::-1]])))

    def test_seams_and_reversed_faces_survive(self):
        a, b, c = tetrahedron()[0]
        attrs = {'POSITION': [a, b, c, a, a, a, a],
                 'NORMAL': [(0, 0, 1)]*6 + [(0, 0, -1)],
                 'TEXCOORD_0': [(0, 0)]*4 + [(1, 1), (0, 0), (0, 0)],
                 'COLOR_0': [(1,)]*5 + [(0,), (1,)]}
        unique, remap = bake.weld(attrs)
        self.assertEqual(remap, [0, 1, 2, 0, 3, 4, 5])
        counts = Counter()
        ids = [(0, 1, 2), (1, 2, 0), (0, 2, 1), (3, 1, 2), (0, 1, 0)]
        self.assertEqual(filter_faces(unique['POSITION'], ids, False, counts),
                         [ids[0], ids[2], ids[3]])
        self.assertEqual(counts, Counter(duplicate=1, collapsed=1))

    def test_skip_sensitive_models(self):
        g = {'buffers': [{}], 'accessors': [], 'materials': [{}],
             'meshes': [{'primitives': [{'material': 0, 'attributes': {'POSITION': 0}}]}]}
        self.assertIsNone(skip_reason(g))
        for extra in [{'skins': [{}]}, {'animations': [{}]}, {'extensionsUsed': ['EXT_meshopt_compression']},
                      {'materials': [{'alphaMode': 'BLEND'}]}, {'materials': [{'alphaMode': 'MASK'}]},
                      {'images': [{'uri': 'tex/albedo.png'}]}, {'accessors': [{'sparse': {}}]},
                      {'meshes': [{'primitives': [{'targets': [{}]}]}]}]:
            self.assertTrue(skip_reason({**g, **extra}))

    def test_round_trip_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            src, dest = Path(root)/'a.glb', Path(root)/'b.glb'
            src.write_bytes(fixture())
            result = process(src, dest)
            self.assertEqual(result['status'], 'candidate')
            self.assertEqual(result['counts']['welded'], 12)
            self.assertEqual(result['counts']['duplicate'], 4)
            self.assertEqual(bake.tri_positions(dest), bake.tri_positions(src)[:1])
            self.assertEqual(bake.parse(src)[0]['nodes'], bake.parse(dest)[0]['nodes'])
            with self.assertRaises(FileExistsError):
                process(src, src)
            self.assertEqual(src.read_bytes(), fixture())
            self.assertEqual(process(dest, src)['status'], 'original')


if __name__ == '__main__':
    unittest.main()
