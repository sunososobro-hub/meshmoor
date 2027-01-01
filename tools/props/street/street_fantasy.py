"""One-style street furniture, stylised urban fantasy (GH #482, #499 batch 2). Original procedural models, metres, origin on the ground, front = -y here (+z in the GLB).
  barrier          2 m of pedestrian railing, origin in its middle; repeat every 2 m along X. Owns its left post only ...
  barrier_end      ... so a run closes with this post, origin in the post: 1 m after the last barrier's middle
  barrier_corner   quarter circle, radius 1 m, origin in its own left post: put it where the run ends (no `barrier_end` there). It leaves 1 m along X
                   and 1 m to the back, heading back; the next barrier is turned +90 degrees about up, its middle 1 m further. Sharp corner: just turn the next barrier
  streetlight      8 m, one arm to the front. Nodes: streetlight_post, streetlight_head (the lantern, origin at its hook), light (empty, where a lamp goes)
  sign_post        3.5 m support without a sign. Empties mount_left, mount_right under the arms: hang a board up to 0.5 m wide there
  name_sign        2.4 m, two blank blades at a right angle. Nodes face_a, face_b: both sides carry the whole 0..1 UV, 0.80 x 0.18 m (40:9), material sign_face - give it a canvas texture
  bollard          1 m, with two hooks for a chain along X
  tactile_bar, tactile_dot   0.4 x 0.4 m paving, 5 cm thick: the top 1 cm is the relief, so sink it 4 cm to lie flush. Bars run along Y
Each one has a _far version (LOD1).
Files are street_fantasy/fantasy_<name>.glb.
  python3 tools/props/street/street_fantasy.py [name ...]      (needs `pip install bpy`), then tools/bake.py on the output"""
import bpy, math, os, sys
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'buildings'))
from bamboo_scaffold import Kit, SHELF, material

TEAL, PALE, BRONZE, IRON = (.045, .135, .130), (.095, .225, .205), (.290, .140, .048), (.050, .068, .082)
GLOW, CREAM, CLAY, CLAY_HI = (1, .50, .12), (.74, .68, .54), (.52, .285, .055), (.68, .40, .095)
shade = lambda c, v: tuple(x * v for x in c)
V = Vector

def lathe(k, prof, colors, sides=8, at=(0, 0), top=True):
    """polygonal column: prof = [(radius, z)...], one colour per band; a flat side faces the front"""
    ring = lambda r, z: [V((at[0] + r * math.cos((i + .5) * math.tau / sides), at[1] + r * math.sin((i + .5) * math.tau / sides), z)) for i in range(sides)]
    for (a, c) in zip(zip(prof, prof[1:]), colors):
        (r1, z1), (r2, z2) = a; A, B = ring(r1, z1), ring(max(r2, 1e-5), z2)
        for i in range(sides):
            j = (i + 1) % sides
            k.face((A[i], A[j], B[j], B[i]) if r2 > 0 else (A[i], A[j], V((at[0], at[1], z2))), c)
    if top and prof[-1][0] > 0: k.face(ring(*prof[-1]), colors[-1])

def sweep(k, pts, r, color, n=3, side=(0, 1, 0), caps=False):
    """bent iron: one skin through all points, so bends have no gaps. side = across the plane it bends in"""
    pts, side, R = [V(p) for p in pts], V(side).normalized(), []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); u = side.cross(t).normalized(); s = t.cross(u)
        rr = r[i] if isinstance(r, (list, tuple)) else r
        R.append([p + (u * math.cos(a) + s * math.sin(a)) * rr for a in ((j + .5) * math.tau / n for j in range(n))])
    for A, B in zip(R, R[1:]):
        for j in range(n): k.face((A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]), color)
    if caps: k.face(R[0][::-1], color); k.face(R[-1], color)

