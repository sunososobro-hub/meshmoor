"""The same person, lighter: for a game that has room for pictures of 1024 only. Works on the finished files (GLB and what they wear when dead), so no
MakeHuman, no Blender and no cloth again. The old files stay.

    MESHOPT=<npm package meshoptimizer 1.x>/index.js python3 tools/people/slim.py <folder>/uncle_v3.glb uncle_v4

Pictures: half of a sheet of person.py is empty, and the back of the head has as many pixels as the face. Every piece is cut out along its edge, made
smaller by how closely one looks at it (LOOK), and laid anew. So at half the size the face and the clothes keep far more than half of their pixels.
Triangles: fewer where nobody sees it (KEEP), by meshoptimizer; every point left is one of the old ones, so bones, dyes and parts stay right.
Dead: the creases at half the size of the colour, the shine at a quarter."""
import io, json, os, struct, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt as edt, gaussian_filter as gf, label
sys.path.insert(0, str(Path(__file__).parent.parent))
import bake

# pixels of each piece against the old sheet, before all are scaled to fill the new one
LOOK = dict(head=1., jacket=.76, tee=.72, jeans=.60, hair=.50, eye=.36, lash=.40, hand=.62, arm=.62, shoe=.62, sole=.40, bag=.66, belt=.50, buckle=.6, keys=.6, watch=.7, pen=.6, mask=.5, sleeves=.45)
# the head is a cylinder unrolled: how closely one looks, across (0 and 1: the back) and down (0: the crown, 1: the chest)
ACROSS, DOWN = ([0, .16, .27, .73, .84, 1], [.34, .42, 1, 1, .42, .34]), ([0, .06, .14, .62, .74, 1], [.35, .5, 1, 1, .55, .5])
# share of the triangles that stays, for near, middle and far; who is not named keeps all
KEEP = dict(hand=(.55, .75, 1), jeans=(.72, .9, 1), jacket=(.95, 1, 1), tee=(.75, .9, 1), head=(.94, 1, 1), hair=(.82, .84, 1), sole=(.5, .7, 1), shoe=(.8, 1, 1), bag=(.7, 1, 1), belt=(.7, 1, 1), arm=(.8, 1, 1))
FAULT = .02                                                                           # of the size of a piece: farther no point goes, whatever KEEP asks
linear = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
curved = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)

