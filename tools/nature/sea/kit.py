"""Shared by the scripts of the sea (turtle, corals, fish, seagrass; #455): surfaces given as functions, each with its own place ("chart") in one picture.
The same function gives the corners of the mesh, near and far, and the point behind every pixel, so the picture is painted in metres and fits every level.
Axes as glTF: +y up, +z the nose, metres. Nothing here is borrowed from another project; what it makes is CC0."""
import io, os, sys
import numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from base import glb                                     # noqa: E402
from base.paint import step                              # noqa: E402,F401

def rgb(h):
    """'#rrggbb' -> 0..1, as painted (sRGB)"""
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
def mix(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]
def curve(x, y):
    """a smooth line through the points that never swings past them"""
    return PchipInterpolator(x, np.asarray(y, float), extrapolate=True)
def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)

# ---- noise that belongs to points in space, so that no seam of the picture shows ----
def _hash(i, seed):
    n = (i[..., 0] * 374761393 + i[..., 1] * 668265263 + i[..., 2] * 1442695041 + seed * 974711) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; n = ((n ^ (n >> 16)) * 2246822519) & 0xffffffff
    return ((n ^ (n >> 15)) & 0xffffff) / 0xffffff
def noise(P, size, seed=0):
    """-1..1, soft lumps of about `size` metres (a number, or one per axis)"""
    Q = P / np.asarray(size, float); i = np.floor(Q).astype(np.int64); f = Q - i; f = f * f * (3 - 2 * f); out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = np.where(a, f[..., 0], 1 - f[..., 0]) * np.where(b, f[..., 1], 1 - f[..., 1]) * np.where(c, f[..., 2], 1 - f[..., 2]); out = out + w * _hash(i + np.array([a, b, c]), seed)
    return out * 2 - 1
def fbm(P, size, seed=0, octaves=4):
    return sum(noise(P, np.asarray(size, float) / 2 ** k, seed + 17 * k) * .5 ** k for k in range(octaves)) / 1.5
def cells(P, seeds):
    """for every point: number of its nearest seed, distance to it, and how far it is from the border to the next cell (metres, about)"""
    shape = P.shape[:-1]; d, i = cKDTree(seeds).query(P.reshape(-1, 3), k=2); gap = np.linalg.norm(seeds[i[:, 0]] - seeds[i[:, 1]], axis=1) + 1e-9
    return i[:, 0].reshape(shape), d[:, 0].reshape(shape), ((d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * gap)).reshape(shape)
def scatter(P, gap, rng, most=6000):
    """some of the points P, none nearer to another than `gap` (a number, or one per point)"""
    P = P.reshape(-1, 3); gap = np.broadcast_to(gap, len(P)) if np.ndim(gap) == 0 or np.size(gap) == 1 else np.ravel(gap); keep = []; K = np.empty((0, 3))
    for i in rng.permutation(len(P)):
        if len(keep) >= most: break
        if len(keep) == 0 or ((K[:len(keep)] - P[i]) ** 2).sum(1).min() > gap[i] ** 2:
            if len(keep) >= len(K): K = np.concatenate([K, np.zeros((max(64, len(K)), 3)) + 1e9])
            K[len(keep)] = P[i]; keep.append(i)
    return P[keep]

