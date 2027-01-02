"""A long robe of monks, nuns and lay people who chant (haiqing), and the brown cloth over one shoulder (kasaya), worn over any body with the 15 bones
(tin-apocalypse #1194). Made from the coat of our own raincoat (outfit.py), which has already been laid on the body by the cloth simulation.
  python3 tools/people/robe.py            writes styles/taiwan/realistic/characters/outfits/monk_robe.glb
Parts (extras.parts, ranges of points): `robe`, `collar` and `kasaya`. The robe is light: the game multiplies it with its own colour. Leave `kasaya` out for a plain robe.
Needs numpy, scipy, meshoptimizer."""
import json, os, struct
import numpy as np, meshoptimizer
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../styles/taiwan/realistic/characters/outfits/')
Types = {5126: '<f4', 5120: 'i1', 5121: 'u1', 5123: '<u2', 5125: '<u4'}; Wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
b = open(OUT + 'raincoat_rider.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; gltf = json.loads(b[20:20 + n]); B = b[28 + n:]
def read(i):
    a = gltf['accessors'][i]; v = gltf['bufferViews'][a['bufferView']]; d = np.dtype(Types[a['componentType']]); w = Wide[a['type']]
    return np.ndarray((a['count'], w), d, B, v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', d.itemsize * w), d.itemsize)).copy()
names = [gltf['nodes'][i]['name'] for i in gltf['skins'][0]['joints']]; bone = names.index; at = []
for i in gltf['skins'][0]['joints']:
    up = next((k for k, j in enumerate(gltf['skins'][0]['joints']) if i in gltf['nodes'][j].get('children', [])), None)
    at.append(np.array(gltf['nodes'][i]['translation']) + (at[up] if up is not None else 0))
smooth = lambda a, c, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (c - a), 0, 1))

def coat(level):
    """points, weights (15 wide) and triangles of the coat alone, every place once"""
    p = gltf['meshes'][level]['primitives'][0]; A = p['attributes']; P = read(A['POSITION']).astype(float); I = read(p['indices']).reshape(-1, 3)
    J, W = read(A['JOINTS_0']), read(A['WEIGHTS_0']) / 255.; full = np.zeros((len(P), 15))
    for k in range(4): full[np.arange(len(P)), J[:, k]] += W[:, k]
    places, first, inv = np.unique(np.round(P, 4), axis=0, return_index=True, return_inverse=True); T = inv[I].reshape(-1, 3); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    _, lab = connected_components(coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), shape=(len(places),) * 2), False)
    tall = [np.ptp(places[np.unique(T[lab[T[:, 0]] == l])][:, 1]) if (lab[T[:, 0]] == l).sum() > 500 else 0 for l in range(lab.max() + 1)]
    T = T[lab[T[:, 0]] == int(np.argmax(tall))]; ids, T = np.unique(T, return_inverse=True); return places[ids], full[first][ids], T.reshape(-1, 3)

def normals(V, T):
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, T[:, k], f)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]

def robe(V, W):
    V = V.copy(); sleeve = W[:, [bone(s + k) for s in ('UpperArm', 'Forearm', 'Grip') for k in ('.L', '.R')]].sum(1); hip = at[bone('Thigh.L')][1]
    # down to the ankles, and wider there
    t = np.clip((hip - V[:, 1]) / (hip - .30), 0, 1.02) * (sleeve < .5); low = t > 0; V[low, 1] = hip - t[low] * (hip - .055); V[low, 0] *= 1 + .16 * t[low]; V[low, 2] *= 1 + .12 * t[low]
    # wide sleeves: from the elbow on they hang open below the arm
    for k in ('.L', '.R'):
        e, h = at[bone('Forearm' + k)], at[bone('Grip' + k)]; d = (h - e) / np.linalg.norm(h - e); far = (V - e) @ d / np.linalg.norm(h - e); on = (W[:, [bone('Forearm' + k), bone('Grip' + k), bone('UpperArm' + k)]].sum(1) > .5)
        s = smooth(-.25, .95, far) * on; off = V - (e + d * ((V - e) @ d)[:, None]); V += off * (1.15 * s)[:, None]; V += np.array([0, 0, -1]) * (.035 * s)[:, None]
    return V

