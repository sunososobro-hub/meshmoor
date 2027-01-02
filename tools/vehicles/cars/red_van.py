"""Red cab-over van with a cream roof (GH #558 batch 1). Original procedural model: no real make, no badge, no lettering.
Metres, origin on the ground in the middle, front = +z, x = the car's left. All numbers below are in that (glTF) frame; B() turns them for Blender.
  red_van      hollow shell you can look through. Nodes:
               body, glass (see-through), glow_head, glow_tail, glow_cabin (lit faces, one material each, emissive only: set emissive to 0 to switch off),
               wheel_fl, wheel_fr, wheel_rl, wheel_rr (origin on the axle, turn about x; the front ones steer about y),
               interior (seats, dashboard: hide it when a game brings its own cockpit), plates (two blank plates, UV 0..1 on each),
               light_1 .. light_4 (empty nodes, -Z is where a spot shines; numbers in `extras`, same as `lights` in index.json)
  red_van_far  one opaque shape plus glow_head and glow_tail, no light nodes
How the shell is made: three curves over the height (half width, nose, tail) give every outline a place in space; sides, nose and tail are flat drawings
with holes, cut along the same rows, so the corner strips between them meet without a gap. The lining is the same drawing, 4 cm further in.
  python3 tools/vehicles/cars/red_van.py [out folder]      (needs `pip install bpy`), then tools/bake.py on the output"""
import bpy, math, os, random, sys
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..'))
from base import glb
SHELF = os.path.join(HERE, '..', '..', '..', 'styles', 'modern', 'lowpoly', 'vehicles')
B = lambda p: (p[0], -p[2], p[1])
V = Vector

def rgb(h): return tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))
RED, CREAM, DUST = rgb('9C2629'), rgb('E9E1CC'), rgb('94775A')
RUBBER, TRIM, DARK, SILVER, STEEL = rgb('26272A'), rgb('3A3B3D'), rgb('17181A'), rgb('B9B5AB'), rgb('A3A5A4')
LINING, FLOOR, SEAT, SEAT2, DASH = rgb('8C857A'), rgb('4A4641'), rgb('86654A'), rgb('6E523C'), rgb('3D3B39')
AMBER, WHITE, PLATE, LINE = rgb('E8892B'), rgb('DAD6CC'), rgb('E6E4DC'), rgb('4A1416')
mix = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))
shade = lambda c, k: tuple(x * k for x in c)

def line(*P):
    """piecewise straight curve through (x, y) points"""
    def f(x):
        for (a, c), (b, d) in zip(P, P[1:]):
            if x <= b: return c + (d - c) * (x - a) / (b - a)
        return P[-1][1]
    return f
ROWS = (.40, .47, .60, .74, .96, 1.13, 1.145, 1.20, 1.88)
WIDE = line((.40, .842), (.47, .862), (.60, .870), (1.13, .870), (1.145, .853), (1.88, .735))
NOSE = line((.40, 1.90), (.47, 1.945), (.60, 1.975), (.74, 1.98), (.96, 1.965), (1.20, 1.69), (1.88, 1.25))
TAIL = line((.40, -2.20), (.47, -2.235), (.60, -2.25), (1.13, -2.25), (1.145, -2.235), (1.88, -2.12))
FX, FZ = line((.96, .14), (1.20, .060), (1.88, .060)), line((.96, .13), (1.20, .12), (1.88, .12))      # front corner, across and along
RX, RZ, BOW_F, BOW_R = .11, .10, .05, .03

def nose(x, y, i=0): return NOSE(y) - BOW_F * (x / .87) ** 2 - i
def tail(x, y, i=0): return TAIL(y) + BOW_R * (x / .87) ** 2 + i
def front_x(y): return WIDE(y) - FX(y)
def rear_x(y): return WIDE(y) - RX
def side_f(y): return nose(front_x(y), y) - FZ(y)
def side_r(y): return tail(rear_x(y), y) + RZ

