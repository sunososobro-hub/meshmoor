"""What somebody of person.py wears when dead, with blood that is wet: beside the colour picture of zombie.py also normals and roughness of its own.
Blood lies on the cloth: it fills the weave, stands up at its edge, runs down, and shines where it is thick. `<name>_dead.webp`, `_dead_normal.webp`, `_dead_orm.webp`."""
import io, numpy as np
from pathlib import Path
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, distance_transform_edt as edt
import zombie, zombie_body
from zombie import noise, fbm, lay
from ink import raster, sm, col, lin, nrm, add_n
CLOTH, GEAR = ('tee', 'jacket', 'jeans'), ('belt', 'bag', 'buckle', 'keys', 'watch', 'pen', 'shoe')
unlin = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)

def picture(path, i, S, mode):
    j, buf = zombie_body.open_glb(path); v = j['bufferViews'][j['images'][i]['bufferView']]; return np.asarray(Image.open(io.BytesIO(bytes(buf[v['byteOffset']:][:v['byteLength']]))).convert(mode).resize((S, S), Image.LANCZOS)) / 255.
def tints(path):
    j, buf = zombie_body.open_glb(path); a = j['accessors'][j['meshes'][0]['primitives'][0]['attributes']['COLOR_0']]; v = j['bufferViews'][a['bufferView']]; return np.frombuffer(bytes(buf), '<u2', a['count'] * 4, v['byteOffset']).reshape(-1, 4)[:, :3] / 65535

def soaked(P, mouth):
    """0..1: how much blood lies there. One big soak from the mouth down the chest, one from a bite at the shoulder, what ran down from both, splashes"""
    chin = mouth[1] - .07; x, y, z = P.T; front = sm(-.01, .04, z)
    bib = np.hypot((x - .02) / .115, (y - chin + .12) / .20) + (fbm(P, .06, 51) - .5) * 2.0
    bite = np.linalg.norm((P - [-.15, chin - .05, 0]) / [.09, .10, .16], axis=1) + (fbm(P, .04, 53) - .5) * 1.8
    pool = np.maximum(sm(1.12, .80, bib) * front, sm(1.15, .80, bite))
    way = noise(P * [1, .035, 1], .013, 57) * .7 + noise(P * [1, .06, 1], .030, 58) * .3; reach = np.maximum(sm(.17, .05, np.abs(x - .02)) * front, sm(.11, .04, np.abs(x + .15)))
    runs = sm(.60, .66, way) * reach * sm(chin - .12, chin - .20, y) * sm(.50, .85, y + .35 * noise(P * [1, 0, 1], .02, 59) - .1)
    drops = np.maximum(sm(.80, .82, noise(P * [1, .7, 1], .007, 60) * .72 + fbm(P, .16, 61) * .46), sm(.84, .86, noise(P * [1, .6, 1], .016, 64) * .72 + fbm(P, .2, 65) * .46))
    return np.clip(np.maximum(np.maximum(pool, runs), .9 * drops), 0, 1), pool

