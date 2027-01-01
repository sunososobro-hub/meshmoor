"""A person who already has a GLB -> the same person as a zombie, in a GLB that loads on its own: <name>_zombie.glb.
Bends the finished meshes (sunken eyes and cheeks, jaw knocked aside, wasted neck and belly, bitten dropped shoulder, clawed hands,
ragged hems) and puts the dead colour picture inside. Triangles, UVs, the 15 bones and the weights stay, so the living person's motions play.
Every near/middle/far mesh goes through the same bend of space, so the levels match. No MakeHuman, no Blender, no new simulation.

    python3 tools/people/zombie_body.py styles/taiwan/realistic/characters/people/uncle.glb [more.glb ...]
"""
import io, json, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image
import zombie
from zombie import noise, fbm
from ink import sm

SIZE = {'i1': 1, 'u1': 1, '<u2': 2, '<u4': 4, '<f4': 4}

def open_glb(path):
    b = Path(path).read_bytes(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), bytearray(b[28 + n:])

def joints(j):
    at = {}
    def walk(i, o):
        x = j['nodes'][i]; p = o + np.array(x.get('translation', [0, 0, 0])); at[x['name']] = p
        for c in x.get('children', []): walk(c, p)
    for r in j['scenes'][0]['nodes']: walk(r, np.zeros(3))
    return at

def ball(P, c, r): return sm(1.25, .25, np.linalg.norm((P - c) / r, axis=1))

def bend(P, part, J, eyes):
    """where each point of one part goes"""
    mid = (eyes[0] + eyes[1]) / 2; mouth = mid + [0, -.068, .012]; D = np.zeros_like(P); x, y, z = P.T
    head = J['Head']; front = sm(head[2] + .03, head[2] + .08, z)
    for i, e in enumerate(eyes):
        side = np.sign(e[0])
        D[:, 2] -= ([.011, .009][i]) * ball(P, e + [0, -.002, .004], [.030, .025, .055])                  # sunken eyes
        D[:, 2] += .004 * ball(P, e + [0, .023, .004], [.040, .012, .040])                                # the brow stands out over them
        cheek = ball(P, mid + [side * .047, -.058, -.020], [.028, .032, .050]); D[:, 0] -= side * .012 * cheek; D[:, 2] -= .010 * cheek
        D[:, 0] -= side * .005 * ball(P, mid + [side * .062, .012, -.040], [.025, .035, .040])           # temples
    jaw = sm(mouth[1] + .004, mouth[1] - .012, y) * sm(head[1] - .045, head[1] - .005, y) * front         # jaw knocked aside and hanging
    D[:, 0] += .013 * jaw; D[:, 1] -= .015 * jaw
    neck = np.array([0., 0., head[2]]); ny = sm(head[1] - .075, head[1] - .035, y) * sm(mouth[1] - .025, mouth[1] - .060, y)
    D[:, [0, 2]] -= .13 * (P - neck)[:, [0, 2]] * (ny * sm(.11, .07, np.abs(x)))[:, None]                 # wasted neck
    chest = J['Chest']; torso = sm(J['Root'][1] + chest[1] * .86, chest[1], y) * sm(chest[1] + .17, chest[1] + .05, y) * sm(.20, .14, np.abs(x))
    D[:, [0, 2]] -= .09 * (P - [0, 0, chest[2]])[:, [0, 2]] * torso[:, None]                              # sunken belly
    D[:, 1] -= .030 * sm(.02, .16, -x) * sm(chest[1] - .25, chest[1] + .05, y) * sm(head[1] - .03, head[1] - .10, y)   # one shoulder hangs
    chin = mouth[1] - .07
    bite = sm(1.2, .5, np.linalg.norm((P - [-.13, chin - .05, 0]) / [.075, .065, .20], axis=1) + (fbm(P, .035, 53) - .5) * 1.6)
    if part in ('tee', 'jacket'):
        D[:, 1] -= .030 * bite; D[:, 2] -= .024 * bite * np.where(z > chest[2], 1, -.4)                   # a piece gone at the shoulder
        hem = P[:, 1].min(); edge = sm(hem + .13, hem + .01, y)
        D[:, 1] += edge * (noise(P * [1, 0, 1], .028, 71) - .55) * .075                                   # ragged hem
        D[:, [0, 2]] += .010 * (noise(P, .045, 72) - .5)[:, None] * np.ones(2)
    if part == 'jeans':
        hem = P[:, 1].min(); D[:, 1] += sm(hem + .09, hem + .01, y) * (noise(P * [1, 0, 1], .022, 73) - .4) * .050
    if part == 'hair':
        loose = sm(mid[1] + .02, mid[1] - .06, y) + .35
        D[:, 0] += .022 * (noise(P, .022, 81) - .5) * loose; D[:, 2] += .018 * (noise(P, .022, 82) - .5) * loose * sm(.02, -.02, z - eyes[0][2] + .03)
    if part == 'hand':                                                                                    # claws: fingers curl toward the leg and grow
        for name in ('Grip.L', 'Grip.R'):
            g = J[name]; side = np.sign(g[0]); m = x * side > 0; knuckle = g[1] - .055; t = np.maximum(knuckle - y[m], 0)
            a = np.minimum(t / .075, 1.2) * .95; L = t * (1.12 + .10 * sm(.04, .08, t)); off = x[m] - g[0]
            D[m, 0] += np.where(t > 0, -side * L * np.sin(a) * .85 + off * (np.cos(a * .5) - 1), 0)
            D[m, 1] += np.where(t > 0, knuckle - L * np.cos(a * .75) - y[m], 0)
            D[m, 2] += np.where(t > 0, (P[m, 2] - g[2]) * .22 * sm(0, .05, t), 0)                          # spread
    return P + D

