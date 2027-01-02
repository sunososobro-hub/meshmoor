"""Light worked out beforehand: a second UV for a still scene, rays through its triangles, and what light reaches every texel. Plain arrays in and out; files and settings are
tools/light_bake.py's business. numba makes the rays about a hundred times faster; without it the same code runs as plain Python (enough for the tests).

Units are those of three.js: a sun of intensity 1 gives a floor facing it 1, a lamp is in candela, a panel in its own brightness. What comes out is that same quantity (irradiance),
so a surface ends up colour x light / pi, as it does under lamps that are worked out while playing."""
import math
import numpy as np
try: from numba import njit, prange
except ImportError:
    prange = range
    def njit(*a, **k): return a[0] if a and callable(a[0]) else (lambda f: f)

# ---------- the second UV

def charts(P, limit=45.):
    """(chart of every triangle, number of charts). P: (triangles, 3, 3) metres. Triangles that share an edge go together while they face within `limit` degrees of the one the chart began with"""
    n = len(P); N, A = facing(P); span = max(float(np.ptp(P.reshape(-1, 3), 0).max()), 1e-9)
    corner = np.unique(np.round(P.reshape(-1, 3) / span * 2e5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3)
    beside = {}
    for t in range(n):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            e = (corner[t, a], corner[t, b]); beside.setdefault((min(e), max(e)), []).append(t)
    near = [[] for _ in range(n)]
    for ts in beside.values():
        for t in ts: near[t] += [o for o in ts if o != t]
    of = np.full(n, -1); k = 0; least = math.cos(math.radians(limit))
    for seed in np.argsort(-A, kind='stable'):
        if of[seed] >= 0: continue
        of[seed] = k; todo = [seed]
        while todo:
            for o in near[todo.pop()]:
                if of[o] < 0 and A[o] > 0 and N[o] @ N[seed] > least: of[o] = k; todo.append(o)
        k += 1
    return of, k

def facing(P):
    """(unit normal, area) of every triangle"""
    c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); l = np.linalg.norm(c, axis=1); return c / np.maximum(l, 1e-20)[:, None], l / 2

def flatten(P):
    """one chart laid flat: (triangles, 3, 2) metres from 0 up, its longest edge along x"""
    N, A = facing(P); n = (N * A[:, None]).sum(0); n = n / max(np.linalg.norm(n), 1e-20)
    if not n.any(): n = np.array([0., 1., 0.])
    E = (P[:, [1, 2, 0]] - P).reshape(-1, 3); E = E - (E @ n)[:, None] * n; x = E[np.argmax((E * E).sum(1))]; l = np.linalg.norm(x)
    x = x / l if l > 1e-12 else np.cross(n, [1., 0, 0] if abs(n[0]) < .9 else [0, 1., 0]); y = np.cross(n, x)
    F = np.stack([P @ x, P @ y], -1); F -= F.reshape(-1, 2).min(0); return F

def pack(sizes, width):
    """places for rectangles in a strip that wide, the tall ones first, each as low as it will go: (corner of each, height used). None if one is wider than the strip"""
    sizes = np.asarray(sizes, int).reshape(-1, 2); at = np.zeros_like(sizes); line = [(0, 0, width)]     # the skyline: x, height, length
    if len(sizes) and sizes[:, 0].max() > width: return None, None
    for i in np.lexsort((-sizes[:, 0], -sizes[:, 1])):
        w, h = sizes[i]; best = None
        for s in range(len(line)):
            x = line[s][0]
            if x + w > width: break
            y, e = 0, s
            while e < len(line) and line[e][0] < x + w: y = max(y, line[e][1]); e += 1
            if best is None or (y, x) < best: best = (y, x)
        y, x = best; at[i] = x, y; new = []
        for (a, b, l) in line:
            if a < x: new.append((a, b, min(l, x - a)))
            if a + l > x + w: new.append((max(a, x + w), b, a + l - max(a, x + w)))
        line = sorted(new + [(x, y + h, w)])
    return at, int((at[:, 1] + sizes[:, 1]).max()) if len(sizes) else 0

# ---------- rays

