"""Hong Kong style bamboo scaffold (GH #499), original procedural models, metres, front = -y here (+z in the GLB).
Everything is placed in the bay's own frame: origin on the ground, middle of a 1.5 x 0.85 m bay.
  bay         every 1.5 m along X, every 2 m up. A bay owns its left frame only ...
  end         ... so the last bay of a run gets one `end` at the same place
  corner      turns the run by 90 degrees: 0.85 x 0.85, origin in its middle, sits 0.75 + 0.425 m after the last bay (no `end` there).
              The next run starts at the corner's back, turned +90 degrees about up; its first bay brings the corner's inner post
  top, top_end, top_corner   guard-rail storey that closes the stack; same plan, put at the height of the next storey
  brace       raking strut, same place as a bay (meets its left frame)
  deck        loose boards to lay on the bamboo deck (1.08 m up), origin under the boards
  net, net_corner   green sheet over the outer face, same place as the bay / corner. No net = leave it out. On a top: scale it 0.55 in height
  construction_fantasy/bamboo_scaffold_fantasy_*   same plan and sizes in jade, with lanterns and pennants
  python3 tools/buildings/bamboo_scaffold.py [part ...]      (needs `pip install bpy`), then tools/bake.py on the output"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector
W, D, H, DECK = 1.5, 0.85, 2.0, 1.0
R_POST, R_BAR = 0.042, 0.032
LEVELS = (0.15, 0.94, 1.55, 1.9)
TOP_H, TOP_LEVELS, TOP_DECK = 1.1, (0.09, 0.6, 1.03), 0.15
SHELF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'styles', 'modern', 'lowpoly')
REAL = dict(bamboo=(0.52, 0.34, 0.10), node=(0.28, 0.17, 0.05), tie=(0.012, 0.012, 0.014))
JADE = dict(bamboo=(0.05, 0.36, 0.25), node=(0.80, 0.50, 0.10), tie=(0.55, 0.03, 0.16))
WOOD = ((0.42, 0.27, 0.13), (0.36, 0.22, 0.10), (0.47, 0.31, 0.16))
NET = (0.02, 0.20, 0.085)
NET_Y = D / 2 + .175            # just outside the diagonals

def tube(bm, col, a, b, r1, r2, color, sides, caps):
    a, b = Vector(a), Vector(b); q = (b - a).to_track_quat('Z', 'Y')
    ring = lambda p, r: [bm.verts.new(p + q @ Vector((r * math.cos(i * math.tau / sides), r * math.sin(i * math.tau / sides), 0))) for i in range(sides)]
    A, B = ring(a, r1), ring(b, r2)
    faces = [bm.faces.new((A[i], A[(i + 1) % sides], B[(i + 1) % sides], B[i])) for i in range(sides)]
    if caps: faces += [bm.faces.new(A[::-1]), bm.faces.new(B)]
    for f in faces:
        for l in f.loops: l[col] = (*color, 1)

class Kit:
    """one mesh being built; material slot 0 is painted by vertex colour, slot 1 glows"""
    def __init__(self, far, pal):
        self.bm = bmesh.new(); self.col = self.bm.loops.layers.float_color.new('Color')
        self.far, self.pal, self.sides = far, pal, 3 if far else 6
    def face(self, pts, color, glow=False):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts]); f.material_index = int(glow)
        for l in f.loops: l[self.col] = (*color, 1)
        return f
    def tube(self, a, b, r1, r2, color, sides=None, caps=True):
        tube(self.bm, self.col, a, b, r1, r2, color, sides or self.sides, caps)
    def pole(self, a, b, r, nodes=1):
        a, b = Vector(a), Vector(b)
        self.tube(a, b, r * 1.06, r * 0.92, self.pal['bamboo'], caps=not self.far)
        if self.far: return
        u = (b - a).normalized()
        for i in range(nodes):
            p = a.lerp(b, (i + random.uniform(.3, .7)) / nodes)
            self.tube(p - u * .01, p + u * .01, r * 1.2, r * 1.2, self.pal['node'], caps=False)
    def tie(self, p, axis, r):
        if self.far: return
        p, ax = Vector(p), Vector(axis)
        self.tube(p - ax * .025, p + ax * .025, r * 1.34, r * 1.34, self.pal['tie'], caps=False)
    def box(self, c, size, color):
        c = Vector(c); x, y, z = (v / 2 for v in size)
        P = [c + Vector((sx * x, sy * y, sz * z)) for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): self.face([P[i] for i in q], color)
    def gem(self, c, r, h, color, sides=6):
        """closed lantern body: six sides, narrow top and bottom"""
        c = Vector(c); ring = lambda k, z: [c + Vector((r * k * math.cos(i * math.tau / sides), r * k * math.sin(i * math.tau / sides), z)) for i in range(sides)]
        R = [ring(.55, -h / 2), ring(1, -h * .2), ring(1, h * .2), ring(.55, h / 2)]
        for A, B in zip(R, R[1:]):
            for i in range(sides): self.face((A[i], A[(i + 1) % sides], B[(i + 1) % sides], B[i]), color, True)
        self.tube(c + Vector((0, 0, h / 2)), c + Vector((0, 0, h / 2 + .03)), r * .62, r * .62, self.pal['node'], sides)
        self.tube(c - Vector((0, 0, h / 2 + .03)), c - Vector((0, 0, h / 2)), r * .62, r * .62, self.pal['node'], sides)

xl, xr, yf, yb = -W / 2, W / 2, -D / 2, D / 2

def frame(k, x, levels, h, top=False, ys=(yf, yb)):
    """posts at x with the bars across the run"""
    for y in ys:
        k.pole((x, y, 0), (x, y, h + (0 if top else 0.08)), R_POST, 2 if top else 4)
        for z in (levels[0], levels[-2]): k.tie((x, y, z), (0, 0, 1), R_POST)
    for z in levels:
        if not k.far or z in (levels[1], levels[-1]): k.pole((x, yf - .1, z + .035), (x, yb + .1, z + .035), R_BAR)
    if not top and len(ys) == 2:
        k.pole((x + .05, yf, LEVELS[0]), (x + .05, yb, LEVELS[1]), R_BAR * .9)
        k.pole((x + .05, yb, LEVELS[1]), (x + .05, yf, LEVELS[3]), R_BAR * .9)

def deck(k, x0, x1, y0, y1, z, n):
    if k.far: return k.box(((x0 + x1) / 2, (y0 + y1) / 2, z + .025), (x1 - x0, y1 - y0, .05), k.pal['bamboo'])
    for i in range(n):
        y = y0 + .045 + (y1 - y0 - .09) * i / (n - 1)
        k.pole((x0, y, z + .025), (x1, y, z + .025), .044, 1)

def part_bay(k):
    frame(k, xl, LEVELS, H)
    for y, s in ((yf, -1), (yb, 1)):
        for z in LEVELS:
            k.pole((xl - .08, y + s * .06, z), (xr + .08, y + s * .06, z), R_BAR, 3)
            if z != LEVELS[0]: k.tie((xl + .06, y + s * .06, z), (1, 0, 0), R_BAR)
        yy = y + s * .1
        k.pole((xl, yy, DECK), (xr, yy, LEVELS[3]), R_BAR * .9, 2); k.pole((xl, yy, LEVELS[3]), (xr, yy, DECK), R_BAR * .9, 2)
        k.pole((xl, yy, LEVELS[0]), (xr, yy, LEVELS[1]), R_BAR * .9, 2)
    if k.far:
        k.tube((xl, 0, DECK), (xr, 0, DECK), D * .6, D * .6, k.pal['bamboo'], 4, False)
        k.bm.verts.ensure_lookup_table()
        for v in list(k.bm.verts)[-8:]: v.co.z = DECK + (v.co.z - DECK) * .05
    else: deck(k, xl, xr, yf + .045, yb - .045, DECK, 8)

def part_end(k):
    frame(k, xr, LEVELS, H)
    for y, s in ((yf, -1), (yb, 1)):
        for z in LEVELS[1:]: k.tie((xr - .06, y + s * .06, z), (1, 0, 0), R_BAR)

def corner(k, levels, h, top):
    c = D / 2
    frame(k, -c, levels, h, top, ys=(-c,))                       # the inner post comes with the next run
    k.pole((c, -c, 0), (c, -c, h + (0 if top else .08)), R_POST, 2 if top else 4)
    for z in (levels[0], levels[-2]): k.tie((c, -c, z), (0, 0, 1), R_POST)
    for z in levels:                                             # outer rails of both runs cross outside the corner post
        k.pole((-c - .08, -c - .06, z), (c + .16, -c - .06, z), R_BAR, 2)
        k.pole((c + .06, -c - .16, z), (c + .06, c + .08, z), R_BAR, 2)
        if z != levels[0]: k.tie((-c + .06, -c - .06, z), (1, 0, 0), R_BAR); k.tie((c + .06, -c + .07, z), (0, 1, 0), R_BAR)
    if not top:
        for z0, z1 in ((LEVELS[0], LEVELS[1]), (DECK, LEVELS[3])):
            k.pole((-c, -c - .1, z0), (c, -c - .1, z1), R_BAR * .9, 1)
            k.pole((c + .1, c, z0), (c + .1, -c, z1), R_BAR * .9, 1)
    deck(k, -c, c, -c + .045, c - .002, TOP_DECK if top else DECK, 9)

def part_corner(k): corner(k, LEVELS, H, False)
def part_top_corner(k): corner(k, TOP_LEVELS, TOP_H, True)

def part_top(k):
    frame(k, xl, TOP_LEVELS, TOP_H, True)
    for y, s in ((yf, -1), (yb, 1)):
        for z in TOP_LEVELS:
            k.pole((xl - .08, y + s * .06, z), (xr + .08, y + s * .06, z), R_BAR, 3)
            if z != TOP_LEVELS[0]: k.tie((xl + .06, y + s * .06, z), (1, 0, 0), R_BAR)
    deck(k, xl, xr, yf + .045, yb - .045, TOP_DECK, 8)

def part_top_end(k):
    frame(k, xr, TOP_LEVELS, TOP_H, True)
    for y, s in ((yf, -1), (yb, 1)):
        for z in TOP_LEVELS[1:]: k.tie((xr - .06, y + s * .06, z), (1, 0, 0), R_BAR)

def part_brace(k):
    x = xl - .075; foot, head = Vector((x, yf - 1.05, 0.03)), Vector((x, yf + .02, LEVELS[3] + .02))
    k.pole(foot, head, R_POST, 5); k.pole((x, foot.y - .12, .15), (x, yf + .12, .15), R_BAR, 3)
    m = foot.lerp(head, .5); k.pole((x - .07, m.y - .1, m.z), (x - .07, yf + .12, m.z), R_BAR, 2)
    u = (head - foot).normalized()
    for t in (.5, .93): k.tie(foot.lerp(head, t), u, R_POST)
    for z in (.15, m.z): k.tie((x if z < .2 else x - .07, yf - .06, z), (0, 1, 0), R_BAR)
    k.box((x, foot.y, .015), (.26, .2, .03), WOOD[1])

def part_deck(k):
    for i, c in enumerate(WOOD): k.box((.004 * (i - 1), (i - 1) * .235, .05), (1.49, .225, .036), c)
    for x in (-.6, .6): k.box((x, 0, .016), (.07, .66, .032), WOOD[1])

def sheet(k, pts, out, mitre=None):
    """two strips of net along a straight line, held by bamboo battens outside; folds are nil at both ends so neighbours meet.
    mitre = index of the end that turns a building corner: its bulge follows the diagonal, so both faces share the edge"""
    out = Vector(out); n = len(pts) - 1; along = (Vector((*pts[-1], 0)) - Vector((*pts[0], 0))).normalized(); size = (Vector(pts[-1]) - Vector(pts[0])).length
    for z0, z1 in ((.03, 1.01), (1.04, 2.02)):
        rows = 1 if k.far else 4; V, C = [], []
        for i in range(rows + 1):
            t = i / rows; row = []; C.append([])
            for j in range(n + 1):
                u = j / n; fold = 0 if k.far else math.sin(u * size * 21 + z0 * 2 + t * .9) * .6 + math.sin(u * size * 9.5 - t * 1.4 + z0 * 5) * .5
                fold *= math.sin(math.pi * u) ** .4 if 0 < u < 1 else 0
                bulge = .035 * math.sin(math.pi * t); q = Vector((*pts[j], z0 + (z1 - z0) * t)) + out * (.03 * fold * (.35 + math.sin(math.pi * t)) + bulge)
                if mitre == j: q += along * (bulge if j else -bulge)
                row.append(k.bm.verts.new(q))
                C[-1].append([v * (1 + .3 * fold) * (.9 + .2 * t) for v in NET])
            V.append(row)
        for i in range(rows):
            for j in range(n):
                f = k.bm.faces.new((V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j])); f.smooth = True
                for l, c in zip(f.loops, (C[i][j], C[i][j + 1], C[i + 1][j + 1], C[i + 1][j])): l[k.col] = (*c, 1)
    p = lambda u, z, d: Vector((*pts[0], z)) + along * u + out * d
    for z in (.09, 1.025, 1.95):
        if not k.far or z == 1.025: k.pole(p(-.05, z, .065), p(size + .05, z, .065), R_BAR * .8, 2)
    for u in (0,) if k.far else (0, size / 2):
        k.pole(p(u, 0, .11), p(u, 2.05, .11), R_BAR * .85, 3)
        for z in (.09, 1.025, 1.95): k.tie(p(u, z, .11), (0, 0, 1), R_BAR)

def part_net(k):
    n = 1 if k.far else 14
    sheet(k, [(xl + W * j / n, -NET_Y) for j in range(n + 1)], (0, -1, 0))

def part_net_corner(k):
    c, e, n = D / 2, NET_Y, 1 if k.far else 9
    sheet(k, [(-c + (e + c) * j / n, -e) for j in range(n + 1)], (0, -1, 0), n)
    sheet(k, [(e, -e + (e + c) * j / n) for j in range(n + 1)], (1, 0, 0), 0)

PINK, GOLD, SKY, LAMP, LEAF = (.75, .06, .25), (.85, .45, .04), (.06, .40, .55), (1, .42, .08), (.38, .72, .08)

def charm(k, name):
    """what makes it a fairy-tale street: lanterns, pennants, living leaves. All inside the plain part's plan except the 0.2 m in front"""
    def lantern(x, y, z, r=.075):
        if not k.far: k.tube((x, y, z), (x, y, z - .1), .006, .006, k.pal['node'], 3, False)
        k.gem((x, y, z - .1 - r * 1.3), r, r * 2.2, LAMP, 3 if k.far else 6)
    def pennants(a, b, n):
        if k.far: return
        a, b = Vector(a), Vector(b)
        for i in range(n):
            p, q = a.lerp(b, (i + .12) / n), a.lerp(b, (i + .88) / n); sag = lambda t: Vector((0, 0, -.16 * t * (1 - t)))
            p += sag((i + .12) / n); q += sag((i + .88) / n)
            k.face((p, q, (p + q) / 2 - Vector((0, 0, .15))), (PINK, GOLD, SKY)[i % 3])
    def leaves(p, n=3):
        if k.far: return
        p = Vector(p)
        for i in range(n):
            a = -math.pi / 2 + (i - (n - 1) / 2) * .9; d = Vector((math.cos(a), math.sin(a), .55)); s = Vector((-math.sin(a), math.cos(a), 0)) * .042
            k.face((p, p + d * .11 + s, p + d * .27 - Vector((0, 0, .04)), p + d * .11 - s), LEAF)
    c, y = D / 2, yf - .13
    if name == 'bay':
        lantern(0, y, LEVELS[3]); pennants((xl, y, LEVELS[2]), (xr, y, LEVELS[2]), 8)
        leaves((xl, yf - .03, 1.25)); leaves((xl, yf - .03, .6)); leaves((xl + .5, yf - .08, LEVELS[1]))
    elif name == 'end': leaves((xr, yf - .03, 1.3)); leaves((xr, yf - .03, .5))
    elif name == 'corner':
        lantern(c + .13, -c - .13, LEVELS[3], .1)
        pennants((-c, y, LEVELS[2]), (c, y, LEVELS[2]), 4); pennants((c + .13, -c, LEVELS[2]), (c + .13, c, LEVELS[2]), 4); leaves((c, -c - .03, .6))
    elif name == 'top':
        pennants((xl, y, TOP_LEVELS[2]), (xr, y, TOP_LEVELS[2]), 8); k.gem((xl, yf, TOP_H + .07), .05, .1, LAMP, 3 if k.far else 6); leaves((xl, yf - .03, .45))
    elif name == 'top_end': k.gem((xr, yf, TOP_H + .07), .05, .1, LAMP, 3 if k.far else 6)
    elif name == 'top_corner':
        k.gem((c, -c, TOP_H + .12), .09, .18, LAMP, 3 if k.far else 6)
        pennants((-c, y, TOP_LEVELS[2]), (c, y, TOP_LEVELS[2]), 4); pennants((c + .13, -c, TOP_LEVELS[2]), (c + .13, c, TOP_LEVELS[2]), 4)

