"""Low-poly parts made by code (#447): vector helpers, `Kit` (one base.mesh.Mesh per part and colour) and the shapes more than one script needs.
Came out of siege/festival.py, handheld.py, lighting.py, lighting_more.py and temple_more.py, word for word. Each script keeps its own save()."""
import math
import numpy as np
from . import glb
from .mesh import Mesh

sin, cos, pi, rad = math.sin, math.cos, math.pi, math.radians
V = lambda *a: np.array(a, float)
unit = lambda v: np.array(v, float) / (np.linalg.norm(v) or 1)
mix = lambda a, b, t: a + (b - a) * t
def step(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
spow = lambda v, p: math.copysign(abs(v) ** p, v)
lin = lambda h: [((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(h[x:x + 2], 16) / 255 for x in (0, 2, 4))]
short = lambda a: [float(str(x)) for x in a]   # shortest text that is still exactly this float32
polar = lambda r, a, y: V(r * sin(a), y, r * cos(a))   # a = 0 is the front (+z)

def read(path):
    """the JSON of a glb already on the shelf"""
    return glb.load(path)[0]

class Kit:
    """meshes by (part, colour)"""
    def __init__(self): self.m = {}
    def __call__(self, part, col): return self.m.setdefault((part, col), Mesh())
    def sheet(self, key, P, ref, crease=50):
        """grid of points; faces point away from ref (a point, or one point per row)"""
        P = [[V(*q) for q in r] for r in P]; s = 0
        for i in range(len(P) - 1):
            c = V(*(ref[i] if np.ndim(ref) == 2 else ref))
            for j in range(len(P[0]) - 1):
                a, b, d, e = P[i][j], P[i][j + 1], P[i + 1][j + 1], P[i + 1][j]; s += np.cross(d - a, e - b) @ ((a + b + d + e) / 4 - c)
        self(*key).grid([[tuple(q) for q in r] for r in P], None, crease, flip=s > 0)
    def tube(self, key, pts, rs, n=6, crease=60, cap=True, flat=1, up=(0, 1, 0)):
        """round bar along points; radius 0 at an end makes a tip; flat squeezes it along `up`"""
        pts = [V(*p) for p in pts]; rs = [rs] * len(pts) if np.isscalar(rs) else rs; R = []; u = None
        for i, p in enumerate(pts):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            if u is None: u = np.cross(d, up); u = u if np.linalg.norm(u) > .3 else np.cross(d, (0, 0, 1) if abs(d[2]) < .8 else (1, 0, 0))
            u = unit(u - d * (u @ d)); w = np.cross(d, u)                                         # the frame is carried along, so the bar never twists
            R.append([p + rs[i] * (cos(2 * pi * k / n) * u + flat * sin(2 * pi * k / n) * w) for k in range(n + 1)])
        self.sheet(key, R, [(pts[i] + pts[i + 1]) / 2 for i in range(len(pts) - 1)] + [pts[-1]], crease)
        if cap:
            for i, o in ((0, pts[0] - pts[1]), (-1, pts[-1] - pts[-2])):
                if rs[i] > 1e-5: self.face(key, R[i][:n], o)
    def face(self, key, P, out, crease=30):
        nrm = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1)); P = list(P) if nrm @ V(*out) > 0 else list(P)[::-1]
        self(*key).poly([tuple(p) for p in P], None, crease)
    def blob(self, key, c, r, n=8, m=5, z=(0, 0, 1), a0=0, a1=180, crease=60):
        """ellipsoid; its pole points along z; a0..a1 cuts a cap out of it"""
        z = unit(z); x = np.cross((0, 1, 0), z); x = unit(x) if np.linalg.norm(x) > 1e-3 else V(1, 0, 0); y = np.cross(z, x); r = [r] * 3 if np.isscalar(r) else r; c = V(*c)
        P = [[c + x * r[0] * sin(t) * cos(p) + y * r[1] * sin(t) * sin(p) + z * r[2] * cos(t) for p in [2 * pi * k / n for k in range(n + 1)]] for t in [rad(mix(a0, a1, i / m)) for i in range(m + 1)]]
        self.sheet(key, P, c, crease)
    def tuft(self, key, a, b, w, thick=.4, side=(1, 0, 0), bend=(0, 0, 0)):
        """a lock of fur or a flame: widest near the root, pointed at b with a ridge on the side it bends to (9 triangles)"""
        a, b = V(*a), V(*b); d = unit(b - a); s = unit(V(*side) - d * (V(*side) @ d)); t = np.cross(d, s); o = V(*bend) if np.linalg.norm(bend) > 1e-6 else V(0, .5, 1); t = t if t @ o >= 0 else -t; m = mix(a, b, .34) + V(*bend)
        q = lambda c, k: [c + s * w * k, c + t * w * thick * 1.5 * k, c - s * w * k, c + s * w * k]
        self.sheet(key, [q(a, .55), q(m, 1), q(b, 0)], [mix(a, m, .5), mix(m, b, .4), b], 70)
    def ring(self, key, c, z, R, r, n=12, k=4, ry=None):
        z = unit(z); x = np.cross((0, 1, 0), z); x = unit(x) if np.linalg.norm(x) > 1e-3 else V(1, 0, 0); y = np.cross(z, x); c = V(*c); ry = ry or R
        C = [c + x * R * cos(a) + y * ry * sin(a) for a in [2 * pi * i / n for i in range(n + 1)]]
        P = [[p + r * (cos(b) * unit(p - c) + sin(b) * z) for b in [2 * pi * j / k + pi / 4 for j in range(k + 1)]] for p in C]
        self.sheet(key, P, [(C[i] + C[(i + 1) % n]) / 2 for i in range(n)] + [C[0]], 60)
    def tooth(self, key, c, w, tip):
        """4-triangle pyramid, no base"""
        c, tip = V(*c), V(*tip); d = unit(tip - c); s = unit(np.cross(d, (0, 0, 1)) if abs(d[2]) < .8 else (1, 0, 0)); t = np.cross(d, s); q = [c + w * v for v in (s, t, -s, -t)]
        for i in range(4): self.face(key, [q[i], q[(i + 1) % 4], tip], (q[i] + q[(i + 1) % 4]) / 2 - c)