def tree(P, leaf=4):
    """a tree of boxes over the triangles: (boxes, links, order). links: (first child, 0) or (first triangle in order, how many)"""
    lo, hi = P.min(1), P.max(1); mid = (lo + hi) / 2; order = np.arange(len(P)); box, link = [None], [None]; todo = [(0, 0, len(P))]
    while todo:
        k, a, b = todo.pop(); t = order[a:b]; box[k] = np.concatenate([lo[t].min(0), hi[t].max(0)])
        if b - a <= leaf: link[k] = (a, b - a); continue
        c = mid[t]; ax = int(np.argmax(np.ptp(c, 0))); m = (b - a) // 2; order[a:b] = t[np.argsort(c[:, ax], kind='stable')]
        link[k] = (len(box), 0); box += [None, None]; link += [None, None]; todo += [(len(box) - 2, a, a + m), (len(box) - 1, a + m, b)]
    return np.array(box), np.array(link, np.int64), order

@njit(cache=True, fastmath=False)
def strike(box, link, V, E1, E2, ox, oy, oz, dx, dy, dz, far, any_):
    """(distance, triangle, u, v) of what a ray meets first (any_: of anything nearer than far); triangle -1 = nothing. V, E1, E2 in the order of the tree"""
    ix = 1 / dx if abs(dx) > 1e-12 else 1e12; iy = 1 / dy if abs(dy) > 1e-12 else 1e12; iz = 1 / dz if abs(dz) > 1e-12 else 1e12
    stack = np.empty(64, np.int64); stack[0] = 0; n = 1; hit = -1; hu = 0.; hv = 0.
    while n > 0:
        n -= 1; k = stack[n]
        a = (box[k, 0] - ox) * ix; b = (box[k, 3] - ox) * ix; t0 = min(a, b); t1 = max(a, b)
        a = (box[k, 1] - oy) * iy; b = (box[k, 4] - oy) * iy; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b))
        a = (box[k, 2] - oz) * iz; b = (box[k, 5] - oz) * iz; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b))
        if t1 < max(t0, 0.) - 1e-9 or t0 > far: continue
        first, count = link[k, 0], link[k, 1]
        if count == 0:
            stack[n] = first; stack[n + 1] = first + 1; n += 2; continue
        for t in range(first, first + count):
            e1x, e1y, e1z = E1[t, 0], E1[t, 1], E1[t, 2]; e2x, e2y, e2z = E2[t, 0], E2[t, 1], E2[t, 2]
            px = dy * e2z - dz * e2y; py = dz * e2x - dx * e2z; pz = dx * e2y - dy * e2x; det = e1x * px + e1y * py + e1z * pz
            if abs(det) < 1e-16: continue
            f = 1 / det; sx = ox - V[t, 0]; sy = oy - V[t, 1]; sz = oz - V[t, 2]; u = f * (sx * px + sy * py + sz * pz)
            if u < -1e-7 or u > 1 + 1e-7: continue
            qx = sy * e1z - sz * e1y; qy = sz * e1x - sx * e1z; qz = sx * e1y - sy * e1x; v = f * (dx * qx + dy * qy + dz * qz)
            if v < -1e-7 or u + v > 1 + 1e-7: continue
            d = f * (e2x * qx + e2y * qy + e2z * qz)
            if d > 0 and d < far:
                far = d; hit = t; hu = u; hv = v
                if any_: return far, hit, hu, hv
    return far, hit, hu, hv

@njit(cache=True)
def chance(i, k):
    """0..1, the same for the same texel and question on every machine"""
    h = (i * 374761393 + k * 668265263 + 1274126177) & 0xffffffff; h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff; h = ((h ^ (h >> 16)) * 69069) & 0xffffffff
    return ((h ^ (h >> 15)) & 0xffffff) / 16777216.

@njit(cache=True)
def around(nx, ny, nz):
    """two directions across a unit one"""
    s = 1. if nz >= 0 else -1.; a = -1 / (s + nz); b = nx * ny * a
    return 1 + s * nx * nx * a, s * b, -s * nx, b, s + ny * ny * a, -ny

