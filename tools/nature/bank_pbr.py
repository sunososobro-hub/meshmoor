"""The stones of nature/bank/ and the earth_bank, on one set of PBR maps (ticket 343).
  python3 tools/nature/bank_pbr.py     writes bank_{boulder,slab,shard}{,_mid,_far}.glb, earth_bank{,_mid,_far}.glb, tex/bank_stone_{c,n,orm}.webp
Needs bpy. The stones keep the shape of ../slate_*.glb; the earth mound is grown here. Colour and fine relief come from
base/textures/ground (cliff_rock = ambientCG Rock023, dirt = Ground103, gravel = gravel_* of textures.py; all CC0).
Base colour has no light or shade in it; occlusion is in the R of the orm map, roughness in G."""
import bpy, bmesh, io, json, math, os, struct, subprocess, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ND
from mathutils import noise as MN, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..'); NAT = ROOT + '/styles/modern/realistic/nature'; OUT = NAT + '/bank'; GROUND = ROOT + '/base/textures/ground'
# where each mesh sits in the 1024 atlas: x, y, side
CELLS = {('earth_bank', ''): (0, 0, 512), ('bank_boulder', ''): (512, 0, 512), ('bank_slab', ''): (0, 512, 512), ('bank_shard', ''): (512, 512, 256),
         ('earth_bank', '_mid'): (768, 512, 256), ('bank_boulder', '_mid'): (512, 768, 256), ('bank_slab', '_mid'): (768, 768, 128), ('bank_shard', '_mid'): (896, 768, 128),
         ('earth_bank', '_far'): (768, 896, 128), ('bank_boulder', '_far'): (896, 896, 64), ('bank_slab', '_far'): (960, 896, 64), ('bank_shard', '_far'): (896, 960, 64)}
TRIS = {'bank_boulder': (398, 198, 104), 'bank_slab': (398, 196, 68), 'bank_shard': (300, 140, 24), 'earth_bank': (1200, 400, 100)}

def source(kind):
    """the dense slate stone: positions (y up) and triangles"""
    b = open(f'{NAT}/slate_{kind}.glb', 'rb').read(); l = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + l]); at = 28 + l
    T = {5126: '<f4', 5123: '<u2', 5125: '<u4'}
    def read(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC3': 3}[a['type']]; t = np.dtype(T[a['componentType']]); o = at + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.ndarray((a['count'], n), t, b, o, (v.get('byteStride', t.itemsize * n), t.itemsize)).copy()
    p = j['meshes'][0]['primitives'][0]; return read(p['attributes']['POSITION']).astype(float), read(p['indices']).reshape(-1, 3).astype(int)

def mesh(name, P, F):
    """P is y up (glTF); Blender is z up"""
    me = bpy.data.meshes.new(name); me.from_pydata([(p[0], -p[2], p[1]) for p in P], [], [list(map(int, f)) for f in F]); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def only(*o):
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in o]; bpy.context.view_layer.objects.active = o[-1]

def weld(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.002); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()

def coords(me):
    P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); return P.reshape(-1, 3)
def put(me, P): me.vertices.foreach_set('co', P.ravel()); me.update()

def fbm(P, scale, seed): return np.array([MN.fractal(Vector(p) * scale + Vector((seed * 7.1, seed * 3.3, seed)), 1., 2., 4) for p in P])

def stone_high(kind, P, F, seed):
    o = mesh('hi', P, F); weld(o); only(o)
    d = o.modifiers.new('s', 'SUBSURF'); d.subdivision_type = 'SIMPLE'; d.levels = d.render_levels = 4 if kind != 'shard' else 3; bpy.ops.object.modifier_apply(modifier='s')
    co = coords(o.data); n = np.array([v.normal for v in o.data.vertices]); size = np.ptp(co, axis=0).max()
    # tilted beds: thin ledges, then pitting
    bed = (co @ np.array([.28, -.12, .95])) / (.055 if kind == 'slab' else .085) + .7 * fbm(co, 2.2, seed)
    ledge = np.where(bed % 1 < .18, -1., 0.) + .35 * np.sin(np.floor(bed) * 12.9)
    disp = ledge * .012 * min(1, size) + fbm(co, 9., seed + 1) * .006 * min(1, size + .3)
    disp *= np.clip(co[:, 2] / .06, 0, 1)      # the foot stays where it is
    put(o.data, co + n * disp[:, None]); return o

# ---------- the earth mound: x across 3.2 m, the road side towards +z, 1.0 m high near the back ----------
def outline(a):
    """how far the foot reaches at angle a, 1 = the plain oval"""
    return 1 + .9 * fbm(np.c_[np.cos(a), np.sin(a), np.zeros(a.size)], 1.4, 12).clip(-.15, .15) * .8