class Sheet:
    """One surface. at(u, v) -> points, u and v 0..1 as arrays; box: x, y, width, height in the picture, 0..1 of its side; paint(P, N, u, v) -> (colours, height in metres).
    flat=(x0, x1, z0, z1): the picture is seen from above over that rectangle instead of running along u and v, and `over(x, z)` gives the points for it"""
    def __init__(self, name, at, box, paint, flat=None, over=None, out=1):
        self.name, self.at, self.box, self.paint, self.flat, self.over, self.out = name, at, box, paint, flat, over, out
    def grid(self, us, vs):
        """corners and triangles for the given steps of u and v"""
        V, U = np.meshgrid(vs, us, indexing='ij'); P = self.at(U, V); e = 1e-4
        du = self.at(U + e, V) - self.at(U - e, V); dv = self.at(U, V + e) - self.at(U, V - e); N = unit(np.cross(du, dv)) * self.out
        for r in (0, -1):                                # a row that is a single point has no slope of its own
            if np.ptp(P[r], axis=0).max() < 1e-6: N[r] = unit(N[1 if r == 0 else -2].mean(0))
        x, y, w, h = self.box
        if self.flat: x0, x1, z0, z1 = self.flat; T = np.stack([x + (P[..., 0] - x0) / (x1 - x0) * w, y + (P[..., 2] - z0) / (z1 - z0) * h], -1)
        else: T = np.stack([x + U * w, y + V * h], -1)
        r, c = P.shape[:2]; i = np.arange(r * c).reshape(r, c); a, b, d, f = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
        F = np.concatenate([np.stack([a, b, d], 1), np.stack([a, d, f], 1)]); F = F if self.out > 0 else F[:, ::-1]
        P, N, T = P.reshape(-1, 3), N.reshape(-1, 3), T.reshape(-1, 2); area = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
        return dict(P=P, N=N, T=T, F=F[area > 1e-9], u=U.ravel(), v=V.ravel(), sheet=self.name)
    def draw(self, colour, normal, pad=5):
        """paint this surface's part of the two pictures"""
        S = colour.shape[0]; x, y, w, h = [b * S for b in self.box]; X = np.arange(max(0, int(x) - pad), min(S, int(np.ceil(x + w)) + pad)); Y = np.arange(max(0, int(y) - pad), min(S, int(np.ceil(y + h)) + pad))
        V, U = np.meshgrid((Y + .5 - y) / h, (X + .5 - x) / w, indexing='ij')
        if self.flat: x0, x1, z0, z1 = self.flat; P = self.over(x0 + U * (x1 - x0), z0 + V * (z1 - z0))
        else: P = self.at(U, np.clip(V, 0, 1))
        gu, gv = np.gradient(P, axis=1), np.gradient(P, axis=0); N = unit(np.cross(gu, gv)) * self.out; N = N if not self.flat else N * np.sign(N[..., 1:2] * (1 if self.over(np.zeros(1), np.zeros(1))[0, 1] > 0 else -1) + 1e-9)
        c, H = self.paint(P, N, U, V); colour[np.ix_(Y, X)] = np.clip(c, 0, 1)
        lu, lv = np.maximum(np.linalg.norm(gu, axis=-1), 2e-4), np.maximum(np.linalg.norm(gv, axis=-1), 2e-4)
        n = unit(np.stack([-np.gradient(H, axis=1) / lu, np.gradient(H, axis=0) / lv, np.ones_like(H)], -1)); normal[np.ix_(Y, X)] = n

class Disc(Sheet):
    """a surface that runs out from a middle: u goes round, v from the middle (0) to the edge (1); round in the picture too, so nothing is pinched in the middle"""
    def spot(self, U, V):
        x, y, w, h = self.box; a = U * 2 * np.pi; return np.stack([x + w * (.5 + .5 * V * np.sin(a)), y + h * (.5 + .5 * V * np.cos(a))], -1)
    def grid(self, us, vs):
        g = super().grid(us, vs); g['T'] = self.spot(g['u'], g['v']); return g
    def draw(self, colour, normal, pad=5):
        S = colour.shape[0]; x, y, w, h = [b * S for b in self.box]; X = np.arange(max(0, int(x) - pad), min(S, int(np.ceil(x + w)) + pad)); Y = np.arange(max(0, int(y) - pad), min(S, int(np.ceil(y + h)) + pad))
        q, p = np.meshgrid((Y + .5 - y) / h * 2 - 1, (X + .5 - x) / w * 2 - 1, indexing='ij'); V = np.hypot(p, q); U = np.mod(np.arctan2(p, q) / (2 * np.pi), 1); P = self.at(U, np.minimum(V, 1))
        gu, gv = np.gradient(P, axis=1), np.gradient(P, axis=0); N = unit(np.cross(gv, gu)) * np.sign(w); lu, lv = np.maximum(np.linalg.norm(gu, axis=-1), 3e-4), np.maximum(np.linalg.norm(gv, axis=-1), 3e-4); c, H = self.paint(P, N, U, V); ok = V < 1 + 2 * pad / abs(w)
        n = unit(np.stack([-np.gradient(H, axis=1) / lu, np.gradient(H, axis=0) / lv, np.ones_like(H)], -1)); i = np.ix_(Y, X); colour[i] = np.where(ok[..., None], np.clip(c, 0, 1), colour[i]); normal[i] = np.where(ok[..., None], n, normal[i])

