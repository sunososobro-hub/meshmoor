"""Build styles/taiwan/realistic/animals/stray_dog{,_mid,_far}.glb and tex/stray_dog.jpg with Blender (as a Python module).
  pip install bpy scikit-image scipy pillow numpy
  python3 tools/animals/stray_dog.py [out folder]
Body: a field (dog_shape.py) -> quads by QuadriFlow on a copy where head, eyes and paws are blown up, so they get the small quads -> put back on the field.
Colour: the four-view drawing stray_dog_ref.jpg projected from the left, front and back, plus drawn fur, eyes and shade. The left half is unwrapped, the right half shares it.
The seed is fixed. Run tools/bake.py on the results."""
import collections, json, os, struct, sys
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dog_shape as D

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '../../styles/taiwan/realistic/animals')
HALF_QUADS, MID_TRIS, FAR_TRIS, TEX, SS = (1710, 1805), 3000, 800, 1024, 2
FRONT_CX, BACK_CX = 144., 859.               # middle of the dog in the front and back drawings
# blown up before quads are laid: centre, how much, radius
ZOOM = [((300, 275, 0), 1., 60)] + [z for s in (1, -1) for z in (((322, 258, 28 * s), .9, 15), ((410, 600, 41 * s), 1.3, 26), ((685, 600, 51.5 * s), 1.3, 26))] + [((624, 270, 0), 1.3, 18)]


def zoom(p):
    for c, a, R in ZOOM: d = p - c; p = c + d * (1 + a * np.exp(-(np.linalg.norm(d, axis=1) / R) ** 2))[:, None]
    return p


def unzoom(p):
    for c, a, R in ZOOM[::-1]:
        d = p - c; t = np.linalg.norm(d, axis=1); lo, hi = np.zeros_like(t), t.copy()
        for _ in range(40): m = (lo + hi) / 2; g = m * (1 + a * np.exp(-(m / R) ** 2)) > t; hi = np.where(g, m, hi); lo = np.where(g, lo, m)
        p = c + d * (lo / np.maximum(t, 1e-9))[:, None]
    return p


def new_object(V, F):
    bpy.ops.object.select_all(action='DESELECT'); me = bpy.data.meshes.new('m'); me.from_pydata(np.asarray(V).tolist(), [], [list(map(int, f)) for f in F]); o = bpy.data.objects.new('m', me)
    bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); return o


def relax(V, E, field, n=6):
    """even out the quads without leaving the surface; points on the middle line stay there"""
    e = np.array(list(E)); mid = np.abs(V[:, 2]) < .35; w = np.ones(len(e)); w[mid[e[:, 0]] ^ mid[e[:, 1]]] = 1
    for _ in range(n):
        a, k = np.zeros_like(V), np.zeros(len(V))
        for i, j in ((0, 1), (1, 0)): on = ~mid[e[:, i]] | mid[e[:, j]]; np.add.at(a, e[on, i], V[e[on, j]]); np.add.at(k, e[on, i], 1)
        d = a / np.maximum(k, 1)[:, None] - V; g = field.normal(V); d -= g * (d * g).sum(1)[:, None]; V = V + d * .5; V[mid, 2] = 0; V = field.snap(V, 4)
    return V