@njit(cache=True)
def over(i, s, n, k, N, G):
    """the s-th of n directions over texel i, more of them straight up (cosine)"""
    a = (s + chance(i, k)) / n; b = (s * .6180339887498949 + chance(i, k + 1)) % 1.; r = math.sqrt(a); x = r * math.cos(2 * math.pi * b); y = r * math.sin(2 * math.pi * b); z = math.sqrt(max(0., 1 - a))
    nx, ny, nz = N[i, 0], N[i, 1], N[i, 2]; ax, ay, az, bx, by, bz = around(nx, ny, nz)
    dx = ax * x + bx * y + nx * z; dy = ay * x + by * y + ny * z; dz = az * x + bz * y + nz * z
    g = dx * G[i, 0] + dy * G[i, 1] + dz * G[i, 2]           # rounded off by its normal: what would go into the surface is turned back out
    if g < 0: dx -= 2 * g * G[i, 0]; dy -= 2 * g * G[i, 1]; dz -= 2 * g * G[i, 2]
    return dx, dy, dz

@njit(cache=True, parallel=True)
def gather(box, link, V, E1, E2, both, W, at, P, N, G, n, off):
    """what the n rays of every texel meet: the number of a texel, -1 the sky, -2 something without light, -3 the back of a wall. W: where the corners of each triangle lie in the picture, at: texel numbers by [row, column]"""
    out = np.empty((len(P), n), np.int32); H, L = at.shape
    for i in prange(len(P)):
        for s in range(n):
            dx, dy, dz = over(i, s, n, 1, N, G); d, t, u, v = strike(box, link, V, E1, E2, P[i, 0] + G[i, 0] * off, P[i, 1] + G[i, 1] * off, P[i, 2] + G[i, 2] * off, dx, dy, dz, 1e9, False)
            if t < 0: out[i, s] = -1; continue
            nx = E1[t, 1] * E2[t, 2] - E1[t, 2] * E2[t, 1]; ny = E1[t, 2] * E2[t, 0] - E1[t, 0] * E2[t, 2]; nz = E1[t, 0] * E2[t, 1] - E1[t, 1] * E2[t, 0]
            if nx * dx + ny * dy + nz * dz > 0 and not both[t]: out[i, s] = -3; continue
            x = W[t, 0, 0] * (1 - u - v) + W[t, 1, 0] * u + W[t, 2, 0] * v; y = W[t, 0, 1] * (1 - u - v) + W[t, 1, 1] * u + W[t, 2, 1] * v
            if x < 0: out[i, s] = -2; continue               # stops light and has no place in the picture
            cx = min(L - 1, int(x)); cy = min(H - 1, int(y)); best = -2; least = 1e9
            if at[cy, cx] >= 0: out[i, s] = at[cy, cx]; continue
            for yy in range(max(0, cy - 1), min(H, cy + 2)):
                for xx in range(max(0, cx - 1), min(L, cx + 2)):
                    q = (xx + .5 - x) ** 2 + (yy + .5 - y) ** 2
                    if at[yy, xx] >= 0 and q < least: least = q; best = at[yy, xx]
            out[i, s] = best
    return out

@njit(cache=True, parallel=True)
def skylight(box, link, V, E1, E2, P, N, G, n, off, sky):
    """light straight from the sky. sky: (sets, 9): overhead, at the horizon, from below; each as strong as a floor would get under a sky all of it"""
    out = np.zeros((len(sky), len(P), 3))
    for i in prange(len(P)):
        for s in range(n):
            dx, dy, dz = over(i, s, n, 5, N, G)
            if strike(box, link, V, E1, E2, P[i, 0] + G[i, 0] * off, P[i, 1] + G[i, 1] * off, P[i, 2] + G[i, 2] * off, dx, dy, dz, 1e9, True)[1] >= 0: continue
            k = math.sqrt(dy) if dy > 0 else 0.
            for q in range(len(sky)):
                for c in range(3): out[q, i, c] += (sky[q, 3 + c] * (1 - k) + sky[q, c] * k if dy > 0 else sky[q, 6 + c]) / n
    return out

