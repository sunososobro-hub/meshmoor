"""A1. Offline, lossless attribute processing for static GLBs. See docs/mesh-optimizer.md."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import struct

import numpy as np

import bake


def closed_boxes(triangles, double_sided=False):
    """Prove all six rectangles exist. An AABB alone doesn't prove enclosure."""
    halves = defaultdict(int)
    for triangle in triangles:
        # (u, v, axis) is right-handed. Pair only complementary halves
        # (opposite missing corners) with the same outward winding.
        for axis in range(3):
            a, b, c = triangle
            if a[axis] != b[axis] or a[axis] != c[axis]:
                continue
            u, v = (axis + 1) % 3, (axis + 2) % 3
            xs, ys = {p[u] for p in triangle}, {p[v] for p in triangle}
            if len(xs) != 2 or len(ys) != 2:
                continue
            cross = (b[u]-a[u])*(c[v]-a[v]) - (c[u]-a[u])*(b[v]-a[v])
            if not cross:
                continue
            x, y = min(xs), min(ys)
            missing = 6 - sum(2*(p[u] != x) + (p[v] != y) for p in triangle)
            for sign in ((False, True) if double_sided else (cross > 0,)):
                key = (axis, sign, a[axis], x, max(xs), y, max(ys))
                halves[key] |= 1 << missing
            break
    rects = {k for k, mask in halves.items() if mask & 9 == 9 or mask & 6 == 6}
    # Join -X and -Y on their common edge. Require the other four sides too.
    edges = defaultdict(list)
    for axis, positive, y, z, Z, x, X in rects:
        if axis == 1 and not positive:
            edges[x, y, z, Z].append(X)
    for axis, positive, x, y, Y, z, Z in rects:
        if axis or positive:
            continue
        for X in edges.get((x, y, z, Z), ()):
            if {(0, True, X, y, Y, z, Z), (1, True, Y, z, Z, x, X),
                (2, False, z, x, X, y, Y), (2, True, Z, x, X, y, Y)} <= rects:
                yield (x, y, z), (X, Y, Z)


def convex_shells(triangles):
    """Yield small closed components with consistent outward winding.

    Join by position across hard normals and UV seams. Each directed edge
    must have exactly one reverse edge. Refuse non-manifold components.
    """
    edges = defaultdict(list)
    for i, (a, b, c) in enumerate(triangles):
        for u, v in ((a, b), (b, c), (c, a)):
            edges[u, v].append(i)
    visited = set()
    for seed in range(len(triangles)):
        if seed in visited:
            continue
        stack, component, closed = [seed], [], True
        while stack:
            i = stack.pop()
            if i in visited:
                continue
            visited.add(i)
            component.append(i)
            a, b, c = triangles[i]
            for u, v in ((a, b), (b, c), (c, a)):
                other = edges.get((v, u), ())
                if len(edges[u, v]) != 1 or len(other) != 1:
                    closed = False
                else:
                    stack.append(other[0])
        if closed and 4 <= len(component) <= 256:
            yield component


def enclosed(triangles, double_sided):
    points = np.asarray(triangles, dtype=np.float64)
    low, high = points.min(axis=1), points.max(axis=1)
    # Leave a clearance of 1/1000 of the longest extent to avoid exposing
    # nearly coincident surfaces through depth/rasterization precision.
    epsilon = max(1., np.abs(points).max()) * 1e-8
    margin = max(100 * epsilon, (high.max(axis=0) - low.min(axis=0)).max() * .001)
    hidden = np.zeros(len(points), dtype=bool)

    def strictly_inside(lo, hi):
        inside = (low[:, 0] > lo[0]+margin) & (high[:, 0] < hi[0]-margin)
        for axis in (1, 2):
            inside &= low[:, axis] > lo[axis]+margin
            inside &= high[:, axis] < hi[axis]-margin
        return inside

    # Adjacent boxes often share edges, so a component walk alone misses them.
    for lo, hi in closed_boxes(triangles, double_sided):
        hidden |= strictly_inside(lo, hi)
    for shell in convex_shells(triangles):
        faces = points[shell]
        lo, hi = faces.min(axis=(0, 1)), faces.max(axis=(0, 1))
        inside = strictly_inside(lo, hi)
        inside[shell] = False
        if not inside.any():
            continue
        # AABB is just a broad phase. All shell vertices must be on or
        # behind each outward plane. Test every corner against every plane.
        a, b, c = faces.transpose(1, 0, 2)
        normals = np.cross(b-a, c-a)
        lengths = np.linalg.norm(normals, axis=1)
        if not lengths.all():
            continue
        normals /= lengths[:, None]
        offset = (normals*a).sum(axis=1)
        if (faces.reshape(-1, 3) @ normals.T - offset > epsilon).any():
            continue
        candidates = np.flatnonzero(inside)
        for start in range(0, len(candidates), 512):
            group = candidates[start:start+512]
            distance = points[group] @ normals.T - offset
            hidden[group] |= (distance < -margin).all(axis=(1, 2))
    return hidden