def tube(path, radius, sides, box, span=(0, 1), tip=True, turn=0, sheet='tube'):
    """a round stem through the points; radius: one per point; span: the part of the chart, along, it wears; tip: closed with a blunt end"""
    Q, R = np.asarray(path, float), np.asarray(radius, float); D = unit(np.gradient(Q, axis=0)); t = unit(np.cross(D[0], [0, 0, 1] if abs(D[0][2]) < .9 else [1, 0, 0])); P, N = [], []; a = turn + np.linspace(0, 2 * np.pi, sides + 1); far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; v = span[0] + (span[1] - span[0]) * far / far[-1]
    for q, d, r in zip(Q, D, R):
        t = unit(t - d * (t @ d)); b = np.cross(d, t); n = np.cos(a)[:, None] * t + np.sin(a)[:, None] * b; P.append(q + n * r); N.append(n)
    if tip: P.append(np.repeat((Q[-1] + D[-1] * R[-1] * .9)[None], sides + 1, 0)); N.append(np.repeat(D[-1][None], sides + 1, 0)); v = np.r_[v, span[1]]
    P, N = np.array(P), np.array(N); r, c = P.shape[:2]; x, y, w, h = box; U, V = np.meshgrid(np.linspace(0, 1, c), v); T = np.stack([x + U * w, y + V * h], -1); i = np.arange(r * c).reshape(r, c); a, b, d, f = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    F = np.stack([a, b, d], 1); G = np.stack([a, d, f], 1); F = np.concatenate([F, G[: len(G) - (sides if tip else 0)]]); return dict(P=P.reshape(-1, 3), N=N.reshape(-1, 3), T=T.reshape(-1, 2), F=F, u=U.ravel(), v=V.ravel(), sheet=sheet)

def maze(n, size, rng, rounds=60):
    """a square picture 0..1 of winding walls about `size` pixels apart, as on a brain coral"""
    from scipy.ndimage import gaussian_filter as g
    x = rng.standard_normal((n, n)); s = size / 4.4
    for _ in range(rounds): x = g(x, s) - g(x, s * 1.6); x = np.tanh(x / (x.std() + 1e-9) * 1.6)
    return x * .5 + .5

def mirrored(g):
    """the same piece on the other side"""
    k = np.array([-1, 1, 1]); return {**g, 'P': g['P'] * k, 'N': g['N'] * k, 'F': g['F'][:, ::-1], 'side': -1}

def shade(pieces, rays=48, reach=.3, floor=None):
    """how open to the light every corner is, 0..1: rays against all the pieces together"""
    import bpy  # noqa: F401  (brings mathutils along)
    from mathutils import Vector; from mathutils.bvhtree import BVHTree; from base.baking import hemisphere
    P = np.concatenate([g['P'] for g in pieces]); k = 0; F = []
    for g in pieces: F.append(g['F'] + k); k += len(g['P'])
    F = np.concatenate(F)
    if floor is not None: P = np.concatenate([P, [[-9, floor, -9], [9, floor, -9], [9, floor, 9], [-9, floor, 9]]]); F = np.concatenate([F, [[k, k + 2, k + 1], [k, k + 3, k + 2]]])
    tree = BVHTree.FromPolygons(P.tolist(), F.tolist()); D = hemisphere(rays)
    for g in pieces:
        out = np.ones(len(g['P']))
        for i, (p, n) in enumerate(zip(g['P'], g['N'])):
            t = unit(np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0])); b = np.cross(n, t); o = Vector(p + n * .002)
            hit = 0
            for d in D[:, :1] * t + D[:, 1:2] * b + D[:, 2:] * n:
                q = tree.ray_cast(o, Vector(d), reach)[3]
                if q is not None: hit += 1 - q / reach
            out[i] = 1 - hit / rays
        g['ao'] = out

def jpeg(a, quality=88):
    from PIL import Image
    b = io.BytesIO(); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(b, 'JPEG', quality=quality, subsampling=0, optimize=True); return b.getvalue()

def webp(a, quality=82):
    from PIL import Image
    b = io.BytesIO(); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(b, 'WEBP', quality=quality, method=6); return b.getvalue()