# ---------------------------------------------------------------- turned and flat shapes of one-body things
def turn(K, col, prof, c, n, axis='y', crease=50, sx=1, sz=1, wob=None):
    """profile [(radius, height)] around a vertical (or z) axis through c, open ends; the outside is on the right hand going up, so a profile may fold over a rim and come down inside"""
    def at(r, h, k):
        a = 2 * pi * (k % n) / n; w = wob(k % n, h) if wob else 1; x, z = r * w * sin(a) * sx, r * w * cos(a) * sz
        return tuple(V(*c) + ((x, h, z) if axis == 'y' else (z, x, h)))
    K('body', col).grid([[at(r, h, k) for k in range(n + 1)] for r, h in prof], None, crease, True)
def disc(K, col, c, r, n, out=(0, 1, 0), sx=1, sz=1, a0=0):
    P = [V(*c) + ((r * sin(a) * sx, 0, r * cos(a) * sz) if out[1] else (r * cos(a), r * sin(a), 0)) for a in [a0 + 2 * pi * k / n for k in range(n)]]; K.face(('body', col), P, out, 20)

# ---------------------------------------------------------------- lanterns, lamp posts
def leaf(K, key, c, w, tip):
    """4-triangle point without a base, smooth so that it needs few vertices"""
    c, tip = V(*c), V(*tip); d = unit(tip - c); s = unit(np.cross(d, (0, 0, 1)) if abs(d[2]) < .8 else (1, 0, 0)); t = np.cross(d, s); q = [c + w * v for v in (s, t, -s, -t)]
    for i in range(4): K.face(key, [q[i], q[(i + 1) % 4], tip], (q[i] + q[(i + 1) % 4]) / 2 - c, 170)
