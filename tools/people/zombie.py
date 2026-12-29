"""A frightening version of one person's colour picture: grey skin, sunken eyes, clouded pupils, blood on mouth and hands, torn and bloody clothes.
Painted by where each texel sits on the body, from the finished GLB, so nothing has to be simulated anew and the pictures line up exactly.

    python3 tools/people/zombie.py styles/taiwan/realistic/characters/people/worker.glb   -> worker_dead.webp beside it (over the one people.py made: run this after it)
"""
import io, json, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image
from ink import raster, fill, sm, col

def read(path):
    b = Path(path).read_bytes(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); at = 28 + n
    def view(i): v = j['bufferViews'][i]; return b[at + v.get('byteOffset', 0):][:v['byteLength']], v.get('byteStride')
    def acc(i):
        a = j['accessors'][i]; data, stride = view(a['bufferView']); t = {5120: 'i1', 5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]
        c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; size = np.dtype(t).itemsize * c; stride = stride or size; off = a.get('byteOffset', 0)
        raw = np.frombuffer(data, 'u1'); rows = raw[off + np.arange(a['count'])[:, None] * stride + np.arange(size)]
        out = rows.copy().view(t).reshape(a['count'], c).astype(float)
        return out / {5120: 127, 5121: 255, 5123: 65535}[a['componentType']] if a.get('normalized') else out
    m = j['meshes'][0]; p = m['primitives'][0]
    image = Image.open(io.BytesIO(view(j['images'][0]['bufferView'])[0])).convert('RGBA')
    return acc(p['attributes']['POSITION']), acc(p['attributes']['TEXCOORD_0']), acc(p['indices']).astype(int).reshape(-1, 3), m['extras']['parts'], np.asarray(image) / 255

def noise(P, cell, seed):
    """value noise in space, 0..1: no seams where the picture is cut"""
    q = P / cell; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f); out = 0
    for c in np.ndindex(2, 2, 2):
        k = i + c; h = (k[..., 0] * 73856093 ^ k[..., 1] * 19349663 ^ k[..., 2] * 83492791 ^ seed * 2654435761) & 0xffffffff
        h = (h * 2246822519) & 0xffffffff; h ^= h >> 15
        out = out + (h & 0xffff) / 65535 * np.prod(np.where(np.array(c), f, 1 - f), -1)
    return out
def fbm(P, cell, seed): return sum(noise(P, cell / 2 ** o, seed + o) * .5 ** o for o in range(4)) / 1.875
def lay(a, b, t): return a + (b - a) * np.clip(t, 0, 1)[..., None]

