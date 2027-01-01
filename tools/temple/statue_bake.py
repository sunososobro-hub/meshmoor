"""From a carved statue (dense meshes, one per garment) to a glb: few triangles, one atlas with base colour, normal and ORM (#440).
Every texel is traced to the dense mesh of its own part, and painted there by the statue's own paint(part, points, normals, shade, edge)."""
import io, os, sys, numpy as np, trimesh
from sdf import length
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from base import glb
from base.paint import to_srgb

def weights(tri, p):
    w = trimesh.triangles.points_to_barycentric(tri, p); return np.where(np.isfinite(w).all(1)[:, None], w, 1 / 3)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def normals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); out = np.zeros_like(v, dtype=np.float64)
    for k in range(3):
        a, b = unit(v[f[:, (k + 1) % 3]] - v[f[:, k]]), unit(v[f[:, (k + 2) % 3]] - v[f[:, k]]); w = np.arccos(np.clip((a * b).sum(1), -1, 1)); u = unit(n) * w[:, None]
        for c in range(3): out[:, c] += np.bincount(f[:, k], u[:, c], len(v))
    return unit(out)
def convex(v, f, n, times=8):
    """how far a point stands out of its surroundings, in millimetres; negative in a valley"""
    from scipy.sparse import coo_matrix
    i = np.r_[f[:, 0], f[:, 1], f[:, 2], f[:, 1], f[:, 2], f[:, 0]]; j = np.r_[f[:, 1], f[:, 2], f[:, 0], f[:, 0], f[:, 1], f[:, 2]]; A = coo_matrix((np.ones(len(i)), (i, j)), (len(v),) * 2).tocsr(); A.data[:] = 1; d = np.maximum(np.asarray(A.sum(1)).ravel(), 1); q = v.copy()
    for _ in range(times): q = (A @ q) / d[:, None]
    return ((v - q) * n).sum(1) * 1000

def clean(v, f, near):
    """points closer than near become one; slivers without area go"""
    _, i, k = np.unique(np.round(v / near).astype(int), axis=0, return_index=True, return_inverse=True); f = k.reshape(-1)[f]; v = v[i]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]; _, j = np.unique(np.sort(f, 1), axis=0, return_index=True); return tidy(v, f[np.sort(j)])
def collapse(v, f, n):
    import bpy
    me = bpy.data.meshes.new('m'); me.from_pydata(v.tolist(), [], f.tolist()); o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = n / len(f); m.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); V = np.empty(len(e.vertices) * 3); e.vertices.foreach_get('co', V); F = np.empty(len(e.loop_triangles) * 3, int); e.loop_triangles.foreach_get('vertices', F); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return V.reshape(-1, 3), F.reshape(-1, 3)