def build(level, most, offset):
    V, W, T = coat(level); N = normals(V, T); inside = ((V - V.mean(0)) * N).sum(1).mean()
    if inside < 0: T = T[:, ::-1]
    flat = robe(V, W); arm = W[:, 6:9].sum(1) + W[:, 12:15].sum(1)
    def less(V, T, count):
        if len(T) <= count: return T
        out = np.zeros(len(T) * 3, np.uint32); k = meshoptimizer.simplify(out, T.astype(np.uint32).reshape(-1), V.astype(np.float32), target_index_count=count * 3, target_error=.05); return out[:k].reshape(-1, 3).astype(int)
    parts = []; T1 = less(flat, T, most); parts.append(('robe', flat, W, T1, [1., 1., 1.]))
    N = normals(flat, T); top = at[bone('Head')][1]; mid = flat[T].mean(1)
    # the collar: two bands from the neck, crossing on the chest, the wearer's left one over the right; the strip lies on the cloth where it is
    front = (N[T].mean(1)[:, 2] > .15) & (arm[T].mean(1) < .5)
    for over, side in ((1, -1), (0, 1)):
        x = mid[:, 0] * side; down = top - .02 - mid[:, 1]; line = -.062 + down * .42; q = front & (np.abs(x + line) < .019) & (down > -.02) & (down < (.44 if over else .17))
        parts.append(('collar', flat + N * (offset * (1.4 + over)), W, less(flat, T[q], most // 12), [.45, .45, .45]))
    # the cloth over the left shoulder (-x is the right hand of whoever wears it) and around below the other arm
    # its edges are straight: what of a crossing triangle lies beyond a line is moved onto it
    line = lambda P: P[:, 1] - (top - .12) - (P[:, 0] - .10) * 1.05; hem = .30; cloth = flat + N * offset * 2.2
    q = (arm[T].max(1) < .55) & (line(flat)[T].min(1) < 0) & (mid[:, 1] - line(mid) * 0 > hem) & (line(mid) < .03); strap = (mid[:, 0] > .02) & (mid[:, 0] < .17) & (mid[:, 1] > top - .30) & (arm[T].max(1) < .8); q |= strap
    q = q | ((flat[:, 1][T].max(1) > hem) & (mid[:, 1] <= hem) & (arm[T].max(1) < .55)); cloth[:, 1] = np.maximum(cloth[:, 1], hem)
    beyond = np.clip(line(cloth), 0, .05) * (cloth[:, 0] <= .02); cloth[:, 1] -= beyond
    parts.append(('kasaya', cloth, W, less(cloth, T[q], most // 2), [1., 1., 1.]))
    points, weights, normal, color, index, ranges, first = [], [], [], [], [], {}, 0
    for name, V, W_, T_, c in parts:
        ids, inv = np.unique(T_, return_inverse=True); points.append(V[ids]); weights.append(W_[ids]); normal.append(N[ids]); color.append(np.tile(c, (len(ids), 1))); index.append(inv.reshape(-1, 3) + first)
        ranges[name] = [ranges.get(name, [first])[0], first + len(ids)]; first += len(ids)
    return [np.concatenate(x) for x in (points, weights, normal, color, index)] + [ranges]

binary = bytearray(); views, accessors, meshes = [], [], []
def put(array, kind, component, normalized=False, limits=False):
    while len(binary) % 4: binary.append(0)
    views.append({'buffer': 0, 'byteOffset': len(binary), 'byteLength': array.nbytes}); binary.extend(array.tobytes()); w = Wide[kind]
    if kind != 'SCALAR' and array.dtype.itemsize * array.shape[1] != array.dtype.itemsize * w: views[-1]['byteStride'] = array.dtype.itemsize * array.shape[1]
    accessors.append({'bufferView': len(views) - 1, 'componentType': component, 'count': len(array), 'type': kind, **({'normalized': True} if normalized else {})})
    if limits: accessors[-1].update(min=array.min(0).tolist(), max=array.max(0).tolist())
    return len(accessors) - 1
images = []
for im in gltf['images']:
    v = gltf['bufferViews'][im['bufferView']]; data = np.frombuffer(B[v['byteOffset']:v['byteOffset'] + v['byteLength']], 'u1')
    while len(binary) % 4: binary.append(0)
    views.append({'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(data)}); binary.extend(data.tobytes()); images.append({**im, 'bufferView': len(views) - 1})
for name, level, most, offset in (('near', 1, 7000, .0035), ('middle', 2, 2400, .005), ('far', 2, 800, .008)):
    V, W, N, C, T, ranges = build(level, most, offset); order = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, order, 1); w = w / w.sum(1, keepdims=True); w8 = np.round(w * 255).astype(int); w8[:, 0] += 255 - w8.sum(1)
    pad = lambda x, fill=0: np.concatenate([x, np.full((len(x), 1), fill, x.dtype)], 1); uv = np.tile(np.round(np.array([.875, .5]) * 65535), (len(V), 1)).astype('<u2')
    attributes = {'POSITION': put(V.astype('<f4'), 'VEC3', 5126, limits=True), 'NORMAL': put(pad(np.round(N * 127).astype('i1')), 'VEC3', 5120, True), 'TEXCOORD_0': put(uv, 'VEC2', 5123, True),
        'COLOR_0': put(pad(np.round(C * 65535).astype('<u2'), 65535), 'VEC4', 5123, True), 'JOINTS_0': put(order.astype('u1'), 'VEC4', 5121), 'WEIGHTS_0': put(w8.astype('u1'), 'VEC4', 5121, True)}
    meshes.append({'name': name, 'extras': {'parts': ranges}, 'primitives': [{'attributes': attributes, 'indices': put(T.reshape(-1, 1).astype('<u2' if len(V) < 65536 else '<u4'), 'SCALAR', 5123), 'material': 0}]}); print(name, len(T), 'triangles', ranges)
inverse = read(gltf['skins'][0]['inverseBindMatrices']).astype('<f4')
skins = [{**gltf['skins'][0], 'inverseBindMatrices': put(inverse, 'MAT4', 5126)}]
while len(binary) % 4: binary.append(0)
out = {**{k: gltf[k] for k in ('extensionsUsed', 'extensionsRequired', 'scene', 'scenes', 'nodes', 'materials', 'samplers', 'textures')}, 'asset': {**gltf['asset'], 'generator': 'tools/people/robe.py'}, 'images': images, 'meshes': meshes, 'skins': skins,
    'extras': {'sex': 'male', 'height': 1.75, 'age': 'middle', 'dyes': {}}, 'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength': len(binary)}]}
text = json.dumps(out, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4)
with open(OUT + 'monk_robe.glb', 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(text) + len(binary)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(binary), 0x004E4942) + binary)