class Part:
    """faces with their own corners and colours; welded and smoothed when it becomes an object"""
    def __init__(s, name, mat='van_paint'): s.name, s.mat, s.F, s.C, s.U = name, mat, [], [], []; s.paint = mat.endswith('_paint')     # paint: the corner colours are stored
    def face(s, pts, color=(1, 1, 1), uv=None):
        s.F.append([V(p) for p in pts]); s.C.append([color(p) for p in s.F[-1]] if callable(color) else [color] * len(pts) if isinstance(color[0], (int, float)) else list(color)); s.U.append(uv)
    def strip(s, P, Q, color, close=False):
        """quads between two rows; P goes to the right when Q is above and you look at the front"""
        n = len(P)
        for i in range(n if close else n - 1): j = (i + 1) % n; s.face((P[i], P[j], Q[j], Q[i]), color)
    def box(s, c, size, color, bevel=0, skip='', turn=0):
        """block, edges cut off by `bevel`; skip: sides left out (x X y Y z Z, capital = plus side); turn: lean about x in degrees"""
        h = [v / 2 for v in size]; b = min(bevel, min(h) * .9); ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        def at(p): x, y, z = p; return (c[0] + x, c[1] + y * ca - z * sa, c[2] + y * sa + z * ca)
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for sg in (-1, 1):
                if 'xyz'[ax] in skip and sg < 0 or 'XYZ'[ax] in skip and sg > 0: continue
                Q = []
                for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1)): p = [0, 0, 0]; p[ax] = sg * h[ax]; p[u] = a * (h[u] - b); p[v] = d * (h[v] - b); Q.append(at(p))
                s.face(Q if sg > 0 else Q[::-1], color)
        if not b: return
        for ax in range(3):                                  # 12 edges
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for a in (-1, 1):
                for d in (-1, 1):
                    if any(('xyz'[k] if q < 0 else 'XYZ'[k]) in skip for k, q in ((u, a), (v, d))): continue
                    def q(e, first): p = [0, 0, 0]; p[ax] = e * (h[ax] - b); p[u] = a * (h[u] - (0 if first else b)); p[v] = d * (h[v] - (b if first else 0)); return at(p)
                    Q = [q(-1, True), q(1, True), q(1, False), q(-1, False)]; s.face(Q if a * d < 0 else Q[::-1], color)
        for x in (-1, 1):                                    # 8 corners
            for y in (-1, 1):
                for z in (-1, 1):
                    if any(t in skip for t in ('xX'[x > 0], 'yY'[y > 0], 'zZ'[z > 0])): continue
                    Q = [at((x * (h[0] - (b if k != 0 else 0)), y * (h[1] - (b if k != 1 else 0)), z * (h[2] - (b if k != 2 else 0)))) for k in range(3)]; s.face(Q if x * y * z > 0 else Q[::-1], color)
    def rod(s, P, r, color, n=5, caps=False):
        R = []; P = [V(p) for p in P]
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); u = t.cross(V((0, 1, 0)) if abs(t.y) < .9 else V((1, 0, 0))).normalized(); w = t.cross(u)
            R.append([p + (u * math.cos(a) + w * math.sin(a)) * r for a in (k * math.tau / n for k in range(n))])
        for a, b in zip(R, R[1:]): s.strip(a, b, color, True)
        if caps: s.face(R[0][::-1], color); s.face(R[-1], color)
    def lathe(s, prof, colors, n, out=1, at=(0, 0, 0), phase=0):
        """turned about x: prof = [(radius, x)], from the inner side over the tread to the outer side; out = -1 mirrors it for the right side"""
        def ring(r, x): return [(at[0] + x * out, at[1] + r * math.cos(a), at[2] + r * math.sin(a)) for a in ((k + phase) * math.tau / n for k in range(n))]
        for (r1, x1), (r2, x2), c in zip(prof, prof[1:], colors):
            P, Q = ring(r1, x1), ring(r2, x2)
            for i in range(n):
                j = (i + 1) % n; f = (P[i], P[j], Q[j], Q[i]) if r1 > 1e-5 and r2 > 1e-5 else (P[i], P[j], (at[0] + x2 * out, at[1], at[2])) if r1 > 1e-5 else ((at[0] + x1 * out, at[1], at[2]), Q[j], Q[i])
                s.face(f[::-1] if out < 0 else f, c)
    def object(s, mats, smooth=32, at=(0, 0, 0)):
        vs, fs, cs, us = [], [], [], []
        for f, c, u in zip(s.F, s.C, s.U): fs.append(range(len(vs), len(vs) + len(f))); vs += [B(p - V(at)) for p in f]; cs += c; us += u or [(0, 0)] * len(f)
        me = bpy.data.meshes.new(s.name); me.from_pydata(vs, [], fs)
        if s.paint: col = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER'); col.data.foreach_set('color', [x for c in cs for x in (*c, 1)])
        if any(s.U): uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [x for u in us for x in u])
        import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:]); bm.to_mesh(me); bm.free()
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(smooth)); me.materials.append(mats(s.mat))
        o = bpy.data.objects.new(s.name, me); o.location = B(at); bpy.context.scene.collection.objects.link(o); return len(me.polygons)