def filter_faces(pos, ids, double_sided, counts):
    seen, keep = set(), []
    for a, b, c in ids:
        key = min((a, b, c), (b, c, a), (c, a, b))
        if key in seen:
            counts['duplicate'] += 1
            continue
        seen.add(key)
        keep.append((a, b, c))
    triangles = [tuple(pos[i] for i in t) for t in keep]
    a, b, c = np.asarray(triangles, dtype=np.float64).transpose(1, 0, 2)
    flat = ~np.cross(b-a, c-a).any(axis=1)
    if flat.any():
        counts['collapsed'] += int(flat.sum())
        keep = [t for t, drop in zip(keep, flat) if not drop]
        triangles = [t for t, drop in zip(triangles, flat) if not drop]
        if not keep:
            raise KeepOriginal('empty primitive')
    # Each face must be strictly inside a single convex solid.
    hidden = enclosed(triangles, double_sided)
    counts['enclosed'] += int(hidden.sum())
    return [t for t, drop in zip(keep, hidden) if not drop]


def primitives(g):
    return [p for mesh in g['meshes'] for p in mesh['primitives']]


def stats(g, size):
    """Count shared attribute/index storage once. No textures or driver padding."""
    ps = primitives(g)
    acc = g['accessors']
    used = set()
    positions = set()
    tris = 0
    for p in ps:
        ai = p['attributes']['POSITION']
        positions.add(ai)
        used.update(p['attributes'].values())
        used.add(p.get('indices', ai))
        tris += acc[p.get('indices', ai)]['count'] // 3
    return dict(triangles=tris, vertices=sum(acc[i]['count'] for i in positions),
                primitives=len(ps), geometry_bytes=sum(
                    acc[i]['count'] * bake.NC[acc[i]['type']] *
                    struct.calcsize(bake.CT[acc[i]['componentType']]) for i in used),
                file_bytes=size)


def skip_reason(g):
    if g.get('animations') or g.get('skins') or any('skin' in n for n in g.get('nodes', [])):
        return 'rig or animation'
    if g.get('extensionsUsed') or g.get('extensionsRequired'):
        return 'extension'
    if len(g['buffers']) != 1 or 'uri' in g['buffers'][0] or any(
            'uri' in im for im in g.get('images', [])):
        return 'external data'
    if any('sparse' in a for a in g['accessors']):
        return 'sparse'
    for p in primitives(g):
        if p.get('mode', 4) != 4 or p.get('targets') or 'JOINTS_0' in p['attributes']:
            return 'non-triangle or deformable'
        if 'material' in p and g['materials'][p['material']].get('alphaMode', 'OPAQUE') != 'OPAQUE':
            return 'alpha'


class KeepOriginal(Exception):
    pass