def simplify(v, f, n):
    """Blender's edge collapse down to n triangles; flat cuts leave clots of empty triangles, so weld and go again"""
    import fast_simplification
    if len(f) > n * 8: v, f = fast_simplification.simplify(v, f, target_count=n * 8, agg=3); v, f = np.asarray(v, float), np.asarray(f, int)
    while len(f) > n:
        m = len(f); v, f = clean(*collapse(v, f, max(n, min(m - 1, n + (m - n) // 2))), .0008)
        if len(f) >= m: break
    return v, f
def tidy(v, f):
    u, k = np.unique(f, return_inverse=True); return v[u], k.reshape(-1, 3)
def sphere(n):
    i = np.arange(n) + .5; z = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), z, r * np.sin(a)], -1)
class Scene:
    def __init__(s, v, f): s.m = trimesh.Trimesh(v, f, process=False); s.v, s.f = v, f
    def first(s, o, d):
        """index of the first triangle hit or -1, distance, barycentrics"""
        i = s.m.ray.intersects_first(o, d); ok = i >= 0; t = np.full(len(o), np.inf); w = np.zeros((len(o), 3)); a, b, c = [s.v[s.f[i[ok], k]] for k in range(3)]; n = np.cross(b - a, c - a); den = (n * d[ok]).sum(1); den[np.abs(den) < 1e-12] = 1e-12; t[ok] = ((a - o[ok]) * n).sum(1) / den; w[ok] = weights(np.stack([a, b, c], 1), o[ok] + d[ok] * t[ok, None]); return i, t, w
    def shade(s, p, n, rays=96, far=.45):
        """0..1 open sky over each point, the seat below counts as a wall"""
        D = sphere(rays * 2); out = np.zeros(len(p)); tot = np.zeros(len(p))
        for d in D:
            w = n @ d; k = w > .03; o = p[k] + n[k] * .0015; dd = np.broadcast_to(d, o.shape); i, t, _ = s.first(o, dd); free = np.where(i < 0, 1., np.clip(t / far, 0, 1) ** 1.5)
            if d[1] < 0: free = np.minimum(free, np.clip(-o[:, 1] / d[1] / far, 0, 1) ** .5)
            out[k] += w[k] * free; tot[k] += w[k]
        return out / np.maximum(tot, 1e-6)
    def seen(s, p, n, rays=80):
        out = np.zeros(len(p), bool)
        for d in sphere(rays):
            if d[1] < -.25: continue
            k = np.flatnonzero(~out & (n @ d > 0)); out[k] = s.m.ray.intersects_first(p[k] + n[k] * .002, np.broadcast_to(d, (len(k), 3))) < 0
        return out

def lower(parts, budget, ready, scene):
    """{name: (v, f)}; ready: parts that are already low"""
    out = {}
    for k, (v, f) in parts.items():
        if k in ready: out[k] = ready[k]; continue
        n = budget[k]; v, f = simplify(v, f, max(n * 5, 1500)); vis = scene.seen(v.copy(), normals(v, f)); keep = vis[f].any(1); near = np.zeros(len(v), bool); near[f[keep]] = True; f = f[near[f].any(1)]; v, f = tidy(v, f)
        # islands of a few triangles that only peep through somewhere are not worth keeping
        g = trimesh.graph.connected_component_labels(trimesh.Trimesh(v, f, process=False).edges_unique, len(v)); big = np.bincount(g[f[:, 0]], minlength=g.max() + 1); f = f[big[g[f[:, 0]]] > max(12, .006 * len(f))]; v, f = tidy(v, f); out[k] = simplify(v, f, n)
    return out

def charts(v, f, least=.30):
    """cut a folded surface into as few flat pieces as possible: neighbours merge, best first, while every face still looks the same way and nothing overlaps
    -> piece of each face, its flat axis"""
    import heapq
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); u = unit(n); m = len(f); par = np.arange(m); mem = {i: [i] for i in range(m)}; total = {i: n[i] + u[i] * 1e-7 for i in range(m)}; E = {}
    for i, t in enumerate(f):
        for k in range(3): E.setdefault(tuple(sorted((t[k], t[(k + 1) % 3]))), []).append(i)
    near = {i: set() for i in range(m)}
    for a in E.values():
        for i in a:
            for j in a:
                if i != j: near[i].add(j)
    def score(a, b):
        ax = unit(total[a] + total[b]); return min((u[mem[a]] @ ax).min(), (u[mem[b]] @ ax).min())
    def clash(a, b):
        q = mem[a] + mem[b]; ax = unit(total[a] + total[b]); x = unit(np.cross(ax, [0, 1, .01] if abs(ax[1]) < .9 else [1, 0, 0])); y = np.cross(ax, x); P = np.stack([v[f[q]] @ x, v[f[q]] @ y], -1); lo = P.min((0, 1)); R = 160; P = (P - lo) / (np.ptp(P.reshape(-1, 2), 0).max() + 1e-9) * (R - 2); count = np.zeros((R, R), np.int16)
        for t in P:
            i0 = np.floor(t.min(0)).astype(int); i1 = np.ceil(t.max(0)).astype(int) + 1; Y, X = np.mgrid[i0[1]:i1[1], i0[0]:i1[0]]; d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[1, 1] - t[0, 1]) * (t[2, 0] - t[0, 0])
            if abs(d) < 1e-9: continue
            w1 = ((X - t[0, 0]) * (t[2, 1] - t[0, 1]) - (Y - t[0, 1]) * (t[2, 0] - t[0, 0])) / d; w2 = ((t[1, 0] - t[0, 0]) * (Y - t[0, 1]) - (t[1, 1] - t[0, 1]) * (X - t[0, 0])) / d; count[i0[1]:i1[1], i0[0]:i1[0]] += (w1 > 1e-3) & (w2 > 1e-3) & (w1 + w2 < 1 - 1e-3)
        return (count > 1).sum() > 2
    live = set(range(m)); H = [(-score(a, b), a, b, 1, 1) for a in near for b in near[a] if a < b]; heapq.heapify(H)
    while H:
        s, a, b, na, nb = heapq.heappop(H)
        if a not in live or b not in live or len(mem[a]) != na or len(mem[b]) != nb or -s < least: continue
        if na + nb > 8 and clash(a, b): continue
        mem[a] = mem[a] + mem.pop(b); total[a] = total[a] + total.pop(b); live.discard(b); near[a] = (near[a] | near.pop(b)) - {a, b}
        for c in near[a]: near[c].discard(b); near[c].add(a); H_ = score(a, c); heapq.heappush(H, (-H_, *((a, c, len(mem[a]), len(mem[c])) if a < c else (c, a, len(mem[c]), len(mem[a])))))
    who = np.zeros(m, int)
    for i, (a, q) in enumerate(mem.items()): who[q] = i
    return who, [unit(total[a]) for a in mem]