# ---------- flat drawings
def inside(p, P):
    c = False
    for (x1, y1), (x2, y2) in zip(P, P[1:] + P[:1]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1: c = not c
    return c
def fill(part, outline, holes, rows, fn, color, cols=(), flip=False):
    """triangles of a drawing (u, v) with holes, cut along rows and cols, each corner put in space by fn"""
    vs, es = [], []
    for P in (outline, *holes): n = len(vs); vs += [V(p) for p in P]; es += [(n + i, n + (i + 1) % len(P)) for i in range(len(P))]
    u0, u1 = min(p[0] for p in outline) - .1, max(p[0] for p in outline) + .1; v0, v1 = min(p[1] for p in outline), max(p[1] for p in outline)
    for r in rows:
        if v0 + 1e-4 < r < v1 - 1e-4: n = len(vs); vs += [V((u0, r)), V((u1, r))]; es.append((n, n + 1))
    for c in cols: n = len(vs); vs += [V((c, v0 - .1)), V((c, v1 + .1))]; es.append((n, n + 1))
    co, _, F, *_ = delaunay_2d_cdt(vs, es, [], 0, 1e-5)
    for f in F:
        m = sum((co[i] for i in f), V((0, 0))) / 3; area = (co[f[1]] - co[f[0]]).cross(co[f[2]] - co[f[0]])
        if abs(area) < 1e-8 or not inside(m, outline) or any(inside(m, h) for h in holes): continue
        P = [fn(*co[i]) for i in (f if (area > 0) != flip else f[::-1])]; part.face(P, color)
def soft(P, r, n=2):
    """round the corners of an outline"""
    out = []
    for i, p in enumerate(P):
        a, p, b = V(P[i - 1]), V(p), V(P[(i + 1) % len(P)]); q, s = p + (a - p).normalized() * r, p + (b - p).normalized() * r
        for k in range(n + 1): t = k / n; out.append(tuple(q * (1 - t) ** 2 + p * 2 * t * (1 - t) + s * t * t))
    return out
def grow(P, d):
    """outline (counter-clockwise) moved outwards"""
    out = []
    for i, p in enumerate(P):
        a, p, b = V(P[i - 1]), V(p), V(P[(i + 1) % len(P)]); e, f = (p - a).normalized(), (b - p).normalized(); n = V((e.y + f.y, -e.x - f.x)); n = n / max(.3, 1 + e.dot(f)); out.append(tuple(p + n * d))
    return out
def cut_at(P, cols):
    """extra points where an outline crosses these columns, so that the frame round a bent pane bends with it"""
    out = []
    for p, q in zip(P, P[1:] + P[:1]):
        out.append(p)
        for c in sorted((c for c in cols if min(p[0], q[0]) + 1e-4 < c < max(p[0], q[0]) - 1e-4), reverse=q[0] < p[0]): out.append((c, p[1] + (q[1] - p[1]) * (c - p[0]) / (q[0] - p[0])))
    return out

COLS = (-.38, 0, .38)
SIDE_W = [soft(P, .055) for P in (((.20, 1.16), (1.12, 1.16), (.975, 1.80), (.20, 1.80)), ((-.94, 1.16), (.08, 1.16), (.08, 1.80), (-.94, 1.80)), ((-2.06, 1.16), (-1.06, 1.16), (-1.06, 1.80), (-1.965, 1.80)))]     # (z, y)
WIND = cut_at(soft([(-.762, 1.240), (.762, 1.240), (.664, 1.828), (-.664, 1.828)], .05), COLS)
BACK = cut_at(soft([(-.625, 1.21), (.625, 1.21), (.585, 1.790), (-.585, 1.790)], .06), COLS)
AXLES, ARCH, HUB = (1.25, -1.25), .405, .33
def arch(z, r=ARCH, n=8, base=.40):
    a = math.asin((base - HUB) / r); return [(z + r * math.cos(t), HUB + r * math.sin(t)) for t in (a + (math.pi - 2 * a) * k / n for k in range(n + 1))]
def side_outline(low=.40, rows=ROWS):
    """counter-clockwise in (z, y): along the sill from the tail with the wheel arches cut out, up the front edge, back along the roof, down the tail edge"""
    P = [(side_r(low), low)]
    for z in AXLES[::-1]: P += arch(z, n=8 if low < .45 else 4, base=low)[::-1]
    return P + [(side_f(y), y) for y in rows] + [(side_r(y), y) for y in rows[:0:-1]]

def dirty(base):
    """road dust: on the sills, more behind the wheels"""
    def f(p):
        k = max(0, (.72 - p.y) / .32); near = max(0, 1 - min(abs(p.z - (a - .55)) for a in AXLES) / .6); wob = random.Random(round(p.z * 50) * 7919 + round(p.y * 50) + round(p.x) * 31).uniform(.75, 1.15)
        return mix(shade(base, .90 + .10 * min(1, p.y / 1.1)), DUST, min(.62, k ** 1.3 * (.42 + .25 * near) * wob))
    return f

def shell(k, far=False):
    """body panels, lining, window frames"""
    red = dirty(RED)
    for inset, color, rows, N in ((0, red, ROWS, 3), (.04, LINING, (.50, .96, 1.20, 1.88), 2)):
        flip = inset > 0
        for s in (1, -1):
            fill(k, side_outline(rows[0], rows), SIDE_W, rows, lambda z, y: (s * (WIDE(y) - inset), y, z), color, flip=(s > 0) != flip)
        def edge(f): return [(-f(y), y) for y in rows][::-1] + [(f(y), y) for y in rows]
        fill(k, edge(front_x), [WIND], rows, lambda x, y: (x, y, nose(x, y, inset)), color, COLS, flip)
        fill(k, edge(rear_x), [BACK], rows, lambda x, y: (x, y, tail(x, y, inset)), color, COLS, not flip)
        for s in (1, -1):
            for fx, fz, sz, rx, rz, d in ((front_x, side_f, 1, FX, FZ, 1), (rear_x, side_r, -1, lambda y: RX, lambda y: RZ, -1)):
                def ring(y): return [(s * (fx(y) + (rx(y) - inset) * math.sin(a)), y, fz(y) + sz * (rz(y) - inset) * math.cos(a)) for a in (j / N * math.pi / 2 for j in range(N + 1))]
                for y1, y2 in zip(rows, rows[1:]): P, Q = ring(y1), ring(y2); P, Q = (P, Q) if (s * d > 0) != flip else (P[::-1], Q[::-1]); k.strip(P, Q, color)
    frames = [(H, lambda z, y, o, s=s: (s * (WIDE(y) + o), y, z), s > 0) for H in SIDE_W for s in (1, -1)] + [(WIND, lambda x, y, o: (x, y, nose(x, y) + o), False), (BACK, lambda x, y, o: (x, y, tail(x, y) - o), True)]
    for H, at, flip in frames:                                # rubber: a flat band round the hole, then the hole's own wall down to the lining
        out = [at(*p, .002) for p in grow(H, .016)]; top, low = [at(*p, .007) for p in H], [at(*p, -.04) for p in H]
        for a, b in ((out, top), (top, low)): k.strip(*((b, a) if flip else (a, b))[::1], RUBBER, True)

def panes(k):
    for s in (1, -1):
        for H in SIDE_W: k.face([(s * (WIDE(y) - .018), y, z) for z, y in (H[::-1] if s > 0 else H)])
    for H, f, d in ((WIND, nose, -.018), (BACK, tail, .018)):
        for a, b in zip((-9,) + COLS, COLS + (9,)):
            P = [p for p in H if a - 1e-6 <= p[0] <= b + 1e-6]; k.face([(x, y, f(x, y) + d) for x, y in (P if d < 0 else P[::-1])])

def roof(k, far=False):
    """cream cap with a drip rail; ring by ring inwards from the top edge of the body"""
    y = 1.88; N = 1 if far else 3; ring = []
    def corner(s, cx, cz, rx, rz, sz): return [(s * (cx + rx * math.sin(a)), cz + sz * rz * math.cos(a)) for a in (j / N * math.pi / 2 for j in range(N + 1))]
    fr, rr = corner(1, front_x(y), side_f(y), FX(y), FZ(y), 1), corner(1, rear_x(y), side_r(y), RX, RZ, -1)        # front -> side, rear -> side
    mid_f = [] if far else [(x, nose(x, y)) for x in COLS]; mid_r = [] if far else [(x, tail(x, y)) for x in COLS[::-1]]
    ring = mid_f + fr + rr[::-1] + mid_r + [(-x, z) for x, z in rr] + [(-x, z) for x, z in fr[::-1]]               # clockwise from above
    zc = (1.25 - 2.12) / 2; scale = lambda d: [(x - math.copysign(min(d, abs(x)), x) if x else 0, z - math.copysign(d, z - zc)) for x, z in ring]
    steps = ((0, 1.88), (.05, 1.96), (.28, 1.989)) if far else ((0, 1.870), (-.017, 1.884), (.002, 1.902), (.022, 1.942), (.085, 1.975), (.26, 1.989))
    R = [[(x, h, z) for x, z in scale(d)] for d, h in steps]
    for a, b in zip(R, R[1:]): k.strip(a, b, lambda p: shade(CREAM, .86 if p.y < 1.89 else 1), True)
    top = [(p[0], p[2]) for p in R[-1]]; k_h = steps[-1][1]; fill(k, top[::-1], (), (), lambda x, z: (x, k_h, z), CREAM, flip=True)
    if far: return
    fill(k, [(x, z) for x, z in scale(.02)], (), (), lambda x, z: (x, 1.879, z), shade(LINING, 1.25))                # headlining
    for x in (-.50, -.25, .25, .50): rib(k, x, -.30 if abs(x) < .4 else .78, -1.86)
def rib(k, x, z1, z0, h=1.989):
    w, t = .030, .009; A, C = [(x - w, h - .003, z1), (x - w * .5, h + t, z1 - .05), (x + w * .5, h + t, z1 - .05), (x + w, h - .003, z1)], [(x - w, h - .003, z0), (x - w * .5, h + t, z0 + .05), (x + w * .5, h + t, z0 + .05), (x + w, h - .003, z0)]
    for i in range(3): k.face((A[i], A[i + 1], C[i + 1], C[i]), CREAM)
    k.face(A[::-1], CREAM); k.face(C, CREAM)

def hatch(k):
    """pop-up roof hatch, hinged in front, open at the back; stays under 2.04"""
    a, b, w = (.46, 2.002), (-.14, 2.032), .30; h = 1.986
    k.box((0, h + .002, .16), (.66, .02, .66), TRIM, 0, 'y'); k.face([(w - .02, h, -.06), (-w + .02, h, -.06), (-w + .02, 2.026, -.06), (w - .02, 2.026, -.06)], DARK)
    P = lambda z, y: [(-w, y, z), (w, y, z)]
    (l0, r0), (l1, r1) = P(*a), P(*b); t = .008
    up = lambda p, d: (p[0], p[1] + d, p[2])
    k.face((up(l0, t), up(r0, t), up(r1, t), up(l1, t)), CREAM); k.face((l0, l1, r1, r0), shade(CREAM, .5))
    for p, q in ((l0, r0), (r0, r1), (r1, l1), (l1, l0)): k.face((p, q, up(q, t), up(p, t)), shade(CREAM, .9))
    for x in (-w + .02, w - .02): k.face([(x, h, -.05), (x, h, .44), (x, a[1], a[0])][::1] + [(x, 2.026, -.05)], TRIM); k.face(([(x, h, -.05), (x, h, .44), (x, a[1], a[0]), (x, 2.026, -.05)])[::-1], TRIM)

def band(k, pts, w, color, at, off=.004, axis=1):
    """thin painted line along points (u, v) of a surface at(u, v, off); w = its width across"""
    P = [V(p) for p in pts]; L, R = [], []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); n = V((-t.y, t.x)) * w / 2; L.append(at(*(p + n), off)); R.append(at(*(p - n), off))
    k.strip(R, L, color)

