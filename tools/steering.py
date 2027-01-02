#!/usr/bin/env python3
"""Which way a steering wheel faces (#581). The nose of a vehicle is +z, so the top of the rim leans away from the driver: its mean z is larger than that of the bottom.
  python3 tools/steering.py [file.glb ...]     every GLB with a `steering_wheel` node (default: the whole library); exit 1 when one is back to front
`tools/check.py --budget` runs it. A wheel that is merged into `cabin` has no node and is not seen here: give it one, or look at a picture."""
import json, os, struct, sys

ROOTS, NODE = ('base', 'styles', 'games', 'third-party'), 'steering_wheel'
EDGE, LEAN = .2, .25                # top and bottom: this share of the height; they stand at least this share of the height apart (a wheel within 14 degrees of upright does not pass)

def head(path):
    """(json, where the binary data starts) without reading the pictures"""
    with open(path, 'rb') as f:
        n = struct.unpack('<5I', f.read(20))[3]; return json.loads(f.read(n)), 28 + n

def points(path, j, at, node):
    """vertices of a node in its own frame, pivot at 0: y up, +z ahead"""
    x, y, z, w = node.get('rotation', (0, 0, 0, 1)); s = node.get('scale', (1, 1, 1)); out = []
    with open(path, 'rb') as f:
        for p in j['meshes'][node['mesh']]['primitives']:
            a = j['accessors'][p['attributes']['POSITION']]; v = j['bufferViews'][a['bufferView']]
            if a['componentType'] != 5126: raise ValueError(f'{path}: {NODE} positions are not float')
            step = v.get('byteStride', 12); f.seek(at + v.get('byteOffset', 0) + a.get('byteOffset', 0)); d = f.read(step * (a['count'] - 1) + 12)
            out += [[c * k for c, k in zip(struct.unpack_from('<3f', d, i * step), s)] for i in range(a['count'])]
    if (x, y, z) == (0, 0, 0): return out
    R = ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)), (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)), (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))
    return [[sum(r * c for r, c in zip(row, q)) for row in R] for q in out]

def lean(P):
    """how far ahead of the bottom edge the top edge is, as a share of the height; a wheel the right way round is above 0"""
    y = [p[1] for p in P]; lo, hi = min(y), max(y); h = hi - lo; mean = lambda q: sum(q) / len(q)
    return (mean([p[2] for p in P if p[1] >= hi - h * EDGE]) - mean([p[2] for p in P if p[1] <= lo + h * EDGE])) / h

def wrong(paths):
    """([(path, lean)] of the wheels that face the wrong way, how many wheels were looked at)"""
    bad, n = [], 0
    for path in paths:
        j, at = head(path)
        for node in j.get('nodes', []):
            if node.get('name') != NODE or 'mesh' not in node: continue
            n += 1; k = lean(points(path, j, at, node))
            if k < LEAN: bad.append((path, k))
    return bad, n

def library(root='.'):
    return sorted(os.path.join(d, f) for r in ROOTS for d, _, F in os.walk(os.path.join(root, r)) for f in F if f.endswith('.glb'))

def main(paths=None):
    bad, n = wrong(paths or library())
    for path, k in bad: print(f'{path}: steering wheel back to front or upright, top edge {k:+.2f} of its height ahead of the bottom edge, at least +{LEAN} wanted (nose is +z; see tools/steering.py)')
    print(f'steering wheels: {n} looked at, {len(bad)} wrong'); return 1 if bad else 0

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
