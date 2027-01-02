"""A2. Offline GLB material batching and lossless PNG packing. See docs/mesh-optimizer-materials.md."""
import argparse
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import struct
import zlib

import numpy as np
from PIL import Image

import bake
from mesh_optimizer import primitives, stats

QUANT = 'KHR_mesh_quantization'


def png_pack(raw):
    """Recompress IDAT. Only refilter simple RGB(A) after verifying decoded pixels."""
    if not raw.startswith(b'\x89PNG\r\n\x1a\n'):
        return raw
    chunks, compressed, i = [], [], 8
    while i < len(raw):
        size, kind = struct.unpack_from('>I4s', raw, i)
        j = i + size + 12
        if j > len(raw) or zlib.crc32(raw[i+4:j-4]) != struct.unpack_from('>I', raw, j-4)[0]:
            raise ValueError('bad PNG chunk')
        if kind in (b'acTL', b'fcTL', b'fdAT'):
            return raw
        if kind == b'IDAT':
            if not compressed:
                chunks.append(None)
            compressed.append(raw[i+8:j-4])
        else:
            chunks.append(raw[i:j])
        i = j
        if kind == b'IEND':
            if raw[i:].strip(b'\0'):
                return raw
            break
    if not compressed:
        return raw
    stream = zlib.decompressobj()
    data = stream.decompress(b''.join(compressed), 64 * 1024**2)
    if not stream.eof or stream.unused_data:
        return raw
    def encode(strategy):
        obj = zlib.compressobj(9, zlib.DEFLATED, 15, 9, strategy)
        return obj.compress(data) + obj.flush()
    payload = min(map(encode, (zlib.Z_DEFAULT_STRATEGY, zlib.Z_FILTERED)), key=len)
    tag = b'IDAT' + payload
    block = struct.pack('>I', len(payload)) + tag + struct.pack('>I', zlib.crc32(tag))
    packed = raw[:8] + b''.join(block if c is None else c for c in chunks)
    # Without ancillary chunks, try new PNG row filters as well.
    if len(chunks) == 3 and raw[24:26] in (b'\x08\x02', b'\x08\x06'):
        with Image.open(BytesIO(raw)) as im:
            if im.width * im.height <= 4096**2:
                buffer = BytesIO()
                im.save(buffer, format='PNG', optimize=True)
                alt = buffer.getvalue()
                if len(alt) < len(packed):
                    with Image.open(BytesIO(alt)) as check:
                        if check.mode == im.mode and check.size == im.size and check.tobytes() == im.tobytes():
                            packed = alt
    if len(packed) >= len(raw):
        return raw
    if zlib.decompress(payload) != data:
        raise ValueError('PNG mismatch')
    return packed


def supported(g):
    if g.get('animations') or g.get('skins') or any('skin' in n for n in g.get('nodes', [])):
        return 'animated or skinned'
    if set(g.get('extensionsUsed', []) + g.get('extensionsRequired', [])) - {'KHR_texture_transform', QUANT}:
        return 'unsupported extension'
    if len(g['buffers']) != 1 or 'uri' in g['buffers'][0] or any('uri' in im for im in g.get('images', [])):
        return 'external data'
    if any('sparse' in a for a in g['accessors']):
        return 'sparse'
    if any(m.get('alphaMode', 'OPAQUE') != 'OPAQUE' for m in g.get('materials', [])):
        return 'transparent'
    for p in primitives(g):
        if p.get('mode', 4) != 4 or 'indices' not in p or 'targets' in p or 'JOINTS_0' in p['attributes']:
            return 'unsupported geometry'


def group_key(g, p):
    # Only a base colour may differ. Preserve physical parameters and texture bindings.
    if set(p) - {'mode', 'material', 'indices', 'attributes'} or 'material' not in p:
        return
    mat = deepcopy(g['materials'][p['material']])
    if 'extensions' in mat or 'extras' in mat:
        return
    mat.pop('name', None)
    pbr = mat.setdefault('pbrMetallicRoughness', {})
    color = pbr.pop('baseColorFactor', [1]*4)
    if len(color) != 4 or color[3] != 1 or not all(0 <= v <= 1 for v in color):
        return
    attrs = p['attributes']
    if not {'POSITION', 'NORMAL'} <= attrs.keys() or set(attrs) - {'POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1'}:
        return
    descr = []
    for k, i in sorted(attrs.items()):
        a = g['accessors'][i]
        if 'extras' in a or 'name' in a:
            return
        descr.append((k, a['componentType'], a['type'], a.get('normalized', False)))
    if any(g['accessors'][attrs[n]]['componentType'] != 5126 for n in ('POSITION','NORMAL')):
        return
    return json.dumps(mat, sort_keys=True), tuple(descr)