def flank(k):
    """arch lips, seams, rubbing strip, door rail, handles, side repeaters, tubs"""
    for s in (1, -1):
        at = lambda u, y, o: (s * (WIDE(y) + o), y, -s * u)     # u runs to the right when you look at this side
        vert = lambda z, y0, y1: [(-s * z, y) for y in (y0,) + tuple(r for r in (.47, .60, 1.13, 1.145) if y0 + .01 < r < y1 - .01) + (y1,)]
        for z, y0, y1 in ((.145, .47, 1.868), (-1.005, .74, 1.868)): band(k, vert(z, y0, y1), .010, LINE, at)
        band(k, [(-s * 1.43, .74), (-s * 1.43, .96), (-s * 1.43, 1.13), (-s * 1.40, 1.145), (-s * 1.31, 1.28)], .010, LINE, at)
        for z0, z1 in ((-.78, .78),):                           # rubbing strip between the wheels
            k.box((s * .876, .665, (z0 + z1) / 2), (.022, .055, z1 - z0), TRIM, .008, 'xX'[s < 0])
        k.box((s * .875, 1.045, -1.56), (.018, .060, 1.00), TRIM, .006, 'xX'[s < 0]); k.face([(s * .888, y, z) for y, z in (((1.037, -2.04), (1.053, -2.04), (1.053, -1.08), (1.037, -1.08)) if s > 0 else ((1.037, -1.08), (1.053, -1.08), (1.053, -2.04), (1.037, -2.04)))], SILVER)
        k.box((s * .885, 1.01, .33), (.035, .038, .17), RUBBER, .010, 'xX'[s < 0]); k.box((s * .885, .985, .03), (.035, .15, .060), RUBBER, .010, 'xX'[s < 0])
        k.box((s * .874, .985, 1.60), (.020, .045, .11), AMBER, 0, 'xX'[s < 0])
        for z in AXLES:
            A, O = arch(z), arch(z, ARCH + .055); x = .870
            lip = [(s * (x + .020), y, q) for q, y in A]; top = [(s * (x + .020), y, q) for q, y in arch(z, ARCH + .030)]; out = [(s * (x - .002 if y > .6 else WIDE(y) - .002), y, q) for q, y in O]; wall = [(s * (WIDE(y) - .005), y, q) for q, y in A]
            f = s < 0; red = dirty(shade(RED, .93))
            for P, Q in ((top, out), (lip, top), (wall, lip)): k.strip(*((P, Q) if not f else (Q, P)), red)
            inn = [(s * .55, y, q) for q, y in A]; x1 = [(s * .865, y, q) for q, y in A]; flip = s > 0
            tub = lambda p: mix(DARK, DUST, .10)
            k.strip(*((inn, x1) if flip else (x1, inn)), tub); k.face(inn[::-1] if flip else inn, tub)          # seen from the wheel
            A2 = arch(z, ARCH + .05, 4); i2, x2 = [(s * .53, y, q) for q, y in A2], [(s * .83, y, q) for q, y in A2]
            k.strip(*((x2, i2) if flip else (i2, x2)), shade(LINING, .75)); k.face(i2 if flip else i2[::-1], shade(LINING, .75))    # seen from the cabin

