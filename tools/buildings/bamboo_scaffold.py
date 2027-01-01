"""Hong Kong style bamboo scaffold (GH #499), original procedural model, metres, origin at ground centre.
Tile bamboo_scaffold_bay every 1.5 m along X, then put one bamboo_scaffold_end at the last bay's position.
  python3 tools/buildings/bamboo_scaffold.py      (needs `pip install bpy`), then tools/bake.py on the output"""
import bpy, bmesh, math, os, random
from mathutils import Vector
W, D, H, DECK, PITCH = 1.5, 0.85, 2.0, 1.0, 1.5
R_POST, R_BAR = 0.042, 0.032
LEVELS = (0.15, 0.94, 1.55, 1.9)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'styles', 'modern', 'lowpoly', 'construction')
BAMBOO, NODE, TIE = (0.52, 0.34, 0.10), (0.28, 0.17, 0.05), (0.012, 0.012, 0.014)

def tube(bm, col, a, b, r1, r2, color, sides, caps):
    a, b = Vector(a), Vector(b); q = (b - a).to_track_quat('Z', 'Y')
    ring = lambda p, r: [bm.verts.new(p + q @ Vector((r * math.cos(i * math.tau / sides), r * math.sin(i * math.tau / sides), 0))) for i in range(sides)]
    A, B = ring(a, r1), ring(b, r2)
    faces = [bm.faces.new((A[i], A[(i + 1) % sides], B[(i + 1) % sides], B[i])) for i in range(sides)]
    if caps: faces += [bm.faces.new(A[::-1]), bm.faces.new(B)]
    for f in faces:
        for l in f.loops: l[col] = (*color, 1)

def build(name, part, far):
    random.seed(7)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm = bmesh.new(); col = bm.loops.layers.float_color.new('Color')
    sides = 3 if far else 6
    def pole(a, b, r, nodes=1):
        a, b = Vector(a), Vector(b)
        tube(bm, col, a, b, r * 1.06, r * 0.92, BAMBOO, sides, not far)
        if far: return
        u = (b - a).normalized()
        for i in range(nodes):
            p = a.lerp(b, (i + random.uniform(.3, .7)) / nodes)
            tube(bm, col, p - u * .01, p + u * .01, r * 1.2, r * 1.2, NODE, sides, False)
    def tie(p, axis, r):
        if far: return
        p, ax = Vector(p), Vector(axis)
        tube(bm, col, p - ax * .025, p + ax * .025, r * 1.34, r * 1.34, TIE, sides, False)
    xl, xr, yf, yb = -W / 2, W / 2, -D / 2, D / 2
    def posts(x):
        for y in (yf, yb):
            pole((x, y, 0), (x, y, H + 0.08), R_POST, 4)
            for z in (LEVELS[0], LEVELS[2]): tie((x, y, z), (0, 0, 1), R_POST)
        for z in LEVELS:
            if not far or z in (LEVELS[1], LEVELS[3]): pole((x, yf - .1, z + .035), (x, yb + .1, z + .035), R_BAR)
        pole((x + .05, yf, LEVELS[0]), (x + .05, yb, LEVELS[1]), R_BAR * .9)
        pole((x + .05, yb, LEVELS[1]), (x + .05, yf, LEVELS[3]), R_BAR * .9)
    if part == 'end':
        posts(xr)
        for y, s in ((yf, -1), (yb, 1)):
            for z in LEVELS[1:]: tie((xr - .06, y + s * .06, z), (1, 0, 0), R_BAR)
    else:
        posts(xl)
        for y, s in ((yf, -1), (yb, 1)):
            for z in LEVELS:
                pole((xl - .08, y + s * .06, z), (xr + .08, y + s * .06, z), R_BAR, 3)
                if z != LEVELS[0]: tie((xl + .06, y + s * .06, z), (1, 0, 0), R_BAR)
            yy = y + s * .1
            pole((xl, yy, DECK), (xr, yy, LEVELS[3]), R_BAR * .9, 2); pole((xl, yy, LEVELS[3]), (xr, yy, DECK), R_BAR * .9, 2)
            pole((xl, yy, LEVELS[0]), (xr, yy, LEVELS[1]), R_BAR * .9, 2)
        if far:
            tube(bm, col, (xl, 0, DECK), (xr, 0, DECK), D * .6, D * .6, BAMBOO, 4, False)
            for v in list(bm.verts)[-8:]: v.co.z = DECK + (v.co.z - DECK) * .05
        else:
            n = 8
            for i in range(n):
                y = yf + .09 + (D - .18) * i / (n - 1)
                pole((xl, y, DECK + .025), (xr, y, DECK + .025), .044, 1)
    bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new('bamboo'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .55
    attr = m.node_tree.nodes.new('ShaderNodeVertexColor'); attr.layer_name = 'Color'
    m.node_tree.links.new(attr.outputs['Color'], b.inputs['Base Color'])
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.calc_loop_triangles()
    path = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_texcoords=False)
    print('STATS', name, len(me.loop_triangles), [round(v, 2) for v in o.dimensions])

os.makedirs(OUT, exist_ok=True)
for part in ('bay', 'end'):
    build(f'bamboo_scaffold_{part}', part, False)
    build(f'bamboo_scaffold_{part}_far', part, True)