def batches(g, static_parts):
    """Limit merges to adjacent primitives or static sibling leaves with identical local frames."""
    nodes = g['nodes']
    meshes = g['meshes']
    refs = [n['mesh'] for n in nodes if 'mesh' in n]
    if sorted(refs) != list(range(len(meshes))) or len(g['scenes']) != 1:
        return
    children = [g['scenes'][0].get('nodes', [])] + [n.get('children', []) for n in nodes]
    if sorted(i for group in children for i in group) != list(range(len(nodes))):
        return
    def runs(items):
        last, run = None, []
        for ni, p in items:
            key = group_key(g, p) if p is not None else None
            if key is not None and not static_parts:
                key = (key, p['material'])
            if key is None or key != last:
                if len(run) > 1:
                    yield run
                run = []
            if key is not None:
                run.append((ni, p))
            last = key
        if len(run) > 1:
            yield run

    for ni, n in enumerate(nodes):
        if 'mesh' in n:
            yield from runs((ni, p) for p in meshes[n['mesh']]['primitives'])
    if static_parts:
        for group in children:
            items = []
            for ni in group:
                n = nodes[ni]
                m = meshes[n['mesh']] if 'mesh' in n else {}
                ps = m.get('primitives', [])
                eligible = (len(ps) == 1 and not set(n) - {'name','mesh'}
                            and not set(m) - {'name','primitives'})
                items.append((ni, ps[0] if eligible else None))
            yield from runs(items)


def join(g, binary, run, added):
    arrays, indices, offset = {}, [], 0
    combine = len({p['material'] for _, p in run}) > 1
    for ni, p in run:
        attrs = p['attributes']
        n = g['accessors'][attrs['POSITION']]['count']
        ids = np.array(bake.read_acc(g, binary, p['indices'])[0], dtype=np.int64).ravel()
        if len(ids) % 3 or ids.min() < 0 or ids.max() >= n:
            raise ValueError('invalid indices')
        indices.append(ids + offset)
        offset += n
        for key, i in attrs.items():
            if g['accessors'][i]['count'] != n:
                raise ValueError('inconsistent vertex counts')
            arrays.setdefault(key, []).extend(bake.read_acc(g, binary, i)[0])
        if combine:
            pbr = g['materials'][p['material']].get('pbrMetallicRoughness', {})
            tint = tuple(round(v * 65535) for v in pbr.get('baseColorFactor', [1]*4))
            arrays.setdefault('COLOR_0', []).extend([tint]*n)
    if offset > 65535:
        return
    if combine:
        normals = np.asarray(arrays['NORMAL'])
        if not np.allclose(np.linalg.norm(normals, axis=1), 1, atol=1e-3):
            return
        arrays['NORMAL'] = [tuple(row) for row in np.rint(normals*127).clip(-127,127).astype('i1')]
    arrays, remap = bake.weld(arrays)
    ids = np.asarray(remap)[np.concatenate(indices)]
    def append(values, component, kind, normalized=False, bounds=False):
        data = np.array(values, dtype='<'+bake.CT[component])
        view = dict(buffer=0, target=34963 if kind == 'SCALAR' else 34962)
        a = dict(bufferView=len(g['bufferViews']), componentType=component, count=len(data), type=kind)
        if normalized:
            a['normalized'] = True
        if bounds:
            a.update(min=data.min(0).tolist(), max=data.max(0).tolist())
        if kind != 'SCALAR' and data.strides[0] % 4:
            view['byteStride'] = (data.strides[0]+3)//4*4
            data = np.pad(data.view('u1').reshape(len(data), -1), ((0,0),(0,view['byteStride']-data.strides[0])))
        added[len(g['bufferViews'])] = data.tobytes()
        g['bufferViews'].append(view)
        g['accessors'].append(a)
        return len(g['accessors'])-1

    first = run[0][1]
    material = first['material']
    mat = g['materials'][material]
    if combine:
        mat = deepcopy(mat)
        mat.setdefault('pbrMetallicRoughness', {}).pop('baseColorFactor', None)
        material = len(g['materials'])
        mat['name'] = 'a2_batch_' + str(len(g['materials']))
    attrs = {}
    for k, rows in arrays.items():
        if k == 'COLOR_0':
            attrs[k] = append(rows, 5123, 'VEC4', True)
        elif k == 'NORMAL' and combine:
            attrs[k] = append(rows, 5120, 'VEC3', True)
        else:
            a = g['accessors'][first['attributes'][k]]
            attrs[k] = append(rows, a['componentType'], a['type'], a.get('normalized'), k=='POSITION')
    merged = dict(attributes=attrs, indices=append(ids, 5123, 'SCALAR'), material=material)
    if combine:
        g['materials'].append(mat)
        for key in ('extensionsUsed','extensionsRequired'):
            if QUANT not in g.setdefault(key, []):
                g[key].append(QUANT)
    sources = []
    for ni, p in run:
        node = g['nodes'][ni]
        mesh = g['meshes'][node['mesh']]
        sources.append(dict(node=ni, mesh=mesh.get('name'), material=g['materials'][p['material']].get('name')))
        ps = mesh['primitives']
        j = next(i for i, q in enumerate(ps) if q is p)
        ps[j:j+1] = [merged] if p is first else []
        if not ps:
            del node['mesh']
    return dict(target=run[0][0], material=mat.get('name'), sources=sources)


