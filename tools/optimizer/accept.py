"""A4 structural and visual gates. Only static opaque triangle meshes are eligible."""
from pathlib import Path
from urllib.parse import unquote, urlsplit

import numpy as np

import bake
import budget
from mesh_optimizer import primitives, skip_reason, stats


class Reject(ValueError):
    """A model or candidate is not safe to promote."""


def textures(doc, src):
    """Allow only existing local pictures under library roots, never arbitrary URLs."""
    files = {}
    for image in doc.get('images', []):
        if 'uri' not in image:
            continue
        uri = urlsplit(image['uri'])
        path = Path(unquote(uri.path))
        if uri.scheme or uri.netloc or path.is_absolute() or uri.query or uri.fragment:
            raise Reject('unsupported image URL')
        file = (src.parent / path).resolve()
        if (not any(file.is_relative_to(Path(root).resolve()) for root in ('base', 'styles'))
                or file.suffix.lower() not in ('.jpg', '.jpeg', '.png', '.webp')
                or not file.is_file()):
            raise Reject('missing or non-library image')
        files[file.relative_to(Path.cwd()).as_posix()] = file
    return files


def flags(g):
    # Record all applicable blockers, even if a model also has extensions.
    reasons = []
    if g.get('skins') or g.get('animations') or any('skin' in n for n in g.get('nodes', [])):
        reasons.append('rig or animation')
    if any(m.get('alphaMode', 'OPAQUE') != 'OPAQUE' for m in g.get('materials', [])):
        reasons.append('alpha')
    if not g.get('meshes'):
        return reasons + ['no mesh']
    if any('targets' in p or any(k.startswith(('WEIGHTS_', 'JOINTS_')) for k in p['attributes'])
           for p in primitives(g)):
        reasons.append('deformable')
    # Relative images are checked separately. External geometry remains unsupported.
    reason = skip_reason(dict(g, images=[]))
    if reason and reason not in reasons:
        reasons.append(reason)
    return reasons


def measure(path, source=None):
    # The temporary GLB uses the same relative image URLs as its source.
    root = str(source or path)
    read = budget.disk('.')
    return budget.measure(root, lambda p: path.read_bytes() if p == root else read(p))


def metrics(path, g, measured=None):
    m = stats(g, path.stat().st_size)
    tri, pixels, _, calls, _, _ = measured or measure(path)
    # Explicit model for comparison, not an allocation counter. No mipmaps.
    m.update(draw_triangles=tri, calls=calls, texture_pixels=pixels,
             estimated_gpu_bytes=m['geometry_bytes'] + 4*pixels)
    return m


def info(g, binary, p):
    attrs = p['attributes']
    pos = np.asarray(bake.read_acc(g, binary, attrs['POSITION'])[0], dtype=float)
    ids = (np.asarray(bake.read_acc(g, binary, p['indices'])[0]).ravel()
           if 'indices' in p else np.arange(len(pos)))
    if (not len(ids) or len(ids) % 3 or ids.min() < 0 or ids.max() >= len(pos)
            or not np.isfinite(pos).all()):
        raise Reject('invalid geometry')
    if any(g['accessors'][ai]['count'] != len(pos) for ai in attrs.values()):
        raise Reject('attribute count')
    pts = pos[ids]
    a, b, c = pts.reshape(-1, 3, 3).transpose(1, 0, 2)
    zero = int((~np.cross(b-a, c-a).any(axis=1)).sum())
    return np.stack((pts.min(0), pts.max(0))), zero


def check(source, candidate):
    g, binary = source
    other, raw = candidate
    if flags(other):
        raise Reject('unsafe candidate')
    for key in ('scene', 'scenes', 'nodes', 'materials', 'textures', 'samplers', 'cameras'):
        if g.get(key) != other.get(key):
            raise Reject('changed ' + key)
    for a, b in zip(g.get('images', []), other.get('images', []), strict=True):
        if {k: v for k, v in a.items() if k != 'bufferView'} != {
                k: v for k, v in b.items() if k != 'bufferView'}:
            raise Reject('changed image reference')
        if 'bufferView' in a:
            def image(doc, data, im):
                v = doc['bufferViews'][im['bufferView']]
                start = v.get('byteOffset', 0)
                return data[start:start+v['byteLength']]
            if image(g, binary, a) != image(other, raw, b):
                raise Reject('changed embedded image')
    for m, n in zip(g['meshes'], other['meshes'], strict=True):
        if m.get('name') != n.get('name'):
            raise Reject('mesh name')
        for p, q in zip(m['primitives'], n['primitives'], strict=True):
            if p.get('material') != q.get('material') or p['attributes'].keys() != q['attributes'].keys():
                raise Reject('material or attributes')
            for k, ai in q['attributes'].items():
                acc = other['accessors'][ai]
                if k in ('NORMAL', 'COLOR_0') and acc['componentType'] == 5126:
                    raise Reject('not baked')
                if not np.isfinite(bake.read_acc(other, raw, ai)[0]).all():
                    raise Reject('non-finite attribute')
            old, old_bad = info(g, binary, p)
            new, new_bad = info(other, raw, q)
            if not np.array_equal(old, new):
                raise Reject('primitive bounds')
            if new_bad > old_bad:
                raise Reject('new collapsed faces')


def gain(before, after):
    return (after['triangles'] < before['triangles']
            and after['draw_triangles'] < before['draw_triangles']
            and after['file_bytes'] < before['file_bytes']
            and all(after[k] <= before[k] for k in before))


def visual_reason(level, views):
    # Ignore a truly edge-on blank projection only when both renders are blank.
    valid = [v for v in views if v['pixels'] > 0]
    if len(valid) < 3:
        return 'insufficient views'
    min_iou, max_mae = (.97, .04) if level == 'mid' else (.94, .06)
    if any(v['holes'] for v in valid):
        return 'new interior gap'
    if min(v['iou'] for v in valid) < min_iou:
        return 'silhouette'
    if max(v['mae'] for v in valid) > max_mae:
        return 'colour error'
    return None