def body(field):
    """left half of the body: vertices (pixels) and quads; the border lies on W = 0"""
    h = field.f[:, :, int(-D.LO[2]):]; v, f, _, _ = marching_cubes(np.concatenate([h[:, :, :0:-1], h], 2), 0.); v += [D.LO[0], D.LO[1], 1 - h.shape[2]]
    o = new_object(zoom(v) * .01, f); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = .25; m.use_symmetry = True; m.symmetry_axis = 'Z'; bpy.ops.object.modifier_apply(modifier='d')
    for w in o.data.vertices: w.co = (w.co.z, w.co.x, -w.co.y)               # QuadriFlow mirrors on X
    o.data.use_mirror_x = True; src = o.data.copy()
    # QuadriFlow is a bit of a lottery: ask until the half is one clean sheet of the wanted size
    for ask in (3680, 3660, 3640, 3670, 3690, 3650, 3630, 3700, 3720, 3740, 3780, 3620):
        o.data = src.copy(); bpy.ops.object.quadriflow_remesh(target_faces=ask, use_mesh_symmetry=True, mode='FACES', seed=1)
        V = np.array([w.co[:] for w in o.data.vertices]) * 100; V = field.snap(unzoom(np.stack([V[:, 1], -V[:, 2], V[:, 0]], 1))); Q = [list(p.vertices) for p in o.data.polygons]
        Q = [q for q in Q if V[q, 2].mean() > 0]; used = sorted({i for q in Q for i in q}); R = {o: n for n, o in enumerate(used)}; V = V[used]; Q = [[R[i] for i in q] for q in Q]
        E = collections.Counter(tuple(sorted((q[i], q[(i + 1) % 4]))) for q in Q for i in range(4)); V = relax(V, E, field); q = np.array(Q); m = np.cross(V[q[:, 2]] - V[q[:, 0]], V[q[:, 3]] - V[q[:, 1]]); n = field.normal(V[q].mean(1)); side = (m * n).sum(1); folds = min((side > 0).sum(), (side < 0).sum()); rim = sorted({i for e, c in E.items() if c == 1 for i in e})
        ok = max(E.values()) == 2 and np.abs(V[rim, 2]).max() < 1 and len(V) - len(E) + len(Q) == 1 and folds == 0; print('quads asked', ask, 'half', len(Q), 'folded', folds, 'clean' if ok else 'broken')
        if ok and HALF_QUADS[0] <= len(Q) <= HALF_QUADS[1]: break
    else: raise SystemExit('no clean mesh, change dog_shape.py or the list above')
    tip = np.array(D.TAIL[-1][:3]); d = np.linalg.norm(V - tip, axis=1); V += (tip + [-2, 3, 0] - V) * (np.clip((11 - d) / 8, 0, 1) * .75)[:, None]      # a pointed brush
    V[rim, 2] = 0; Q = [q[::-1] for q in Q]; bpy.data.objects.remove(o); return V, Q


BODY, HEAD, TAIL_, FORE_IN, HIND_IN, EAR_BACK, EAR_FRONT, EYE_, CLAW, BELLY = range(10)
DENSITY = {HEAD: 1.75, EAR_BACK: 1.0, EAR_FRONT: 1.4, EYE_: 2.6, CLAW: 1., TAIL_: 1.}


def chart(c, n):
    """which piece of the unwrap a body face belongs to, from its middle and normal (pixels)"""
    X, Y, W = c
    if X > 600 and (Y < 300 or (X - 672) * .73 - (Y - 338) * .68 > 4) and W < 20: return TAIL_
    if (X - 412) * (351 - 259) - (Y - 259) * (361 - 412) < 0: return HEAD
    if X < 480 and Y > 452 and (n[2] < -.05 or n[1] > .8): return FORE_IN
    if X > 610 and Y > 432 and (n[2] < -.05 or n[1] > .8): return HIND_IN
    if Y > 385 and 405 < X < 680 and (n[1] > .62 or n[2] < -.05): return BELLY
    return BODY


def left_half(field):
    """everything on the left: V, faces, chart of each face, normals per vertex"""
    V, Q = body(field); N = field.normal(V); cs = []
    for q in Q: n = N[q].mean(0); cs.append(chart(V[q].mean(0), n))
    adj = collections.defaultdict(list)
    for i, q in enumerate(Q):
        for a, b in zip(q, q[1:] + q[:1]): adj[tuple(sorted((a, b)))].append(i)
    nb = collections.defaultdict(list)
    for e in adj.values():
        if len(e) == 2: nb[e[0]].append(e[1]); nb[e[1]].append(e[0])
    for _ in range(6): cs = [max(set(k), key=lambda x: (k.count(x), x == cs[i])) for i in range(len(Q)) for k in [[cs[i]] + [cs[j] for j in nb[i]]]]  # straighten the seams
    # loose crumbs join their neighbour
    seen = {}
    for i in range(len(Q)):
        if i in seen: continue
        st, comp = [i], {i}
        while st:
            for j in nb[st.pop()]:
                if j not in comp and cs[j] == cs[i]: comp.add(j); st.append(j)
        for j in comp: seen[j] = 1
        if len(comp) < 25: k = [cs[j] for a in comp for j in nb[a] if j not in comp]; new = max(set(k), key=k.count); cs = [new if a in comp else c for a, c in enumerate(cs)]
    parts = [(V, Q, cs, N)]
    ev, ef, inner = D.ear(False); ef = [list(f) for f in ef]; parts.append((ev, ef, [EAR_FRONT if k else EAR_BACK for k in inner], None))
    v, f, ax = D.eyeball(); parts.append((v, D.outward(v, f, D.EYE[:3]), [EYE_] * len(f), None))
    v, f = D.claws(); parts.append((v, f, [CLAW] * len(f), None)); return parts