def read(path):
    g, b = bake.parse(path); kind = {5120: '<i1', 5121: '<u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; d = np.dtype(kind[a['componentType']]); n = bake.NC[a['type']]
        x = np.ndarray((a['count'], n), d, bytes(b), v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', d.itemsize * n), d.itemsize)); return x.astype('f8') / np.iinfo(d).max if a.get('normalized') else x.copy()
    meshes = {}
    for m in g['meshes']: p = m['primitives'][0]; meshes[m['name']] = dict({k: acc(i) for k, i in p['attributes'].items()}, T=acc(p['indices']).reshape(-1, 3).astype(int), parts=m['extras']['parts'])
    view = lambda i: (lambda v: bytes(b[v.get('byteOffset', 0):][:v['byteLength']]))(g['bufferViews'][i])
    return g, meshes, [view(i['bufferView']) for i in g['images']], acc(g['skins'][0]['inverseBindMatrices'])

def pixels(x, mode, size=None):
    im = Image.open(io.BytesIO(x) if isinstance(x, bytes) else x).convert(mode); return np.asarray(im if size in (None, im.size[0]) else im.resize((size, size), Image.BICUBIC)).astype('f4') / 255

def curve(knots, n=1024):
    """density at knots -> (old place, new place), both along 0..old length"""
    t = np.linspace(0, 1, n + 1); d = np.interp(t, *knots); s = np.concatenate([[0], np.cumsum((d[1:] + d[:-1]) / 2) / n]); return t, s

def pieces(meshes, S):
    """pieces of the sheet. Things that lie on the same spot (both arms, the lips of all clothes) are one piece; things that only touch are not.
    -> which piece each pixel is (0: none), of each piece its box, its name, how closely one looks, and for each thing which of its pixels are which piece"""
    names = sorted({p for m in meshes.values() for p in m['parts']}); one, big, n = {}, {}, 0
    for part in names:
        c = np.zeros((S, S), 'u1')
        for m in meshes.values():
            a, b = m['parts'].get(part, (0, 0))
            for t in m['TEXCOORD_0'][m['T'][(m['T'][:, 0] >= a) & (m['T'][:, 0] < b)]] * S: cv2.fillConvexPoly(c, np.round(t).astype('i4'), 1)
        l, k = label(binary_dilation(c, iterations=3), np.ones((3, 3))); big[part] = np.where(l, l + n, 0); one[part] = np.where(c, big[part], 0); n += k
    same = np.arange(n + 1); area = np.bincount(np.concatenate([x.ravel() for x in one.values()]), minlength=n + 1)
    for i, p in enumerate(names):
        for q in names[i + 1:]:
            both = (one[p] > 0) & (one[q] > 0); pairs, c = np.unique(np.stack([one[p][both], one[q][both]]), axis=1, return_counts=True)
            for (x, y), z in zip(pairs.T, c):
                if z > .05 * min(area[x], area[y]): same[same == same[y]] = same[x]
    lab = np.zeros((S, S), int)
    for part in names: big[part] = same[big[part]]; lab = np.where(one[part] > 0, same[one[part]], lab)
    d, j = edt(lab == 0, return_indices=True); lab = np.where(d < 5, lab[j[0], j[1]], 0); out = []
    for k in np.unique(lab)[1:]: ys, xs = np.nonzero(lab == k); who = {p for p in names if (big[p] == k).any()}; out.append(dict(k=k, box=(xs.min(), ys.min(), xs.max() + 1, ys.max() + 1), look=max(LOOK[p] for p in who), names=who, bent='head' in who))
    return lab, out, big

def bend(p, axis, scale):
    """where along the piece an old pixel comes to lie: two rows of numbers to interpolate"""
    a, b = p['box'][axis], p['box'][axis + 2]
    if not p['bent']: return np.array([a, b], float), np.array([0, (b - a) * p['look'] * scale])
    t, s = curve((ACROSS, DOWN)[axis]); return a + t * (b - a), s * (b - a) * p['look'] * scale

APART = dict(hair=16)                                                                  # pixels round a piece, else 5: seen from afar the smaller copies mix in what lies beside, and hair took on the red of the shirt
room = lambda p: max(APART.get(q, 5) for q in p['names'])
def lay(lab, ps, S, cell=4):
    """places for all pieces, by their shape and not by their box, as large as they go"""
    N = S // cell
    def attempt(scale):
        taken = np.zeros((N, N), 'f4'); spots = {}
        def shape(p):
            gap = room(p)
            (ox, nx), (oy, ny) = bend(p, 0, scale), bend(p, 1, scale); w, h = int(np.ceil(nx[-1])), int(np.ceil(ny[-1])); gx, gy = np.interp(np.arange(w) + .5, nx, ox), np.interp(np.arange(h) + .5, ny, oy)
            m = (lab[np.clip(gy.astype(int), 0, lab.shape[0] - 1)[:, None], np.clip(gx.astype(int), 0, lab.shape[1] - 1)[None]] == p['k']); m = np.pad(m, gap); m = binary_dilation(m, iterations=gap - 2); H, W = -(-m.shape[0] // cell), -(-m.shape[1] // cell); m = np.pad(m, ((0, H * cell - m.shape[0]), (0, W * cell - m.shape[1]))); return m.reshape(H, cell, W, cell).any((1, 3)).astype('f4')
        for p, m in sorted(((p, shape(p)) for p in ps), key=lambda q: -q[1].size):
            if m.shape[0] > N or m.shape[1] > N: return None
            free = cv2.matchTemplate(taken, m, cv2.TM_CCORR) < .5; ys, xs = np.nonzero(free)
            if not len(ys): return None
            i = np.argmin(ys * 1. + (xs * .02)); y, x = ys[i], xs[i]; taken[y:y + m.shape[0], x:x + m.shape[1]] += m; spots[p['k']] = (x * cell + room(p), y * cell + room(p))
        return spots
    lo, hi, best = .2, 1.2, None
    for _ in range(12):
        mid = (lo + hi) / 2; r = attempt(mid)
        if r is None: hi = mid
        else: lo, best = mid, (mid, r)
    return best

def redraw(I, ps, lab, scale, spots, S, kind):
    """a picture on the new sheet, every new pixel the mean of what it covers"""
    old = I.shape[0]; F = lab.shape[0] / old; Q = 4; out = np.zeros((S, S, I.shape[2]), 'f4'); own = np.zeros((S, S), bool); src = linear(I[..., :3]).astype('f4') if kind == 'colour' else I * 2 - 1 if kind == 'normal' else I
    if kind == 'colour' and I.shape[2] == 4: src = np.dstack([src, I[..., 3]]).astype('f4')
    for p in ps:
        (ox, nx), (oy, ny) = bend(p, 0, scale), bend(p, 1, scale); g = room(p) - 1; w, h = int(np.ceil(nx[-1])) + 2 * g, int(np.ceil(ny[-1])) + 2 * g; X, Y = spots[p['k']]
        def back(n, new, o): t = (np.arange(n * Q) + .5) / Q - g; e = np.interp(t, new, o); e = np.where(t < 0, o[0] + t * (o[-1] - o[0]) / new[-1], np.where(t > new[-1], o[-1] + (t - new[-1]) * (o[-1] - o[0]) / new[-1], e)); return e
        mx, my = np.meshgrid(back(w, nx, ox) / F - .5, back(h, ny, oy) / F - .5); big = cv2.remap(src, mx.astype('f4'), my.astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        who = lab[np.clip((my + .5) * F, 0, lab.shape[0] - 1).astype(int), np.clip((mx + .5) * F, 0, lab.shape[1] - 1).astype(int)] == p['k']; who = who.reshape(h, Q, w, Q).any((1, 3)); who = edt(~who) < g - 1
        big = big.reshape(h, Q, w, Q, -1).mean((1, 3)); y0, x0 = Y - g, X - g; ys, xs = np.nonzero(who); ok = (ys + y0 >= 0) & (ys + y0 < S) & (xs + x0 >= 0) & (xs + x0 < S); ys, xs = ys[ok], xs[ok]; new = ~own[ys + y0, xs + x0]; ys, xs = ys[new], xs[new]; out[ys + y0, xs + x0] = big[ys, xs]; own[ys + y0, xs + x0] = True
    # between the pieces: the nearest colour, soft farther out, so that smaller copies do not bleed and the file stays small
    d, j = edt(~own, return_indices=True); out = out[j[0], j[1]]; soft = np.stack([gf(out[..., k], 12) for k in range(out.shape[2])], -1); f = np.clip((d - 5) / 6, 0, 1)[..., None]; out = out * (1 - f) + soft * f
    if kind == 'normal': return out / (np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9) * .5 + .5
    return np.dstack([curved(out[..., :3]), *([out[..., 3]] if out.shape[2] == 4 else [])]) if kind == 'colour' else out

def webp(I, q, size, kind):
    if size != I.shape[0]:
        I = cv2.resize(I.astype('f4'), (size, size), interpolation=cv2.INTER_AREA)
        if kind == 'normal': I = I * 2 - 1; I = I / (np.linalg.norm(I, axis=-1, keepdims=True) + 1e-9) * .5 + .5
    f = io.BytesIO(); Image.fromarray(np.round(np.clip(I, 0, 1) * 255).astype('u1')).save(f, 'WEBP', quality=q, method=6, exact=True); return f.getvalue()

NODE = """import {pathToFileURL} from 'node:url'; import fs from 'node:fs'; const {MeshoptSimplifier: M} = await import(pathToFileURL(process.argv[1]).href); await M.ready;
const out = JSON.parse(fs.readFileSync(0, 'utf8')).map(g => { const [t, e] = M.simplifyWithAttributes(Uint32Array.from(g.T), Float32Array.from(g.V), 3, Float32Array.from(g.A), g.w.length, g.w, Uint8Array.from(g.lock), g.want * 3, g.fault, []); return {T: Array.from(t), e} }); process.stdout.write(JSON.stringify(out));"""
def thin(meshes):
    jobs, where = [], []
    for l, n in enumerate(('near', 'middle', 'far')):
        m = meshes[n]
        for part, (a, b) in m['parts'].items():
            keep = KEEP.get(part, (1, 1, 1))[l]; q = (m['T'][:, 0] >= a) & (m['T'][:, 0] < b)
            if keep >= 1 or not q.any(): continue
            T = m['T'][q] - a; V = m['POSITION'][a:b]; lock = np.zeros(b - a, int)
            if part in ('head', 'arm', 'hand', 'jacket', 'tee', 'jeans'):                 # open edges stay: another piece begins there
                _, w = np.unique(np.round(V * 1e5).astype(int), axis=0, return_inverse=True); w = w.reshape(-1); e = np.sort(np.concatenate([w[T[:, [0, 1]]], w[T[:, [1, 2]]], w[T[:, [2, 0]]]]), 1); u, c = np.unique(e, axis=0, return_counts=True); lock = np.isin(w, u[c == 1]).astype(int)
            A = np.c_[m['NORMAL'][a:b], m['TEXCOORD_0'][a:b], m['COLOR_0'][a:b, :3]]
            jobs.append(dict(T=T.reshape(-1).tolist(), V=np.round(V.reshape(-1), 6).tolist(), A=np.round(A.reshape(-1), 5).tolist(), w=[.35] * 3 + [2.] * 2 + [.3] * 3, lock=lock.tolist(), want=round(len(T) * keep), fault=FAULT if part != 'hair' else .05)); where.append((n, part, q, a))
    got = json.loads(subprocess.run(['node', '--input-type=module', '-e', NODE, os.path.abspath(os.environ['MESHOPT'])], input=json.dumps(jobs), capture_output=True, text=True, check=True).stdout); new = {n: [] for n in meshes}; gone = {n: np.zeros(len(m['T']), bool) for n, m in meshes.items()}
    for (n, part, q, a), r, job in zip(where, got, jobs): new[n].append(np.array(r['T'], int).reshape(-1, 3) + a); gone[n] |= q; print(f"  {n} {part}: {len(job['T']) // 3} -> {len(r['T']) // 3}, off by {r['e']:.4f}")
    for n, m in meshes.items():
        T = np.concatenate([m['T'][~gone[n]], *new[n]]); used = np.zeros(len(m['POSITION']), bool); used[T] = True; at = np.concatenate([[0], np.cumsum(used)]); T = at[T]; m['T'] = T[np.argsort(T.min(1), kind='stable')]
        for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'COLOR_0', 'JOINTS_0', 'WEIGHTS_0'): m[k] = m[k][used]
        m['parts'] = {p: [int(at[a]), int(at[b])] for p, (a, b) in m['parts'].items()}

def save(path, g, meshes, pictures, ibm):
    buf, bv, ac = bytearray(), [], []
    def view(x): buf.extend(b'\0' * (-len(buf) % 4)); bv.append(dict(buffer=0, byteOffset=len(buf), byteLength=len(x))); buf.extend(x); return len(bv) - 1
    def acc(a, ct, ty, norm=False, mm=False): ac.append({'bufferView': view(a.tobytes()), 'componentType': ct, 'count': len(a), 'type': ty, **({'normalized': True} if norm else {}), **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if mm else {})}); return len(ac) - 1
    for im, x in zip(g['images'], pictures): im['bufferView'] = view(x)
    for m in g['meshes']:
        d = meshes[m['name']]; m['extras']['parts'] = d['parts']; r = lambda k, n, t: np.round(d[k] * n).astype(t)
        m['primitives'][0].update(attributes=dict(POSITION=acc(d['POSITION'].astype('<f4'), 5126, 'VEC3', mm=True), NORMAL=acc(r('NORMAL', 127, 'i1'), 5120, 'VEC3', True), TEXCOORD_0=acc(r('TEXCOORD_0', 65535, '<u2'), 5123, 'VEC2', True), COLOR_0=acc(r('COLOR_0', 255, 'u1'), 5121, 'VEC4', True), JOINTS_0=acc(d['JOINTS_0'].astype('u1'), 5121, 'VEC4'), WEIGHTS_0=acc(r('WEIGHTS_0', 255, 'u1'), 5121, 'VEC4', True)), indices=acc(d['T'].reshape(-1).astype('<u2'), 5123, 'SCALAR'))
    g['skins'][0]['inverseBindMatrices'] = acc(ibm.astype('<f4'), 5126, 'MAT4'); g.update(accessors=ac, bufferViews=bv, buffers=[dict(byteLength=len(buf) + -len(buf) % 4)]); g['asset']['generator'] = 'tools/people/person.py, tools/people/slim.py'; Path(path).write_bytes(bake.encode(g, buf))

def slim(src, name, S=1024, S_dead=(1024, 512, 256), S_live=(1024, 1024, 512), quality=(84, 80, 78), quality_dead=(80, 80, 78)):
    src = Path(src); g, meshes, pics, ibm = read(src); lab, ps, big = pieces(meshes, pixels(pics[0], 'RGB').shape[0]); scale, spots = lay(lab, ps, S); O = lab.shape[0]
    print(f'{len(ps)} pieces, scale {scale:.3f}:', {'/'.join(sorted(p['names'])): round(p['look'] * scale, 2) for p in ps})
    kinds = ('colour', 'normal', 'orm'); out = lambda end: src.with_name(name + end); draw = lambda x, k, mode: redraw(pixels(x, mode), ps, lab, scale, spots, S, k)
    new = [webp(draw(x, k, 'RGBA' if k == 'colour' else 'RGB'), q, s, k) for x, k, q, s in zip(pics, kinds, quality, S_live)]
    worn = src.with_name(src.stem + '_dead.webp').exists()                             # who is never seen dead (passers-by) has no such pictures
    dead = [webp(draw(src.with_name(src.stem + e), k, 'RGBA' if k == 'colour' else 'RGB'), q, s, k) for e, k, q, s in zip(('_dead.webp', '_dead_normal.webp', '_dead_orm.webp'), kinds, quality_dead, S_dead) if worn]
    thin(meshes)
    for m in meshes.values():
        uv = m['TEXCOORD_0'] * O; px = np.clip(uv.astype(int), 0, O - 1); at = np.concatenate([big[p][px[a:b, 1], px[a:b, 0]] for p, (a, b) in m['parts'].items()]); res = np.zeros_like(uv)
        for p in ps:
            q = at == p['k']
            for i in (0, 1): old, n = bend(p, i, scale); res[q, i] = np.interp(uv[q, i], old, n) + spots[p['k']][i]
        assert (at > 0).all(); m['TEXCOORD_0'] = res / S
    save(out('.glb'), g, meshes, new, ibm)
    for e, x in zip(('_dead.webp', '_dead_normal.webp', '_dead_orm.webp'), dead): out(e).write_bytes(x)
    print(name, 'triangles', {n: len(m['T']) for n, m in meshes.items()}, 'pictures', [len(x) // 1024 for x in new], 'dead', [len(x) // 1024 for x in dead], 'KB, file', out('.glb').stat().st_size // 1024, 'KB')

if __name__ == '__main__': slim(sys.argv[1], sys.argv[2])