def cover(P, w, h):
    """cells of a grid that the triangles P (n,3,2; in cells) touch"""
    M = np.zeros((h, w), bool)
    for t in P:
        lo = np.maximum(np.floor(t.min(0) - .5).astype(int), 0); hi = np.minimum(np.ceil(t.max(0) + .5).astype(int), (w, h)); y, x = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]]; c = np.stack([x + .5, y + .5], -1); ok = np.ones(x.shape, bool); d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[1, 1] - t[0, 1]) * (t[2, 0] - t[0, 0]); s = 1 if d >= 0 else -1
        for i in range(3): e = t[(i + 1) % 3] - t[i]; ok &= s * (e[0] * (c[..., 1] - t[i, 1]) - e[1] * (c[..., 0] - t[i, 0])) >= -.75 * (abs(e[0]) + abs(e[1]))
        M[lo[1]:hi[1], lo[0]:hi[0]] |= ok
    return M
def pack(shapes, size, cell=2):
    """shapes: flat pieces, [(uv, faces)] in texels at scale 1 -> scale, placed uv; biggest first, lowest free spot, quarter turns allowed"""
    from scipy.fft import rfft2, irfft2, next_fast_len
    G = size // cell; L = next_fast_len(2 * G); area = sum(np.abs((u[f[:, 1], 0] - u[f[:, 0], 0]) * (u[f[:, 2], 1] - u[f[:, 0], 1]) - (u[f[:, 1], 1] - u[f[:, 0], 1]) * (u[f[:, 2], 0] - u[f[:, 0], 0])).sum() / 2 for u, f in shapes); order = np.argsort([-np.ptp(u, 0).max() for u, _ in shapes]); k = (size * size * .80 / area) ** .5
    while True:
        O = np.zeros((G, G)); out = [None] * len(shapes)
        for i in order:
            u, f = shapes[i]; FO = rfft2(O, (L, L)); best = None
            for r in range(4):
                c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[r]; q = np.stack([c * u[:, 0] - s * u[:, 1], s * u[:, 0] + c * u[:, 1]], -1) * k / cell; q = q - q.min(0) + .5; w, h = np.ceil(q.max(0) + .5).astype(int)
                if w > G or h > G: continue
                M = cover(q[f], w, h); C = irfft2(FO * np.conj(rfft2(M, (L, L))), (L, L))[:G - h + 1, :G - w + 1]; y, x = np.nonzero(C < .5)
                if not len(y): continue
                j = np.argmin((y + h) * 1000 + x); v = (y[j] + h) * 1000 + x[j]
                if best is None or v < best[0]: best = (v, y[j], x[j], M, q)
            if best is None: break
            _, y, x, M, q = best; O[y:y + M.shape[0], x:x + M.shape[1]] += M; out[i] = (q + [x, y]) * cell
        else: return k, out
        k *= .975
