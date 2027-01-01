"""Two street shops for Hong Kong and Taiwan (GH #499 batch 3). Original procedural models, no brands, no lettering. Metres, origin on the pavement in the middle of the
footprint, front = -y here (+z in the GLB). Each shop is one shared shell plus one outfit, all put at the same place:
  shop_milktea_shell   4.2 x 3.6 x 3.5 m kiosk      + shop_milktea_hk  or  shop_milktea_tw
  shop_burger_shell    6.0 x 8.5 m, two storeys     + shop_burger_hk   or  shop_burger_tw  (the outfit brings the parapet: 7.5 m)
  shop_*_sidewalk      optional slab, its top is the shop's zero: lift everything 0.12 m when you use it on bare ground
Boards to write on are nodes of their own (sign_*, menu_*): every face carries the whole 0..1 UV, materials sign_face / menu_face (the menus glow). Give them a canvas texture.
The burger shell's ground floor panes are the node `glass`, the only see-through part. Each file has a _far version (LOD1).
  python3 tools/buildings/street_shops.py [name ...]      (needs `pip install bpy`), then tools/bake.py on the output"""
import bpy, math, os, random, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'props', 'street')]
from bamboo_scaffold import SHELF, material
from street_fantasy import Set, lathe, sweep, shade
V = Vector
def hx(s): return tuple((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)))
WALL, WALL_IN, CONC, ROOF, STEEL, DARK, WHITE = hx('d8cfb8'), hx('cbbf98'), hx('a9a59b'), hx('9b9a94'), hx('9aa0a0'), hx('3b4144'), hx('dcdcd4')
CREAM, RED, GLASS, FRAME = hx('e6d2a6'), hx('a8483a'), hx('4b6070'), hx('5c6468')
GREEN, GREEN_D, LEAF = hx('3f7f62'), hx('2f5f4a'), hx('4f8a3f')
WOOD, WOOD_D, WOOD_L = hx('a86f42'), hx('7c4e2d'), hx('c08a58')
BOARD, MENU = hx('efe9d6'), hx('f6e3b4')
jitter = lambda c, a=.12: shade(c, random.uniform(1 - a, 1 + a))

class Side:
    """one facade: u runs to the right when you look at it, z up, o outwards"""
    def __init__(self, k, origin, right):
        self.k, self.o, self.r = k, V(origin), V(right); self.n = self.r.cross(V((0, 0, 1)))
    def p(self, u, z, o=0): return self.o + self.r * u + self.n * o + V((0, 0, z))
    def rect(self, u0, z0, u1, z1, c, o=0, glow=False):
        return self.k.face([self.p(u0, z0, o), self.p(u1, z0, o), self.p(u1, z1, o), self.p(u0, z1, o)], c, glow)
    def sheet(self, u0, z0, u1, z1, o=0): self.k.sheet([self.p(u0, z0, o), self.p(u1, z0, o), self.p(u1, z1, o), self.p(u0, z1, o)])
    def wall(self, u0, z0, u1, z1, holes, c, o=0, cuts=()):
        """rectangle with rectangular holes, as one grid so there are no cracks. c: colour or c(z)"""
        U = sorted({u0, u1, *[h[i] for h in holes for i in (0, 2)]}); Z = sorted({z0, z1, *cuts, *[h[i] for h in holes for i in (1, 3)]})
        for a, b in zip(U, U[1:]):
            for d, e in zip(Z, Z[1:]):
                if not any(h[0] < (a + b) / 2 < h[2] and h[1] < (d + e) / 2 < h[3] for h in holes): self.rect(a, d, b, e, c(d) if callable(c) else c, o)
    def reveal(self, h, c, d=.12, sill=True, o=0):
        """the four cheeks of a hole, d deep"""
        u0, z0, u1, z1 = h; p = self.p; k = self.k; i = o - d
        k.face((p(u0, z0, o), p(u0, z1, o), p(u0, z1, i), p(u0, z0, i)), c); k.face((p(u1, z0, i), p(u1, z1, i), p(u1, z1, o), p(u1, z0, o)), c)
        k.face((p(u0, z1, o), p(u1, z1, o), p(u1, z1, i), p(u0, z1, i)), shade(c, .7))
        if sill: k.face((p(u0, z0, i), p(u1, z0, i), p(u1, z0, o), p(u0, z0, o)), c)
    def box(self, u0, z0, u1, z1, o0, o1, c, skip='b', top=None):
        """box standing on the facade; skip: b back, f front, l, r, t top, d down"""
        p = self.p; F = dict(f=((u0, z0, o1), (u1, z0, o1), (u1, z1, o1), (u0, z1, o1)), b=((u1, z0, o0), (u0, z0, o0), (u0, z1, o0), (u1, z1, o0)),
            l=((u0, z0, o0), (u0, z0, o1), (u0, z1, o1), (u0, z1, o0)), r=((u1, z0, o1), (u1, z0, o0), (u1, z1, o0), (u1, z1, o1)),
            t=((u0, z1, o1), (u1, z1, o1), (u1, z1, o0), (u0, z1, o0)), d=((u0, z0, o0), (u1, z0, o0), (u1, z0, o1), (u0, z0, o1)))
        for n, q in F.items():
            if n not in skip: self.k.face([p(*x) for x in q], (top or c) if n == 't' else shade(c, .7) if n == 'd' else c)
    def tiles(self, u0, z0, u1, z1, size, c, o=.015, edge=True):
        """patchwork of small tiles: c(i, j) -> colour. Far: one flat average"""
        nu, nz = max(1, round((u1 - u0) / size)), max(1, round((z1 - z0) / size))
        if self.k.far:
            S = [c(i, j) for i in range(nu) for j in range(nz)]; self.rect(u0, z0, u1, z1, [sum(x[a] for x in S) / len(S) for a in range(3)], o)
        else:
            for i in range(nu):
                for j in range(nz): self.rect(u0 + (u1 - u0) * i / nu, z0 + (z1 - z0) * j / nz, u0 + (u1 - u0) * (i + 1) / nu, z0 + (z1 - z0) * (j + 1) / nz, c(i, j), o)
            if edge: self.k.face((self.p(u0, z1, o), self.p(u1, z1, o), self.p(u1, z1, 0), self.p(u0, z1, 0)), shade(c(0, 0), .9))
    def planks(self, u0, z0, u1, z1, c, w=.15, o=.02):
        if self.k.far: return self.rect(u0, z0, u1, z1, c, o)
        n = max(1, round((u1 - u0) / w)); g = .008
        for i in range(n):
            a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n; cc = jitter(c)
            self.rect(a + g, z0, b - g, z1, cc, o)
            self.k.face((self.p(b - g, z0, o), self.p(b, z0, o - .015), self.p(b, z1, o - .015), self.p(b - g, z1, o)), shade(c, .45)); self.k.face((self.p(b, z0, o - .015), self.p(b + g, z0, o), self.p(b + g, z1, o), self.p(b, z1, o - .015)), shade(c, .45)) if i < n - 1 else None
    def corrugated(self, u0, u1, hi, lo, c, w=.14, d=.022):
        """ribbed sheet between two lines hi = (z, out), lo = (z, out)"""
        p = self.p
        if self.k.far: return self.k.face((p(u0, *lo), p(u1, *lo), p(u1, *hi), p(u0, *hi)), c)
        n = round((u1 - u0) / w); t = (V((hi[0], hi[1])) - V((lo[0], lo[1]))).normalized(); nz, no = (t.y, -t.x) if t.y < 0 else (-t.y, t.x)      # lift along the sheet's own normal
        if nz < 0 or (nz == 0 and no < 0): nz, no = -nz, -no
        for i in range(n):
            a, m, b = (u0 + (u1 - u0) * (i + f) / n for f in (0, .5, 1)); up = lambda q: (q[0] + nz * d, q[1] + no * d)
            self.k.face((p(a, *lo), p(m, *up(lo)), p(m, *up(hi)), p(a, *hi)), c); self.k.face((p(m, *up(lo)), p(b, *lo), p(b, *hi), p(m, *up(hi))), shade(c, .74))
    def striped(self, u0, u1, prof, colors, w, valance=.14, scallop=True):
        """canvas awning: prof = [(z, out)...] from the wall down, stripes across, hanging edge below the last point"""
        n = max(1, round((u1 - u0) / w)); p = self.p
        for i in range(n):
            a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n; c = colors[i % len(colors)]
            for A, B in zip(prof, prof[1:]): self.k.face((p(a, *B), p(b, *B), p(b, *A), p(a, *A)), c)
            z, o = prof[-1]
            if valance and (self.k.far or not scallop): self.k.face((p(a, z - valance, o), p(b, z - valance, o), p(b, z, o), p(a, z, o)), shade(c, .9))
            elif valance: self.k.face((p(a, z - valance * .6, o), p(a + (b - a) * .25, z - valance, o), p(a + (b - a) * .75, z - valance, o), p(b, z - valance * .6, o), p(b, z, o), p(a, z, o)), shade(c, .9))
        for u, s in ((u0, 1), (u1, -1)):                          # cheeks
            if len(prof) > 2: self.k.face([p(u, z, o) for z, o in prof][::s] + [p(u, prof[-1][0], prof[0][1])], shade(colors[0], .8))