def ground(x, z):
    """height of the mound at (x, z); 0 on and outside its outline"""
    p = np.c_[x.ravel(), z.ravel(), np.zeros(x.size)]
    a = np.arctan2(z.ravel() / .95, x.ravel() / 1.62); rho = (np.hypot(x.ravel() / 1.62, z.ravel() / .95) / outline(a)).reshape(x.shape)
    edge = np.clip(1 - rho ** 3.2, 0, 1) ** .75
    front = np.clip((1.0 - z) / 1.45, 0, 1) ** .9; back = np.clip((z + 1.0) / .55, 0, 1) ** .7
    h = 1.16 * edge * np.minimum(front, back)
    gully = np.abs(fbm(np.c_[x.ravel() * 1.5, z.ravel() * .35, np.zeros(x.size)], 1., 8)).reshape(x.shape)
    h *= 1 - .09 * np.clip(1 - gully * 2.5, 0, 1) ** 2
    h += (fbm(p, 2.2, 5).reshape(x.shape) * .065 + fbm(p, 7., 6).reshape(x.shape) * .018) * np.clip(h / .2, 0, 1)
    return np.clip(h, 0, None)

def polar(sectors, rings):
    """rings around the middle, so the outline stays a smooth line however few triangles there are"""
    a = np.arange(sectors) * 2 * math.pi / sectors; rho = (np.arange(1, rings + 1) / rings) ** .85; R = outline(a)
    x = np.r_[0, np.outer(rho, np.cos(a) * 1.62 * R).ravel()]; z = np.r_[0, np.outer(rho, np.sin(a) * .95 * R).ravel()]; P = np.c_[x, ground(x, z), z]
    at = lambda i, k: 1 + i * sectors + k % sectors
    F = [(0, at(0, k + 1), at(0, k)) for k in range(sectors)]
    for i in range(rings - 1):
        for k in range(sectors): F += [(at(i, k), at(i + 1, k + 1), at(i + 1, k)), (at(i, k), at(i, k + 1), at(i + 1, k + 1))]
    return P, np.array(F)

def stones():
    """the stones half sunk in the face, largest first: (x, z, height, radius, turn, number)"""
    rng = np.random.default_rng(31); got = []
    for k in range(120):
        x, z = rng.uniform(-1.3, 1.3), rng.uniform(-.6, .75); r = .022 + .11 * rng.random() ** 2.8; turn = (rng.uniform(.1, .5), rng.uniform(-.3, .3), rng.uniform(0, 6.3))
        h = ground(np.array([x]), np.array([z]))[0]
        if h > .05: got.append((x, z, h, r, turn, k))
    return sorted(got, key=lambda q: -q[3])

def stone(st, detail, name):
    x, z, h, r, turn, k = st
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=r)
    for v in bm.verts: v.co *= 1 + .45 * MN.noise(v.co * (2.2 / r) + Vector((k, 0, 0))); v.co.z *= .7
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); q = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(q)
    q.location = (x, -z, h + r * .05); q.rotation_euler = turn; return q

def earth_high():
    o = mesh('hi', *polar(420, 110)); parts = [o]
    for st in stones(): q = stone(st, 3, 'pebble'); q['stone'] = True; parts.append(q)
    return parts

def earth_low(level):
    o = mesh('lo', *polar(*((58, 8), (30, 5), (18, 3))[level])); parts = [stone(st, 1, 'rock') for st in stones()[:(12, 4, 0)[level]]]
    if parts:
        only(*parts, o); bpy.ops.object.join(); o = bpy.context.object; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o

# ---------- materials for the bake: everything is given off as light, so no shade gets into it ----------
def image(path, colour=True):
    i = bpy.data.images.load(os.path.abspath(path)); i.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'; return i
def material(name, layers, scale, tint, mix_scale=None):
    """one picture box-projected, or two mixed by noise"""
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; N, L = T.nodes, T.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); L.new(em.outputs[0], out.inputs[0]); tc = N.new('ShaderNodeTexCoord'); got = []
    for path in layers:
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,) * 3; L.new(tc.outputs['Object'], mp.inputs[0])
        t = N.new('ShaderNodeTexImage'); t.image = image(path); t.projection = 'BOX'; t.projection_blend = .25; L.new(mp.outputs[0], t.inputs[0]); got.append(t.outputs[0])
    col = got[0]
    if len(got) > 1:
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = mix_scale; nz.inputs['Detail'].default_value = 7; L.new(tc.outputs['Object'], nz.inputs['Vector'])
        rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .46; rp.color_ramp.elements[1].position = .60; L.new(nz.outputs[0], rp.inputs[0])
        mx = N.new('ShaderNodeMixRGB'); L.new(rp.outputs[0], mx.inputs[0]); L.new(got[0], mx.inputs[1]); L.new(got[1], mx.inputs[2]); col = mx.outputs[0]
    mu = N.new('ShaderNodeMixRGB'); mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; mu.inputs[2].default_value = (*tint, 1); L.new(col, mu.inputs[1]); L.new(mu.outputs[0], em.inputs[0]); return m