def mirror(k, s, far=False):
    c = (s * 1.0, 1.26, 1.10)
    if far: k.box(c, (.15, .22, .07), RUBBER); return
    k.box(c, (.155, .235, .075), RUBBER, .020); k.face([(c[0] + x, c[1] + y, c[2] - .039) for x, y in ((.058, -.098), (-.058, -.098), (-.058, .098), (.058, .098))], rgb('9FA9AD'))
    k.rod([(s * .965, 1.155, 1.11), (s * .90, 1.125, 1.12), (s * .855, 1.12, 1.12)], .013, RUBBER, 4)

LAMP_C = .64, .80, 1.99
def octo(cx, cy, w, h, c, z, mirror_x):
    """rectangle with cut corners, the outer lower corner cut deeper; counter-clockwise from the front"""
    a, b = w / 2, h / 2; d = c * 2.1; P = [(-a + c, -b), (a - d, -b), (a, -b + d), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c)]
    P = [(cx + x, cy + y) for x, y in P]; P = P if not mirror_x else [(-x, y) for x, y in P][::-1]; return [(x, y, z) for x, y in P]

def face_front(k, head):
    """one dark mask across the nose: a lamp at each end, three broad bars between them (own layout, not any maker's)"""
    zf = lambda x, y, o: (x, y, nose(x, y) + o); y0, y1 = .655, .945
    X = (-.79, -.50, -.25, 0, .25, .50, .79); m = lambda x: max(0, abs(x) - .73) * .45
    low, high = [(x, y0 + (.03 if abs(x) > .7 else 0), nose(x, y0) + .013 - m(x)) for x in X], [(x, y1 - (.02 if abs(x) > .7 else 0), nose(x, y1) + .014 - m(x)) for x in X]
    k.strip(low, high, TRIM)
    for a, b, o in ((low, [(x, y - .016, z - .016) for x, y, z in low], 1), (high, [(x, y + .016, z - .018) for x, y, z in high], -1)): k.strip(*((b, a) if o > 0 else (a, b)), SILVER)
    for y, t in ((.722, .034), (.800, .034), (.878, .034)):
        P = [[(x, y + dy, nose(x, y) + dz) for x in (-.475, -.25, 0, .25, .475)] for dy, dz in ((-t / 2, .010), (-t / 2 + .006, .028), (t / 2 - .006, .028), (t / 2, .010))]
        for a, b in zip(P, P[1:]): k.strip(a, b, SILVER)
    for s in (False, True):
        R = [octo(.64, .80, w, h, c, z, s) for w, h, c, z in ((.300, .262, .030, 1.950), (.290, .252, .030, 2.004), (.262, .222, .026, 2.006), (.246, .206, .024, 1.990))]
        for a, b in zip(R, R[1:]): k.strip(a, b, SILVER, True)
        head.face(R[-1])
        sg = -1 if s else 1                                    # amber corner light
        cor = lambda y, o: [(sg * (front_x(y) + (FX(y) + o) * math.sin(a)), y, side_f(y) + (FZ(y) + o) * math.cos(a)) for a in map(math.radians, (34, 60, 86))]
        P = [cor(y, o) for y, o in ((.695, 0), (.705, .014), (.74, .014), (.895, .014), (.905, 0))]
        for a, b in zip(P, P[1:]): k.strip(*((a, b) if not s else (a[::-1], b[::-1])), AMBER)
    for x in (-.24, .24): k.face([zf(x + a, y, .004) for a, y in ((-.19, .612), (.19, .612), (.19, .636), (-.19, .636))], DARK)        # air slots over the bumper
    band(k, [(x, 1.005) for x in (-.70, -.38, 0, .38, .70)], .010, LINE, zf)                                       # service flap under the windscreen
    for s in (-1, 1): band(k, [(s * .70, 1.005), (s * .68, 1.13), (s * .665, 1.17)], .010, LINE, zf)
    for x0, x1, y1 in ((.30, -.28, 1.345), (-.30, -.66, 1.34)):                                                      # wipers
        a, b = V(zf(x0, 1.215, .012)), V(zf(x1, y1 - .05, .014)); k.rod([a, b], .008, RUBBER, 3); k.box(tuple(a), (.05, .03, .03), RUBBER)

def lamp_seat(k, s, red):
    """the corner swells out to carry the tail lamp: flush with the body above, into the bumper below, flush towards the door and along the side, flat where the lamp sits"""
    rows = []
    for y, t, o in ((.59, .9, .003), (.752, 1, .003), (1.137, 1, .009), (1.288, 1, .003), (1.56, 0, .003)):
        body = lambda a: (rear_x(y) + RX * math.sin(math.radians(a)), side_r(y) - RZ * math.cos(math.radians(a))); w = WIDE(y) + o
        flat = [(.655, tail(.655, y) - o), (.668, tail(.668, y) - o), (body(40)[0], body(40)[1] - o), (body(75)[0] + o, body(75)[1] - o), (w, -2.09)]; full = [flat[0], (.668, -2.296), (.812, -2.296), (w, -2.215), (w, -2.09)]
        rows.append([(s * (a + (c - a) * t), y, b + (d - b) * t) for (a, b), (c, d) in zip(flat, full)])
    for a, b in zip(rows, rows[1:]): k.strip(*((b, a) if s > 0 else (a, b)), red)