SUN, POINT, SPOT, PANEL = 0, 1, 2, 3
@njit(cache=True, parallel=True)
def lamps(box, link, V, E1, E2, P, N, G, n, off, L):
    """light straight from suns and lamps, with soft edges. A row of L: kind, place 3, direction 3 (to the sun; the way a spot or panel shines), half width 3, half height 3, colour 3, radius (the sun: of its disc, radians),
    cosines of a spot's edge and of where it is full"""
    out = np.zeros((len(P), 3))
    for i in prange(len(P)):
        ox = P[i, 0] + G[i, 0] * off; oy = P[i, 1] + G[i, 1] * off; oz = P[i, 2] + G[i, 2] * off
        for l in range(len(L)):
            kind = int(L[l, 0]); got = 0.; m = 1 if kind != PANEL and L[l, 16] <= 0 else n
            for s in range(m):
                a = (s + chance(i, 20 + 2 * l)) / m; b = (s * .6180339887498949 + chance(i, 21 + 2 * l)) % 1.; r = math.sqrt(a) * L[l, 16]; x = r * math.cos(2 * math.pi * b); y = r * math.sin(2 * math.pi * b)
                if kind == SUN:
                    nx, ny, nz = L[l, 4], L[l, 5], L[l, 6]; ax, ay, az, bx, by, bz = around(nx, ny, nz); dx = nx + ax * x + bx * y; dy = ny + ay * x + by * y; dz = nz + az * x + bz * y; d = math.sqrt(dx * dx + dy * dy + dz * dz); far = 1e9; k = 1.
                elif kind == PANEL:
                    x = 2 * a - 1; y = 2 * b - 1; dx = L[l, 1] + L[l, 7] * x + L[l, 10] * y - ox; dy = L[l, 2] + L[l, 8] * x + L[l, 11] * y - oy; dz = L[l, 3] + L[l, 9] * x + L[l, 12] * y - oz; d = math.sqrt(dx * dx + dy * dy + dz * dz); far = d - 2 * off
                    wide = 4 * math.sqrt(L[l, 7] ** 2 + L[l, 8] ** 2 + L[l, 9] ** 2) * math.sqrt(L[l, 10] ** 2 + L[l, 11] ** 2 + L[l, 12] ** 2)
                    k = wide * max(0., -(dx * L[l, 4] + dy * L[l, 5] + dz * L[l, 6]) / d) / (d * d)
                else:
                    cx = L[l, 1] - ox; cy = L[l, 2] - oy; cz = L[l, 3] - oz; d = math.sqrt(cx * cx + cy * cy + cz * cz)
                    ax, ay, az, bx, by, bz = around(cx / d, cy / d, cz / d); dx = cx + ax * x + bx * y; dy = cy + ay * x + by * y; dz = cz + az * x + bz * y; d = math.sqrt(dx * dx + dy * dy + dz * dz); far = d - 2 * off; k = 1 / (d * d)
                    if kind == SPOT:
                        c = -(dx * L[l, 4] + dy * L[l, 5] + dz * L[l, 6]) / d; e = min(1., max(0., (c - L[l, 17]) / max(1e-6, L[l, 18] - L[l, 17]))); k *= e * e * (3 - 2 * e)
                dx /= d; dy /= d; dz /= d; c = dx * N[i, 0] + dy * N[i, 1] + dz * N[i, 2]
                if c <= 0 or k <= 0 or dx * G[i, 0] + dy * G[i, 1] + dz * G[i, 2] <= 0: continue
                if strike(box, link, V, E1, E2, ox, oy, oz, dx, dy, dz, far, True)[1] < 0: got += c * k / m
            for c_ in range(3): out[i, c_] += got * L[l, 13 + c_]
    return out

@njit(cache=True, parallel=True)
def passed_on(hits, sent):
    """light by way of other surfaces. sent: (texels, 3), what each gives away"""
    out = np.zeros((len(hits), 3)); n = hits.shape[1]
    for i in prange(len(hits)):
        for s in range(n):
            h = hits[i, s]
            if h >= 0:
                for c in range(3): out[i, c] += sent[h, c] / n
    return out

# ---------- texels