def material(name, glow):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .55
    if glow:
        b.inputs['Base Color'].default_value = (*LAMP, 1); b.inputs['Emission Color'].default_value = (*LAMP, 1); b.inputs['Emission Strength'].default_value = 1
    else:
        attr = m.node_tree.nodes.new('ShaderNodeVertexColor'); attr.layer_name = 'Color'
        m.node_tree.links.new(attr.outputs['Color'], b.inputs['Base Color'])
    return m

def save(k, name, folder, main='bamboo'):
    """write the mesh as <folder>/<name>.glb; the glow slot only exists when something glows"""
    glow = any(f.material_index for f in k.bm.faces)
    k.bm.normal_update(); me = bpy.data.meshes.new(name); k.bm.to_mesh(me); k.bm.free()
    me.materials.append(material(main, False))
    if glow: me.materials.append(material('lantern_glow', True))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.calc_loop_triangles(); os.makedirs(os.path.join(SHELF, folder), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(SHELF, folder, name + '.glb'), export_format='GLB', export_texcoords=False)
    print('STATS', name, len(me.loop_triangles), [round(v, 2) for v in o.dimensions])

def build(part, far, fantasy):
    random.seed(7)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k = Kit(far, JADE if fantasy else REAL); globals()['part_' + part](k)
    if fantasy: charm(k, part)
    save(k, 'bamboo_scaffold_' + ('fantasy_' if fantasy else '') + part + ('_far' if far else ''), 'construction_fantasy' if fantasy else 'construction')

FRAMES = ('bay', 'end', 'corner', 'top', 'top_end', 'top_corner')
PARTS = [(p, False) for p in FRAMES + ('brace', 'deck', 'net', 'net_corner')] + [(p, True) for p in FRAMES]

if __name__ == '__main__':
    want = sys.argv[1:]
    for part, fantasy in PARTS:
        if want and ('fantasy_' if fantasy else '') + part not in want: continue
        for far in (False,) if part in ('deck', 'brace') else (False, True): build(part, far, fantasy)