def split(F): return [[f[0], f[k], f[k + 1]] for f in F for k in range(1, len(f) - 1)]


def smooth_normals(V, F):
    M = np.asarray(V); N = np.zeros_like(M)
    for f in F:
        for k in range(1, len(f) - 1): n = np.cross(M[f[k]] - M[f[0]], M[f[k + 1]] - M[f[0]]); [N.__setitem__(i, N[i] + n) for i in (f[0], f[k], f[k + 1])]
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def unwrap(V, F, C):
    """uv per face corner; pieces keep the texture density asked for in DENSITY"""
    o = new_object(D.to_metres(V), F); me = o.data; me.uv_layers.new(name='uv'); E = {}
    for i, f in enumerate(F):
        for a, b in zip(f, f[1:] + f[:1]): E.setdefault(tuple(sorted((a, b))), []).append(C[i])
    for e in me.edges: e.use_seam = len(set(E[tuple(sorted(e.vertices))])) > 1
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', iterations=60, margin=.002); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    uv = me.uv_layers[0].data
    for i, p in enumerate(me.polygons):
        for l in p.loop_indices: uv[l].uv = uv[l].uv * DENSITY.get(C[i], 1.)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.006, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    uv = me.uv_layers[0].data; out = [[tuple(uv[l].uv) for l in p.loop_indices] for p in me.polygons]; bpy.data.objects.remove(o)
    size = lambda q: abs(sum(q[i][0] * q[i - 1][1] - q[i - 1][0] * q[i][1] for i in range(len(q)))) / 2
    print('picture used by each piece:', {c: round(sum(size(q) for q, k in zip(out, C) if k == c), 3) for c in sorted(set(C))}); return out


# where each near leg lies in the drawings (Y, from, to), so that ink lines and the leg behind are not picked up
SIDE_FORE = [(470, 419, 458), (480, 422, 457), (500, 425, 456), (520, 426, 455), (540, 426, 452), (560, 425, 449), (575, 422, 444), (590, 406, 441), (605, 399, 440)]
SIDE_HIND = [(440, 625, 696), (460, 636, 692), (480, 648, 694), (500, 662, 702), (520, 680, 716), (540, 693, 718), (560, 696, 715), (580, 694, 712), (595, 680, 712), (605, 674, 712)]
FRONT_FORE = [(465, 26, 53), (480, 24, 53), (500, 25, 51), (520, 27, 48), (540, 27, 46), (560, 25, 47), (575, 26, 47), (590, 25, 56), (605, 24, 58)]
BACK_HIND = [(465, 31, 65), (480, 35, 65), (500, 37, 61), (520, 39, 57), (540, 38, 59), (580, 38, 59), (600, 37, 67)]
SIDE_EAR = [(350, 224), (352, 200), (357, 184), (365, 179), (374, 187), (391, 226), (394, 264), (376, 264), (360, 253), (350, 238)]
SIDE_BROW = [(306, 247), (312, 240), (322, 239), (323, 250), (314, 257), (306, 257)]      # comes from the front drawing instead


def within(x, y, table, on, gap=3.5):
    t = np.array(table, float); lo, hi = np.interp(y, t[:, 0], t[:, 1]) + gap, np.interp(y, t[:, 0], t[:, 2]) - gap; return np.where(on & (y > t[0, 0]), np.clip(x, lo, hi), x)


