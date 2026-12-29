"""The long tongue of the dead, in two parts: styles/modern/realistic/weapons/zombie_tongue.glb and zombie_tongue_tip.glb
  python3 tools/tongue.py && python3 tools/bake.py styles/modern/realistic/weapons/zombie_tongue*.glb
The first runs along +Z from 0 to 1 with a radius of about 1: the game scales it to its length and thickness.
The second is the flat sticky end in metres, its middle at the origin. Colour is on the corners (COLOR_0, linear). No pictures."""
import json, math, pathlib, struct
import numpy as np

DIR = pathlib.Path(__file__).resolve().parent.parent / 'styles/modern/realistic/weapons'
FLESH, DARK, PALE, VEIN = np.array((.30, .045, .055)), np.array((.13, .012, .028)), np.array((.48, .13, .12)), np.array((.075, .012, .07))


def colour(a, z):
    """a: round the tongue, 0 at its right; z: along it"""
    c = FLESH + (PALE - FLESH) * max(0., -math.sin(a)) * .8
    c = c + (DARK - c) * min(1., max(0., math.sin(a)) * (.35 + .45 * max(0., math.sin(z * 71 + a * 2))))
    if abs(math.sin(a * 2 + 3 * math.sin(z * 17))) < .28 and math.sin(z * 29 + a) > -.2:
        c = c + (VEIN - c) * .7
    return c


def surface(rings, sides, point, paint):
    """point(u 0..1 along, a round) -> xyz"""
    P, C, I = [], [], []
    for i in range(rings + 1):
        for s in range(sides + 1):
            a = 2 * math.pi * s / sides
            P.append(point(i / rings, a))
            C.append(paint(i / rings, a))
    P = np.array(P, 'f4')
    for i in range(rings):
        for s in range(sides):
            a = i * (sides + 1) + s
            b, c, d = a + 1, a + sides + 1, a + sides + 2
            I += [a, b, c, b, d, c]
    N = np.zeros_like(P)
    for t in range(0, len(I), 3):
        p, q, r = (P[v] for v in I[t:t + 3])
        face = np.cross(q - p, r - p)
        for v in I[t:t + 3]:
            N[v] += face
    for i in range(rings + 1):   # the seam
        a, b = i * (sides + 1), i * (sides + 1) + sides
        N[a] = N[b] = N[a] + N[b]
    length = np.linalg.norm(N, axis=1, keepdims=True)
    N = np.where(length > 1e-12, N / np.maximum(length, 1e-12), (0, 0, 1)).astype('f4')
    return P, N, np.array(C, 'f4'), np.array(I, 'u2')


def shaft_point(u, a):
    # thicker at the root, a few swellings, flatter than round, a groove down the back
    r = 1.15 - .35 * u + .09 * math.sin(u * 47) + .05 * math.sin(u * 113 + 2 * a)
    groove = 1 - .28 * max(0., math.sin(a)) ** 12
    return (r * 1.15 * math.cos(a), r * .72 * groove * math.sin(a), u)


def tip_point(u, a):
    t = math.pi * u
    lump = 1 + .14 * math.sin(a * 5 + t * 3) * math.sin(t * 4)
    return (.085 * math.sin(t) * math.cos(a) * lump, .045 * math.sin(t) * math.sin(a) * lump, -.11 * math.cos(t))


def save(name, arrays):
    blob, views, accessors = b'', [], []
    for i, a in enumerate(arrays):
        data = a.tobytes()
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data), 'target': 34963 if i == 3 else 34962})
        acc = {'bufferView': i, 'componentType': 5123 if i == 3 else 5126, 'count': len(a), 'type': 'SCALAR' if i == 3 else 'VEC3'}
        if i == 0:
            acc.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        accessors.append(acc)
        blob += data + b'\0' * (-len(data) % 4)
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}],
           'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2}, 'indices': 3, 'material': 0}]}],
           'materials': [{'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': .28}}],
           'buffers': [{'byteLength': len(blob)}], 'bufferViews': views, 'accessors': accessors}
    j = json.dumps(doc, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    out = DIR / (name + '.glb')
    out.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(blob)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(out, out.stat().st_size, 'bytes', len(arrays[3]) // 3, 'triangles')


save('zombie_tongue', surface(28, 12, shaft_point, lambda u, a: colour(a, u)))
save('zombie_tongue_tip', surface(10, 14, tip_point, lambda u, a: colour(a, .9 + u * .2)))
