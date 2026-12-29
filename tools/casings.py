"""A spent 9x19 pistol case, for the air beside a gun: styles/modern/realistic/weapons/pistol_casing.glb
  python3 tools/casings.py && python3 tools/bake.py styles/modern/realistic/weapons/pistol_casing.glb
Metres. It lies along +X with the mouth at +X; the origin is the middle. Colour is on the corners (COLOR_0, linear). No pictures, no marks."""
import json, math, pathlib, struct
import numpy as np

OUT = pathlib.Path(__file__).resolve().parent.parent / 'styles/modern/realistic/weapons/pistol_casing.glb'
SIDES = 10
BRASS, WORN, SOOT = (.57, .32, .062), (.72, .47, .13), (.035, .025, .012)
# (x, radius, colour) from the middle of the base, round the outside, over the lip and down into the case
PROFILE = [((-.0095, .0000), (-.0095, .0046), WORN),   # base
           ((-.0095, .0046), (-.0089, .0050), WORN), ((-.0089, .0050), (-.0083, .0050), BRASS),   # rim
           ((-.0083, .0050), (-.0080, .0043), BRASS), ((-.0080, .0043), (-.0067, .0043), BRASS),   # groove
           ((-.0067, .0043), (-.0061, .0049), BRASS), ((-.0061, .0049), (.0095, .0047), BRASS),   # body
           ((.0095, .0047), (.0095, .0042), WORN), ((.0095, .0042), (-.0040, .0042), SOOT), ((-.0040, .0042), (-.0040, .0000), SOOT)]   # lip, inside


def build():
    P, N, C, I = [], [], [], []
    for (x0, r0), (x1, r1), colour in PROFILE:
        dx, dr = x1 - x0, r1 - r0
        length = math.hypot(dx, dr)
        start = len(P)
        for s in range(SIDES + 1):
            a = 2 * math.pi * s / SIDES
            for x, r in ((x0, r0), (x1, r1)):
                P.append((x, r * math.cos(a), r * math.sin(a)))
                # outward of the path: (-dr, dx) in (x, radius)
                N.append((-dr / length, dx / length * math.cos(a), dx / length * math.sin(a)))
                C.append(colour)
        for s in range(SIDES):
            a, b, c, d = (start + 2 * s + k for k in range(4))
            for t in ((a, c, b), (b, c, d)):
                p, q, r = (np.array(P[v]) for v in t)
                face = np.cross(q - p, r - p)
                if np.linalg.norm(face) < 1e-12:
                    continue
                I.extend(t if face.dot(np.array(N[t[0]]) + N[t[1]] + N[t[2]]) > 0 else (t[0], t[2], t[1]))
    return np.array(P, 'f4'), np.array(N, 'f4'), np.array(C, 'f4'), np.array(I, 'u2')


def save():
    arrays = build()
    blob, views, accessors = b'', [], []
    for i, a in enumerate(arrays):
        data = a.tobytes()
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data), 'target': 34963 if i == 3 else 34962})
        acc = {'bufferView': i, 'componentType': 5123 if i == 3 else 5126, 'count': len(a), 'type': 'SCALAR' if i == 3 else 'VEC3'}
        if i == 0:
            acc.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        accessors.append(acc)
        blob += data + b'\0' * (-len(data) % 4)
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': 'pistol_casing'}],
           'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2}, 'indices': 3, 'material': 0}]}],
           'materials': [{'pbrMetallicRoughness': {'metallicFactor': .6, 'roughnessFactor': .35}}],
           'buffers': [{'byteLength': len(blob)}], 'bufferViews': views, 'accessors': accessors}
    j = json.dumps(doc, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    OUT.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(blob)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(OUT, OUT.stat().st_size, 'bytes', len(arrays[3]) // 3, 'triangles')


save()