def picture(path):
    """the dead colour picture, RGBA bytes"""
    V, U, T, parts, A = read(path); S = A.shape[0]; rgb = A[..., :3].copy()
    eyes = V[slice(*parts['eye'])]; eyes = [eyes[eyes[:, 0] < 0].mean(0), eyes[eyes[:, 0] > 0].mean(0)]
    mid = (eyes[0] + eyes[1]) / 2; mouth = mid + [0, -.068, .012]
    BLOOD, DARK, FLESH = col(105, 8, 6), col(34, 7, 6), col(92, 30, 26)
    for name, (a, b) in parts.items():
        tri = T[(T[:, 0] >= a) & (T[:, 0] < b)]
        if not len(tri): continue
        M, ok, _ = raster(U[tri] * S, V[tri], S, S)
        if not ok.any(): continue
        ys, xs = np.nonzero(ok); P = M[ys, xs]; c = rgb[ys, xs]; lum = c @ [.3, .59, .11]
        wet = lambda amount, cell, s: sm(.56 - amount * .12, .60 - amount * .12, fbm(P, cell, s) * .75 + noise(P, cell / 6, s + 9) * .25)
        blood = lambda s: lay(np.broadcast_to(DARK, c.shape), BLOOD, sm(.35, .65, fbm(P, .035, s)))
        if name in ('head', 'arm', 'hand'):
            # ash grey, a little cold: not green
            c = lay(c, lum[:, None] * col(222, 226, 232) * 1.18 + .03, np.full(len(c), .93))
            c = lay(c, c * col(118, 108, 134), sm(.52, .72, fbm(P, .07, 3)))
            vein = np.exp(-((fbm(P, .035, 5) - .5) / .014) ** 2); c = lay(c, c * col(96, 92, 122), .35 * vein)
        if name == 'head':
            for e in eyes:
                d = np.linalg.norm((P - e) / [.034, .029, .06], axis=1)
                c = lay(c, c * col(52, 34, 44), .96 * sm(1.35, .45, d))
            d = (P - mouth) / [.040, .026, .06]; r = np.linalg.norm(d, axis=1) + (fbm(P, .018, 11) - .5) * 1.4
            front = sm(mouth[2] - .07, mouth[2] - .03, P[:, 2])
            run = sm(.50, .62, noise(P * [1, .09, 1], .009, 13)) * sm(.055, .02, np.abs(P[:, 0])) * sm(mouth[1] + .005, mouth[1] - .015, P[:, 1]) * sm(mouth[1] - .15, mouth[1] - .06, P[:, 1])
            c = lay(c, blood(12), np.maximum(sm(1.35, .9, r), run) * front)
            c = lay(c, blood(14), .85 * wet(-.1, .06, 15) * sm(mid[1] - .09, mid[1] - .14, P[:, 1]))
        if name == 'hand':
            c = lay(c, blood(21), .95 * wet(.9, .05, 22))
        if name == 'arm':
            c = lay(c, blood(23), .92 * wet(-.45, .09, 24))
        if name == 'eye':
            for e in eyes:
                d = np.linalg.norm((P - e)[:, :2], axis=1)
                near = d < .02
                c[near] = lay(c, np.broadcast_to(col(206, 208, 198), c.shape), .92 * sm(.0085, .0055, d))[near]
                c[near] = lay(c, c * col(214, 120, 104), sm(.007, .012, d))[near]
        if name == 'hair':
            c = lay(c, c * col(150, 146, 140), np.full(len(c), .6))
        if name in ('tee', 'jacket', 'jeans', 'shoe'):
            grime = sm(.38, .66, fbm(P, .12, 31)); c = lay(c, c * col(146, 130, 112), .8 * grime)
            if name != 'shoe':
                # tears: the flesh under it, a pale frayed edge around
                t = fbm(P * [1, 2.4, 1], .14, 41 if name in ('tee', 'jacket') else 43) * .8 + noise(P, .012, 44) * .2
                cut = .645 if name in ('tee', 'jacket') else .665
                c = lay(c, np.clip(c * 1.35, 0, 1), sm(cut - .035, cut - .012, t))
                c = lay(c, lay(np.broadcast_to(DARK, c.shape), FLESH, sm(.4, .7, noise(P, .02, 45))), sm(cut - .006, cut + .006, t))
            if name in ('tee', 'jacket'):
                # one big soak from the mouth down the chest, and a bite at one shoulder: what is seen from afar
                chin = mouth[1] - .07
                bib = np.linalg.norm((P[:, :2] - [.02, chin - .14]) / [.13, .23], axis=1) + (fbm(P, .06, 51) - .5) * 2.2
                c = lay(c, blood(52), .97 * sm(1.1, .85, bib) * sm(-.01, .04, P[:, 2]))
                bite = np.linalg.norm((P - [-.15, chin - .05, 0]) / [.09, .09, .16], axis=1) + (fbm(P, .04, 53) - .5) * 2
                c = lay(c, blood(54), .97 * sm(1.15, .85, bite))
                c = lay(c, blood(55), .9 * wet(-.5, .10, 56))
            if name == 'jeans':
                c = lay(c, blood(61), .9 * wet(-.4, .13, 62))
        rgb[ys, xs] = np.clip(c, 0, 1)
    # carry the colour a few texels past the edges, so no old colour shows at seams
    seen = np.zeros((S, S), bool)
    for a, b in parts.values():
        tri = T[(T[:, 0] >= a) & (T[:, 0] < b)]
        if len(tri): seen |= raster(U[tri] * S, V[tri], S, S)[1]
    from scipy.ndimage import distance_transform_edt as edt
    d, j = edt(~seen, return_indices=True); near = (~seen) & (d < 6); rgb[near] = rgb[j[0][near], j[1][near]]
    return np.round(np.dstack([rgb, A[..., 3]]) * 255).astype('u1')

def paint(path):
    out = Path(path).with_name(Path(path).stem + '_dead.webp')
    Image.fromarray(picture(path), 'RGBA').save(out, quality=90)
    print(out, out.stat().st_size)

if __name__ == '__main__':
    for p in sys.argv[1:]: paint(p)