@njit(cache=True)
def texels(W, H, L):
    """which triangle each texel shows and where on it: (triangle or -1, u, v), [row, column]. A texel just outside an edge takes the nearest point on it, so that the edge can be read smoothly"""
    at = np.full((H, L), -1, np.int64); U = np.zeros((H, L, 2)); near = np.full((H, L), 1e9); twice = 0
    for t in range(len(W)):
        ax, ay = W[t, 0]; bx, by = W[t, 1]; cx, cy = W[t, 2]
        if ax < 0: continue
        det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        for y in range(max(0, int(min(ay, by, cy) - 1.5)), min(H, int(max(ay, by, cy) + 2.5))):
            for x in range(max(0, int(min(ax, bx, cx) - 1.5)), min(L, int(max(ax, bx, cx) + 2.5))):
                px = x + .5; py = y + .5; u = v = -1.
                if abs(det) > 1e-12: u = ((px - ax) * (cy - ay) - (cx - ax) * (py - ay)) / det; v = ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / det
                if u >= 0 and v >= 0 and u + v <= 1:
                    if near[y, x] == 0 and min(u, v, 1 - u - v) > 1e-3 and min(U[y, x, 0], U[y, x, 1], 1 - U[y, x, 0] - U[y, x, 1]) > 1e-3: twice += 1
                    d = 0.
                else:
                    d = 1e9
                    for e in range(3):
                        x0, y0 = W[t, e]; x1, y1 = W[t, (e + 1) % 3]; l = (x1 - x0) ** 2 + (y1 - y0) ** 2; k = min(1., max(0., ((px - x0) * (x1 - x0) + (py - y0) * (y1 - y0)) / l)) if l > 0 else 0.
                        q = (x0 + (x1 - x0) * k - px) ** 2 + (y0 + (y1 - y0) * k - py) ** 2
                        if q < d:
                            d = q
                            if e == 0: u = k; v = 0.
                            elif e == 1: u = 1 - k; v = k
                            else: u = 0.; v = 1 - k
                if d < near[y, x] and d <= 2.: near[y, x] = d; at[y, x] = t; U[y, x, 0] = u; U[y, x, 1] = v
    return at, U, twice

@njit(cache=True, parallel=True)
def smooth(E, at, rows, P, N, wide, reach, much):
    """evens out the grain of too few rays: a texel and those around it, as far as they lie on the same flat piece. much: texels, how far it reaches by half"""
    H, L = at.shape; out = np.empty_like(E)
    for i in prange(len(E)):
        y, x = rows[i]; sum_ = 0.; a = b = c = 0.
        for yy in range(max(0, y - reach), min(H, y + reach + 1)):
            for xx in range(max(0, x - reach), min(L, x + reach + 1)):
                j = at[yy, xx]
                if j < 0: continue
                n = N[i, 0] * N[j, 0] + N[i, 1] * N[j, 1] + N[i, 2] * N[j, 2]
                if n < .9: continue
                dx = P[j, 0] - P[i, 0]; dy = P[j, 1] - P[i, 1]; dz = P[j, 2] - P[i, 2]; out_ = dx * N[i, 0] + dy * N[i, 1] + dz * N[i, 2]; d = dx * dx + dy * dy + dz * dz
                if d > (3 * wide[i] * reach) ** 2: continue        # beside it in the picture, elsewhere in the scene
                w = math.exp(-d / (2 * (wide[i] * much) ** 2) - (out_ / (wide[i] * .5)) ** 2); sum_ += w; a += w * E[j, 0]; b += w * E[j, 1]; c += w * E[j, 2]
        out[i, 0] = a / sum_; out[i, 1] = b / sum_; out[i, 2] = c / sum_
    return out

def spread(A, known):
    """empty texels take the mean of their neighbours, outwards, until none is left that has one. A: (rows, columns, n)"""
    A = A.copy(); known = known.copy()
    while known.any() and not known.all():
        s = np.zeros_like(A); n = np.zeros(known.shape)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if not (dx or dy): continue
                k = np.zeros_like(known); v = np.zeros_like(A); to = (slice(max(0, dy), A.shape[0] + min(0, dy)), slice(max(0, dx), A.shape[1] + min(0, dx))); fr = (slice(max(0, -dy), A.shape[0] + min(0, -dy)), slice(max(0, -dx), A.shape[1] + min(0, -dx)))
                k[to] = known[fr]; v[to] = A[fr]; s += v * k[..., None]; n += k
        new = ~known & (n > 0); A[new] = s[new] / n[new][:, None]; known |= new
    return A