def tassel(K, key, c, top, bot, r, n, head=True):
    """silk tassel: a bound head and a skirt pleated into threads, hollow underneath because people look up at it; n threads"""
    c = V(c[0], 0, c[2]); L = top - bot; hh = min(L * .3, r * 1.5); y1 = top - hh
    ring = lambda y, r0, r1: [c + polar(r1 if k % 2 else r0, pi * k / n, y) for k in range(2 * n + 1)]
    if head: K.blob(key, c + V(0, top - hh * .5, 0), (r * .62, hh * .55, r * .62), max(4, min(8, n)), 3 if n < 7 else 4, (0, 1, 0), crease=70)
    P = [ring(y1 + hh * .12, r * .5, r * .42), ring(y1 - hh * .3, r * .74, r * .56), ring(bot, r, r * .74)]
    if n < 5: P = P[::2]
    K.sheet(key, P, [c + V(0, (p[0][1] + q[0][1]) / 2, 0) for p, q in zip(P, P[1:])] + [c], 25 if n > 4 else 100)
    for k in range(2 * n): K.face(key, [P[-1][k], P[-1][k + 1], c + V(0, bot + L * .3, 0)], (0, -1, 0), 170)
def hook(K, key, y0, y1, r, ring, q):
    """thin rod with an eye on top"""
    n = (6, 4, 3)[q]; K.tube(key, [(0, y0, 0), (0, y1 - 2 * ring, 0)], r, n, 80, False); t = r * (1, 1.05, 1.25)[q]
    K.ring(key, (0, y1 - ring - t * .7, 0), (0, 0, 1), ring - t * .35, t, (12, 7, 5)[q], (4, 3, 3)[q])
def flutes(K, key, y0, y1, r0, r1, n):
    """column with n flat ribs and n grooves"""
    P = [[polar(r * (1 if k % 4 < 2 else .84), pi / 2 * ((k // 4) * 4 + (0, 1.7, 2.35, 3.35)[k % 4]) / n, y) for k in range(4 * n + 1)] for y, r in ((y0, r0), (y1, r1))]; K.sheet(key, P, (0, (y0 + y1) / 2, 0), 20)

# ---------------------------------------------------------------- temple things
def frustum(K, key, c, y0, y1, h0, h1, top=False, bottom=False):
    """square block, half width h0 at y0 and h1 at y1"""
    q = lambda y, h: [V(c[0] + a * h, y, c[1] + b * h) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]; A, B = q(y0, h0), q(y1, h1); m = V(c[0], 0, c[1])
    for i in range(4): k = (i + 1) % 4; K.face(key, [A[i], A[k], B[k], B[i]], (A[i] + A[k]) / 2 * (1, 0, 1) - m, 20)
    if top: K.face(key, B, (0, 1, 0), 20)
    if bottom: K.face(key, A, (0, -1, 0), 20)

def bar(K, key, prof, half, along):
    """flat profile [(s, y)] (counter-clockwise, may be concave only at the bottom) made 2 * half thick; s runs along x (0) or z (1)"""
    at = lambda s, y, t: V(s, y, t) if along == 0 else V(t, y, s); n = len(prof); side = (0, 0, 1) if along == 0 else (1, 0, 0); cs, cy = np.mean(prof, 0)
    for t in (half, -half): K.face(key, [at(s, y, t) for s, y in prof], V(*side) * t, 20)
    for (s0, y0), (s1, y1) in zip(prof, prof[1:] + prof[:1]): o = V(y1 - y0, s0 - s1); o = o if o @ V((s0 + s1) / 2 - cs, (y0 + y1) / 2 - cy) > 0 else -o; K.face(key, [at(s0, y0, half), at(s1, y1, half), at(s1, y1, -half), at(s0, y0, -half)], at(o[0], o[1], 0), 20)

# ---------------------------------------------------------------- finishing
def weld(v, i, near=.955):
    """corners in the same spot whose normals are nearly the same (cosine > near) become one vertex"""
    at, new, keep = {}, np.zeros(len(v), int), []
    for k, x in enumerate(v):
        L = at.setdefault(tuple(np.round(x[:3] * 1e4).astype(int)), []); m = next((o for o in L if v[keep[o]][3:6] @ x[3:6] > near), None)
        if m is None: m = len(keep); keep.append(k); L.append(m)
        new[k] = m
    return v[keep], new[i]