def arc(c, r0, r1, a0, a1, n):
    """spiral in a plane: [(u, z)...], angles in degrees"""
    return [(c[0] + (r0 + (r1 - r0) * i / n) * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + (r0 + (r1 - r0) * i / n) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

# ---- railing
def post(k, x=0, y=0):
    def sq(h1, z1, h2, z2, c, cap=False):
        A, B = [[V((x + a * h, y + b * h, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for h, z in ((h1, z1), (h2, z2))]
        for i in range(4): k.face((A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]), c)
        if cap: k.face(B, c)
    if k.far: sq(.115, 0, .115, .20, TEAL); sq(.115, .20, .088, .235, PALE); sq(.088, .235, .088, .86, TEAL); sq(.088, .86, .118, .97, BRONZE); sq(.118, .97, .035, 1.1, PALE, True); return
    sq(.115, 0, .115, .20, TEAL); sq(.115, .20, .088, .235, PALE)
    sq(.082, .235, .082, .86, TEAL)
    for a, b in ((0, -1), (1, 0), (0, 1), (-1, 0)):          # raised bronze panel on each side
        o, t, w, zz = V((x + a * .088, y + b * .088, 0)), V((-b, a, 0)), .045, (.29, .80)
        k.face([o + t * s * w + V((0, 0, z)) for s, z in ((-1, zz[0]), (1, zz[0]), (1, zz[1]), (-1, zz[1]))], BRONZE)
    sq(.082, .86, .108, .895, BRONZE); sq(.108, .895, .108, .93, BRONZE); sq(.108, .93, .088, .945, PALE)
    sq(.088, .945, .118, .985, TEAL); sq(.118, .985, .118, 1.03, PALE); sq(.118, 1.03, .035, 1.1, PALE, True)

def panel(k, at, length, cells, steps=1):
    """ironwork between two posts, drawn flat as (s, z) and laid along `at`"""
    a0, a1 = .08, length - .08; line = lambda z: [at(a0 + (a1 - a0) * i / steps, z) for i in range(steps + 1)]
    up = (0, 0, 1)
    sweep(k, line(.985), .034, PALE, 3 if k.far else 4, up); sweep(k, line(.165), .026, TEAL, 3 if k.far else 4, up)
    if not k.far: sweep(k, line(.83), .018, TEAL, 4, up)
    w = (a1 - a0) / cells
    def iron(P, r=.013):
        m = P[len(P) // 2][0]; d = at(m + .01, 0) - at(m - .01, 0); sweep(k, [at(*p) for p in P], r, IRON, 3, V((0, 0, 1)).cross(d))
    for i in range(cells):
        c = a0 + (i + .5) * w
        if k.far:
            iron([(c, .16), (c, .97)], .022); continue
        if i: iron([(a0 + i * w, .16), (a0 + i * w, .83)], .011)
        if i % 2 == 0:                                          # lens with a curl on top
            for s in (-1, 1): iron([(c, .17), (c + s * w * .27, .32), (c + s * w * .37, .50), (c + s * w * .27, .68), (c, .82)])
            iron([(c, .40), (c + w * .14, .49), (c, .58), (c - w * .14, .49), (c, .40)], .010)
        else:                                                   # two scrolls back to back
            for s in (-1, 1): iron([(c + s * (u), z) for u, z in ((w * .07, .17), (w * .08, .46), (w * .13, .62), (w * .24, .71), (w * .36, .69), (w * .38, .60), (w * .29, .56))])
        iron(arc((c, .905), .054, .054, 90, 450, 6), .010)

def barrier(k):
    post(k, -1); panel(k, lambda s, z: V((s - 1, 0, z)), 2.0, 5 if not k.far else 6)
def barrier_end(k): post(k)
def barrier_corner(k):
    post(k); panel(k, lambda s, z: V((math.sin(s), 1 - math.cos(s), z)), math.pi / 2, 4 if not k.far else 5, 3 if k.far else 6)

# ---- columns
def spear(k, z, s, color=BRONZE, sides=6):
    if k.far: lathe(k, [(.05 * s, z), (.085 * s, z + .2 * s), (0, z + .5 * s)], [color] * 2, 4); return
    lathe(k, [(.05 * s, z), (.085 * s, z + .05 * s), (.04 * s, z + .11 * s), (.085 * s, z + .22 * s), (0, z + .5 * s)], [color] * 4, sides)

def bracket(k, sgn, x0, z0, x1, drop, axis, r=.022):
    """scrolled iron under an arm, from the column to the arm"""
    put = lambda P: [V((sgn * u, 0, z)) if axis == 'x' else V((0, sgn * u, z)) for u, z in P]; side = (0, 1, 0) if axis == 'x' else (1, 0, 0)
    w = x1 - x0
    sweep(k, put([(x0, z0 - drop), (x0 + w * .18, z0 - drop * .52), (x0 + w * .5, z0 - drop * .2), (x1, z0)]), r, IRON, 3 if k.far else 4, side)
    if k.far: return
    sweep(k, put(arc((x0 + w * .22, z0 - drop * .22), drop * .19, drop * .08, -60, 240, 6)), r * .7, IRON, 3, side)
    sweep(k, put(arc((x0 + w * .62, z0 - drop * .30), drop * .17, drop * .07, 120, -190, 6)), r * .7, BRONZE, 3, side)

def streetlight(k):
    n = 5 if k.far else 8
    if k.far:
        lathe(k, [(.44, 0), (.42, .36), (.29, .5), (.20, 1.75), (.20, 2.5), (.095, 2.75), (.075, 7.45)], [TEAL, BRONZE, TEAL, BRONZE, BRONZE, TEAL], n, top=False)
    else:
        lathe(k, [(.46, 0), (.46, .26), (.40, .36), (.40, .46), (.32, .54), (.22, 1.55), (.28, 1.62), (.28, 1.74), (.19, 1.84), (.23, 2.15), (.15, 2.62), (.19, 2.68), (.19, 2.80), (.105, 2.88),
                  (.095, 5.05), (.14, 5.09), (.14, 5.19), (.09, 5.23), (.08, 7.0), (.125, 7.05), (.125, 7.17), (.075, 7.22), (.075, 7.45), (.12, 7.5), (.12, 7.56)],
              [TEAL, PALE, TEAL, BRONZE, TEAL, BRONZE, BRONZE, BRONZE, BRONZE, BRONZE, BRONZE, BRONZE, BRONZE, TEAL, BRONZE, BRONZE, BRONZE, TEAL, BRONZE, BRONZE, BRONZE, TEAL, BRONZE, BRONZE], n)
        for i in range(8):                                      # ribs up the flared foot
            a = i * math.tau / 8; d = V((math.cos(a), math.sin(a), 0)); t = V((-d.y, d.x, 0)) * .035
            p, q = d * (.32 * .924 + .008) + V((0, 0, .60)), d * (.22 * .924 + .012) + V((0, 0, 1.50)); k.face((p - t, p + t, q + t * .7, q - t * .7), BRONZE)
    spear(k, 7.55 if not k.far else 7.45, .9 if not k.far else 1.1)
    top, tip = 7.10, 1.45
    sweep(k, [(0, -.05, top), (0, -tip + .16, top)] + ([] if k.far else [(0, -u, z) for u, z in arc((tip - .16, top + .13), .13, .05, -90, 200, 7)]), .035 if k.far else .032, IRON, 3 if k.far else 5, (1, 0, 0))
    bracket(k, -1, .08, top, 1.0, .95, 'y', .026)
    k.split('streetlight_head', HOOK, lambda: lantern(k))

HOOK = (0, -1.27, 7.08)
def lantern(k):
    """hangs from (0, 0, 0)"""
    n = 4 if k.far else 6
    if k.far:
        lathe(k, [(.03, -.16), (.40, -.50)][::-1], [TEAL], n, top=False); glass(k, n, .35, -.50, .19, -1.18); lathe(k, [(0.001, -1.34), (.21, -1.18)], [BRONZE], n, top=False); k.tube((0, 0, 0), (0, 0, -.2), .025, .025, IRON, 3, False); return
    sweep(k, [(u, 0, z) for u, z in arc((0, -.055), .055, .055, 90, 450, 6)], .014, IRON, 3, (0, 1, 0))
    lathe(k, [(.43, -.56), (.43, -.51), (.17, -.28), (.19, -.26), (.07, -.15), (.03, -.10)], [BRONZE, TEAL, BRONZE, PALE, BRONZE], n)
    lathe(k, [(.001, -.56), (.43, -.56)], [BRONZE], n, top=False)
    glass(k, n, .345, -.56, .20, -1.20)
    for i in range(n):
        a = (i + .5) * math.tau / n; d = V((math.cos(a), math.sin(a), 0)); k.tube(d * .205 + V((0, 0, -1.20)), d * .36 + V((0, 0, -.56)), .022, .022, IRON, 3, False)
    lathe(k, [(.001, -1.46), (.05, -1.40), (.03, -1.34), (.14, -1.27), (.24, -1.24), (.24, -1.19), (.19, -1.19)], [BRONZE, BRONZE, BRONZE, TEAL, BRONZE, BRONZE], n)
def glass(k, n, r1, z1, r2, z2):
    P = [[V((r * math.cos((i + .5) * math.tau / n), r * math.sin((i + .5) * math.tau / n), z)) for i in range(n)] for r, z in ((r2, z2), (r1, z1))]
    for i in range(n): k.face((P[0][i], P[0][(i + 1) % n], P[1][(i + 1) % n], P[1][i]), GLOW, True)

def sign_post(k):
    n = 5 if k.far else 8
    if k.far: lathe(k, [(.28, 0), (.26, .22), (.17, .32), (.12, 1.1), (.06, 1.2), (.05, 2.98)], [TEAL, BRONZE, IRON, BRONZE, TEAL], n, top=False)
    else:
        lathe(k, [(.28, 0), (.28, .17), (.235, .24), (.235, .30), (.19, .35), (.13, .95), (.165, 1.0), (.165, 1.07), (.085, 1.15), (.085, 1.21), (.062, 1.25), (.055, 2.52), (.085, 2.55), (.085, 2.62), (.055, 2.65), (.055, 2.93), (.10, 2.98), (.10, 3.05), (.05, 3.1)],
              [TEAL, PALE, IRON, BRONZE, IRON, IRON, PALE, IRON, BRONZE, BRONZE, TEAL, BRONZE, BRONZE, BRONZE, TEAL, BRONZE, BRONZE, BRONZE], n)
        for s in (-1, 1): sweep(k, [(s * u, 0, z) for u, z in ((.03, 3.20), (.10, 3.17), (.13, 3.24), (.09, 3.27))], .018, BRONZE, 3)      # the two leaves of the finial
    spear(k, 3.08 if not k.far else 2.95, .84 if not k.far else 1.1)
    z = 2.80
    sweep(k, [(-.98, 0, z), (.98, 0, z)], .024, IRON, 3 if k.far else 5)
    for s in (-1, 1):
        if not k.far: sweep(k, [(s * .96, 0, z), (s * .99, 0, z), (s * 1.10, 0, z)], [.024, .05, .002], BRONZE, 4)
        bracket(k, s, .055, z, .44, .46, 'x', .018)
    k.empty('mount_left', (-.70, 0, z - .024)); k.empty('mount_right', (.70, 0, z - .024))

def name_sign(k):
    n = 5 if k.far else 8; z, h, x0, x1 = 1.90, .26, .045, .945
    if k.far: lathe(k, [(.15, 0), (.10, .55), (.045, .65), (.038, 2.15)], [TEAL, BRONZE, IRON], n, top=False)
    else:
        lathe(k, [(.16, 0), (.16, .09), (.115, .14), (.095, .50), (.125, .53), (.125, .60), (.05, .66), (.042, 1.68), (.068, 1.70), (.068, 1.75), (.045, 1.77), (.045, 2.06), (.068, 2.08), (.068, 2.13), (.04, 2.15), (.04, 2.18)],
              [BRONZE, BRONZE, TEAL, BRONZE, BRONZE, BRONZE, IRON, BRONZE, BRONZE, BRONZE, IRON, BRONZE, BRONZE, BRONZE, IRON], n)
    spear(k, 2.16 if not k.far else 2.12, .48 if not k.far else .56)
    for name, axis in (('face_a', 'x'), ('face_b', 'y')):
        put = (lambda u, v, w: V((u, v, w))) if axis == 'x' else (lambda u, v, w: V((v, -u, w)))
        c, t, b = (x0 + x1) / 2, .018, .03                      # chamfered board
        O = [(x0, -h / 2), (x1 - b, -h / 2), (x1, -h / 2 + b), (x1, h / 2 - b), (x1 - b, h / 2), (x0, h / 2)]
        F, B = [put(u, -t, z + w) for u, w in O], [put(u, t, z + w) for u, w in O]
        k.face(F, TEAL); k.face(B[::-1], TEAL)
        for i in range(6): k.face((F[(i + 1) % 6], F[i], B[i], B[(i + 1) % 6]), PALE)
        if not k.far:                                           # scroll on top of the board
            d = (0, 1, 0) if axis == 'x' else (1, 0, 0); q = lambda P: [put(u, 0, w) for u, w in P]
            sweep(k, q([(.04, 2.19), (.20, 2.17), (.42, 2.07), (.66, 2.045)] + arc((.70, 2.10), .055, .025, -80, 200, 5)), .014, IRON, 4, d)
            sweep(k, q(arc((.17, 2.09), .045, .02, 200, -90, 5)), .010, BRONZE, 3, d)
        def faces():
            e = t + (.004 if not k.far else .006); u0, u1, w = c - .40, c + .40, .09
            k.sheet([put(u0, -e, z - w), put(u1, -e, z - w), put(u1, -e, z + w), put(u0, -e, z + w)])
            k.sheet([put(u1, e, z - w), put(u0, e, z - w), put(u0, e, z + w), put(u1, e, z + w)])
        k.split(name, (0, 0, 0), faces, 'sign_face')

def bollard(k):
    if k.far: lathe(k, [(.24, 0), (.24, .17), (.165, .24), (.14, .74), (.18, .78), (.18, .85), (.10, .95), (0, 1.0)], [TEAL, BRONZE, TEAL, BRONZE, BRONZE, PALE, PALE], 5); return
    lathe(k, [(.25, 0), (.25, .13), (.215, .17), (.215, .22), (.178, .26), (.142, .71), (.185, .75), (.185, .82), (.150, .845), (.125, .90), (.065, .945), (.04, .95), (.048, .972), (.03, .994), (0, 1.0)],
          [TEAL, PALE, BRONZE, BRONZE, TEAL, BRONZE, BRONZE, BRONZE, TEAL, PALE, BRONZE, BRONZE, BRONZE, BRONZE], 8)
    for s in (-1, 1):
        k.tube((s * .13, 0, .60), (s * .185, 0, .60), .042, .034, BRONZE, 6)
        sweep(k, [(s * u, 0, z) for u, z in ((.17, .60), (.225, .595), (.25, .55), (.235, .49), (.25, .44), (.29, .425), (.325, .45), (.33, .50))], [.02, .02, .018, .017, .017, .016, .015, .010], IRON, 4, caps=True)

# ---- paving
def slab(k):
    h, t = .2, .04; P = [[V((x * h, y * h, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (0, t)]
    k.face(P[1], CLAY)
    for i in range(4): k.face((P[0][i], P[0][(i + 1) % 4], P[1][(i + 1) % 4], P[1][i]), shade(CLAY, .62))
def bump(k, pts, inset):
    c = sum(pts, V()) / len(pts); up = V((0, 0, .05)); top = [V((c.x + (p.x - c.x) * inset[0], c.y + (p.y - c.y) * inset[1], 0)) + up for p in pts]; low = [p + V((0, 0, .04)) for p in pts]
    if not k.far:
        for i in range(len(pts)): j = (i + 1) % len(pts); k.face((low[i], low[j], top[j], top[i]), shade(CLAY, .85))
    k.face(top if not k.far else [p - V((0, 0, .006)) for p in top], CLAY_HI)
def tactile_bar(k):
    slab(k)
    for i in range(4):
        x = -.15 + i * .1; w, l = .022, .182
        bump(k, [V((x - w, -l, 0)), V((x, -l - .010, 0)), V((x + w, -l, 0)), V((x + w, l, 0)), V((x, l + .010, 0)), V((x - w, l, 0))] if not k.far else [V((x - w, -l, 0)), V((x + w, -l, 0)), V((x + w, l, 0)), V((x - w, l, 0))], (.62, .96))
def tactile_dot(k):
    slab(k); n, r = (4, .024) if k.far else (5, .025)
    for i in range(25): x, y = (i % 5 - 2) * .08, (i // 5 - 2) * .08; bump(k, [V((x + r * math.cos((j + .5) * math.tau / n), y + r * math.sin((j + .5) * math.tau / n), 0)) for j in range(n)], (.62, .62))

# ---- output
class Set(Kit):
    """a Kit that can also put pieces in their own node, add empties, and make blank sign faces"""
    def __init__(self, far): super().__init__(far, {}); self.nodes, self.empties = [], []
    def split(self, name, at, draw, main=None):
        keep = self.bm, self.col; fresh = Kit(self.far, {}); self.bm, self.col = fresh.bm, fresh.col
        draw(); self.nodes.append((name, self.bm, V(at), main)); self.bm, self.col = keep
    def empty(self, name, at): self.empties.append((name, V(at)))
    def sheet(self, pts):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts]); uv = self.bm.loops.layers.uv.verify()
        for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = c

def settle(bm, height):
    """darker near the ground, so it sits on the street instead of floating"""
    col = bm.loops.layers.float_color['Color']
    for f in bm.faces:
        for l in f.loops: v = .62 + .38 * min(1, l.vert.co.z / height); l[col] = (*[x * v for x in l[col][:3]], 1)

def build(f, far):
    bpy.ops.wm.read_factory_settings(use_empty=True); k = Set(far); f(k); paving = f in (tactile_bar, tactile_dot)
    if not paving: settle(k.bm, .45)
    mats = {}
    def mat(n):
        if n not in mats:
            mats[n] = m = material(n, n == 'lantern_glow')
            if n == 'sign_face':
                m.node_tree.links.clear(); b = m.node_tree.nodes['Principled BSDF']; out = next(x for x in m.node_tree.nodes if x.type == 'OUTPUT_MATERIAL'); m.node_tree.links.new(b.outputs[0], out.inputs[0]); b.inputs['Base Color'].default_value = (*CREAM, 1)
            if n == 'paving': m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .85
        return mats[n]
    name = 'fantasy_' + f.__name__; tris = 0
    if f is streetlight: k.empty('light', V(HOOK) - V((0, 0, .88)))
    for node, bm, at, main in [(name if f is not streetlight else 'streetlight_post', k.bm, V(), 'paving' if paving else 'painted_iron')] + [(a, b, c, d or 'painted_iron') for a, b, c, d in k.nodes]:
        glow = any(x.material_index for x in bm.faces)
        bm.normal_update(); me = bpy.data.meshes.new(node); bm.to_mesh(me); bm.free(); me.materials.append(mat(main))
        if main == 'sign_face': me.color_attributes.remove(me.color_attributes['Color'])
        if glow: me.materials.append(mat('lantern_glow'))
        o = bpy.data.objects.new(node, me); o.location = at; bpy.context.scene.collection.objects.link(o); me.calc_loop_triangles(); tris += len(me.loop_triangles)
    for n, at in k.empties: o = bpy.data.objects.new(n, None); o.location = at; bpy.context.scene.collection.objects.link(o)
    out = os.path.join(SHELF, 'street_fantasy'); os.makedirs(out, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + ('_far' if far else '') + '.glb'), export_format='GLB')
    print('STATS', name, 'far' if far else '', tris)

THINGS = (barrier, barrier_end, barrier_corner, streetlight, sign_post, name_sign, bollard, tactile_bar, tactile_dot)
if __name__ == '__main__':
    for f in THINGS:
        if sys.argv[1:] and f.__name__ not in sys.argv[1:]: continue
        for far in (False, True): build(f, far)