def light(P, corner_normals, W, size, albedo, emits, both, clear, sets, samples=256, sky_samples=1024, soft=32, bounces=6, off=1e-3, buried=.5, even=2, edge=.8, say=lambda *a: None):
    """The light on every texel: ({name: (rows, columns, 3)}, report).
      P, corner_normals   (triangles, 3, 3), metres, in the world
      W                   (triangles, 3, 2) where their corners lie in the picture, in texels; below 0 = stops light but has no place there
      albedo, emits       (triangles, 3) colour it throws back; {set: (triangles, 3)} brightness of its own
      both, clear         (triangles,) seen from both sides; lets light through
      even, edge          texels: how far skylight and thrown light are evened out; how far the edge of a shadow is, so that it shows no steps
      sets                {name: (sky (9,), lamps (n, 19))}, see skylight() and lamps()"""
    H, L = size; names = list(sets); N, _ = facing(P); solid = np.flatnonzero(~clear)
    if not len(solid): raise ValueError('nothing in the scene stops light')
    box, link, order = tree(P[solid]); order = solid[order]
    V, E1, E2 = P[order, 0].copy(), P[order, 1] - P[order, 0], P[order, 2] - P[order, 0]; T = (box, link, V, E1, E2)
    tri, U, twice = texels(np.ascontiguousarray(W, float), H, L); rows = np.argwhere(tri >= 0); t = tri[tri >= 0]; u = U[tri >= 0]; at = np.full((H, L), -1, np.int64); at[tri >= 0] = np.arange(len(t))
    w = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); X = np.einsum('ij,ijk->ik', w, P[t]); G = N[t].copy(); S = np.einsum('ij,ijk->ik', w, corner_normals[t]); l = np.linalg.norm(S, axis=1); S = np.where((l > 1e-6)[:, None], S / np.maximum(l, 1e-9)[:, None], G)
    S = np.where((np.einsum('ij,ij->i', S, G) > .2)[:, None], S, G)
    mid = P[t].mean(1) - X; l = np.linalg.norm(mid, axis=1); X = X + mid * (np.minimum(2 * off, l / 2) / np.maximum(l, 1e-12))[:, None]       # off the very edge, or half the rays would start inside the next wall
    a, b = W[t, 1] - W[t, 0], W[t, 2] - W[t, 0]; flat = abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])      # how many metres a texel is wide there
    wide = np.sqrt(2 * facing(P[t])[1] / np.maximum(flat, 1e-9)); wide = np.clip(wide, 1e-6, np.median(wide) * 8)
    say(f'{len(t)} texels, {len(P)} triangles; rays'); A = (*T, both[order], W[order].astype(float).copy(), at, X, S, G)
    hits = gather(*A, samples, off); inside = (hits == -3).mean(1) > buried; fill = lambda e: (lambda g: g[at >= 0])(spread(_grid(e, at), (at >= 0) & ~_grid(inside[:, None], at)[..., 0].astype(bool))) if inside.any() and not inside.all() else e
    say('sky'); sky = np.array([sets[n][0] for n in names], float).reshape(len(names), 9); straight = skylight(*T, X, S, G, sky_samples, off, sky) if sky.any() else np.zeros((len(names), len(t), 3))
    out, tell = {}, {'texels': len(t), 'buried': int(inside.sum()), 'twice': int(twice)}
    for q, name in enumerate(names):
        say(name); D = np.asarray(sets[name][1], float).reshape(-1, 19); sharp = lamps(*T, X, S, G, soft, off, D) if len(D) else np.zeros((len(t), 3)); first = sharp + straight[q]; gives = albedo[t]; own = math.pi * emits[name][t] if name in emits else np.zeros((len(t), 3))
        first[inside] = 0; back = np.zeros_like(first)
        for _ in range(bounces): back = passed_on(hits, gives * fill(first + back) + own); back[inside] = 0
        calm = fill(straight[q] + back)
        if even: calm = smooth(calm, at, rows, X, S, wide, even, even * .5)
        out[name] = spread(_grid((smooth(fill(sharp), at, rows, X, S, wide, 1, edge) if edge else fill(sharp)) + calm, at), at >= 0)
    return out, tell

def _grid(e, at):
    g = np.zeros((*at.shape, e.shape[1])); g[at >= 0] = e; return g