def unwrap(low, weight, size):
    """one atlas; weight(part, face centres, face normals) -> texel density"""
    S = []
    for k, (v, f) in low.items():
        n = normals(v, f); c = v[f].mean(1); fn = unit(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])); w = weight(k, c, fn); who, axes = charts(v, f)
        for i, ax in enumerate(axes):
            g = f[who == i]; u, ff = np.unique(g, return_inverse=True); x = unit(np.cross([0, 1, .01] if abs(ax[1]) < .9 else [1, 0, 0], ax)); uv = np.stack([v[u] @ x, -(v[u] @ np.cross(ax, x))], -1)
            cr = np.cross(v[g[:, 1]] - v[g[:, 0]], v[g[:, 2]] - v[g[:, 0]]); area = np.linalg.norm(cr, axis=1) + 1e-12; S.append((k, v[u], n[u], ff.reshape(-1, 3), uv * np.average(w[who == i], weights=area) * (area.sum() / np.maximum(np.abs(cr @ ax).sum(), 1e-12)) ** .5))        # slopes get back the texels the projection took
    m, P = pack([(s[4], s[3]) for s in S], size); V, N, U, F, K, o = [], [], [], [], [], 0
    for (k, v, n, f, _), uv in zip(S, P): V.append(v); N.append(n); U.append(uv / size); F.append(f + o); K += [k] * len(f); o += len(v)
    return np.concatenate(V), np.concatenate(N), np.concatenate(U), np.concatenate(F), np.array(K), m

def raster(U, F, size):
    """texel -> triangle, barycentrics"""
    T = np.full((size, size), -1, int); W = np.zeros((size, size, 3)); P = U * size - .5
    for i, f in enumerate(F):
        a, b, c = P[f]; lo = np.maximum(np.floor(np.min([a, b, c], 0)).astype(int), 0); hi = np.minimum(np.ceil(np.max([a, b, c], 0)).astype(int) + 1, size); den = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(den) < 1e-12 or (hi <= lo).any(): continue
        y, x = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]]; w1 = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / den; w2 = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / den; w = np.stack([1 - w1 - w2, w1, w2], -1); ok = (w > -.02).all(-1) & ((T[y, x] < 0) | (w > 0).all(-1)); T[y[ok], x[ok]] = i; W[y[ok], x[ok]] = w[ok]
    return T, np.clip(W, 0, 1) / np.maximum(np.clip(W, 0, 1).sum(-1, keepdims=True), 1e-9)