def paint(V, F, C, UV, N, field, ears):
    """colour picture of the left half, TEX*SS square"""
    S = TEX * SS; pos, nor, cov = np.zeros((S, S, 3)), np.zeros((S, S, 3)), np.full((S, S), -1)
    ao = shade(V, F, N); aom = np.ones((S, S))
    for f, c, u in zip(F, C, UV):
        for k in range(1, len(f) - 1):
            t = [0, k, k + 1]; P = np.array([u[i] for i in t]) * S; x0, y0 = np.maximum(np.floor(P.min(0)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(P.max(0)).astype(int) + 2, S)
            gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); d = (P[1, 1] - P[2, 1]) * (P[0, 0] - P[2, 0]) + (P[2, 0] - P[1, 0]) * (P[0, 1] - P[2, 1])
            if abs(d) < 1e-9: continue
            a = ((P[1, 1] - P[2, 1]) * (gx - P[2, 0]) + (P[2, 0] - P[1, 0]) * (gy - P[2, 1])) / d; b = ((P[2, 1] - P[0, 1]) * (gx - P[2, 0]) + (P[0, 0] - P[2, 0]) * (gy - P[2, 1])) / d
            B = np.stack([a, b, 1 - a - b], -1); m = B.min(-1) > -.02; ix = [f[i] for i in t]; gyi, gxi = np.arange(y0, y1), np.arange(x0, x1); yy, xx = np.nonzero(m)
            pos[gyi[yy], gxi[xx]] = B[m] @ V[ix]; nor[gyi[yy], gxi[xx]] = B[m] @ N[ix]; cov[gyi[yy], gxi[xx]] = c; aom[gyi[yy], gxi[xx]] = B[m] @ ao[ix]
    m = cov >= 0; P, Nn, K = pos[m], nor[m], cov[m]; Nn /= np.maximum(np.linalg.norm(Nn, axis=1), 1e-9)[:, None]
    img = np.asarray(Image.open(os.path.join(HERE, 'stray_dog_ref.jpg')).convert('RGB'), float)
    # cut the drawing out, lose its ink outline, and stretch the inside colour over the edge
    bg = np.median(img[:60].reshape(-1, 3), 0); inside = gaussian_filter((np.abs(img - bg).max(-1) > 26).astype(float), 1) > .5; deep = distance_transform_edt(inside) > 3.2; _, (iy, ix) = distance_transform_edt(~deep, return_indices=True)
    full = img[iy, ix]; soft = gaussian_filter(full, (1.5, 1.5, 0)); full = np.where(deep[..., None], full, soft)
    pen = Image.new('L', (img.shape[1], img.shape[0])); ImageDraw.Draw(pen).polygon(SIDE_EAR, fill=1); ImageDraw.Draw(pen).polygon(SIDE_BROW, fill=1); hole = np.asarray(pen) > 0; _, (iy, ix) = distance_transform_edt(hole | ~deep, return_indices=True); bare = full[iy, ix]; bare = np.where(hole[..., None], gaussian_filter(bare, (5, 5, 0)), full)   # the side drawing without its ear and brow spot
    blur = gaussian_filter(bare, (4, 2, 0))
    def look(x, y, full=full): return np.stack([map_coordinates(full[..., i], [y, x], order=1, mode='nearest') for i in range(3)], 1)
    tris = split(F); tree = BVHTree.FromPolygons([Vector(v) for v in V.tolist()] + [Vector((v[0], v[1], -v[2])) for v in V.tolist()], tris + [[i + len(V) for i in f] for f in tris])
    def free(d):
        step = 3; out = np.ones(len(P), bool); d = Vector(d)
        q = P + Nn * 1.8
        for i in range(0, len(P), step): out[i:i + step] = tree.ray_cast(Vector(q[i]), d, 400)[0] is None
        return out
    X, Y, W = P.T; ear = (K == EAR_BACK) | (K == EAR_FRONT); head = K == HEAD
    w = [np.maximum(Nn[:, 2], 0) ** 7 * free((0, 0, 1)) * np.where(ear, .15, 1), np.maximum(-Nn[:, 0], 0) ** 7 * free((-1, 0, 0)) * np.where(X < 470, np.where((X > 298) & (X < 335) & (Y < 270), 4, 1.3), 0), np.maximum(Nn[:, 0], 0) ** 7 * free((1, 0, 0)) * np.where((X > 560) | ear, 1.2, 0)]
    w[0] = np.where(K == EAR_FRONT, 0, w[0]); w[1] = np.where(K == EAR_FRONT, 1, np.where(K == EAR_BACK, 0, w[1])); w[2] = np.where(K == EAR_BACK, 1, np.where(K == EAR_FRONT, 0, w[2]))
    w[1] *= np.where((K == HIND_IN) | (K == TAIL_), 0, 1)
    fore, hind = X < 520, X >= 520; sx = within(within(X, Y, SIDE_FORE, fore), Y, SIDE_HIND, hind); cols = [np.where(ear[:, None], look(X, Y), np.where((np.abs(sx - X) > 1)[:, None], look(sx, Y, blur), look(sx, Y, bare))), look(FRONT_CX + within(W, Y, FRONT_FORE, fore), Y), look(BACK_CX - within(W, Y, BACK_HIND, hind), Y)]
    col = sum(c * a[:, None] for c, a in zip(cols, w)); tot = sum(w)
    # what no drawing shows: back line and belly follow the side drawing, inner legs are tan
    k = .05 * np.clip(1 - tot / .05, 0, 1); lum = lambda c: c.mean(1, keepdims=True)
    tan, dark = np.array([163., 119, 80]), np.array([52., 47, 43]); limb = np.where(X < 475, np.clip((Y - 462) / 26, 0, 1), np.where(X > 612, np.clip((Y - 418) / 26, 0, 1), 0))[:, None]; hidden = dark * (1 - limb) + tan * limb
    side = np.clip(.5 + Nn[:, 2] / .5, 0, 1)[:, None]; k = k[:, None]; low = ((Y > 440) | (K == FORE_IN) | (K == HIND_IN) | (K == BELLY))[:, None]; rest = np.where(low, cols[0] * side + hidden * (1 - side), cols[0]); col = (col + rest * k) / (tot[:, None] + k + 1e-9)
    # fur: noise dragged along the lie of the coat
    rng = np.random.default_rng(7); G = rng.random((96, 96, 96)); d = np.zeros_like(P); d[:] = (.94, .34, 0); leg = np.clip((Y - 430) / 50, 0, 1)[:, None]; d = d * (1 - leg) + np.array([.1, 1, 0]) * leg
    tail = np.stack([-(Y - 285), X - 664, 0 * X], 1); d = np.where((K == TAIL_)[:, None], -tail / 45, d); d = np.where(ear[:, None], np.array([.15, -1, .1]), d); d -= Nn * (d * Nn).sum(1)[:, None]; d /= np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
    def drag(cell, length, n=14):
        s = 0
        for t in np.linspace(-1, 1, n): q = np.floor((P + d * t * length) / cell).astype(int) % 96; s = s + G[q[:, 0], q[:, 1], q[:, 2]]
        return (s / n - .5) * np.sqrt(12 * n) / 2.2
    amount = np.where(ear & (K == EAR_FRONT), .04, np.where(head, .075, .13)) * np.where((X < 283) & head, 0.15, 1)
    amount *= np.clip((GROUND_CUT - Y) / 10, .35, 1); fur = drag(.62, 7) * .65 + drag(1.3, 13) * .5; col = col * np.exp(fur * amount)[:, None]
    col = col * (.62 + .38 * aom[m])[:, None]
    pad = ((Nn[:, 1] > .75) & (Y > 600))[:, None]; col = np.where(pad, np.array([58., 47, 42]) * (1 + .2 * fur)[:, None], col)
    # lids
    e = np.linalg.norm((P - np.array(D.EYE[:3])) / D.EYE[3], axis=1); q = np.clip((1.28 - e) / .16, 0, 1)[:, None] * head[:, None]; col = col * (1 - q) + np.array([20., 15, 13]) * q
    col[K == CLAW] = np.array([44., 37, 33]) * (1 + .25 * fur[K == CLAW])[:, None]
    # eyes: brown iris, black pupil, a window in it
    ax, up, sd = D.eyeball()[2]; r = (P - np.array(D.EYE[:3])) / D.EYE[3]; gaze = np.array([-.8, 0, .6]); u = np.cross([0, -1, 0], gaze); a, b = r @ u, -r[:, 1]; rr = np.hypot(a, b); g = lambda x, c, s: np.clip((c - x) / s + .5, 0, 1)[:, None]
    eye = np.array([30., 20, 16]) * np.ones((len(P), 1)); iris = np.array([74., 42, 23]) * (1 + .35 * np.clip(-b, -1, 1))[:, None]; eye = eye + (iris - eye) * g(rr, .8, .1); eye = eye + (np.array([9., 7, 7]) - eye) * g(rr, .42, .12); eye = eye + (np.array([215., 215, 220]) - eye) * g(np.hypot(a + .2, b - .32), .11, .1); col = np.where((K == EYE_)[:, None], eye, col)
    pic = np.zeros((S, S, 3)); pic[m] = np.clip(col, 0, 255); _, (iy, ix) = distance_transform_edt(~m, return_indices=True); pic = pic[iy, ix]
    return Image.fromarray(pic[::-1].astype('uint8')).resize((TEX, TEX), Image.LANCZOS)