def face_rear(k, tails):
    red = dirty(RED); zr = lambda x, y, o: (-x, y, tail(x, y) - o)               # x to the right when you look at the tail
    for s in (-1, 1):
        cx = s * .74; lamp_seat(k, s, red)
        for y0, y1, c, glow in ((1.03, 1.27, None, True), (.915, 1.022, AMBER, False), (.845, .907, WHITE, False), (.77, .837, None, True)):
            A = [(cx - s * 0 + a * .065, y, -2.2995) for a, y in ((1, y0), (-1, y0), (-1, y1), (1, y1))]; O = [(x + (x - cx) * .0, y, -2.290) for x, y, _ in A]
            (tails if glow else k).face(A, c or (1, 1, 1))
    k.box((0, 1.055, -2.262), (.62, .062, .050), RUBBER, .012, 'Z')                                                # handle bar over the plate
    k.face([zr(x, y, .004) for x, y in ((-.27, .76), (.27, .76), (.27, 1.02), (-.27, 1.02))], shade(RED, .72))     # plate recess
    for s in (-1, 1): band(k, [(s * .645, y) for y in (.62, .74, .96, 1.13, 1.145, 1.20)] + [(s * .60, 1.835)], .010, LINE, zr)
    band(k, [(x, .62) for x in (-.645, -.38, 0, .38, .645)], .010, LINE, zr); band(k, [(x, 1.835) for x in (-.60, -.38, 0, .38, .60)], .010, LINE, zr)
    k.rod([zr(-.12, 1.20, .012), zr(.34, 1.27, .014)], .007, RUBBER, 3)

def bumper(k, front):
    """bar that wraps round both corners; section = (out, y)"""
    if front: y0, y1, out, color, ends = .445, .600, .085, SILVER, 1.70
    else: y0, y1, out, color, ends = .425, .605, .090, dirty(shade(RED, .92)), -2.02
    sg = 1 if front else -1; zc = 1.975 if front else -2.25; X = (.0, .38, .70)
    plan = lambda o: [(x, zc + sg * (o - .03 * (x / .87) ** 2)) for x in X] + [(.815, zc + sg * (o - .075)), (.862 + o * .22, zc - sg * (.16 - o)), (.868 + o * .18, ends)]
    sec = ((0, y0), (out * .8, y0), (out, y0 + .03), (out, y1 - .03), (out * .8, y1), (0, y1)); R = []
    for o, y in sec: P = plan(o); R.append([(-x, y, z) for x, z in P[::-1]] + [(x, y, z) for x, z in P[1:]])
    for i, (a, b) in enumerate(zip(R, R[1:])): k.strip(*((a, b) if front else (b, a)), color)
    for i, f in ((0, True), (-1, False)): P = [r[i] for r in R]; k.face(P if f != front else P[::-1], color)
    if front:
        for a, b in ((R[2], R[3]),):                           # dark insert
            m = [[(x, y + d, z + .003 if abs(x) < .8 else z) for x, y, z in r[3:-3]] for r, d in ((a, .030), (b, -.030))]; k.strip(*m, TRIM)

def under(k):
    """floor, belly, axles, silencer"""
    for y, c, up, e, f, w0, w1 in ((.50, FLOOR, True, .0, .42, .83, .53), (.402, DARK, False, .035, .397, .841, .56)):
        zs = (1.86 + e, 1.25 + f, 1.25 - f, -1.25 + f, -1.25 - f, -2.165 - e)
        for i, (a, b) in enumerate(zip(zs, zs[1:])): w = w1 if i in (1, 3) else w0; P = [(-w, y, a), (w, y, a), (w, y, b), (-w, y, b)]; k.face(P if up else P[::-1], c)
    for z in AXLES: k.rod([(-.64, .33, z), (.64, .33, z)], .035, DARK, 5)
    k.rod([(.30, .36, -.3), (.30, .36, -1.9)], .075, rgb('4B4743'), 5, True); k.rod([(.42, .37, -1.9), (.42, .37, -2.30)], .025, rgb('5A5550'), 4, True); k.box((0, .385, 1.0), (.9, .06, .10), DARK)

def cabin_lamp(k, glow):
    k.box((0, 1.868, -.20), (.20, .024, .12), WHITE, 0, 'Y'); glow.box((0, 1.852, -.20), (.15, .014, .08), (1, 1, 1), 0, 'Y')

def seat(k, x, z, w, head=True):
    k.box((x, .60, z), (w * .8, .20, .36), DASH, 0, 'y'); k.box((x, .76, z + .01), (w, .15, .50), SEAT, .035, 'y', -4); k.box((x, 1.08, z - .27), (w, .60, .13), SEAT, .035, 'y', -10)
    for dx in ((0,) if head is True else head or ()): k.box((x + dx, 1.428, z - .337), (.25, .17, .095), SEAT2, .03, 'y', -8)