def optimize(g, binary, counts):
    """Edit private accessors only. Preserve original IDs, types, view targets and metadata."""
    ps = primitives(g)
    acc = g['accessors']
    refs = Counter(i for p in ps for i in p['attributes'].values())
    refs.update(p['indices'] for p in ps if 'indices' in p)
    views = g['bufferViews']
    owners = Counter(a['bufferView'] for a in acc)
    owners.update(im['bufferView'] for im in g.get('images', []))
    changes = {}

    def put(ai, values):
        a = acc[ai]
        pack = struct.Struct('<' + bake.CT[a['componentType']] * bake.NC[a['type']]).pack
        changes[a['bufferView']] = b''.join(pack(*v) for v in values)
        a['count'] = len(values)
        for name, op in [('min', min), ('max', max)]:
            if name in a:
                a[name] = list(map(op, zip(*values)))

    for p in ps:
        attrs = p['attributes']
        indices = list(attrs.values()) + ([p['indices']] if 'indices' in p else [])
        if any(refs[i] > 1 or owners[acc[i]['bufferView']] > 1 or acc[i].get('byteOffset')
               or 'byteStride' in views[acc[i]['bufferView']] for i in indices):
            counts['shared_or_strided_skipped'] += 1
            continue
        source = {k: bake.read_acc(g, binary, ai)[0] for k, ai in attrs.items()}
        uniq, remap = bake.weld(source)
        n = len(remap)
        idx = [v[0] for v in bake.read_acc(g, binary, p['indices'])[0]] if 'indices' in p else range(n)
        if len(idx) % 3 or max(idx) >= n or min(idx) < 0:
            raise ValueError('invalid indices')
        ids = [remap[i] for i in idx]
        mat = g['materials'][p['material']] if 'material' in p else {}
        triples = zip(ids[::3], ids[1::3], ids[2::3])
        faces = filter_faces(uniq['POSITION'], triples, mat.get('doubleSided'), counts)
        live = sorted({i for t in faces for i in t})
        if len(live) == n and len(faces)*3 == len(idx):
            continue
        pos = [uniq['POSITION'][i] for i in live]
        for op in (min, max):
            if list(map(op, zip(*pos))) != list(map(op, zip(*source['POSITION']))):
                raise KeepOriginal('bounds changed')
        counts['welded'] += n - len(uniq['POSITION'])
        counts['unused'] += len(uniq['POSITION']) - len(live)
        for k, ai in attrs.items():
            put(ai, [uniq[k][i] for i in live])
        if 'indices' not in p:
            p['indices'] = len(acc)
            acc.append(dict(bufferView=len(views), componentType=5123 if len(live) < 65536 else 5125,
                            type='SCALAR'))
            views.append(dict(buffer=0, target=34963))
        dense = {old: i for i, old in enumerate(live)}
        put(p['indices'], [(dense[i],) for t in faces for i in t])

    if not changes:
        return None
    data = bytearray()
    for i, view in enumerate(views):
        start = view.get('byteOffset', 0)
        raw = changes[i] if i in changes else binary[start:start+view['byteLength']]
        data.extend(b'\0' * (-len(data) % 4))
        view.update(byteOffset=len(data), byteLength=len(raw))
        data.extend(raw)
    g['buffers'][0]['byteLength'] = len(data)
    return bake.encode(g, data)


def process(src, dest):
    with src.open('rb') as stream:
        magic, version, length = struct.unpack('<4sII', stream.read(12))
    if magic != b'glTF' or version != 2 or length != src.stat().st_size:
        raise ValueError('invalid GLB header')
    g, binary = bake.parse(src)
    reason = skip_reason(g)
    if reason:
        return dict(status='original', reason=reason)
    if len(binary) < g['buffers'][0]['byteLength'] or any(
            v.get('byteOffset', 0) + v['byteLength'] > len(binary) for v in g['bufferViews']):
        raise ValueError('truncated GLB buffer')
    before = stats(g, length)
    report = dict(before=before, after=before, status='original')
    counts = Counter()
    try:
        blob = optimize(g, binary, counts)
    except KeepOriginal as exc:
        return dict(report, reason=str(exc))
    report['counts'] = dict(counts)
    if blob is None:
        return dict(report, reason='no safe reduction')
    after = stats(g, len(blob))
    if any(after[k] > before[k] for k in before):
        return dict(report, reason='budget')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open('xb') as out:
        out.write(blob)
    return dict(report, after=after, status='candidate')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='new directory')
    parser.add_argument('inputs', nargs='+', type=Path, help='GLBs or directories under cwd')
    args = parser.parse_args()
    paths = set()
    for path in args.inputs:
        for f in path.rglob('*.glb') if path.is_dir() else [path]:
            if not f.is_file() or f.suffix != '.glb' or not f.resolve().is_relative_to(Path.cwd()):
                parser.error(f'invalid input: {f}')
            paths.add(f.resolve().relative_to(Path.cwd()))
    if not paths or args.out.exists():
        parser.error('need GLBs and a fresh output directory')
    args.out.mkdir(parents=True)
    errors = 0
    results = {}
    for src in sorted(paths):
        try:
            result = process(src, args.out / src)
        except (ValueError, KeyError, IndexError, TypeError, struct.error, OSError) as exc:
            errors += 1
            result = dict(status='error', reason=str(exc))
        results[src.as_posix()] = result
        print(src, result['status'], result.get('reason', result.get('counts')))
    (args.out / 'report.json').write_text(json.dumps(results, indent=2)+'\n')
    return int(errors > 0)


if __name__ == '__main__':
    raise SystemExit(main())