def turn_normals(P, N, f):
    """normals follow the bend: inverse transpose of its Jacobian"""
    h = .0015; Jc = np.stack([(f(P + e) - f(P - e)) / (2 * h) for e in np.eye(3) * h], 2)
    bad = np.linalg.det(Jc) < .2; Jc[bad] = np.eye(3)
    n = np.linalg.solve(Jc.transpose(0, 2, 1), N[..., None])[..., 0]
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)

def make(path):
    path = Path(path); j, buf = open_glb(path); J = joints(j)
    def span(i, t, c):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; size = SIZE[t] * c; stride = v.get('byteStride') or size
        start = v.get('byteOffset', 0) + a.get('byteOffset', 0); return a, start + np.arange(a['count'])[:, None] * stride + np.arange(size)
    def get(i):
        a = j['accessors'][i]; t = {5120: 'i1', 5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]; c = {'SCALAR': 1, 'VEC3': 3}[a['type']]
        a, rows = span(i, t, c); return np.frombuffer(bytes(buf), 'u1')[rows].copy().view(t).reshape(a['count'], c)
    def put(i, val):
        a, rows = span(i, val.dtype.str.replace('|', ''), val.shape[1]); view = np.frombuffer(buf, 'u1'); view[rows] = np.ascontiguousarray(val).view('u1').reshape(rows.shape)
    V0 = get(j['meshes'][0]['primitives'][0]['attributes']['POSITION']).astype(float)
    E = V0[slice(*j['meshes'][0]['extras']['parts']['eye'])]; eyes = [E[E[:, 0] < 0].mean(0), E[E[:, 0] > 0].mean(0)]
    for m in j['meshes']:
        att = m['primitives'][0]['attributes']; P = get(att['POSITION']).astype(float); N = get(att['NORMAL'])[:, :3].astype(float) / 127
        Q, M = P.copy(), N.copy(); spans = m.get('extras', {}).get('parts') or {m['name']: [0, len(P)]}
        for part, (a, b) in spans.items():
            if b <= a: continue
            hem = P[a:b, 1].min()
            f = lambda X, part=part, hem=hem: bend(np.vstack([X, [0, hem, 0]]), part, J, eyes)[:-1]           # the extra point keeps the hem where it was
            Q[a:b] = f(P[a:b]); M[a:b] = turn_normals(P[a:b], N[a:b], f)
        put(att['POSITION'], Q.astype('<f4')); put(att['NORMAL'], np.round(np.clip(M, -1, 1) * 127).astype('i1'))
        acc = j['accessors'][att['POSITION']]; acc['min'] = [float(v) for v in Q.astype('<f4').min(0)]; acc['max'] = [float(v) for v in Q.astype('<f4').max(0)]
    # the dead colour picture goes inside
    pic = io.BytesIO(); Image.fromarray(zombie.picture(path), 'RGBA').save(pic, 'WEBP', quality=88)
    new = bytearray(); swap = j['images'][0]['bufferView']
    for k, v in enumerate(j['bufferViews']):
        data = pic.getvalue() if k == swap else bytes(buf[v.get('byteOffset', 0):][:v['byteLength']])
        while len(new) % 4: new.append(0)
        v['byteOffset'] = len(new); v['byteLength'] = len(data); new.extend(data)
    while len(new) % 4: new.append(0)
    j['buffers'] = [{'byteLength': len(new)}]; j['asset']['generator'] = 'tools/people/zombie_body.py'
    t = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode(); t += b' ' * (-len(t) % 4)
    out = path.with_name(path.stem + '_zombie.glb')
    out.write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(new)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(new), 0x004E4942) + bytes(new))
    print(out, round(out.stat().st_size / 1e6, 2), 'MB'); return out

def check(alive, dead):
    """same 15 bones as the motions, weights whole, levels small enough, box within 5 % of the living one"""
    motions, _ = open_glb(Path(__file__).resolve().parents[2] / 'styles/modern/realistic/characters/people_clips.glb'); want = set(joints(motions))
    a, _ = open_glb(alive); d, buf = open_glb(dead)
    bones = [d['nodes'][i]['name'] for i in d['skins'][0]['joints']]; assert len(bones) == 15 and set(bones) <= want, bones
    assert all(np.allclose(joints(a)[n], joints(d)[n]) for n in bones), 'bones moved'
    tris = {m['name']: d['accessors'][m['primitives'][0]['indices']]['count'] // 3 for m in d['meshes']}
    for name, most in (('near', 65000), ('middle', 20000), ('far', 6000)): assert tris[name] <= most, (name, tris[name])
    for m in d['meshes']:
        ac = d['accessors'][m['primitives'][0]['attributes']['WEIGHTS_0']]; v = d['bufferViews'][ac['bufferView']]
        w = np.frombuffer(bytes(buf), 'u1', ac['count'] * 4, v.get('byteOffset', 0)).reshape(-1, 4); assert (w.sum(1, dtype=int) == 255).all(), 'weights'
    def box(j):
        x = j['accessors'][j['meshes'][0]['primitives'][0]['attributes']['POSITION']]; return np.array(x['max']) - x['min']
    change = np.abs(box(d) / box(a) - 1).max(); assert change < .05, change
    size = Path(dead).stat().st_size; assert size <= 4.5e6, size
    print('ok', Path(dead).name, tris, f'{size / 1e6:.2f} MB box {change:.1%}')

if __name__ == '__main__':
    for p in sys.argv[1:]: check(p, make(p))