def tangents(V, N, U, F):
    """mikktspace, as every glTF viewer makes it"""
    import bpy
    me = bpy.data.meshes.new('t'); me.from_pydata(V.tolist(), [], F.tolist()); uv = me.uv_layers.new(); uv.data.foreach_set('uv', np.stack([U[:, 0], 1 - U[:, 1]], -1)[F].astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.normals_split_custom_set_from_vertices(N.tolist()); me.calc_tangents(); T = np.empty(len(F) * 9, np.float32); me.loops.foreach_get('tangent', T); s = np.empty(len(F) * 3, np.float32); me.loops.foreach_get('bitangent_sign', s); bpy.data.meshes.remove(me); return T.reshape(-1, 3, 3), s.reshape(-1, 3)

def bake(parts, low, paint, weight, sizes, scene, over=2, log=print):
    """-> vertex arrays and three pictures (colour, normal, ORM) as uint8"""
    size = sizes[0] * over; V, N, U, F, K, dens = unwrap(low, weight, sizes[0]); log(f'{len(F)} triangles, {len(V)} vertices, {dens:.0f} texels per metre, atlas {np.ptp(U, 0).round(2)}'); T, W = raster(U, F, size); ok = T >= 0; t = T[ok]; w = W[ok][:, :, None]; P = (V[F[t]] * w).sum(1); n = unit((N[F[t]] * w).sum(1)); tan, sg = tangents(V, N, U, F); tx = unit((tan[t] * w).sum(1)); tx = unit(tx - n * (tx * n).sum(1)[:, None]); ty = np.cross(n, tx) * sg[t, :1]
    C = np.zeros((len(P), 3)); M = np.zeros((len(P), 2)); H = np.zeros((len(P), 3)); O = np.zeros(len(P))
    for k in low:
        sel = np.flatnonzero(K[t] == k); v, f = parts[k]
        if not len(sel): continue
        vn = normals(v, f); cv = convex(v, f, vn); s = Scene(v, f); p, d = P[sel], n[sel]; a = s.first(p + d * .03, -d); far = a[1] - .03; b = s.first(p - d * .0005, d); use_b = np.abs(b[1]) < np.abs(far); i = np.where(use_b, b[0], a[0]); dist = np.where(use_b, b[1], far); bw = np.where(use_b[:, None], b[2], a[2]); bad = (i < 0) | (np.abs(dist) > .028)
        facing = np.where(i >= 0, (unit(np.cross(v[f[i, 1]] - v[f[i, 0]], v[f[i, 2]] - v[f[i, 0]])) * d).sum(1), 0); bad |= facing < -.2
        if bad.any(): q, _, i2 = trimesh.proximity.closest_point(s.m, p[bad]); i[bad] = i2; bw[bad] = weights(v[f[i2]], q)
        bw = np.clip(bw, 0, 1)[:, :, None]; bw = bw / bw.sum(1, keepdims=True); q = (v[f[i]] * bw).sum(1); h = unit((vn[f[i]] * bw).sum(1)); e = (cv[f[i]] * bw[:, :, 0]).sum(1); ao = scene.shade(q, h); O[sel] = ao; H[sel] = h; C[sel], M[sel, 0], M[sel, 1] = paint(k, q.astype(np.float32), h.astype(np.float32), ao, e); log(f'  {k}: {len(sel)} texels, {bad.mean():.1%} by nearest point')
    nt = np.stack([(H * tx).sum(1), (H * ty).sum(1), np.maximum((H * n).sum(1), .05)], -1); nt = unit(nt)
    def sheet(a):
        from scipy.ndimage import distance_transform_edt
        A = np.zeros((size, size, a.shape[1])); A[ok] = a; i = distance_transform_edt(~ok, return_distances=False, return_indices=True); return A[i[0], i[1]]
    def small(A, s):
        k = size // s
        if size % s == 0: return A.reshape(s, k, s, k, -1).mean((1, 3))
        from scipy.ndimage import zoom, uniform_filter
        return zoom(uniform_filter(A, (size / s, size / s, 1), mode='nearest'), (s / size, s / size, 1), order=1, grid_mode=True, mode='nearest')
    col = to_srgb(small(sheet(C), sizes[0])); nm = unit(small(sheet(nt), sizes[1])) * .5 + .5; orm = small(sheet(np.c_[.25 + .75 * O, M[:, 0], M[:, 1]]), sizes[2]); u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); return (V, N, U, F), (u8(col), u8(nm), u8(orm))

def write(path, name, geo, pics, quality, extras):
    from PIL import Image
    V, N, U, F = geo; out, views, blob = [], [], b''
    def put(b, target=None):
        nonlocal blob
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(b), **({'target': target} if target else {})}); blob = glb.pad(blob + b); return len(views) - 1
    V = V.astype('<f4'); acc = [{'bufferView': put(V.tobytes(), 34962), 'componentType': 5126, 'count': len(V), 'type': 'VEC3', 'min': V.min(0).tolist(), 'max': V.max(0).tolist()}, {'bufferView': put(N.astype('<f4').tobytes(), 34962), 'componentType': 5126, 'count': len(V), 'type': 'VEC3'}, {'bufferView': put(np.clip(U, 0, 1).astype('<f4').tobytes(), 34962), 'componentType': 5126, 'count': len(V), 'type': 'VEC2'}, {'bufferView': put(F.astype('<u2').tobytes(), 34963), 'componentType': 5123, 'count': F.size, 'type': 'SCALAR'}]
    images = []
    for a, r, q in zip(pics, 'cnr', quality): b = io.BytesIO(); Image.fromarray(a).save(b, 'JPEG', quality=q, subsampling=2 if r == 'c' else 0, optimize=True); images.append({'name': f'{name}_{r}', 'mimeType': 'image/jpeg', 'bufferView': put(b.getvalue())})
    mat = {'name': 'painted_gilt_wood', 'extras': extras, 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 2}}, 'normalTexture': {'index': 1}, 'occlusionTexture': {'index': 2, 'strength': .6}}
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/temple'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}], 'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3, 'material': 0}]}], 'materials': [mat], 'textures': [{'source': i, 'sampler': 0} for i in range(3)], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}], 'images': images, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}; glb.save(path, j, blob)