def sides(k, hw, yf, yb):
    """front, right, back, left. u is x, y, -x, -y"""
    return Side(k, (0, yf, 0), (1, 0, 0)), Side(k, (hw, 0, 0), (0, 1, 0)), Side(k, (0, yb, 0), (-1, 0, 0)), Side(k, (-hw, 0, 0), (0, -1, 0))

def flat(k, x0, y0, x1, y1, z, c, up=True):
    P = [V((x0, y0, z)), V((x1, y0, z)), V((x1, y1, z)), V((x0, y1, z))]; k.face(P if up else P[::-1], c)
def block(k, x0, y0, z0, x1, y1, z1, c, top=None, bottom=False):
    Side(k, (0, y0, 0), (1, 0, 0)).box(x0, z0, x1, z1, y0 - y1, 0, c, '' if bottom else 'd', top)
def ring_beam(k, x0, y0, x1, y1, z0, z1, t, c, top=None):
    """parapet or cap: outer faces, top and inner faces of a rectangular frame"""
    O = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; I = [(x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, y1 - t), (x0 + t, y1 - t)]; q = lambda a, z: V((*a, z))
    for i in range(4):
        j = (i + 1) % 4
        k.face((q(O[i], z0), q(O[j], z0), q(O[j], z1), q(O[i], z1)), c); k.face((q(O[i], z1), q(O[j], z1), q(I[j], z1), q(I[i], z1)), top or c); k.face((q(I[j], z0), q(I[i], z0), q(I[i], z1), q(I[j], z1)), shade(c, .85))
        k.face((q(O[j], z0), q(O[i], z0), q(I[i], z0), q(I[j], z0)), shade(c, .6))
def room(k, x0, y0, x1, y1, z0, z1, c, floor, ceil=None, front=False):
    """inside of a box, faces look inwards"""
    q = lambda *a: V(a)
    flat(k, x0, y0, x1, y1, z0, floor); flat(k, x0, y0, x1, y1, z1, ceil or shade(c, .75), False)
    k.face((q(x1, y1, z0)[:] and q(x0, y1, z0), q(x1, y1, z0), q(x1, y1, z1), q(x0, y1, z1)), c)
    k.face((q(x0, y0, z0), q(x0, y1, z0), q(x0, y1, z1), q(x0, y0, z1)), shade(c, .9)); k.face((q(x1, y1, z0), q(x1, y0, z0), q(x1, y0, z1), q(x1, y1, z1)), shade(c, .9))

# ---- things on walls
def board(k, name, s, u0, z0, u1, z1, o0, o1, c, both=True, fr=.05, main='sign_face'):
    """framed blank board; its faces become node `name`"""
    s.box(u0, z0, u1, z1, o0, o1, c, '')
    def faces():
        s.sheet(u0 + fr, z0 + fr, u1 - fr, z1 - fr, o1 + .008)
        if both: Side(k, s.p(0, 0, o0), -s.r).sheet(-u1 + fr, z0 + fr, -u0 - fr, z1 - fr, .008)
    k.split(name, (0, 0, 0), faces, main)
def aircon(k, s, u, z, w=.72, h=.56, d=.3, c=WHITE):
    s.box(u, z, u + w, z + h, .06, .06 + d, c, '')
    if k.far: return
    f = .06 + d + .006; cu, cz, r = u + w * .38, z + h / 2, h * .40; n = 10
    disc = lambda r, o, c: k.face([s.p(cu + r * math.cos(i * math.tau / n), cz + r * math.sin(i * math.tau / n), o) for i in range(n)], c)
    disc(r, f, DARK); disc(r * .28, f + .008, STEEL)
    for a in (0, 1, 2, 3): a = a * math.pi / 4 + .2; t = .012; k.face([s.p(cu + x * math.cos(a) - y * math.sin(a), cz + x * math.sin(a) + y * math.cos(a), f + .005) for x, y in ((-r, -t), (r, -t), (r, t), (-r, t))], STEEL)
    for i in range(4): zz = z + h * (.2 + .18 * i); s.rect(u + w * .74, zz, u + w * .94, zz + .03, shade(c, .5), f)
    for x in (u + .1, u + w - .1): s.box(x - .02, z - .05, x + .02, z, 0, .06 + d, DARK, 'b')
def pipe(k, s, pts, r=.018, c=FRAME): sweep(k, [s.p(*q) for q in pts], r, c, 3 if k.far else 4, s.n)
def window(k, s, h, cols=2, c=FRAME, d=.09, rail=.68):
    """opaque window set back in a wall hole"""
    u0, z0, u1, z1 = h; s.reveal(h, shade(CREAM, .75), d); s.rect(u0, z0, u1, z1, GLASS, -d)
    if k.far: return
    t = .025; o = -d + .025
    s.box(u0 - .06, z0 - .07, u1 + .06, z0, 0, .05, shade(CREAM, .85))
    for a, b in ((u0, u0 + 2 * t), (u1 - 2 * t, u1)): s.box(a, z0, b, z1, -d, o, c, 'btd')
    for i in range(1, cols): u = u0 + (u1 - u0) * i / cols; s.box(u - t, z0, u + t, z1, -d, o, c, 'btd')
    for z in (z0, z0 + (z1 - z0) * rail, z1 - 2 * t): s.box(u0, z, u1, z + 2 * t, -d, o + .004, c, 'blr')
    for i in range(cols): a = u0 + (u1 - u0) * (i + .25) / cols; w = (u1 - u0) / cols * .18; zz = z0 + (z1 - z0) * .15; hh = (z1 - z0) * .42; k.face([s.p(a, zz, -d + .006), s.p(a + w, zz, -d + .006), s.p(a + w * 2, zz + hh, -d + .006), s.p(a + w, zz + hh, -d + .006)], shade(GLASS, 1.5))