# ---------- low meshes ----------
def decimated(P, F, tris):
    o = mesh('lo', P, F); weld(o); only(o)
    for _ in range(4):
        have = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if have <= tris: break
        d = o.modifiers.new('d', 'DECIMATE'); d.ratio = tris / have * .999; bpy.ops.object.modifier_apply(modifier='d')
    return o

def low(kind, level, P, F):
    tris = TRIS[kind][level]
    if kind == 'earth_bank': o = earth_low(level)
    else:
        o = decimated(P, F, tris); co = coords(o.data)     # the same box as before
        want = np.c_[P[:, 0], -P[:, 2], P[:, 1]]; lo, hi = co.min(0), co.max(0); co = want.min(0) + (co - lo) / (hi - lo) * np.ptp(want, axis=0); put(o.data, co)
    only(o); bpy.ops.object.shade_smooth()
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces)
    for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(50 if kind == 'earth_bank' else 38))
    bm.to_mesh(o.data); bm.free()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.012); bpy.ops.object.mode_set(mode='OBJECT')
    return o

def bake(lo, his, size, reach):
    sc = bpy.context.scene; m = bpy.data.materials.new('lo'); m.use_nodes = True; lo.data.materials.clear(); lo.data.materials.append(m)
    ti = m.node_tree.nodes.new('ShaderNodeTexImage'); m.node_tree.nodes.active = ti; res = {}
    for key, kw, samples in (('c', dict(type='EMIT'), 4), ('n', dict(type='NORMAL'), 4), ('ao', dict(type='AO'), 64), ('hit', dict(type='EMIT'), 1)):
        I = bpy.data.images.new(key, size, size, alpha=True, float_buffer=True); I.colorspace_settings.name = 'Non-Color'; I.pixels.foreach_set(np.zeros(size * size * 4, np.float32)); ti.image = I; sc.cycles.samples = samples
        if key == 'hit':                                  # which texels belong to an island
            only(lo); white = m.node_tree.nodes.new('ShaderNodeEmission'); out = m.node_tree.nodes['Material Output']; m.node_tree.links.new(white.outputs[0], out.inputs[0])
            bpy.ops.object.bake(use_selected_to_active=False, margin=0, **kw)
        else:
            only(*his, lo); bpy.ops.object.bake(use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 2.2, margin=0, use_clear=False, **kw)
        A = np.empty(size * size * 4, np.float32); I.pixels.foreach_get(A); res[key] = A.reshape(size, size, 4)[::-1].copy(); bpy.data.images.remove(I)
    island = res['hit'][..., 0] > .5; good = island & (res['n'][..., 2] > .55)          # a ray that missed leaves nothing, or a back face
    _, idx = ND.distance_transform_edt(~good, return_indices=True)                     # bleed over misses and margins
    return {k: res[k][..., :3][idx[0], idx[1]] for k in ('c', 'n', 'ao')}

srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)

