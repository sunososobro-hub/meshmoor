"""Shapes for a motorcycle, built with Blender's subdivision and bevels, written as a plain glb.
A Kit collects parts by node and material; `save` shades the hollows (vertex colours), lays every `Trim` face on one tile of
the shared sheet (bike_sheet.py) and writes the file. Metres, y up, nose to +z, the rider's left is +x.
Needs bpy (pip install bpy), numpy, pillow."""
import io, math, os, subprocess, sys
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..')
sys.path.append(os.path.join(ROOT, 'tools'))
from base import glb
import bike_sheet as sheet

V = lambda *a: np.array(a, float)
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12)

def lin(h):
    c = np.array([int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)

def smooth(P, n=4, closed=False):
    """Catmull-Rom through the points, n pieces each"""
    P = np.array(P, float)
    if n <= 1: return P
    Q = np.vstack([P[-1:], P, P[:2]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for t in np.arange(n) / n: out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out if closed else out + [P[-1]])

def basis(d, up=(0, 1, 0)):
    """columns: side, up, along"""
    z = unit(d); x = np.cross(up, z)
    if np.linalg.norm(x) < .05: x = np.cross((0, 0, 1), z)
    x = unit(x); return np.stack([x, np.cross(z, x), z], 1)

def turn(axis, a):
    x, y, z = unit(axis); c, s = math.cos(a), math.sin(a); C = 1 - c
    return np.array([[x*x*C + c, x*y*C - z*s, x*z*C + y*s], [y*x*C + z*s, y*y*C + c, y*z*C - x*s], [z*x*C - y*s, z*y*C + x*s, z*z*C + c]])


class Kit:
    """level 0 near, 1 middle, 2 far; `fine` > 0 is for what the rider looks at from half a metre"""
    def __init__(s, level=0, fine=0):
        s.level, s.fine, s.parts, s.node, s.nodes = level, fine, [], 'body', {'body': ((0, 0, 0), None)}

    def on(s, node, origin=None, parent=None):
        if origin is not None: s.nodes[node] = (tuple(origin), parent)
        s.node = node; return s

    def n(s, a, b=None, c=None):
        """a count for this level"""
        near = a if s.fine or a <= 8 else max(8, round(a * .8))
        return (near, b if b is not None else max(3, a // 2), c if c is not None else max(3, a // 4))[s.level]

    # ---------- raw ----------
    def add(s, v, f, mat='Trim', tile='plastic', col='#ffffff', sharp=35, uv=None, mats=None, mods=(), closed=True, out=None, span=None, cut=None, keep=None):
        """one part: points, faces; uv per face corner when the tile must lie a certain way; cut: share of triangles to keep at level 1 and 2"""
        if s.level and keep is None and mat == 'Trim' and not mats and np.linalg.norm(np.ptp(np.array(v, float), axis=0)) < (0, .045, .11)[s.level]: return      # too small to be seen from there
        me = bpy.data.meshes.new('p'); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f])
        names = list(dict.fromkeys(mats)) if mats else [mat]
        for m in names: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        if mats: me.polygons.foreach_set('material_index', [names.index(m) for m in mats])
        if uv is not None:
            L = me.uv_layers.new(name='uv'); L.data.foreach_set('uv', np.array([c for q in uv for c in q], float).ravel())
        bm = bmesh.new(); bm.from_mesh(me)
        if closed: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        elif out is not None:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            if sum(q.normal.dot(q.calc_center_median() - Vector(out)) * q.calc_area() for q in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new('p', me); bpy.context.scene.collection.objects.link(o)
        for kind, kw in mods:
            m = o.modifiers.new(kind, kind)
            for k, x in kw.items(): setattr(m, k, x)
        cut = (1, .72, .62)[s.level] if cut is None else cut
        if s.level and cut < 1 and len(f) > 24:
            m = o.modifiers.new('d', 'DECIMATE'); m.ratio = cut
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh()
        em.set_sharp_from_angle(angle=math.radians(sharp)); em.calc_loop_triangles()
        nt = len(em.loop_triangles); P = np.empty(len(em.vertices) * 3, 'f'); em.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float)
        tl = np.empty(nt * 3, 'i'); em.loop_triangles.foreach_get('loops', tl); tv = np.empty(nt * 3, 'i'); em.loop_triangles.foreach_get('vertices', tv)
        mi = np.empty(nt, 'i'); em.loop_triangles.foreach_get('material_index', mi)
        N = np.empty(len(em.loops) * 3, 'f'); em.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3)[tl].reshape(-1, 3, 3).astype(float)
        U = None
        if uv is not None:
            U = np.empty(len(em.loops) * 2, 'f'); em.uv_layers[0].data.foreach_get('uv', U); U = U.reshape(-1, 2)[tl].reshape(-1, 3, 2).astype(float)
        T = P[tv].reshape(-1, 3, 3)
        ok = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-10
        for i, m in enumerate(names):
            k = ok & (mi == i)
            if k.any(): s.parts.append(dict(node=s.node, mat=m, tile=tile, col=lin(col) if isinstance(col, str) else np.array(col), P=T[k], N=N[k], U=None if U is None else U[k], span=span))
        ev.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)

    # ---------- skins ----------
    def skin(s, rows, mat='Paint', sym=False, skip=(), mats=None, crease_r=None, crease_c=None, thick=.003, sub=None, out=(0, .6, .2), closed_c=False, inner='Trim', **kw):
        """a cage of points rows x columns, rounded by subdivision. sym: each row is a left half that ends on x = 0. skip: cage faces left open. mats: {(row, col): material}"""
        R = np.array(rows, float); skip = set(skip); mats = dict(mats or {})
        nc = R.shape[1]
        if sym:
            on_axis = np.abs(R[:, -1, 0]).max() < 1e-6
            M = R[:, ::-1] * [-1, 1, 1]; R = np.concatenate([R, M[:, 1:] if on_axis else M], 1); w = R.shape[1] - 1
            skip |= {(i, w - 1 - j) for i, j in skip}; mats.update({(i, w - 1 - j): m for (i, j), m in list(mats.items())})
            crease_c = {**(crease_c or {}), **{w - c: x for c, x in (crease_c or {}).items()}}
        nr, nc = R.shape[:2]; F, MT = [], []
        for i in range(nr - 1):
            for j in range(nc if closed_c else nc - 1):
                if (i, j) in skip: continue
                k = (j + 1) % nc; F.append((i * nc + j, i * nc + k, (i + 1) * nc + k, (i + 1) * nc + j)); MT.append(mats.get((i, j), mat))
        sub = (2 if sub is None else sub) + (s.fine if sub is None else 0) - s.level; sub = max(0, sub)
        # creases go in through a custom edge attribute, so the mesh is made here and handed over as is
        me = bpy.data.meshes.new('c'); me.from_pydata([tuple(p) for p in R.reshape(-1, 3)], [], F)
        cr = {}
        for r, x in (crease_r or {}).items():
            for j in range(nc if closed_c else nc - 1): cr[frozenset((r % nr * nc + j, r % nr * nc + (j + 1) % nc))] = x
        for c, x in (crease_c or {}).items():
            for i in range(nr - 1): cr[frozenset((i * nc + c % nc, (i + 1) * nc + c % nc))] = x
        names = list(dict.fromkeys(MT))
        for m in names: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.polygons.foreach_set('material_index', [names.index(m) for m in MT])
        if cr:
            at = me.attributes.new('crease_edge', 'FLOAT', 'EDGE'); at.data.foreach_set('value', [cr.get(frozenset(e.vertices), 0) for e in me.edges])
        o = bpy.data.objects.new('c', me); bpy.context.scene.collection.objects.link(o)
        if sub:
            m = o.modifiers.new('s', 'SUBSURF'); m.levels = sub; m.boundary_smooth = 'PRESERVE_CORNERS'
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh()
        v = [tuple(q.co) for q in em.vertices]; f = [tuple(q.vertices) for q in em.polygons]; mt = [names[q.material_index] for q in em.polygons]
        ev.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
        v = [q for q in v]; keep = sorted({i for q in f for i in q}); ix = {a: b for b, a in enumerate(keep)}; v = [v[i] for i in keep]; f = [tuple(ix[i] for i in q) for q in f]
        kw.setdefault('sharp', 40); kw.setdefault('tile', 'plastic'); kw.setdefault('col', '#ffffff')
        if thick and s.level == 0:
            bm = bmesh.new(); bv = [bm.verts.new(p) for p in v]; bf = [bm.faces.new([bv[i] for i in q]) for q in f]; bm.normal_update()
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            if sum(q.normal.dot(q.calc_center_median() - Vector(out)) * q.calc_area() for q in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
            bm.normal_update(); low = [q.co - q.normal * thick for q in bm.verts]; rim = [(e.verts[0].index, e.verts[1].index) for e in bm.edges if e.is_boundary]
            bm.verts.index_update(); rim = [(e.verts[0].index, e.verts[1].index) for e in bm.edges if e.is_boundary]; f2 = [tuple(q.index for q in g.verts) for g in bm.faces]; bm.free()
            n = len(v); s.add(v, f2, mats=mt, closed=False, out=out, **kw)
            back = [(a, b, b + n, a + n) for a, b in rim]          # only the rim has a depth: from behind one sees the same skin
            s.add(v + [tuple(p) for p in low], back, mat=inner, tile='plastic', col='#16171a', closed=False, sharp=40)
        else: s.add(v, f, mats=mt, closed=False, out=out, **kw)

    def mirrored(s, make):
        """make(+1) and make(-1)"""
        for k in (1, -1): make(k)

    # ---------- solids ----------
    def tube(s, path, r, col='#808285', tile='metal', sides=10, bend=1, caps=True, mat='Trim', flat=1., up=(0, 1, 0), closed=False, **kw):
        """round pipe along points; r one number or one per point; flat squashes it across"""
        P = np.array(path, float); r = np.broadcast_to(np.array(r, float), (len(P),)); n = max(1, round(bend / (1, 2, 3)[s.level])) if bend > 1 else 1
        if n > 1:
            r = np.interp(np.linspace(0, len(P) - (0 if closed else 1), len(P) * n if closed else (len(P) - 1) * n + 1), np.arange(len(P) + closed), np.append(r, r[0]) if closed else r)
            P = smooth(P, n, closed)
        sides = max(3, s.n(sides)); m = len(P); v, f = [], []; B = None
        for i in range(m):
            d = (P[(i + 1) % m] - P[i - 1]) if closed else P[min(i + 1, m - 1)] - P[max(i - 1, 0)]
            if B is None: B = basis(d, up)
            else:
                z = unit(d); x = unit(B[:, 0] - z * (B[:, 0] @ z)); B = np.stack([x, np.cross(z, x), z], 1)
            for k in range(sides):
                a = 2 * math.pi * (k + .5) / sides; v.append(P[i] + r[i] * (B[:, 0] * math.cos(a) * flat + B[:, 1] * math.sin(a)))
        for i in range(m if closed else m - 1):
            j = (i + 1) % m
            for k in range(sides): f.append((i * sides + k, i * sides + (k + 1) % sides, j * sides + (k + 1) % sides, j * sides + k))
        if caps and not closed: f += [tuple(range(sides))[::-1], tuple(range((m - 1) * sides, m * sides))]
        s.add(v, f, mat, tile, col, sharp=kw.pop('sharp', 50), **kw)

    def lathe(s, prof, c, axis=(1, 0, 0), seg=24, col='#808285', tile='metal', mat='Trim', uv=None, closed=False, a0=0, **kw):
        """profile of (radius, along the axis) turned round c. uv: (turns of the tile round, list of v per profile point). closed: the profile comes back to its start"""
        B = basis(axis); seg = s.n(seg, seg // 2, seg // 4) if seg > 8 else seg; seg = max(5, seg); m = len(prof); v, f, U = [], [], []
        for i in range(seg):
            a = 2 * math.pi * i / seg + a0; d = B[:, 0] * math.cos(a) + B[:, 1] * math.sin(a)
            v += [np.array(c) + d * r + B[:, 2] * h for r, h in prof]
        for i in range(seg):
            j = (i + 1) % seg
            for k in range(m if closed else m - 1):
                l = (k + 1) % m; f.append((i * m + k, j * m + k, j * m + l, i * m + l))
                if uv:
                    rep = max(1, round(uv[0])); per = seg / rep; u0 = (i % per) / per; u1 = u0 + 1 / per
                    va, vb = uv[1][k], uv[1][k + 1]; U.append(((u0, va), (u1, va), (u1, vb), (u0, vb)))
        if not closed:
            for k, e in ((0, 1), (m - 1, 0)):
                if prof[k][0] > 1e-5:
                    q = tuple(i * m + k for i in range(seg)); f.append(q[::-1] if e else q)
                    if uv: U.append(((.5, .5),) * seg)
        s.add(v, f, mat, tile, col, sharp=kw.pop('sharp', 40), uv=U if uv else None, **kw)

    def box(s, c, size, R=None, bev=.004, col='#808285', tile='metal', mat='Trim', seg=2, taper=None, **kw):
        """taper: (x, z) scale of the top face"""
        h = np.array(size, float) / 2; R = np.eye(3) if R is None else np.array(R); tx, tz = taper or (1, 1)
        v = [np.array(c) + R @ (h * [x * (tx if y > 0 else 1), y, z * (tz if y > 0 else 1)]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        mods = [('BEVEL', dict(width=min(bev, min(size) * .45), segments=seg if s.level == 0 else 1, limit_method='NONE'))] if bev and s.level < 2 else []
        s.add(v, f, mat, tile, col, sharp=kw.pop('sharp', 50), mods=mods, **kw)

    def plate(s, poly, place, thick, bev=.002, round_=0, col='#808285', tile='metal', mat='Trim', holes=(), **kw):
        """a flat outline, `place` maps (u, v, w) to space, w from 0 to thick. round_: Catmull-Rom pieces. holes: lists of points"""
        def ring(p): return smooth([(*q, 0) for q in p], max(1, round_ - s.level), True)[:, :2] if round_ > 1 else np.array(p, float)
        bm = bmesh.new(); loops = []
        for q in [ring(poly), *([ring(h) for h in holes] if s.level < 2 else [])]:
            vs = [bm.verts.new((a, b, 0)) for a, b in q]; loops += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=True, edges=loops)
        r = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces)); bmesh.ops.translate(bm, vec=(0, 0, thick), verts=[g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)])
        bm.verts.index_update(); v = [place(*q.co) for q in bm.verts]; f = [tuple(q.index for q in g.verts) for g in bm.faces]; bm.free()
        mods = [('BEVEL', dict(width=bev, segments=2 if s.fine else 1, limit_method='ANGLE', angle_limit=math.radians(50)))] if bev and s.level == 0 else []
        s.add(v, f, mat, tile, col, sharp=kw.pop('sharp', 40), mods=mods, **kw)

    def bolt(s, c, axis, r=.006, h=.005, col='#b0b2b4'):
        """socket head screw: a washer face with a hexagon hole"""
        if s.level: return
        if s.fine: s.lathe([(r, 0), (r, h * .8), (r * .86, h), (r * .5, h), (r * .46, h * .35), (0, h * .35)], c, axis, 8 if r < .006 else 12, col, 'metal')
        else: s.lathe([(r, 0), (r, h), (0, h)], c, axis, 6, col, 'metal')

    # ---------- out ----------
    def shade(s, alone=(), reach=.30, rays=40):
        """how open every corner is: rays over the half ball, the nodes in `alone` see only themselves (they turn)"""
        k = np.arange(rays) + .5; z = np.sqrt(1 - k / rays); a = math.pi * (1 + 5 ** .5) * k; r = np.sqrt(1 - z * z); D = np.stack([r * np.cos(a), r * np.sin(a), z], 1)
        solid = [p for p in s.parts if p['mat'] not in ('Glass', 'glass')]
        def tree(ps):
            P = np.concatenate([p['P'] for p in ps]).reshape(-1, 3); return BVHTree.FromPolygons(P.tolist(), np.arange(len(P)).reshape(-1, 3).tolist())
        full = tree(solid); own = {n: tree([p for p in solid if p['node'] == n]) for n in alone if any(p['node'] == n for p in solid)}; memo = {}
        for p in s.parts:
            t = own.get(p['node'], full); A = np.empty(len(p['P']) * 3); g = p['P'].mean(1)
            for i, (q, n) in enumerate(zip(p['P'].reshape(-1, 3), p['N'].reshape(-1, 3))):
                key = (*np.round(q, 4), *np.round(n, 1), p['node'] in own)
                if key not in memo:
                    B = basis(n); W = D @ B.T; o = Vector(q + n * .0015 + (g[i // 3] - q) * .03); hit = 0.
                    for w in W:
                        d = t.ray_cast(o, Vector(w), reach)[3]
                        if d is not None: hit += 1 - d / reach
                    memo[key] = 1 - hit / rays
                A[i] = memo[key]
            p['A'] = A.reshape(-1, 3)

    def save(s, path, materials, sockets=None, size=1024, alone=(), quality=86, extras=None, pictures=None, shade=.82, fold=None):
        """materials: name -> dict(factor, metal, rough, emissive, sheet, alpha). sheet True: lies on the tile sheet"""
        for p in s.parts:       # seen from afar a few materials become one: fold name -> (tile, colour)
            if p['mat'] in (fold or {}): t, c = fold[p['mat']]; p.update(mat='Trim', tile=t, col=lin(c), U=None)
        s.shade(alone); j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/vehicles/bikes'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': []}
        blob = bytearray(); used = {}; files = {}
        def view(b, target=None):
            blob.extend(b'\0' * (-len(blob) % 4)); j['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(b), **({'target': target} if target else {})}); blob.extend(b); return len(j['bufferViews']) - 1
        def acc(a, ct, typ, target, **k):
            j['accessors'].append({'bufferView': view(a.tobytes(), target), 'componentType': ct, 'count': len(a), 'type': typ, **k}); return len(j['accessors']) - 1
        def texture(name, im, png=False):
            if name not in files:
                buf = io.BytesIO()
                if png: im.save(buf, 'PNG', optimize=True)
                else: im.save(buf, 'JPEG', quality=quality, subsampling=0, optimize=True)
                j.setdefault('samplers', [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}])
                j.setdefault('images', []).append({'name': name, 'bufferView': view(buf.getvalue()), 'mimeType': 'image/png' if png else 'image/jpeg'})
                j.setdefault('textures', []).append({'source': len(j['images']) - 1, 'sampler': 0}); files[name] = len(j['textures']) - 1
            return {'index': files[name]}
        def material(name):
            if name not in used:
                m = materials[name]; p = {'baseColorFactor': [*(lin(m['col']) if 'col' in m else (1, 1, 1)), m.get('alpha', 1)], 'metallicFactor': m.get('metal', 0), 'roughnessFactor': m.get('rough', .5)}; g = {'name': name, 'doubleSided': True, 'pbrMetallicRoughness': p}
                if m.get('sheet'):
                    c, n, o = sheet.pictures(size); p['baseColorTexture'] = texture('sheet_c', c); p['metallicRoughnessTexture'] = texture('sheet_orm', o); g['normalTexture'] = texture('sheet_n', n); p['metallicFactor'] = p['roughnessFactor'] = 1
                if m.get('picture'):
                    p['baseColorTexture'] = texture(m['picture'], pictures[m['picture']], True)
                    if m.get('emissive'): g['emissiveTexture'] = texture(m['picture'], None)
                if m.get('emissive'): g['emissiveFactor'] = [float(x) for x in (lin(m['emissive']) if isinstance(m['emissive'], str) else m['emissive'])]
                if m.get('alpha', 1) < 1: g['alphaMode'] = 'BLEND'
                used[name] = len(j['materials']); j['materials'].append(g)
            return used[name]
        total = 0; index = {}
        for name, (origin, parent) in s.nodes.items():
            prims = []; mine = [p for p in s.parts if p['node'] == name]
            for mat in dict.fromkeys(m for m in materials if any(p['mat'] == m for p in mine)):
                ps = [p for p in mine if p['mat'] == mat]; m = materials[mat]; flat = not m.get('sheet') and not m.get('picture')
                P = np.concatenate([p['P'] for p in ps]).reshape(-1, 3) - origin; N = np.concatenate([p['N'] for p in ps]).reshape(-1, 3)
                dim = m.get('shade', shade); C = np.concatenate([(p['col'] if m.get('sheet') else np.ones(3)) * np.repeat((1 - dim + dim * p['A'] ** 1.2).reshape(-1, 1), 3, 1) for p in ps])
                if m.get('sheet'): uv = np.concatenate([sheet.lay(p['tile'], p['P'], p['N'], p['U'], p['span']).reshape(-1, 2) for p in ps])
                elif m.get('picture'): uv = np.concatenate([p['U'].reshape(-1, 2) for p in ps])
                row = [np.round(P, 5), np.round(N, 2), np.round(np.clip(C, 0, 1), 3)] + ([] if flat else [np.round(uv, 4)])
                rows, ix = np.unique(np.hstack(row), axis=0, return_inverse=True); I = ix.reshape(-1, 3); I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]; total += len(I)
                P = rows[:, :3].astype('<f4'); n = rows[:, 3:6]; n = (n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)).astype('<f4')
                at = {'POSITION': acc(P, 5126, 'VEC3', 34962, min=P.min(0).tolist(), max=P.max(0).tolist()), 'NORMAL': acc(n, 5126, 'VEC3', 34962)}
                if not flat: at['TEXCOORD_0'] = acc(rows[:, 9:11].astype('<f4'), 5126, 'VEC2', 34962)
                at['COLOR_0'] = acc(rows[:, 6:9].astype('<f4'), 5126, 'VEC3', 34962)
                prims.append({'attributes': at, 'indices': acc(I.astype('<u2' if len(rows) < 65536 else '<u4').ravel(), 5123 if len(rows) < 65536 else 5125, 'SCALAR', 34963), 'material': material(mat)})
            index[name] = len(j['nodes']); node = {'name': name}
            if prims: j['meshes'].append({'name': name, 'primitives': prims}); node['mesh'] = len(j['meshes']) - 1
            at = np.array(origin, float) - (s.nodes[parent][0] if parent else 0)
            if np.abs(at).max() > 0: node['translation'] = [round(float(x), 5) for x in at]
            j['nodes'].append(node)
            if parent: j['nodes'][index[parent]].setdefault('children', []).append(index[name])
            else: j['scenes'][0]['nodes'].append(index[name])
        for name, e in (extras or {}).items(): j['nodes'][index[name]].setdefault('extras', {}).update(e)
        if sockets: j['nodes'][0].setdefault('extras', {})['sockets'] = {k: [[round(float(x), 4) for x in p] for p in v] for k, v in sockets.items()}
        for name, t in getattr(s, 'scales', {}).items(): j['nodes'][index[name]]['scale'] = list(t)
        j['buffers'] = [{'byteLength': len(blob)}]; glb.save(path, j, bytes(blob))
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools/bake.py'), path], check=True, stdout=subprocess.DEVNULL)
        print(os.path.basename(path), total, 'triangles', os.path.getsize(path) // 1024, 'KB', sum(len(m['primitives']) for m in j['meshes']), 'draws', len(j['materials']), 'materials')
        return total