def interior(k):
    for s in (1, -1): seat(k, s * .40, .46, .52)
    seat(k, 0, -.62, 1.34, (-.42, .42)); seat(k, 0, -1.62, 1.02, (-.30, .30))
    D = [(1.02, 1.045), (1.10, 1.125), (1.24, 1.165), (1.50, 1.165), (1.58, 1.05)]             # dashboard section (z, y)
    w = (.80, .80, .79, .78, .78); R = [[(-a, y, z), (a, y, z)] for a, (z, y) in zip(w, D)]
    low = [(-.80, .88, 1.06), (.80, .88, 1.06)]; back = [(-.78, .88, 1.60), (.78, .88, 1.60)]
    for a, b in zip([back, low] + R, [low] + R + []): k.strip(a[::-1], b[::-1], DASH)
    for i in (0, 1): P = [low[i]] + [r[i] for r in R] + [back[i]]; k.face(P if i else P[::-1], DASH)
    k.box((.40, 1.17, 1.20), (.36, .10, .16), shade(DASH, .8), 0, 'y'); k.box((0, .985, 1.045), (.30, .15, .03), shade(DASH, .7), 0, 'Z')
    k.box((0, .69, 1.36), (1.56, .40, .04), LINING, 0, 'yYzxX'); k.face([(x, y, z) for x, y, z in ((.80, .5, 1.55), (-.80, .5, 1.55), (-.78, .88, 1.60), (.78, .88, 1.60))][::1], DASH)
    c, a = V((.40, 1.13, .90)), math.radians(28); up, side = V((0, math.cos(a), math.sin(a))), V((1, 0, 0)); axis = side.cross(up); n = 12      # steering wheel, driver on the left
    ring = [c + (side * math.cos(t) + up * math.sin(t)) * .185 for t in (i * math.tau / n for i in range(n))]
    q = [[p + ((p - c).normalized() * math.cos(u) + axis * math.sin(u)) * .014 for p in ring] for u in (j * math.tau / 3 for j in range(3))]
    for j in range(3): k.strip(q[j], q[(j + 1) % 3], RUBBER, True)
    for t in (-.1, math.pi + .1, -math.pi / 2): k.rod([c, c + (side * math.cos(t) + up * math.sin(t)) * .18], .012, RUBBER, 3)
    k.rod([c - axis * .012, (.40, 1.03, 1.14)], .035, RUBBER, 5, True)
    k.rod([(.06, .5, .80), (.04, .86, .70)], .012, RUBBER, 4); k.box((.04, .88, .695), (.045, .05, .045), RUBBER)
    k.box((0, 1.765, 1.03), (.25, .075, .025), RUBBER); k.rod([(0, 1.79, 1.04), (0, 1.87, 1.06)], .008, RUBBER, 3)
    for s in (1, -1): P = [(s * .42 + x, y, z) for x, y, z in ((-.21, 1.855, .84), (.21, 1.855, .84), (.21, 1.862, 1.00), (-.21, 1.862, 1.00))]; k.face(P, shade(LINING, 1.1)); k.face(P[::-1], shade(LINING, 1.1))

def wheel(k, out, at=(0, 0, 0)):
    n = 16; T, W = RUBBER, mix(RUBBER, DUST, .16)
    k.lathe([(.0, -.05), (.20, -.085), (.325, -.080), (.330, .055), (.302, .085), (.222, .078)], (DARK, T, W, T, mix(T, DUST, .08)), n, out, at)
    k.lathe([(.222, .078), (.198, .042), (.095, .066), (.072, .082), (0, .088)], (shade(STEEL, .62), STEEL, SILVER, SILVER), n, out, at)
    for i in range(8):                                         # cooling slots
        a = (2 * i + .5) * math.tau / n; P = [(at[0] + out * x, at[1] + r * math.cos(a + d), at[2] + r * math.sin(a + d)) for r, x, d in ((.182, .0475, -.10), (.182, .0475, .10), (.140, .0575, .09), (.140, .0575, -.09))]; k.face(P if out > 0 else P[::-1], DARK)