def write(path, name, o, cell, kind):
    me = o.data; uv = me.uv_layers[0].data; V, P, N, U, I = {}, [], [], [], []; cn = me.corner_normals; x, y, s = cell; pad = 2 if s > 64 else 1
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index]; n = cn[li].vector; u = uv[li].uv; key = (v.index, round(u[0], 5), round(u[1], 5), round(n[0], 2), round(n[1], 2), round(n[2], 2))
            if key not in V:
                V[key] = len(P); P.append((v.co[0], v.co[2], -v.co[1])); N.append((n[0], n[2], -n[1])); U.append(((x + pad + u[0] * (s - 2 * pad)) / 1024, (y + pad + (1 - u[1]) * (s - 2 * pad)) / 1024))
            I.append(V[key])
    P, N, U = np.array(P, '<f4'), np.array(N, '<f4'), np.array(U, '<f4'); P[:, 1] = np.maximum(P[:, 1], 0)
    # weathered as before: light on top, darker towards the earth it stands in (gentler, there is an occlusion map now)
    h = (P[:, 1] / P[:, 1].max()).clip(0, 1); w = np.ones(len(P)) if kind == 'earth_bank' else (.72 + .28 * h) * (.9 + .1 * N[:, 1])
    C = np.round(np.c_[w, w, w, np.ones(len(P))].clip(0, 1) * 255).astype('u1')
    b = b''; vw, ac = [], []
    def add(a, ct, ty, tg, mm=False, norm=False):
        nonlocal b; d = a.tobytes(); vw.append(dict(buffer=0, byteOffset=len(b), byteLength=len(d), target=tg)); b += d + b'\0' * (-len(d) % 4); q = dict(bufferView=len(vw) - 1, componentType=ct, count=len(a), type=ty)
        if mm: q.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        if norm: q['normalized'] = True
        ac.append(q); return len(ac) - 1
    att = dict(POSITION=add(P, 5126, 'VEC3', 34962, True), NORMAL=add(N, 5126, 'VEC3', 34962), TEXCOORD_0=add(U, 5126, 'VEC2', 34962), TEXCOORD_1=add(np.zeros((len(P), 2), '<f4'), 5126, 'VEC2', 34962), COLOR_0=add(C, 5121, 'VEC4', 34962, norm=True))
    ind = add(np.array(I, '<u2'), 5123, 'SCALAR', 34963); ext = dict(EXT_texture_webp=None)
    j = dict(asset=dict(version='2.0', generator='meshmoor bank_pbr'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)], meshes=[dict(name=name, primitives=[dict(attributes=att, indices=ind, material=0)])],
             materials=[dict(name='Bank', doubleSided=False, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1, baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1), occlusionTexture=dict(index=2))],
             images=[dict(uri=f'tex/bank_stone_{q}.webp') for q in ('c', 'n', 'orm')], textures=[dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=i))) for i in range(3)],
             samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], extensionsUsed=['EXT_texture_webp'], extensionsRequired=['EXT_texture_webp'], accessors=ac, bufferViews=vw, buffers=[dict(byteLength=len(b))])
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(b)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(b), 0x004E4942) + b)
    print(name, len(I) // 3, 'triangles,', np.round(np.ptp(P, axis=0), 3).tolist(), flush=True)

def main():
    C = np.zeros((1024, 1024, 3)) + (.45, .43, .40); N = np.zeros((1024, 1024, 3)) + (.5, .5, 1); O = np.zeros((1024, 1024, 3)) + (1, .9, 0); paths = []
    for seed, kind in enumerate(('earth_bank', 'bank_boulder', 'bank_slab', 'bank_shard')):
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.world = bpy.data.worlds.new('w'); sc.world.light_settings.distance = .35
        if kind == 'earth_bank':
            P = F = None; his = earth_high()
            soil = material('soil', [f'{GROUND}/dirt_c.jpg', f'{GROUND}/gravel_1024_c.webp'], 1.1, (1.2, 1.14, 1.04), 2.3); pebble = material('pebble', [f'{GROUND}/cliff_rock_1024_c.webp'], 2.2, (.82, .76, .64))
            for q in his: q.data.materials.clear(); q.data.materials.append(pebble if q.get('stone') else soil)
            reach = .09
        else:
            k = kind[5:]; P, F = source(k); his = [stone_high(k, P, F, seed)]
            his[0].data.materials.append(material('rock', [f'{GROUND}/cliff_rock_1024_c.webp', f'{GROUND}/rock_layered_1024_c.webp'], dict(boulder=.75, slab=1.0, shard=1.7)[k], (.93, .9, .84), 2.6))
            reach = dict(boulder=.09, slab=.07, shard=.03)[k]
        for level, end in enumerate(('', '_mid', '_far')):
            x, y, s = CELLS[(kind, end)]; lo = low(kind, level, P, F); r = bake(lo, his, s, reach * (1, 1.3, 1.9)[level]); pad = 2 if s > 64 else 1; inner = s - 2 * pad
            def cell(a): return np.pad(np.asarray(Image.fromarray((a.clip(0, 1) * 255 + .5).astype('u1')).resize((inner, inner), Image.BOX), float) / 255, ((pad, pad), (pad, pad), (0, 0)), 'edge')
            col = srgb(r['c'].clip(0, 1)); ao = r['ao'].mean(2)
            lum = col @ (.3, .59, .11)
            rough = (.96 - .12 * lum) if kind == 'earth_bank' else (.9 - .2 * lum)
            C[y:y + s, x:x + s] = cell(col); N[y:y + s, x:x + s] = cell(r['n']); O[y:y + s, x:x + s] = cell(np.dstack([ao, rough, np.zeros_like(ao)]))
            path = f'{OUT}/{kind}{end}.glb'; write(path, kind + end, lo, (x, y, s), kind); paths.append(path); bpy.data.objects.remove(lo)
    save = lambda n, a, q, size=1024: Image.fromarray((a.clip(0, 1) * 255 + .5).astype('u1')).resize((size, size), Image.LANCZOS).save(f'{OUT}/tex/bank_stone_{n}.webp', quality=q, method=6)
    save('c', C, 88); save('n', N, 90); save('orm', O, 88, 512)
    for p in paths: subprocess.run([sys.executable, f'{ROOT}/tools/bake.py', p], check=True)

main()