GROUND_CUT = D.GROUND


def shade(V, F, N, rays=96):
    """how open each vertex is to the sky and sides, 0..1"""
    tris = split(F); A = [Vector(v) for v in V.tolist()] + [Vector((v[0], v[1], -v[2])) for v in V.tolist()]; tree = BVHTree.FromPolygons(A, tris + [[i + len(V) for i in f] for f in tris]); rng = np.random.default_rng(3); d = rng.normal(size=(rays, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; out = []
    for v, n in zip(V, N):
        e = d + n * 1.02; e /= np.linalg.norm(e, axis=1)[:, None]; o = Vector(v + n * 1.5); out.append(np.mean([tree.ray_cast(o, Vector(x), 90)[0] is None for x in e]))
    return np.array(out)


def curl(V):
    """the tail leans to the dog's left towards its tip, as in the back drawing"""
    V = V.copy(); a = np.degrees(np.arctan2(V[:, 1] - 285, V[:, 0] - 664)); t = np.clip((20 - a) / 180, 0, 1); on = (V[:, 0] > 600) & (V[:, 1] < 320); V[:, 2] += np.where(on & (a < 20), 15 * t ** 2 * (3 - 2 * t), 0); return V


def corners(V, F, UV, N):
    """triangles with their own corner data: position, normal (metres space), uv"""
    M = D.to_metres(V); n = np.stack([N[:, 2], -N[:, 1], -N[:, 0]], 1); T = [(f[0], f[k], f[k + 1], u[0], u[k], u[k + 1]) for f, u in zip(F, UV) for k in range(1, len(f) - 1)]; I = np.array([t[:3] for t in T]); return M[I], n[I], np.array([t[3:] for t in T])


def thin(P, N, U, want, drop):
    """collapse edges in Blender down to `want` triangles, keeping uv; normals come from the near model"""
    k = ~drop; key = {}; idx = [[key.setdefault(tuple(np.round(p, 6)), len(key)) for p in t] for t in P[k]]; keep = [i for i, t in enumerate(idx) if len(set(t)) == 3]
    o = new_object(list(key), [idx[i] for i in keep]); me = o.data; uv = me.uv_layers.new(name='uv').data; Uk = U[k][keep]
    for p in me.polygons:
        for c, l in enumerate(p.loop_indices): uv[l].uv = Uk[p.index][list(idx[keep[p.index]]).index(me.loops[l].vertex_index)]
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = want / len(me.polygons); m.use_collapse_triangulate = True; m.use_symmetry = True; m.symmetry_axis = 'X'; bpy.ops.object.modifier_apply(modifier='d'); me = o.data; co = np.array([v.co[:] for v in me.vertices]); uv = me.uv_layers[0].data
    tri = np.array([p.vertices[:] for p in me.polygons]); u = np.array([[uv[l].uv[:] for l in p.loop_indices] for p in me.polygons]); bpy.data.objects.remove(o)
    # shade like the near model: the closest near corners that face the same way
    A, B = P.reshape(-1, 3), N.reshape(-1, 3); T = co[tri]; f = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); f /= np.maximum(np.linalg.norm(f, axis=1), 1e-12)[:, None]; f = np.repeat(f, 3, 0); q = T.reshape(-1, 3); d, i = cKDTree(A).query(q, k=40)
    w = np.exp(-(d / .006) ** 2) * np.maximum((B[i] * f[:, None]).sum(-1) - .15, 0); n = (B[i] * w[..., None]).sum(1); l = np.linalg.norm(n, axis=1)[:, None]; n = np.where(l > 1e-5, n / np.maximum(l, 1e-9), f); return T, n.reshape(-1, 3, 3), u


def write(path, P, N, U):
    """one mesh, one material, picture shared in tex/"""
    P = P.reshape(-1, 3).astype('<f4'); N = N.reshape(-1, 3); N = (N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]).astype('<f4'); U = U.reshape(-1, 2).copy(); U[:, 1] = 1 - U[:, 1]; U = np.clip(U, 0, 1).astype('<f4'); I = np.arange(len(P), dtype='<u4'); parts = [P.tobytes(), N.tobytes(), U.tobytes(), I.tobytes()]; off = np.cumsum([0] + [len(p) for p in parts])
    g = dict(asset=dict(version='2.0', generator='meshmoor tools/animals/stray_dog.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name='stray_dog', mesh=0)], meshes=[dict(name='stray_dog', primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3, material=0)])],
             materials=[dict(name='StrayDog', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.82))], textures=[dict(source=0, sampler=0)], samplers=[dict(magFilter=9729, minFilter=9987)], images=[dict(uri='tex/stray_dog.jpg')],
             accessors=[dict(bufferView=0, componentType=5126, count=len(P), type='VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()), dict(bufferView=1, componentType=5126, count=len(P), type='VEC3'), dict(bufferView=2, componentType=5126, count=len(P), type='VEC2'), dict(bufferView=3, componentType=5125, count=len(I), type='SCALAR')],
             bufferViews=[dict(buffer=0, byteOffset=int(off[i]), byteLength=len(parts[i])) for i in range(4)], buffers=[dict(byteLength=int(off[-1]))])
    js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); b = b''.join(parts)
    with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 20 + len(js) + 8 + len(b)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(b), 0x004E4942) + b)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); os.makedirs(os.path.join(OUT, 'tex'), exist_ok=True); field = D.Field(); parts = left_half(field)
    V, F, C, N = [], [], [], []
    for v, f, c, n in parts:
        if n is None: m = D.to_metres(v); s = smooth_normals(m, f); n = np.stack([-s[:, 2], -s[:, 1], s[:, 0]], 1)
        b = sum(map(len, V)); V.append(np.asarray(v, float)); F += [[i + b for i in q] for q in f]; C += c; N.append(n)
    at = np.cumsum([0] + [len(v) for v in V]); V, N = np.concatenate(V), np.concatenate(N)
    UV = unwrap(V, F, C); paint(V, F, C, UV, N, field, None).save(os.path.join(OUT, 'tex/stray_dog.jpg'), quality=90, subsampling=0)
    L = V.copy(); L[at[1]:at[2]] = D.ear(True)[0]; R = V * [1, 1, -1]; lp = corners(curl(L), F, UV, N); rp = corners(curl(R), [q[::-1] for q in F], [u[::-1] for u in UV], N * [1, 1, -1])
    P, Nn, U = (np.concatenate(x) for x in zip(lp, rp)); kind = np.concatenate([[c for f, c in zip(F, C) for _ in range(len(f) - 2)]] * 2); ok = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-10; P, Nn, U, kind = P[ok], Nn[ok], U[ok], kind[ok]
    write(os.path.join(OUT, 'stray_dog.glb'), P, Nn, U); print('near', len(P))
    for name, n, drop in (('mid', MID_TRIS, kind == CLAW), ('far', FAR_TRIS, (kind == CLAW) | (kind == EYE_))): t = thin(P, Nn, U, n, drop); write(os.path.join(OUT, f'stray_dog_{name}.glb'), *t); print(name, len(t[0]))


if __name__ == '__main__': main()