class File:
    """one glb: buffers in, file out"""
    def __init__(self): self.bin = bytearray(); self.j = {'asset': {'version': '2.0', 'generator': 'meshmoor'}, 'scene': 0, 'bufferViews': [], 'accessors': []}
    def view(self, b, target=None):
        self.bin += b'\0' * (-len(self.bin) % 4); self.j['bufferViews'].append({'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(b), **({'target': target} if target else {})}); self.bin += b; return len(self.j['bufferViews']) - 1
    def put(self, a, target=34962, norm=False, bounds=False):
        a = np.ascontiguousarray(a); kind = {'f4': 5126, 'i1': 5120, 'u1': 5121, 'u2': 5123, 'u4': 5125, 'i2': 5122}[a.dtype.str[1:]]; n = 1 if a.ndim == 1 else a.shape[1]
        raw = a if n * a.itemsize % 4 == 0 or target != 34962 else np.pad(a, ((0, 0), (0, (-n * a.itemsize % 4) // a.itemsize))); v = self.view(raw.tobytes(), target)
        if raw is not a: self.j['bufferViews'][v]['byteStride'] = raw.shape[1] * raw.itemsize
        A = {'bufferView': v, 'componentType': kind, 'count': len(a), 'type': {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4', 16: 'MAT4'}[n]}
        if norm: A['normalized'] = True
        if bounds: lo, hi = np.atleast_1d(a.min(0)), np.atleast_1d(a.max(0)); A['min'], A['max'] = [float(x) for x in lo], [float(x) for x in hi]
        self.j['accessors'].append(A); return len(self.j['accessors']) - 1
    def save(self, path):
        self.j['buffers'] = [{'byteLength': len(self.bin) + -len(self.bin) % 4}]; glb.save(path, self.j, bytes(self.bin))

def join(pieces):
    k = 0; F = []
    for g in pieces: F.append(g['F'] + k); k += len(g['P'])
    return np.concatenate([g['P'] for g in pieces]), np.concatenate([g['N'] for g in pieces]), np.concatenate([g['T'] for g in pieces]), np.concatenate(F), np.concatenate([g.get('ao', np.ones(len(g['P']))) for g in pieces])

def write(path, name, material, pieces, colour, normal=None, rough=.6, tone=None, two_sided=False, cutoff=None, extras=None):
    """pieces -> one mesh with one material; colour and normal are encoded pictures. Returns the File before saving when `path` is None"""
    P, N, T, F, ao = join(pieces); f = File(); j = f.j
    at = {'POSITION': f.put(P.astype('<f4'), bounds=True), 'NORMAL': f.put((np.clip(N, -1, 1) * 127).round().astype('i1'), norm=True), 'TEXCOORD_0': f.put((np.clip(T, 0, 1) * 65535).round().astype('<u2'), norm=True)}
    col = np.repeat(ao[:, None], 3, 1) if tone is None else tone(pieces, ao)
    at['COLOR_0'] = f.put((np.concatenate([np.clip(col, 0, 1), np.ones((len(col), 1))], 1) * 255).round().astype('u1'), norm=True)
    idx = f.put(F.ravel().astype('<u2' if len(P) < 65535 else '<u4'), 34963)
    look = {'baseColorTexture': {'index': 0}, 'metallicFactor': 0, 'roughnessFactor': rough}; m = {'name': material, 'pbrMetallicRoughness': look}; pics = [(colour, name + '_c')]
    if normal: m['normalTexture'] = {'index': 1}; pics.append((normal, name + '_n'))
    if two_sided: m['doubleSided'] = True
    if cutoff: m['alphaMode'] = 'MASK'; m['alphaCutoff'] = cutoff
    kind = lambda b: 'image/png' if b[:4] == b'\x89PNG' else 'image/webp' if b[:4] == b'RIFF' else 'image/jpeg'
    j.update(scenes=[{'nodes': [0]}], nodes=[{'mesh': 0, 'name': name, **({'extras': extras} if extras else {})}], meshes=[{'name': name, 'primitives': [{'attributes': at, 'indices': idx, 'material': 0}]}], materials=[m],
             samplers=[{'magFilter': 9729, 'minFilter': 9987}], textures=[{'sampler': 0, **({'extensions': {'EXT_texture_webp': {'source': i}}} if kind(b) == 'image/webp' else {'source': i})} for i, (b, _) in enumerate(pics)], images=[{'bufferView': f.view(b), 'mimeType': kind(b), 'name': n} for b, n in pics])
    if any(kind(b) == 'image/webp' for b, _ in pics): j['extensionsUsed'] = j['extensionsRequired'] = ['EXT_texture_webp']
    if path: f.save(path); print(f'{os.path.relpath(path, ROOT)}: {len(F)} triangles, {len(P)} corners, {os.path.getsize(path)} bytes, box {P.min(0).round(3)} {P.max(0).round(3)}')
    return f