def dress(path, wet=False, places=None, skin=None):
    """skin: another way to paint what is not cloth, path -> (RGBA 0..1, where blood lies), see head.dead"""
    path = Path(path); pic, bled = (zombie.picture(path), None) if not skin else skin(path); pic = pic if not skin else np.round(pic * 255).astype('u1'); S = pic.shape[0]; out = lambda n: path.with_name(path.stem + n)
    if not wet: Image.fromarray(pic, 'RGBA').save(out('_dead.webp'), quality=88, method=6); return
    V, U, T, parts, A = zombie.read(path); N0 = picture(path, 1, S, 'RGB') * 2 - 1; O0 = picture(path, 2, S, 'RGB'); C0 = tints(path); eyes = V[slice(*parts['eye'])]; mid = (eyes[eyes[:, 0] < 0].mean(0) + eyes[eyes[:, 0] > 0].mean(0)) / 2; mouth = mid + [0, -.068, .012]
    C = pic[..., :3] / 255.; al = A[..., 3].copy(); Hgt, M, Pool, mm, own = np.zeros((S, S)), np.zeros((S, S)), np.zeros((S, S)), np.full((S, S), 1.), np.zeros((S, S), bool)
    lip = np.zeros((S, S), bool)
    for q in ('lip',):
        if places and q in places: x, y, w_, h_ = [int(round(v * S)) for v in places[q]]; lip[y - 4:y + h_ + 4, x - 4:x + w_ + 4] = True
    top = 'jacket' if 'jacket' in parts else 'tee'                                    # what is worn outermost: it tears
    for name, (a, b) in parts.items():
        tri = T[(T[:, 0] >= a) & (T[:, 0] < b)]
        if not len(tri): continue
        R, ok, _ = raster(U[tri] * S, np.concatenate([V, C0], 1)[tri], S, S); own |= ok; g = np.linalg.norm(np.gradient(R[..., :3], axis=1), axis=-1) * 1000; inside = edt(ok) > 2
        if inside.any(): mm[ok] = np.median(g[inside])
        ys, xs = np.nonzero(ok); P, tint = R[ys, xs, :3], np.clip(R[ys, xs, 3:], .02, 1)
        if name in CLOTH + GEAR:
            c = A[ys, xs, :3]; m, pool = soaked(P, mouth); m = m * (1. if name in CLOTH else .8); low = sm(.75, .15, P[:, 1])
            grime = sm(.36, .66, fbm(P, .12, 31)); c = lay(c, c * col(150, 134, 116), .75 * grime + .25 * low)
            hole = np.zeros(len(c)); fray = hole
            if name in (top, 'jeans'):                                                    # tears: a pale edge of threads, dark under it
                t = fbm(P * [1, 2.4, 1], .14, 41 if name == top else 43) * .8 + noise(P, .012, 44) * .2; cut = .665 if name == top else .675; fray = sm(cut - .03, cut - .010, t); hole = sm(cut - .004, cut + .004, t)
                c = lay(c, np.clip(c * 1.35, 0, 1), fray * (.6 + .4 * noise(P, .003, 46))); c = lay(c, lay(np.broadcast_to(col(30, 9, 8), c.shape), col(96, 34, 28), sm(.4, .7, noise(P, .02, 45))), hole)
            # a stain wider than the blood itself: what the cloth drank, old and brown
            rim = soaked(P + [0, .012, 0], mouth)[1]; c = lay(c, c * col(150, 74, 58), .8 * np.maximum(sm(0, .35, rim), sm(0, .5, m)))
            clot = fbm(P, .030, 62); thick = m * (.30 + .70 * sm(.30, .72, clot)); red = lay(lin(col(112, 9, 8)) * np.ones((len(c), 1)), lin(col(52, 5, 6)), sm(.1, 1., thick)); c = lay(c, np.clip(unlin(red / tint), 0, 1), .96 * sm(.12, .45, m))
            C[ys, xs] = np.clip(c, 0, 1); M[ys, xs] = m * (1 - hole); Pool[ys, xs] = pool; Hgt[ys, xs] = .9 * sm(.10, .5, m) + 1.1 * thick * sm(.3, .8, m) - 1.0 * hole + .35 * fray * (1 - hole)
            if name == top:                                                               # the hem hangs in rags
                hem = P[:, 1].min(); al[ys, xs] = np.where(P[:, 1] < hem + .052 * sm(.44, .74, noise(P * [1, .12, 1], .021, 71)) + .010 * noise(P, .004, 72) - .006, 0, 1)
        elif name in ('head', 'arm', 'hand'):                                             # skin: where zombie.py painted blood
            c = C[ys, xs]; m = sm(1.9, 3.4, c[:, 0] / (c[:, 1] + .03)) * sm(.03, .08, c[:, 0]) if bled is None else bled[ys, xs]; C[ys, xs] = lay(c, c * [.80, .85, .85], m); M[ys, xs] = m; Hgt[ys, xs] = m * (.5 + .7 * sm(.4, .65, fbm(P, .012, 63)))
    for X in (C, Hgt[..., None], M[..., None]): X[lip] = 0 if X is not C else np.clip(A[..., :3] * col(150, 120, 100), 0, 1)[lip]
    d, j = edt(~own, return_indices=True); near = (~own) & (d < 8); fill = lambda X: X[j[0], j[1]]
    M, Hgt, mm = fill(M), fill(Hgt), fill(mm); C[near] = fill(C)[near]; al = np.where(near, fill(al), al)
    wetness = gf(M, .8); smooth = np.stack([gf(N0[..., k], 3.) for k in range(3)], -1); N = N0 + (smooth - N0) * (.85 * sm(.2, .8, wetness))[..., None]; N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    gx, gy = np.gradient(gf(Hgt, .7), axis=1) / mm, np.gradient(gf(Hgt, .7), axis=0) / mm; n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); N = add_n(N, n)
    O = O0.copy(); dry = sm(.12, .40, wetness) * sm(.65, .40, wetness); O[..., 1] = O0[..., 1] + (.17 - O0[..., 1]) * sm(.35, .8, wetness); O[..., 1] += .18 * dry * (O[..., 1] < .5)
    save = lambda I, n_, q, size=S: Image.fromarray(np.round(np.clip(I, 0, 1) * 255).astype('u1')).resize((size, size), Image.LANCZOS if I.shape[-1] == 3 else Image.BOX).save(out(n_), quality=q, method=6, exact=True)
    save(np.dstack([C, al]), '_dead.webp', 86); save(N * .5 + .5, '_dead_normal.webp', 82); save(O, '_dead_orm.webp', 78, S // 2)
    print(path.stem, 'dead', [out(n_).stat().st_size // 1000 for n_ in ('_dead.webp', '_dead_normal.webp', '_dead_orm.webp')], 'kB')