# ---- small goods
def can(k, x, y, z, r=.05, h=.11, c=RED, n=6): lathe(k, [(r, z), (r, z + h * .5), (r, z + h)], [c, WHITE], n, (x, y))
def crate(k, x, y, z, c, w=.42, d=.32, h=.30):
    block(k, x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + h, c, shade(c, .45), True)
    if k.far: return
    for s, hw in zip((Side(k, (x, y - d / 2, z), (1, 0, 0)), Side(k, (x + w / 2, y, z), (0, 1, 0)), Side(k, (x - w / 2, y, z), (0, -1, 0))), (w / 2, d / 2, d / 2)):
        s.rect(-hw * .45, h * .68, hw * .45, h * .86, shade(c, .3), .004)
        s.box(-hw, h * .50, hw, h * .58, 0, .012, shade(c, 1.3), 'blr'); s.box(-hw, 0, hw, h * .10, 0, .012, shade(c, 1.3), 'blr')
    for i in range(6): a, b = x + (i % 3 - 1) * w * .29, y + (i // 3 - .5) * d * .42; lathe(k, [(.032, z + h - .02), (.014, z + h + .06)], [hx('5f3a20')], 4, (a, b))
def plant(k, x, y, s=1, pot=hx('c9bfa8'), n=9):
    lathe(k, [(.11 * s, 0), (.15 * s, .24 * s), (.15 * s, .28 * s)], [pot, shade(pot, 1.12)], 5 if k.far else 7, (x, y))
    for i in range(5 if k.far else n):
        a = i * 2.4; d = V((math.cos(a), math.sin(a), 0)); t = V((-d.y, d.x, 0)); hi = (.45 + .30 * ((i * 7) % n) / n) * s; r = (.14 + .15 * ((i * 4) % n) / n) * s; w = .085 * s; b = V((x, y, .27 * s)); c = jitter(LEAF, .22)
        m, e = b + d * r * .8 + V((0, 0, hi)), b + d * r * 1.9 + V((0, 0, hi * .72)); g = b + d * r * .35 + V((0, 0, hi * .62))
        k.face((g, m - t * w, m), c); k.face((g, m, m + t * w), shade(c, .8)); k.face((m - t * w, e, m), c); k.face((m, e, m + t * w), shade(c, .8))
        if not k.far: k.face((b, b + t * .015, g), shade(LEAF, .6))

# ---- milk tea kiosk: footprint 4.2 x 3.6, the back 0.6 m is a lean-to
T_HW, T_YF, T_YB, T_BACK = 2.1, -1.8, 1.2, 1.8
T_OPEN, T_SIDE = (-1.8, 0, 1.8, 2.4), (-1.3, .95, -.25, 1.95)
def milktea_shell(k):
    F, R, B, L = sides(k, T_HW, T_YF, T_YB); top = 3.3
    F.wall(-T_HW, 0, T_HW, top, [T_OPEN], WALL); F.reveal(T_OPEN, WALL, .18, False)
    R.wall(T_YF, 0, T_YB, top, [T_SIDE], WALL); R.reveal(T_SIDE, WALL, .12)
    L.rect(-T_YB, 0, -T_YF, top, WALL); B.rect(-T_HW, 0, T_HW, top, WALL)
    flat(k, -T_HW + .1, T_YF + .1, T_HW - .1, T_YB - .1, 3.22, ROOF)
    x0, x1, y0, y1 = -1.95, 1.98, T_YF + .18, T_YB - .15; floor = shade(CONC, .75)
    room(k, x0, y0, x1, y1, .01, 2.75, WALL_IN, floor); flat(k, -1.8, T_YF, 1.8, y0, .01, floor)
    I = Side(k, (0, y0, 0), (-1, 0, 0))                         # inner face of the front wall above and beside the opening
    I.wall(-x1, .01, -x0, 2.75, [(-1.8, 0, 1.8, 2.4)], shade(WALL_IN, .8))
    if k.far: pass
    else:
        J = Side(k, (0, y1, 0), (1, 0, 0)); J.box(-1.12, 0, -.38, 2.0, 0, .03, FRAME); J.rect(-1.06, .01, -.44, 1.94, hx('6f6654'), .035); J.box(-.55, .95, -.50, 1.05, .03, .07, STEEL)
    # lean-to
    a, b, h = .55, T_HW - .02, 2.45
    S = Side(k, (b, 0, 0), (0, 1, 0)); S.wall(T_YB, 0, T_BACK, h - .12, [] if k.far else [(1.36, 1.35, 1.68, 1.9)], shade(WALL, .93))
    if not k.far: S.reveal((1.36, 1.35, 1.68, 1.9), WALL, .05); S.rect(1.36, 1.35, 1.68, 1.9, DARK, -.05); S.box(1.50, 1.35, 1.54, 1.9, -.05, -.02, FRAME)
    Side(k, (a, 0, 0), (0, -1, 0)).rect(-T_BACK, 0, -T_YB, h - .12, shade(WALL, .93)); K = Side(k, (0, T_BACK, 0), (-1, 0, 0)); K.rect(-b, 0, -a, h - .12, shade(WALL, .93)); K.rect(-1.75, 0, -1.0, 2.0, hx('6f6654'), .015)
    hi, lo = (h + .14, T_YB), (h - .14, T_BACK + .12)
    k.face((V((a - .08, lo[1], lo[0])), V((a - .08, hi[1], hi[0])), V((b + .1, hi[1], hi[0])), V((b + .1, lo[1], lo[0])))[::-1], CONC)
    k.face((V((b + .1, hi[1], hi[0])), V((b + .1, lo[1], lo[0])), V((b + .1, lo[1], lo[0] - .07)), V((b + .1, hi[1], hi[0] - .07)))[::-1], shade(CONC, .7)); K.box(-b - .1, lo[0] - .07, -a + .08, lo[0], .05, .12, shade(CONC, .8))
    # services on the right wall
    aircon(k, R, .32, 2.45)
    R.box(-1.35, 2.5, -1.15, 2.78, 0, .1, STEEL); R.box(.48, 1.42, .72, 1.82, 0, .1, STEEL)
    if not k.far:
        R.rect(.52, 1.62, .68, 1.76, DARK, .106)
        pipe(k, R, [(-1.15, 2.66, .03), (-.3, 2.70, .03), (.32, 2.66, .03)]); pipe(k, R, [(.6, 2.42, .03), (.6, 1.82, .03)]); pipe(k, R, [(.6, 1.42, .03), (.6, .02, .03)])
        pipe(k, L, [(-.9, 3.2, .05), (-.9, .05, .05)], .035); pipe(k, B, [(1.2, 3.2, .05), (1.2, .05, .05)], .035)

def sign_arm(k, L, c, z=2.5):
    """board off the left wall, facing the street. L: left facade"""
    u = 1.5; F = Side(k, (0, -u, 0), (1, 0, 0))
    sweep(k, [L.p(u, z, 0), L.p(u, z, 1.06)], .02, FRAME, 4, (0, 1, 0)); sweep(k, [L.p(u, z + .42, 0), L.p(u, z, .62)], .014, FRAME, 3, (0, 1, 0))
    for x in (-2.28, -2.92): sweep(k, [V((x, -u, z)), V((x, -u, z - .13))], .012, FRAME, 3, (0, 1, 0))
    board(k, 'sign_side', F, -3.06, z - .58, -2.16, z - .12, -.045, .045, c)
def roof_sign(k, c):
    F = Side(k, (0, -1.62, 0), (1, 0, 0)); board(k, 'sign_roof', F, 0, 3.66, 1.9, 4.28, -.06, .06, c, fr=.06)
    for x in (.25, 1.65):
        block(k, x - .03, -1.65, 3.2, x + .03, -1.59, 3.66, FRAME)
        if not k.far: sweep(k, [V((x, -1.57, 4.1)), V((x, -.95, 3.24))], .018, FRAME, 3, (1, 0, 0))
def brace(k, s, u, z, o, dz=.5):
    if not k.far: sweep(k, [s.p(u, z - dz, .01), s.p(u, z - .05, o * .88)], .016, DARK, 3, s.r); sweep(k, [s.p(u, z - dz - .1, .015), s.p(u, z + .05, .015)], .016, DARK, 3, s.r)
def side_awning(k, R, draw): draw(R, T_SIDE[0] - .12, T_SIDE[2] + .12, (2.32, .01), (2.08, .46))

def milktea_hk(k):
    F, R, B, L = sides(k, T_HW, T_YF, T_YB)
    ring_beam(k, -T_HW - .1, T_YF - .1, T_HW + .1, T_YB + .1, 3.28, 3.5, .26, GREEN, shade(GREEN, 1.15))
    F.corrugated(-T_HW - .05, T_HW + .05, (3.24, .02), (2.86, .88), GREEN); F.box(-T_HW - .05, 2.825, T_HW + .05, 2.86, .85, .89, GREEN_D, '')
    for u in (-T_HW + .06, T_HW - .06): brace(k, F, u, 2.88, .85, .55)
    side_awning(k, R, lambda s, a, b, hi, lo: [s.corrugated(a, b, hi, lo, GREEN), brace(k, s, a + .03, lo[0], lo[1], .3), brace(k, s, b - .03, lo[0], lo[1], .3)])
    mosaic = [hx(c) for c in ('a9c7a0', '8fb68c', 'bcd2b0', '7ba37c', 'c9d9bd', '9cbf98')]; tile = lambda i, j: random.choice(mosaic)
    for a, b in ((-T_HW - .015, -1.8), (1.8, T_HW + .015)): F.tiles(a, 0, b, 1.0, .15, tile)
    R.tiles(T_YF - .015, 0, T_YB, .95, .19, tile); L.tiles(-T_YB, 0, -T_YF + .015, .95, .30, tile)
    # counter with its return along the side window
    c0, y = -.42, T_YF + .10; C = Side(k, (0, y, 0), (1, 0, 0)); C.tiles(c0, 0, 1.8, .90, .15, tile, .0, False)
    Side(k, (c0, 0, 0), (0, -1, 0)).rect(-(y + .55), 0, -y, .90, mosaic[1]); block(k, c0 - .05, y - .05, .90, 1.80, y + .6, .95, hx('b9b6ab'), hx('cfccc0'), True)
    block(k, 1.5, y + .6, .0, 1.97, -.2, .95, hx('b9b6ab'), hx('cfccc0'))
    # folding gate, pushed to the left
    G = Side(k, (0, T_YF + .05, 0), (1, 0, 0)); u0, u1, n = -1.78, -.86, 7
    if k.far: G.rect(u0, .03, u1, 2.4, shade(GREEN_D, .8))
    else:
        for i in range(n + 1): u = u0 + (u1 - u0) * i / n; G.box(u - .013, .03, u + .013, 2.38, -.02, .012, GREEN_D, 'btd')
        for i in range(n):
            a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
            for j in range(6):
                z = .10 + j * .38; w = .012
                for p, q in (((a, z), (b, z + .34)), ((a, z + .34), (b, z))): k.face((G.p(p[0], p[1] - w, 0), G.p(q[0], q[1] - w, 0), G.p(q[0], q[1] + w, 0), G.p(p[0], p[1] + w, 0)), GREEN)
        G.box(-1.8, 2.36, 1.8, 2.4, -.05, .02, GREEN_D); G.box(-1.8, 0, -.42, .025, -.05, .02, STEEL)
    # menus
    M = Side(k, (0, -.55, 0), (1, 0, 0))
    def menus():
        for i in range(4): u = -.16 + i * .40; M.sheet(u + .025, 1.72, u + .335, 2.13, .03)
    for i in range(4): u = -.16 + i * .40; M.box(u, 1.69, u + .36, 2.16, 0, .024, hx('8a4a2c'), '' if not k.far else 'btdlr')
    k.split('menu_boards', (0, 0, 0), menus, 'menu_face')
    if not k.far: M.box(-.2, 2.24, 1.44, 2.27, .0, .03, FRAME, ''); [M.box(u, 2.16, u + .015, 2.75, .01, .025, FRAME) for u in (.02, .42, .82, 1.22)]
    roof_sign(k, FRAME); sign_arm(k, L, FRAME)
    # goods: milk tins, urn, kettle, strainers, drinks crates
    if k.far: block(k, -.35, y + .1, .95, .05, y + .3, 1.35, hx('c87a6a')); block(k, .7, y + .2, .95, 1.6, y + .45, 1.3, STEEL); block(k, 1.18, -2.2, 0, 1.6, -1.88, .6, GREEN); block(k, 2.2, -1.5, 0, 2.52, -1.08, .6, GREEN); return
    for row, m in enumerate((4, 3, 2, 1)):
        for i in range(m): can(k, -.14 + (i - (m - 1) / 2) * .115, y + .2, .95 + row * .115, .054)
    lathe(k, [(.07, .95), (.085, 1.0), (.085, 1.10), (.05, 1.13)], [hx('c8a878')] * 3, 7, (.26, y + .2))
    lathe(k, [(.12, .95), (.12, 1.28), (.125, 1.29), (.10, 1.36), (.02, 1.38), (.02, 1.41)], [STEEL, DARK, STEEL, STEEL, DARK], 9, (1.42, y + .28)); C.box(1.40, 1.0, 1.44, 1.05, -.16, -.10, DARK, '')
    block(k, .55, y + .28, .95, 1.1, y + .5, 1.18, FRAME, STEEL)
    for i in range(3):
        x = .65 + i * .18; lathe(k, [(.045, 1.18), (.055, 1.30), (.02, 1.36), (.02, 1.44)], [hx('b98d5c'), STEEL, DARK], 6, (x, y + .39))
    lathe(k, [(.055, .95), (.065, 1.06), (.03, 1.14)], [WHITE, WHITE], 7, (1.14, y + .14)); sweep(k, [(1.20, y + .14, 1.10), (1.25, y + .14, 1.08), (1.24, y + .14, 1.0), (1.20, y + .14, .98)], .009, WHITE, 3)
    W = Side(k, (0, 1.05, 0), (1, 0, 0)); cu, cz = 1.55, 2.12; W.box(cu - .24, cz - .24, cu + .24, cz + .24, 0, .05, GREEN_D); k.face([W.p(cu + .2 * math.cos(i * math.tau / 9), cz + .2 * math.sin(i * math.tau / 9), .056) for i in range(9)], DARK)
    for a in range(4): a = a * math.pi / 2 + .4; k.face([W.p(cu, cz, .065), W.p(cu + .18 * math.cos(a), cz + .18 * math.sin(a), .065), W.p(cu + .18 * math.cos(a + .7), cz + .18 * math.sin(a + .7), .075)], STEEL)
    for x, yy, z in ((1.40, -2.05, 0), (1.40, -2.05, .31)): crate(k, x, yy, z, hx('2e7d4a'))
    for z in (0, .31): crate(k, 2.36, -1.32, z, hx('2a7468'), .32, .42)
    for i in range(4): can(k, .88 + (i % 2) * .17, -2.03, (i // 2) * .25, .08, .245, RED, 7)

def milktea_tw(k):
    F, R, B, L = sides(k, T_HW, T_YF, T_YB)
    ring_beam(k, -T_HW - .1, T_YF - .1, T_HW + .1, T_YB + .1, 3.28, 3.5, .26, WOOD, WOOD_L)
    stripes = [hx('f0e6cf'), hx('cdb08a')]
    F.striped(-T_HW + .05, T_HW - .05, [(3.24, .02), (2.92, .88)], stripes, .165, .17)
    for u in (-T_HW + .08, T_HW - .08): brace(k, F, u, 2.88, .85, .55)
    side_awning(k, R, lambda s, a, b, hi, lo: [s.striped(a, b, [hi, lo], stripes, .16, .09), brace(k, s, a + .03, lo[0], lo[1], .3), brace(k, s, b - .03, lo[0], lo[1], .3)])
    for a, b in ((-T_HW - .02, -1.8), (1.8, T_HW + .02)): F.planks(a, 0, b, .95, WOOD)
    R.planks(T_YF - .02, 0, T_YB, .92, WOOD); L.planks(-T_YB, 0, -T_YF + .02, .92, WOOD, .3); R.box(T_YF, .92, T_YB, .97, 0, .05, WOOD_D); L.box(-T_YB, .92, -T_YF, .97, 0, .05, WOOD_D)
    S = Side(k, (T_HW - .02, 0, 0), (0, 1, 0)); S.planks(T_YB + .01, 0, T_BACK, 1.33, WOOD)
    # counter closes the whole opening; the left part is a little higher
    y = T_YF + .06; C = Side(k, (0, y, 0), (1, 0, 0)); C.planks(-1.8, 0, -.5, 1.05, WOOD, .15, 0); C.planks(-.5, 0, 1.8, .90, WOOD, .15, 0)
    block(k, -1.8, y - .05, 1.05, -.5, y + .30, 1.10, WOOD_D, WOOD_L, True); block(k, -.56, y - .12, .90, 1.8, y + .60, .95, WOOD_D, WOOD_L, True); block(k, 1.5, y + .6, 0, 1.97, -.2, .95, WOOD_D, WOOD_L)
    F.box(-1.8, 2.14, 1.8, 2.4, -.17, -.02, STEEL)                # roller shutter, up
    if not k.far:
        for i in range(3): F.rect(-1.8, 2.17 + i * .075, 1.8, 2.185 + i * .075, shade(STEEL, .5), -.015)
        for u in (-1.8, 1.74): F.box(u, .0, u + .06, 2.14, -.1, -.03, STEEL, 'b')
    M = Side(k, (0, y + .18, 0), (1, 0, 0)); board(k, 'menu_board', M, -1.62, 1.36, -.66, 1.90, -.03, .03, WOOD, False, .05, 'menu_face')
    if not k.far: [M.box(u, 1.9, u + .015, 2.2, -.01, .005, DARK) for u in (-1.45, -.85)]
    roof_sign(k, WOOD); sign_arm(k, L, WOOD)
    if k.far:
        block(k, -.25, y + .1, .95, .75, y + .4, 1.45, STEEL); block(k, 1.0, y + .15, .95, 1.65, y + .4, 1.4, WHITE); block(k, .35, -2.25, .36, 1.5, -1.95, .42, WOOD)
        plant(k, -1.95, -2.05, 1.25); plant(k, 1.88, -1.98, .8); lathe(k, [(.17, 0), (.18, .6), (.05, .78)], [STEEL, STEEL], 5, (2.42, .05)); return
    # tea barrels, sealing machine, cups, shelf
    block(k, -.28, y + .12, .95, .78, y + .48, 1.06, FRAME, DARK)
    for i in range(3):
        x = -.08 + i * .34; lathe(k, [(.125, 1.06), (.135, 1.10), (.135, 1.38), (.14, 1.39), (.14, 1.43), (.11, 1.48), (.02, 1.50), (.03, 1.53)], [DARK, STEEL, DARK, DARK, STEEL, DARK, DARK], 10, (x, y + .3)); block(k, x - .02, y + .12, 1.10, x + .02, y + .17, 1.16, DARK, None, True)
    for x, w, h, c in ((1.08, .24, .42, WHITE), (1.48, .32, .50, hx('b9c9cf'))):
        block(k, x - w / 2, y + .16, .95, x + w / 2, y + .46, 1.0, c); block(k, x - w / 2, y + .32, 1.0, x + w / 2, y + .46, .95 + h, c); block(k, x - w / 2, y + .16, .95 + h * .62, x + w / 2, y + .32, .95 + h, c, None, True); D = Side(k, (x, y + .16, 0), (1, 0, 0)); D.rect(-w * .3, .95 + h * .72, w * .3, .95 + h * .9, hx('4f7f95'), .004)
        lathe(k, [(.035, 1.0), (.045, 1.12)], [hx('d9a96a')], 6, (x, y + .24))
    for i in range(3): lathe(k, [(.035, .95), (.042, 1.06 + .05 * i), (.046, 1.07 + .05 * i)], [WHITE, WHITE], 6, (-.42 + i * .0 + (i % 2) * .1, y + .12 + .1 * i))
    W = Side(k, (0, 1.05, 0), (1, 0, 0)); W.box(.35, 1.80, 1.55, 1.84, 0, .26, WOOD, ''); [W.box(u, 1.66, u + .03, 1.8, 0, .2, WOOD_D) for u in (.5, 1.37)]
    for u, w, h, c in ((.45, .2, .16, hx('b5523c')), (.72, .16, .2, WOOD_L), (.95, .22, .13, hx('6f8f6a')), (1.24, .16, .18, hx('d9c48a'))): W.box(u, 1.84, u + w, 1.84 + h, .05, .2, c)
    # out on the pavement
    block(k, .30, -2.32, .38, 1.50, -2.02, .43, WOOD, WOOD_L, True); [block(k, x - .03, yy - .03, 0, x + .03, yy + .03, .38, WOOD_D) for x in (.42, 1.38) for yy in (-2.27, -2.07)]; block(k, .42, -2.19, .16, 1.38, -2.15, .20, WOOD_D, None, True)
    plant(k, -1.98, -2.08, 1.25, n=11); plant(k, -1.55, -2.12, .85, hx('a85f3c')); plant(k, 1.88, -2.0, .82)
    lathe(k, [(.16, 0), (.18, .58), (.19, .60), (.19, .64), (.15, .74), (.05, .79)], [STEEL, DARK, STEEL, STEEL, STEEL], 9, (2.42, .05)); S = Side(k, (2.42, .05, 0), (1, 0, 0)); S.box(-.08, .64, .08, .72, .0, .165, DARK, 'd')

def slab(k, x0, y0, x1, y1, step):
    block(k, x0, y0, -.12, x1, y1, -.004, shade(CONC, .8), CONC)
    nx, ny = (1, 1) if k.far else (max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step)))
    for i in range(nx):
        for j in range(ny): g = .012; flat(k, x0 + (x1 - x0) * i / nx + g, y0 + (y1 - y0) * j / ny + g, x0 + (x1 - x0) * (i + 1) / nx - g, y0 + (y1 - y0) * (j + 1) / ny - g, 0, jitter(shade(CONC, 1.12), .05))
def milktea_sidewalk(k): slab(k, -2.75, -2.6, 2.75, 2.1, .9)

# ---- burger shop: 6.0 x 8.5, ground floor 3.5, first floor 3.0
B_HW, B_YF, B_YB, B_1, B_2, B_TOP = 3.0, -4.25, 4.25, 3.5, 6.5, 7.5
B_WIN = ((-2.45, .80, -.85, 2.3), (.85, .80, 2.45, 2.3)); B_DOOR = (-.75, 0, .75, 2.5); B_SIDE = (-3.7, .80, -1.3, 2.3)
CHECK = (hx('b8503f'), hx('ecdcc4'))
def checker(s, u0, z0, u1, z1, size=.14, o=.015): s.tiles(u0, z0, u1, z1, size, lambda i, j: CHECK[(i + j) % 2], o)
def burger(k, s, u, z, w, h, d0, d1):
    """layered bun, seen from the street"""
    def layer(pts, c):
        P = [(u + a * w / 2, z + b * h) for a, b in pts]; k.face([s.p(*q, d1) for q in P], c)
        for p, q in zip(P, P[1:] + P[:1]): k.face((s.p(*q, d1), s.p(*p, d1), s.p(*p, d0), s.p(*q, d0)), shade(c, .8))
    bun, n = hx('d79a4e'), 4 if k.far else 9
    layer([(-.80, 0), (.80, 0), (.94, .08), (.94, .22), (-.94, .22), (-.94, .08)], bun); layer([(-.98, .23), (.98, .23), (.98, .36), (-.98, .36)], hx('6b3a22'))
    layer([(-1, .37), (1, .37), (1, .43), (-1, .43)], hx('e8b23c')); layer([(-1.02, .44), (1.02, .44), (1.02, .51), (-1.02, .51)], hx('6f9a45'))
    layer([(.96 * math.cos(math.pi * i / n), .53 + .47 * math.sin(math.pi * i / n) ** .8) for i in range(n + 1)], bun)
    if not k.far:
        for a, b in ((-.5, .78), (-.2, .88), (.12, .80), (.42, .86), (.62, .70), (-.72, .66)): s.rect(u + a * w / 2 - .022, z + b * h - .012, u + a * w / 2 + .022, z + b * h + .012, hx('f3e2b8'), d1 + .005)
def burger_shell(k):
    F, R, B, L = sides(k, B_HW, B_YF, B_YB); y2 = (4.72, 6.05)
    up = [(-2.45, y2[0], -.35, y2[1]), (.35, y2[0], 2.45, y2[1])]; ur = [(-3.3, 4.75, -2.4, 6.05), (-.1, 4.75, .8, 6.05), (1.9, 4.75, 2.8, 6.05)]; ub = [(-1.9, 4.75, -.7, 6.0), (.7, 4.75, 1.9, 6.0)]; low = shade(CREAM, .93)
    F.wall(-B_HW, 0, B_HW, B_2, [*B_WIN, B_DOOR, *up], lambda z: CREAM if z >= B_1 else low, 0, (B_1,))
    R.wall(B_YF, 0, B_YB, B_2, [B_SIDE, *ur], lambda z: CREAM if z >= B_1 else low, 0, (B_1,)); B.wall(-B_HW, 0, B_HW, B_2, ub, lambda z: CREAM if z >= B_1 else low, 0, (B_1,)); L.wall(-B_YB, 0, -B_YF, B_2, [], lambda z: CREAM if z >= B_1 else low, 0, (B_1,))
    for h in up: window(k, F, h, 4)
    for h in ur: window(k, R, h, 2)
    for h in ub: window(k, B, h, 2)
    for z, t, d in ((B_1 - .12, .24, .12), (B_2 - .04, .24, .14)): ring_beam(k, -B_HW - d, B_YF - d, B_HW + d, B_YB + d, z, z + t, d + .12, RED, shade(RED, 1.2))
    flat(k, -B_HW + .1, B_YF + .1, B_HW - .1, B_YB - .1, B_2 + .06, ROOF)
    # roof hut
    block(k, .55, .3, B_2, 2.15, 2.1, 8.15, CREAM); block(k, .45, .2, 8.15, 2.25, 2.2, 8.29, shade(CONC, .9), CONC, True); H = Side(k, (0, .3, 0), (1, 0, 0)); H.rect(.80, B_2 + .06, 1.55, 8.0, FRAME, .01)
    if not k.far: H.box(1.72, 7.2, 2.02, 7.6, 0, .02, DARK); Side(k, (2.15, 0, 0), (0, 1, 0)).box(.8, 7.2, 1.5, 7.7, 0, .02, GLASS)
    # street front
    for h in (*B_WIN, B_DOOR): F.reveal(h, low, .2, h[1] > 0)
    for h in B_WIN: checker(F, h[0], .12, h[2], .78); F.box(h[0] - .04, .78, h[2] + .04, .83, 0, .07, shade(RED, 1.1))
    R.reveal(B_SIDE, low, .2)
    f = FRAME
    def frame(s, h, cols, d=-.12):
        u0, z0, u1, z1 = h; t = .03
        for i in range(cols + 1): u = u0 + t + (u1 - u0 - 2 * t) * i / cols; s.box(u - t, z0, u + t, z1, d - .04, d, f, 'td' if not k.far else 'tdb')
        for z in (z0, z1 - 2 * t): s.box(u0, z, u1, z + 2 * t, d - .04, d + .002, f, 'lr' if not k.far else 'lrb')
    for h in B_WIN: frame(F, h, 2)
    frame(R, B_SIDE, 3)
    d = (B_DOOR[0], 0, B_DOOR[2], 2.2); frame(F, d, 2, -.17); frame(F, (d[0], 2.2, d[2], 2.5), 1, -.17)
    if not k.far:
        for s in (-1, 1): F.box(s * .09 - .015, .85, s * .09 + .015, 1.35, -.17, -.10, STEEL, ''); u = s * .375; F.box(u - .28, .08, u + .28, .32, -.19, -.165, STEEL, '')
    def panes():
        for h in B_WIN: F.sheet(*h, -.14)
        F.sheet(*d, -.19); F.sheet(d[0], 2.2, d[2], 2.5, -.19); R.sheet(*B_SIDE, -.14)
    if not k.far: k.split('glass', (0, 0, 0), panes, 'glass')
    # fascia with the burger
    z0, z1 = 3.66, 4.42
    for a, b in ((-2.55, -.72), (.72, 2.55)):
        F.box(a, z0, b, z1, 0, .07, WHITE); g = .075
        for i in range(1 if k.far else 3): zz = z0 + .14 + i * .19; F.rect(a + .14, zz, b - .14, zz + (.48 if k.far else .10), RED if not k.far else shade(RED, 1.6), g)
    burger(k, F, 0, 3.62, 1.32, 1.02, 0, .22)
    # inside: counter and a row of light boxes
    x0, x1, y0, y1 = -2.8, 2.8, B_YF + .2, -.9; inw = hx('f0dcae')
    room(k, x0, y0, x1, y1, .01, 3.1, inw, hx('d2c4a6'), hx('c9c3b2')); flat(k, B_DOOR[0], B_YF, B_DOOR[2], y0, .01, hx('8f8878'))
    Side(k, (0, y0, 0), (-1, 0, 0)).wall(x0, .01, x1, 3.1, [(-h[2], h[1], -h[0], h[3]) for h in (*B_WIN, B_DOOR)], shade(inw, .7))
    if not k.far:
        n = 8
        for i in range(n):
            for j in range(4):
                if (i + j) % 2: flat(k, x0 + 5.6 * i / n, y0 + 1.75 * j / 4, x0 + 5.6 * (i + 1) / n, y0 + 1.75 * (j + 1) / 4, .014, hx('7c3c33'))
    cy = -2.6; C = Side(k, (0, cy, 0), (1, 0, 0))
    block(k, -2.1, cy, 0, 2.1, cy + .6, 1.0, shade(RED, 1.15)); block(k, -2.16, cy - .06, 1.0, 2.16, cy + .66, 1.06, STEEL, WHITE, True); checker(C, -2.1, .30, 2.1, .72, .21, .01)
    for u in (-1.2, 1.2) if k.far else (-1.35, 0, 1.35):
        block(k, u - .17, cy + .2, 1.06, u + .17, cy + .45, 1.16, DARK); block(k, u - .19, cy + .24, 1.16, u + .19, cy + .30, 1.45, DARK, None, True)
    M = Side(k, (0, -2.25, 0), (1, 0, 0)); M.box(-2.3, 1.92, 2.3, 2.52, -.12, 0, DARK, '')
    def menus():
        for i in range(5): u = -2.25 + i * .91; M.sheet(u, 1.96, u + .86, 2.48, .01)
    k.split('menu_boards', (0, 0, 0), menus, 'menu_face')
    if not k.far:
        for u in (-1.9, 1.9): M.box(u - .02, 2.52, u + .02, 3.1, -.08, -.04, DARK, 'td')
        K = Side(k, (0, y1, 0), (1, 0, 0)); K.box(-.7, .9, .9, 1.7, 0, .06, STEEL); K.rect(-.62, 1.0, .82, 1.62, hx('4a4038'), .065); block(k, -2.4, y1 - .45, 0, -1.0, y1, 1.9, STEEL); block(k, 1.2, y1 - .45, 0, 2.5, y1, 1.5, STEEL)
        for x in (-2.0, 1.95):                                  # tables behind the windows
            lathe(k, [(.18, 0), (.03, .04), (.03, .72)], [DARK, STEEL], 6, (x, -3.42), False); block(k, x - .33, -3.72, .72, x + .33, -3.12, .76, CHECK[1], None, True)
            for s in (-1, 1): lathe(k, [(.03, 0), (.03, .42), (.17, .44), (.17, .50)], [STEEL, RED, RED], 7, (x + s * .55, -3.42))
    # services on the right wall
    aircon(k, R, .95, 2.62, .8, .6); aircon(k, R, -1.35, 4.0, .85, .62); aircon(k, R, -1.35, 5.1, .8, .58)
    R.box(2.75, 2.5, 3.15, 2.95, 0, .14, STEEL); R.box(.65, 0, 1.45, 1.35, .04, .5, hx('6f8a8c'), 'b')
    if not k.far:
        for z in (.25, .75): R.rect(.72, z, 1.38, z + .42, hx('627b7d'), .506)
        pipe(k, R, [(-1.9, 6.4, .05), (-1.9, 3.75, .05)], .035); pipe(k, R, [(3.5, 6.4, .05), (3.5, 3.75, .05)], .035); pipe(k, R, [(3.5, 3.3, .05), (3.5, .05, .05)], .035); pipe(k, R, [(-.5, 4.3, .03), (.3, 4.3, .03), (.3, 3.7, .03)]); pipe(k, R, [(1.75, 2.9, .03), (2.75, 2.75, .03)]); pipe(k, R, [(2.95, 2.5, .03), (2.95, .05, .03)])
        r = .07; lathe(k, [(r, 0), (r, .48), (r * 1.25, .5), (r * 1.25, .56), (.02, .66)], [hx('b03226')] * 4, 7, (3.3, 2.45))
        D = B; D.rect(-.5, 0, .5, 2.1, FRAME, .015); pipe(k, B, [(2.5, 6.4, .05), (2.5, 3.75, .05)], .035); pipe(k, B, [(2.5, 3.3, .05), (2.5, .05, .05)], .035); pipe(k, L, [(2.0, 6.4, .05), (2.0, 3.75, .05)], .035); pipe(k, L, [(2.0, 3.3, .05), (2.0, .05, .05)], .035)

def truss(k, s, u0, z0, u1, z1, r=.03):
    """braced steel panel in the plane of s"""
    P = lambda a, b: sweep(k, [s.p(*a), s.p(*b)], r, FRAME, 3, s.n)
    P((u0, z0), (u1, z0)); P((u0, z1), (u1, z1)); P((u0, z0), (u1, z1)); P((u0, z1), (u1, z0))
    if not k.far: P((u0, z0), (u0, z1))
def burger_hk(k):
    F, R, B, L = sides(k, B_HW, B_YF, B_YB); mint = [hx(c) for c in ('8fb8a4', '7faa95', '9cc3b0', '88b39d')]; tile = lambda i, j: mint[0] if k.far else random.choice(mint)
    ring_beam(k, -B_HW, B_YF, B_HW, B_YB, B_2 + .2, B_TOP - .1, .18, CREAM); ring_beam(k, -B_HW - .05, B_YF - .05, B_HW + .05, B_YB + .05, B_TOP - .1, B_TOP, .28, shade(CREAM, 1.08))
    for a, b in ((-B_HW, -2.49), (2.49, B_HW + .015)): F.tiles(a, 0, b, 3.3, .26, tile)
    F.tiles(-.81, 0, -.75, 2.45, .3, tile, .015, False); F.tiles(.75, 0, .81, 2.45, .3, tile, .015, False)
    R.tiles(B_YF - .015, 0, -3.72, 3.3, .26, tile); R.tiles(-1.28, 0, -1.0, 3.3, .28, tile); checker(R, -3.7, .12, -1.3, .78); R.box(-3.74, .78, -1.26, .83, 0, .07, shade(RED, 1.1))
    st = [GREEN, hx('efe4c8')]; arc = [(3.28, .02), (3.22, .42), (3.02, .75), (2.70, .92)] if not k.far else [(3.28, .02), (3.1, .6), (2.70, .92)]
    F.striped(-2.95, 2.95, arc, st, .655, .17); R.striped(-3.95, -1.05, arc, st, .58, .17)
    # two boards over the street, hung from the left corner
    S = Side(k, (-2.72, 0, 0), (0, 1, 0)); w0, w1, e = B_YF - 1.5, B_YF - .02, B_YF - 4.9
    for i, (a, b) in enumerate(((5.35, 6.42), (3.92, 4.99))):
        truss(k, S, w0, a + .06, w1, b - .06); board(k, 'sign_' + 'ab'[i], S, e, a, w0, b, -.09, .09, FRAME, True, .06)
    for u in (e + .5, w0 - .5): S.box(u - .03, 4.99, u + .03, 5.35, -.03, .03, FRAME, 'td')
    mast = V((-2.72, B_YF + .1, 8.15)); sweep(k, [(-2.72, B_YF + .1, 7.4), mast], .035, FRAME, 4)
    for u in (e + .25, w0 - .6): sweep(k, [mast, S.p(u, 6.42)], .012, DARK, 3, (1, 0, 0))
    sweep(k, [mast, (-2.72, B_YF + 1.2, 7.45)], .015, DARK, 3, (1, 0, 0))
    # window air conditioner and kerb railings
    F.box(-2.35, 5.52, -1.72, 5.98, -.1, .32, WHITE, '')
    if not k.far: [F.rect(-2.3, 5.57 + i * .07, -1.95, 5.60 + i * .07, shade(WHITE, .5), .326) for i in range(5)]
    for x in (-2.0, 1.75):
        y = B_YF - 1.35; n = 3 if k.far else 5
        sweep(k, [(x - .7, y, 0), (x - .7, y, .95), (x + .7, y, .95), (x + .7, y, 0)], .03, STEEL, n, (0, 1, 0)); sweep(k, [(x - .7, y, .5), (x + .7, y, .5)], .022, STEEL, n, (0, 1, 0))

def burger_tw(k):
    F, R, B, L = sides(k, B_HW, B_YF, B_YB); tin = hx('a9aca6')
    # iron sheet and rails round the roof
    z0, z1 = B_2 + .2, B_TOP
    for s, hw in ((F, B_HW), (R, B_YB), (B, B_HW), (L, B_YB)):
        m = hw * .34; s2 = Side(k, s.p(0, 0, -.06), s.r)
        for a, b in ((-hw + .06, -m), (m, hw - .06)): s2.corrugated(a, b, (z1, 0), (z0, 0), tin, .22, .03); s2.box(a, z1 - .05, b, z1, -.03, .035, STEEL, '')
        s2.box(-m, z1 - .16, m, z1 - .10, -.03, .03, STEEL, '')
        n = 4 if k.far else round(m * 2 / .22)
        for i in range(n + 1): u = -m + 2 * m * i / n; s2.box(u - .025, z0, u + .025, z1 - .12, -.02, .02, STEEL, 'td' if not k.far else 'tdb')
    # canopy on posts
    o = 1.45; st = [hx('efe0ba'), hx('dcc593')]
    F.striped(-2.98, 2.98, [(3.26, .02), (2.82, o)], st, .33, .16)
    for u in (-2.86, 2.86): block(k, u - .035, B_YF - o + .03, 0, u + .035, B_YF - o + .10, 2.78, STEEL); sweep(k, [F.p(u, 3.2, 0), F.p(u, 2.78, o - .06)], .025, STEEL, 3, (1, 0, 0))
    F.box(-2.9, 2.74, 2.9, 2.80, o - .1, o - .04, STEEL, '')
    for a, b in ((-B_HW, -2.49), (2.49, B_HW)): F.tiles(a, 0, b, 1.0, .25, lambda i, j: shade(hx('c9a987'), 1 + .1 * ((i * 3 + j * 5) % 4 - 1.5)))
    # roller shutter on the side
    a, b, h = -3.75, -1.25, 2.62
    if k.far: R.rect(a, 0, b, h, STEEL, .04)
    else:
        n = 13
        for i in range(n): z = h * i / n; e = h * (i + 1) / n; k.face((R.p(a, z, .03), R.p(b, z, .03), R.p(b, e - .03, .055), R.p(a, e - .03, .055)), shade(STEEL, 1.05)); k.face((R.p(a, e - .03, .055), R.p(b, e - .03, .055), R.p(b, e, .03), R.p(a, e, .03)), shade(STEEL, .5))
        for u in (a, b): R.box(u - .05, 0, u + .05, h, 0, .09, FRAME)
    R.box(a - .08, h, b + .08, h + .32, 0, .2, shade(STEEL, .9))
    # upright board over the street
    S = Side(k, (-2.72, 0, 0), (0, 1, 0)); w = B_YF - .62
    for z in (3.95, 5.55): truss(k, S, w, z, B_YF - .02, z + .7, .024)
    board(k, 'sign_a', S, w - .95, 3.62, w, 6.62, -.10, .10, FRAME, True, .06)
    plant(k, 3.35, 3.0, 1.1, hx('a85f3c')); plant(k, 3.35, 3.5, 1.0, hx('a85f3c')); plant(k, 3.32, -4.0, .95, WOOD)
def burger_sidewalk(k): slab(k, -3.9, -5.85, 3.9, 4.75, 1.3)

# ---- output
def occlude(bm, solid, strength=.5, reach=1.1, rays=24):
    """soft contact shade painted into the corners"""
    col = bm.loops.layers.float_color['Color']; rnd = random.Random(3); ga = math.pi * (3 - 5 ** .5)
    dirs = [V((math.sqrt(1 - z * z) * math.cos(i * ga), math.sqrt(1 - z * z) * math.sin(i * ga), z)) for i, z in ((i, math.sqrt(1 - (i + .5) / rays)) for i in range(rays))]
    bm.normal_update()
    for f in bm.faces:
        if f.normal.length < .5: continue
        q = f.normal.to_track_quat('Z', 'Y'); c = f.calc_center_median(); D = [q @ d for d in dirs]
        for l in f.loops:
            p = l.vert.co; p = p + (c - p) * min(.25, .05 / max(1e-6, (c - p).length)) + f.normal * .006; s = 0
            for d in D:
                h = solid.ray_cast(p, d, reach)
                if h[0] is not None and not (h[3] < .1 and h[1].dot(d) > 0): s += 1 - h[3] / reach     # a start inside a sill or frame does not count
            v = 1 - strength * s / rays; l[col] = (*[x * v for x in l[col][:3]], 1)
def special(n):
    m = material(n, False); m.node_tree.links.clear(); b = m.node_tree.nodes['Principled BSDF']; out = next(x for x in m.node_tree.nodes if x.type == 'OUTPUT_MATERIAL'); m.node_tree.links.new(b.outputs[0], out.inputs[0]); b.inputs['Roughness'].default_value = .5
    b.inputs['Base Color'].default_value = (*{'sign_face': BOARD, 'menu_face': MENU, 'glass': hx('7f9aa6')}[n], 1)
    if n == 'menu_face': b.inputs['Emission Color'].default_value = (*MENU, 1); b.inputs['Emission Strength'].default_value = 1
    if n == 'glass': b.inputs['Alpha'].default_value = .14; b.inputs['Roughness'].default_value = .1; m.surface_render_method = 'BLENDED'
    return m

def draw(f, far): random.seed(7); k = Set(far); f(k); return k
def build(f, far):
    bpy.ops.wm.read_factory_settings(use_empty=True); k = draw(f, far); parts = f.__name__.split('_'); solid = [k.bm]
    if parts[1] in ('hk', 'tw'): solid.append(draw(THINGS[parts[0] + '_shell'], far).bm)
    v, p = [], []
    for bm in solid:
        n = len(v); bm.verts.index_update(); v += [x.co.copy() for x in bm.verts]; p += [[n + x.index for x in y.verts] for y in bm.faces]
    n = len(v); v += [V((a, b, -.001)) for a, b in ((-20, -20), (20, -20), (20, 20), (-20, 20))]; p.append([n, n + 1, n + 2, n + 3])
    if parts[1] != 'sidewalk': occlude(k.bm, BVHTree.FromPolygons(v, p))
    name = 'shop_' + f.__name__; tris = 0; mats = {}
    for node, bm, main in [(name, k.bm, 'shop_paint')] + [(a, b, d) for a, b, c, d in k.nodes]:
        bm.normal_update(); me = bpy.data.meshes.new(node); bm.to_mesh(me); bm.free()
        if main not in mats:
            mats[main] = material(main, False) if main == 'shop_paint' else special(main)
            if main == 'shop_paint': mats[main].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8
        me.materials.append(mats[main])
        if main != 'shop_paint': me.color_attributes.remove(me.color_attributes['Color'])
        o = bpy.data.objects.new(node, me); bpy.context.scene.collection.objects.link(o); me.calc_loop_triangles(); tris += len(me.loop_triangles)
    out = os.path.join(SHELF, 'shops'); os.makedirs(out, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + ('_far' if far else '') + '.glb'), export_format='GLB'); print('STATS', name, 'far' if far else '', tris)

THINGS = {f.__name__: f for f in (milktea_shell, milktea_hk, milktea_tw, milktea_sidewalk, burger_shell, burger_hk, burger_tw, burger_sidewalk)}
if __name__ == '__main__':
    for n, f in THINGS.items():
        if sys.argv[1:] and n not in sys.argv[1:]: continue
        for far in (False, True): build(f, far)