def pack(g, binary, added, prune):
    """Prune only storage made unreachable by batches. Remap all surviving references."""
    def compact(key, refs):
        refs = list(refs)
        ids = sorted({obj[k] for obj, k in refs})
        remap = {old:new for new,old in enumerate(ids)}
        g[key] = [g[key][i] for i in ids]
        for obj, k in refs:
            obj[k] = remap[obj[k]]
        return ids
    if prune:
        compact('meshes', ((n,'mesh') for n in g['nodes'] if 'mesh' in n))
        ps = primitives(g)
        if 'materials' in g:
            compact('materials', ((p,'material') for p in ps if 'material' in p))
        compact('accessors', [(p,'indices') for p in ps] + [
            (p['attributes'],k) for p in ps for k in p['attributes']])
        old = compact('bufferViews', ((a,'bufferView') for a in g['accessors'] + g.get('images', [])))
    else:
        old = range(len(g['bufferViews']))
    out = bytearray()
    for i,v in zip(old,g['bufferViews']):
        start = v.get('byteOffset',0)
        data = added[i] if i in added else binary[start:start+v['byteLength']]
        out.extend(bytes(-len(out)%4))
        v.update(byteOffset=len(out), byteLength=len(data))
        out.extend(data)
    g['buffers'][0]['byteLength'] = len(out)
    return bake.encode(g,out)


def process(src, dest, static_parts=False):
    g, binary = bake.parse(src)
    reason = supported(g)
    if reason:
        return dict(status='original', reason=reason)
    def metrics(size):
        result = stats(g,size)
        views = {g['accessors'][i]['bufferView'] for p in primitives(g)
                 for i in [p['indices'], *p['attributes'].values()]}
        result['geometry_bytes'] = sum(g['bufferViews'][i]['byteLength'] for i in views)
        return dict(**result, materials=len(g.get('materials',[])),
                    image_bytes=sum(g['bufferViews'][im['bufferView']]['byteLength'] for im in g.get('images',[])))
    before = metrics(src.stat().st_size)
    record = dict(status='original', before=before, after=before)
    added, groups = {}, []
    for im in g.get('images', []):
        if im.get('mimeType') == 'image/png':
            i = im['bufferView']
            v = g['bufferViews'][i]
            start = v.get('byteOffset',0)
            raw = binary[start:start+v['byteLength']]
            packed = png_pack(raw)
            if len(packed) < len(raw):
                added[i] = packed
    for run in list(batches(g, static_parts)):
        group = join(g, binary, run, added)
        if group:
            groups.append(group)
    if not added:
        return dict(record, reason='no compatible batch or smaller PNG')
    data = pack(g,binary,added,groups)
    after = metrics(len(data))
    if (before['triangles'] != after['triangles'] or after['file_bytes'] >= before['file_bytes']
            or any(after[k] > before[k] for k in before)):
        return dict(record, reason='budget')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb') as f:
        f.write(data)
    return dict(record, status='candidate', after=after, batches=groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--static-parts', action='store_true',
                        help='allow merging sibling leaves that will never be controlled independently')
    parser.add_argument('inputs', nargs='+', type=Path)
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
    result = {}
    for src in sorted(paths):
        try:
            row = process(src,args.out/src,args.static_parts)
        except (ValueError, KeyError, IndexError, TypeError, struct.error, OSError, zlib.error) as exc:
            row = dict(status='error',reason=str(exc))
        result[src.as_posix()] = row
        print(src, row['status'], row.get('reason',''))
    (args.out/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    return int(any(r['status']=='error' for r in result.values()))


if __name__ == '__main__':
    raise SystemExit(main())
