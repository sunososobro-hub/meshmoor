"""Carving with signed distances (#440): shapes are functions of points (N,3) -> metres, negative inside. glTF axes: y up, +z front, +x the statue's left."""
import numpy as np
from skimage.measure import marching_cubes

V = lambda *a: np.array(a, np.float32)
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
length = lambda q: np.sqrt((q * q).sum(-1))

def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k / 4
def smax(a, b, k): return -smin(-a, -b, k)
def join(k, *d):
    r = d[0]
    for e in d[1:]: r = smin(r, e, k)
    return r

def ell(p, c, r):
    q = p - V(*c); r = V(*r); a = length(q / r); b = length(q / (r * r)); return a * (a - 1) / np.maximum(b, 1e-6)
def along(p, a, b):
    """(0..1 along a-b, distance from it)"""
    a, b = V(*a), V(*b); ab = b - a; t = np.clip((p - a) @ ab / (ab @ ab), 0, 1); return t, length(p - a - t[:, None] * ab)
def cap(p, a, b, ra, rb):
    t, d = along(p, a, b); return d - (ra + (rb - ra) * t)
def chain(p, pts, rs, k=0):
    d = [cap(p, pts[i], pts[i + 1], rs[i], rs[i + 1]) for i in range(len(pts) - 1)]
    return join(k, *d) if k else np.min(d, 0)
def triangle(p, a, b, c):
    a, b, c = V(*a), V(*b), V(*c); n = np.cross(b - a, c - a); n /= np.linalg.norm(n); inside = np.ones(len(p), bool)
    for u, v in ((a, b), (b, c), (c, a)): inside &= (p - u) @ np.cross(n, v - u) >= 0
    return np.where(inside, np.abs((p - a) @ n), np.min([along(p, u, v)[1] for u, v in ((a, b), (b, c), (c, a))], 0))
def lathe(p, c, prof):
    """turned about y; prof: (radius, height) from the bottom up, closed on the axis"""
    q = p - V(*c); r = np.hypot(q[:, 0], q[:, 2]); y = q[:, 1]; R, Y = np.array(prof, np.float32).T; return np.maximum((r - np.interp(y, Y, R)) * .8, np.maximum(Y[0] - y, y - Y[-1]))

def fold(t, lean=.12):
    """cloth cut in wood: round backs, sharp valleys; 0..1, one fold per unit"""
    t = t + lean * np.sin(2 * np.pi * t) / (2 * np.pi) * 2; return np.abs(np.cos(np.pi * t))

_R = np.random.default_rng(440).random((64, 64, 64), np.float32)
def noise(p, s):
    """smooth 3D noise, -1..1, blobs about s metres"""
    q = p / s + 17.3; i = np.floor(q).astype(np.int32); f = q - i; f = f * f * (3 - 2 * f); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + _R[(i[:, 0] + a) & 63, (i[:, 1] + b) & 63, (i[:, 2] + c) & 63] * np.abs(1 - a - f[:, 0]) * np.abs(1 - b - f[:, 1]) * np.abs(1 - c - f[:, 2])
    return r * 2 - 1
def fbm(p, s, n=3): return sum(noise(p + 9 * i, s / 2 ** i) / 2 ** i for i in range(n)) / 1.6

def surface(f, lo, hi, h, block=8):
    """triangles of f = 0; only blocks near the surface are measured finely"""
    lo, hi = np.array(lo, float), np.array(hi, float); n = np.ceil((hi - lo) / h / block).astype(int); H = h * block
    def grid(o, m, s): return np.stack(np.meshgrid(*[o[k] + np.arange(m[k]) * s for k in range(3)], indexing='ij'), -1).reshape(-1, 3).astype(np.float32)
    def run(P): return np.concatenate([f(P[i:i + 400000]) for i in range(0, len(P), 400000)]).astype(np.float32)
    C = run(grid(lo + H / 2, n, H)).reshape(n); G = np.repeat(np.repeat(np.repeat(C, block, 0), block, 1), block, 2); near = np.argwhere(np.abs(C) < H * 1.9)
    o = grid(np.zeros(3), (block,) * 3, h); P = (lo + near * H)[:, None].astype(np.float32) + o[None]; D = run(P.reshape(-1, 3)).reshape(len(near), block, block, block)
    for (i, j, k), d in zip(near, D): G[i * block:(i + 1) * block, j * block:(j + 1) * block, k * block:(k + 1) * block] = d
    v, t, _, _ = marching_cubes(G, 0); return (v * h + lo).astype(np.float32), t[:, ::-1].astype(np.int32)

def gradient(f, P, e=.0012):
    g = np.stack([f(P + V(*(e * np.eye(3)[k]))) - f(P - V(*(e * np.eye(3)[k]))) for k in range(3)], -1); return g / np.maximum(length(g)[:, None], 1e-9)