def plates(k):
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]; w, h = .16, .075
    for c, n in (((0, .522, 2.066), 1), ((0, .875, -2.262), -1)):
        x, y, z = c; k.face([(x + n * a * w, y + b * h, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], PLATE, uv)
        P, Q = [(x + n * a * w, y + b * h, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(x + n * a * w, y + b * h, z - n * .008) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; k.strip(Q, P, shade(PLATE, .7), True)

# ---------- far
def far_parts():
    k, head, tails = Part('body'), Part('glow_head', 'glow_head'), Part('glow_tail', 'glow_tail'); red = dirty(RED); rows = (.40, .60, .96, 1.20, 1.88)
    ring = lambda y: [(front_x(y), nose(front_x(y), y)), (WIDE(y), side_f(y)), (WIDE(y), side_r(y)), (rear_x(y), tail(0, y))]
    full = lambda y: [(x, y, z) for x, z in ring(y)] + [(-x, y, z) for x, z in ring(y)[::-1]]
    for a, b in zip(rows, rows[1:]): k.strip(full(a), full(b), red, True)
    roof(k, True); k.face(full(.40)[::-1], DARK); G = rgb('4B565A')
    for s in (1, -1):
        for a, b, c, d in ((.20, 1.10, .95, .20), (-.94, .08, .08, -.94), (-2.04, -1.06, -1.06, -1.95)): P = [(s * (WIDE(y) + .006), y, z) for z, y in ((a, 1.17), (b, 1.17), (c, 1.79), (d, 1.79))]; k.face(P if s < 0 else P[::-1], G)
        for z in AXLES:
            A = [(s * .876, y, q) for q, y in arch(z, .41, 5)]; k.face(A if s < 0 else A[::-1], DARK)
            k.lathe([(.33, -.13), (.33, .155), (.215, .160)], (RUBBER, RUBBER), 8, s, (s * .73, HUB, z))
            for rr, x, c, out in ((.33, .60, DARK, s < 0), (.215, .89, STEEL, s > 0)): W = [(s * x, HUB + rr * math.cos(a), z + rr * math.sin(a)) for a in (i * math.tau / 8 for i in range(8))]; k.face(W if out else W[::-1], c)
        mirror(k, s, True); k.face([(s * .877, y, z) for y, z in (((1.015, -2.06), (1.075, -2.06), (1.075, -1.06), (1.015, -1.06)) if s > 0 else ((1.015, -1.06), (1.075, -1.06), (1.075, -2.06), (1.015, -2.06)))], TRIM)
        head.face([(s * .64 + x, .80 + y, 1.99) for x, y in ((-.125, -.105), (.125, -.105), (.125, .105), (-.125, .105))])
        tails.face([(s * .74 + x, y, -2.275) for x, y in ((.065, .78), (-.065, .78), (-.065, 1.27), (.065, 1.27))])
    for P, f, d in (([(-.70, 1.25), (.70, 1.25), (.625, 1.81), (-.625, 1.81)], nose, .035), ([(-.62, 1.21), (.62, 1.21), (.56, 1.775), (-.56, 1.775)], tail, -.022)): k.face([(x, y, f(x, y) + d) for x, y in (P if d > 0 else P[::-1])], G)
    k.face([(x, y, 1.975) for x, y in ((-.78, .66), (.78, .66), (.78, .94), (-.78, .94))], TRIM)
    for y in (.74, .86): k.face([(x, y + d, 1.985) for x, d in ((-.47, -.022), (.47, -.022), (.47, .022), (-.47, .022))], SILVER)
    k.box((0, .522, 1.97), (1.76, .155, .18), SILVER, 0, 'z'); k.box((0, .515, -2.25), (1.76, .18, .18), dirty(shade(RED, .92)), 0, 'Z')
    for z, n, y in ((2.064, 1, .522), (-2.256, -1, .875)): k.face([(n * x, y + b, z) for x, b in ((-.16, -.075), (.16, -.075), (.16, .075), (-.16, .075))], PLATE)
    k.box((0, 2.004, .16), (.60, .034, .60), shade(CREAM, .92), 0, 'y', 3.5)
    return [k, head, tails]

# ---------- lights: suggested values for three.js physical lights at exposure 1, not measured in a game
def kelvin(t):
    """sRGB colour of a glowing body (Tanner Helland's fit)"""
    t /= 100; g = 99.4708 * math.log(t) - 161.1196; b = 0 if t <= 19 else 138.5177 * math.log(t - 10) - 305.0448; return '#%02X%02X%02X' % (255, round(max(0, min(255, g))), round(max(0, min(255, b))))
LIGHTS = [dict(name='light_1', at=[.64, .80, 1.99], aim=[0, -.087, .996], type='spot', kelvin=3200, color=kelvin(3200), intensity=90, range=25, angle=32),
          dict(name='light_2', at=[-.64, .80, 1.99], aim=[0, -.087, .996], type='spot', kelvin=3200, color=kelvin(3200), intensity=90, range=25, angle=32),
          dict(name='light_3', at=[0, 1.02, -2.75], type='point', kelvin=1000, color='#FF2A14', intensity=1.0, range=4),
          dict(name='light_4', at=[0, 1.84, -.20], type='point', kelvin=2700, color=kelvin(2700), intensity=1.5, range=3)]
def light_nodes(path):
    g, blob = glb.load(path); scene = g['scenes'][g.get('scene', 0)]['nodes']
    for l in LIGHTS:
        n = {'name': l['name'], 'translation': l['at'], 'extras': {k: v for k, v in l.items() if k not in ('name', 'at', 'aim')}}
        if 'aim' in l: a = math.atan2(-l['aim'][1], l['aim'][2]) / 2; n['rotation'] = [0, round(math.cos(a), 6), round(math.sin(a), 6), 0]     # half a turn about y, then nose down
        scene.append(len(g['nodes'])); g['nodes'].append(n)
    glb.save(path, g, blob)

def build(out, far):
    bpy.ops.wm.read_factory_settings(use_empty=True); made = {}
    def mats(n):
        if n not in made:
            made[n] = m = bpy.data.materials.new(n); m.use_backface_culling = True; b = m.node_tree.nodes['Principled BSDF']
            if n == 'van_paint': b.inputs['Roughness'].default_value = .55; a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Color'; m.node_tree.links.new(a.outputs[0], b.inputs['Base Color'])
            elif n == 'van_glass': b.inputs['Base Color'].default_value = (*rgb('A9BDC2'), 1); b.inputs['Alpha'].default_value = .26; b.inputs['Roughness'].default_value = .08
            else: c = dict(glow_head=('8A8272', 'FFE3A6'), glow_tail=('8E1712', 'C4241A'), glow_cabin=('F3E6CC', 'FFCB82'))[n]; b.inputs['Base Color'].default_value = (*rgb(c[0]), 1); b.inputs['Roughness'].default_value = .3; b.inputs['Emission Color'].default_value = (*rgb(c[1]), 1); b.inputs['Emission Strength'].default_value = 1
        return made[n]
    if far: P = [(p, (0, 0, 0)) for p in far_parts()]
    else:
        k, glass, head, tails, lamp, seats, pl = Part('body'), Part('glass', 'van_glass'), Part('glow_head', 'glow_head'), Part('glow_tail', 'glow_tail'), Part('glow_cabin', 'glow_cabin'), Part('interior'), Part('plates')
        shell(k); roof(k); hatch(k); flank(k); face_front(k, head); face_rear(k, tails); bumper(k, True); bumper(k, False); under(k); cabin_lamp(k, lamp); panes(glass); interior(seats); plates(pl)
        for s in (1, -1): mirror(k, s); bar = lambda z, d: [(s * (WIDE(y) - d), y, z) for y in (1.155, 1.805)]; e = .015 * s; k.strip(bar(-.43 + e, .008), bar(-.43 - e, .008), RUBBER); k.strip(bar(-.43 - e, .030), bar(-.43 + e, .030), RUBBER)         # bar of the sliding window
        P = [(p, (0, 0, 0)) for p in (k, glass, head, tails, lamp, seats, pl)]
        for n, s, z in (('wheel_fl', 1, 1.25), ('wheel_fr', -1, 1.25), ('wheel_rl', 1, -1.25), ('wheel_rr', -1, -1.25)): w = Part(n); wheel(w, s, (s * .73, HUB, z)); P.append((w, (s * .73, HUB, z)))
    tris = {p.name: p.object(mats, at=at) for p, at in P}
    path = os.path.join(out, 'red_van' + ('_far' if far else '') + '.glb'); os.makedirs(out, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB')
    if not far: light_nodes(path)
    print('STATS', os.path.basename(path), sum(tris.values()), tris)

if __name__ == '__main__':
    for far in (False, True): build(sys.argv[1] if sys.argv[1:] else SHELF, far)
