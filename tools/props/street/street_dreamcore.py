"""Dreamcore props: everyday things that stand alone where they should not (GH #558 batch 2). Original procedural models, no brand, no lettering.
Metres, origin on the ground in the middle, front = +z, x = the thing's left. Faded paint is corner colours on `dream_paint`.
  dream_door            frame on a slab, leaf ajar. Node `leaf`: origin on the hinge, turn about y (0 = shut, built at 80 degrees)
  dream_phone_booth     glass on four sides, phone inside. `signs`: four blank lit boards, whole 0..1 UV each; `glass`
  dream_tv              tube television, `screen` bulges and carries the whole 0..1 UV (put a picture there)
  dream_vending         drinks machine, `panel` is one blank lit board, whole 0..1 UV
  dream_bench           slats on cast ends
  dream_slide           ladder behind, chute to the front
  dream_carousel_horse  `horse` moves up and down on its own (y +-0.12), `pole` and foot stay
  dream_floor_lamp      pleated shade
Lit faces are nodes and materials named glow_<...>: set emissive to 0 to switch off. light_1 is an empty node, numbers in `extras` (same as `lights` in index.json).
Each has a _far version: no light node, the lit material stays.
  python3 tools/props/street/street_dreamcore.py [-o folder] [name ...]      (needs `pip install bpy`), then tools/bake.py on the output"""
import bpy, math, os, random, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..', '..', 'vehicles', 'cars')]
from base import glb
from red_van import Part, fill, soft, grow, rgb, mix, shade, kelvin
SHELF = os.path.join(HERE, '..', '..', '..', 'styles', 'modern', 'lowpoly', 'street_dreamcore')
V = Vector; rad = math.radians

BONE, TAUPE, SOOT, RUST = rgb('EAE4D6'), rgb('9C8C78'), rgb('3C3A38'), rgb('9A6B4C')
SAGE, TEAL, MINT, DEEP = rgb('BFD1BF'), rgb('7DB2AD'), rgb('A9D6C8'), rgb('3F6F6C')
CORAL, ROSE, MUSTARD, SKY = rgb('EFA595'), rgb('D2767A'), rgb('E3C168'), rgb('8FB0B8')
STONE, PLINTH, WOOD, IRON = rgb('B3AEA5'), rgb('77665A'), rgb('AD8A68'), rgb('6C9484')
BRASS, CHROME, CASE, SHELL = rgb('CDAA6C'), rgb('ABA9A3'), rgb('C9B79C'), rgb('6F6258')
HIDE, MANE, HOOF, SADDLE, CLOTH, GOLD = rgb('F1E8DA'), rgb('D3B285'), rgb('7B6353'), rgb('D08784'), rgb('8FBDB0'), rgb('D0A75E')

def wob(p, lo=.94, hi=1.05): return random.Random(round(p.x * 97) * 7919 + round(p.y * 97) * 131 + round(p.z * 97)).uniform(lo, hi)
def aged(c, low=0, high=.35, dirt=TAUPE, most=.55, top=0):
    """faded paint: dirt creeps up from `low` to `high`, a little paler towards `top`"""
    def f(p):
        k = max(0, min(1, (high - p.y) / max(1e-6, high - low))); t = mix(c, dirt, most * k ** 1.4 * wob(p, .7, 1.25)); return shade(mix(t, BONE, .25 * max(0, min(1, (p.y - high) / top))) if top else t, wob(p))
    return f
def lit(c, k):
    """a colour function, a little brighter or darker"""
    return (lambda p: shade(c(p), k)) if callable(c) else shade(c, k)

class Shape(Part):
    def block(s, c, size, color, bevel=.008, skip='', edge=1.16, turn=0):
        """box whose cut edges are paler, like paint rubbed off"""
        a = len(s.F); s.box(c, size, color, bevel, skip, turn); flat = sum(1 for ax in range(3) for q in (-1, 1) if ('xyz'[ax] if q < 0 else 'XYZ'[ax]) not in skip)
        for i in range(a + flat, len(s.F)): s.C[i] = [shade(q, edge) for q in s.C[i]]
    def turned(s, prof, colors, n, at=(0, 0), phase=.5, sx=1, sz=1):
        """turned about y: prof = [(radius, y)] upwards on the outside"""
        ring = lambda r, y, i: [(at[0] + r * sx * math.sin(a), y, at[1] + r * sz * math.cos(a)) for a in ((k + phase) * math.tau / n for k in range(n))]
        for i, ((r1, y1), (r2, y2)) in enumerate(zip(prof, prof[1:])):
            c = colors[i] if isinstance(colors, list) else colors; P, Q = ring(r1, y1, i), ring(r2, y2, i)
            if r1 < 1e-5: s.fan(Q, (at[0], y1, at[1]), c, True)
            elif r2 < 1e-5: s.fan(P, (at[0], y2, at[1]), c)
            else: s.strip(P, Q, c, True)
    def fan(s, ring, tip, c, flip=False):
        for a, b in zip(ring, ring[1:] + ring[:1]): s.face((b, a, tip) if flip else (a, b, tip), c)
    def tube(s, path, radii, color, n=6, ends=(True, True), phase=0, side=(1, 0, 0)):
        """skin over ellipses along a path; radii = (across, in the plane of the path), one pair per point; radius 0 closes to a point"""
        P = [V(p) for p in path]; radii = [r if isinstance(r, (tuple, list)) else (r, r) for r in radii] if isinstance(radii, (list, tuple)) and len(radii) == len(P) else [radii if isinstance(radii, (tuple, list)) else (radii, radii)] * len(P); R = []
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); u = V(side); u = (u - t * u.dot(t)).normalized(); w = t.cross(u); a, b = radii[i]
            R.append(None if a < 1e-6 else [p + u * a * math.cos(q) + w * b * math.sin(q) for q in ((k + phase) * math.tau / n for k in range(n))])
        col = lambda i: color[i] if isinstance(color, list) else color
        for i, (a, b) in enumerate(zip(R, R[1:])):
            if a is None: s.fan(b, P[i], col(i), True)
            elif b is None: s.fan(a, P[i + 1], col(i))
            else: s.strip(a, b, col(i), True)
        if ends[0] and R[0]: s.face(R[0][::-1], col(0))
        if ends[1] and R[-1]: s.face(R[-1], col(len(R) - 2))
    def plate(s, P, x0, x1, color, edge=None):
        """outline (z, y) as a plate between two x"""
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) > 0: P = P[::-1]
        A, C = [(x0, y, z) for z, y in P], [(x1, y, z) for z, y in P]; s.face(C, color); s.face(A[::-1], color); s.strip(C[::-1], A[::-1], edge or color, True)
    def board(s, c, w, h, color, n=(0, 0, 1), uv=False):
        """upright rectangle facing n (horizontal)"""
        r = V((0, 1, 0)).cross(V(n)); q = ((-1, -1), (1, -1), (1, 1), (-1, 1)); s.face([V(c) + r * a * w / 2 + V((0, b * h / 2, 0)) for a, b in q], color, [((a + 1) / 2, (b + 1) / 2) for a, b in q] if uv else None)
    def ironwork(s, path, x, w, t, color):
        """flat cast bar bent in the plane x = const: w across, t (one or one per point) in the plane"""
        t = t if isinstance(t, (list, tuple)) else [t] * len(path); r = math.sqrt(.5); P = [(x, y, z) for z, y in path]; s.tube(P, [(w * r, q * r) for q in t], color, 4, (True, True), .5)

def sheet(k, f, us, vs, color, flip=False):
    """grid of quads, f(u, v) -> point; u to the right and v up when you look at it"""
    G = [[f(u, v) for u in us] for v in vs]
    for a, b in zip(G, G[1:]): k.strip(*((b, a) if flip else (a, b)), color)

class Set:
    """the nodes of one model"""
    def __init__(s): s.parts = {}; s.turn = {}
    def __call__(s, name, mat='dream_paint', at=(0, 0, 0)):
        if name not in s.parts: s.parts[name] = (Shape(name, mat), at)
        return s.parts[name][0]

# ---------- door
def door(K, far):
    k = K('dream_door'); G = aged(STONE, 0, .10, TAUPE, .5); T = .10
    out = [(-.60, -.67), (.20, -.69), (.61, -.66), (.60, .10), (.62, .64), (.18, .68), (-.10, .655), (-.58, .69), (-.62, .05)] if not far else [(-.60, -.67), (.61, -.67), (.61, .67), (-.60, .67)]; F0 = .17          # (x, z)
    low, mid, top = [(x, 0, z) for x, z in out][::-1], [(x, T - .02, z) for x, z in out][::-1], [(x * .975, T, z * .975) for x, z in out][::-1]
    if far: k.strip(low, top, G, True)
    else: k.strip(low, mid, G, True); k.strip(mid, top, lit(G, 1.14), True)
    k.face(top, G)
    W, H, wood = .50, 2.10, aged(BONE, T, .80, RUST, .55)                           # frame: one section carried up, across and down
    sec = [(0, -.07), (0, .06), (.012, .072), (.075, .072), (.088, .055), (.11, .055), (.11, .0), (.095, .0), (.095, -.07)] if not far else [(0, -.07), (0, .07), (.11, .07), (.11, -.07)]; sec = [(a, b + F0) for a, b in sec]
    def at(d, z, i): x = W - d; return [(-x, T, z), (-x, .95, z), (-x, H - d, z), (x, H - d, z), (x, .95, z), (x, T, z)][i]
    R = [[at(d, z, i) for d, z in sec] for i in range(6)]
    if far: R = [R[i] for i in (0, 2, 3, 5)]
    for a, b in zip(R, R[1:]): k.strip(a, b, wood, True)
    hinge = (-.395, T + .012, F0 - .012); w, h, t = .785, 1.87, .042; L = K('leaf', at=hinge); hx, hy, hz = hinge; K.turn['leaf'] = 80
    paint = aged(SAGE, T, .9, rgb('7F9C82'), .6)
    if far: L.box((hx + w / 2, hy + h / 2, hz - t / 2), (w, h, t), paint)
    else:
        holes = [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)] for x0, x1 in ((.10, .35), (.435, .685)) for y0, y1 in ((.20, .74), (.98, 1.74))]
        for s in (1, -1):
            z = hz if s > 0 else hz - t; F = lambda u, v, d=0: (hx + u, hy + v, z - s * d)
            fill(L, [(0, 0), (w, 0), (w, h), (0, h)], holes, (), F, paint, flip=s < 0)
            for Q in holes:
                I = grow(Q, -.030); J = grow(Q, -.055); a, b, c = [F(*p) for p in Q], [F(*p, .014) for p in I], [F(*p, .006) for p in J]
                for p, q, cc in ((a, b, lit(paint, .72)), (b, c, lit(paint, 1.1))): L.strip(*((p, q) if s > 0 else (q, p)), cc, True)
                L.face(c if s > 0 else c[::-1], lit(paint, 1.04))
        e = [(0, 0), (w, 0), (w, h), (0, h)]; L.strip([(hx + u, hy + v, hz - t) for u, v in e], [(hx + u, hy + v, hz) for u, v in e], lit(paint, 1.1), True)
        for s in (1, -1):                                                           # knob on both sides
            c = V((hx + w - .065, hy + .88, hz if s > 0 else hz - t)); L.box(tuple(c + V((0, 0, s * .004))), (.045, .15, .008), shade(BRASS, .8), 0, 'z' if s > 0 else 'Z')
            prof = ((.014, .006), (.014, .032), (.030, .044), (.030, .060), (0, .070)); n = 7
            ring = lambda r, d: [c + V((r * math.cos(a), r * math.sin(a), s * d)) for a in (i * math.tau / n * s for i in range(n))]
            for (r1, d1), (r2, d2) in zip(prof, prof[1:]):
                if r2: L.strip(ring(r1, d1), ring(r2, d2), BRASS, True)
                else: L.fan(ring(r1, d1), c + V((0, 0, s * d2)), lit(BRASS, 1.25))
        for y in (.35, 1.0, 1.66): k.rod([(hx - .004, hy + y - .05, hz + .008), (hx - .004, hy + y + .05, hz + .008)], .011, rgb('8A6F4E'), 5, True)
        for a, b, d in (((-.60, .30), (-.30, .42), .006), ((-.30, .42), (-.13, .60), .006)): r = (V(b) - V(a)).normalized(); q = V((-r.y, r.x)) * d; k.face([(p[0] * .97, T + .001, p[1] * .97) for p in (V(a) + q, V(b) + q, V(b) - q, V(a) - q)], shade(STONE, .55))       # cracks

# ---------- phone booth
def booth(K, far):
    k = K('dream_phone_booth'); P0 = .10; W = .435; y1 = 1.86; paint = aged(TEAL, P0, .75, RUST, .5); pale = aged(MINT, 2.0, 2.01, MINT, 0)
    dirs = [((0, 0, 1), (1, 0, 0)), ((1, 0, 0), (0, 0, -1)), ((0, 0, -1), (-1, 0, 0)), ((-1, 0, 0), (0, 0, 1))]                                     # outwards, to the right
    sq = lambda w, y, c=0: [(x, y, z) for x, z in (((-w + c, w), (w - c, w), (w, w - c), (w, -w + c), (w - c, -w), (-w + c, -w), (-w, -w + c), (-w, w - c)) if c else ((-w, w), (w, w), (w, -w), (-w, -w)))]
    def tower(steps, c, n=0):
        for (a, b), cc in zip(zip(steps, steps[1:]), c): k.strip(sq(*a, n), sq(*b, n), cc, True)
    plinth = aged(PLINTH, 0, .09, SOOT, .4)
    if far:
        tower([(.49, 0), (.49, P0)], [plinth]); k.face(sq(.49, P0), plinth)
        for x in (-1, 1):
            for z in (-1, 1): k.box((x * (W - .035), (P0 + y1) / 2, z * (W - .035)), (.07, y1 - P0, .07), paint, 0, 'yY')
        for n, r in dirs:
            for y, h in ((.20, .20), (1.80, .12)): k.board(V(n) * W + V((0, y, 0)), .80, h, paint, n); k.board(V(n) * (W - .03) + V((0, y, 0)), .80, h, lit(paint, .7), tuple(-V(n)))
        k.box((0, (.3 + y1) / 2, W - .02), (.07, 1.5, .03), paint, 0, 'yY')
    else:
        tower([(.49, 0), (.49, .055), (.475, .065), (.465, .065), (.465, P0)], [plinth, shade(PLINTH, 1.25), plinth, plinth]); k.face(sq(.465, P0), shade(PLINTH, 1.1))
        for x in (-1, 1):
            for z in (-1, 1):
                c, h, b = (x * (W - .035), z * (W - .035)), .035, .009; ring = lambda y: [(c[0] + u, y, c[1] + v) for u, v in ((-h + b, h), (h - b, h), (h, h - b), (h, -h + b), (h - b, -h), (-h + b, -h), (-h, -h + b), (-h, h - b))]
                for a, d in ((P0, .7), (.7, y1)):
                    A, D = ring(a), ring(d)
                    for i in range(8): j = (i + 1) % 8; k.face((A[i], A[j], D[j], D[i]), lit(paint, 1 if i % 2 == 0 else 1.25))
        for i, (n, r) in enumerate(dirs):
            n, r = V(n), V(r); q = lambda u, y, d: n * (W - d) + r * u + V((0, y, 0))
            def rail(u0, u1, a, b, d0=.012, d1=.045, c=paint, ends=False):
                f = [q(u0, a, d0), q(u1, a, d0), q(u1, b, d0), q(u0, b, d0)]; g = [q(u0, a, d1), q(u1, a, d1), q(u1, b, d1), q(u0, b, d1)]
                k.face(f, c); k.face(g[::-1], lit(c, .8)); k.face((f[3], f[2], g[2], g[3]), lit(c, 1.2)); k.face((f[1], f[0], g[0], g[1]), lit(c, .7))
                if ends: k.face((f[1], g[1], g[2], f[2]), lit(c, .95)); k.face((f[0], f[3], g[3], g[0]), lit(c, .95))
            rail(-.365, .365, P0 + .02, .27); rail(-.365, .365, 1.76, y1)
            if i == 0:                                                              # folding door: a stile at each edge, two in the middle, a pull
                for u0, u1 in ((-.345, -.305), (-.045, -.005), (.005, .045), (.305, .345)): rail(u0, u1, .27, 1.76, .006, .040, ends=True)
                k.box(tuple(q(-.065, 1.05, -.006)), (.018, .20, .03), CHROME, 0)
            else: rail(-.365, .365, 1.00, 1.035, .018, .04)
        board_c = rgb('E5D3AE'); k.box((.12, 1.32, -.365), (.42, .86, .025), board_c, 0)                                                     # backing board, shelf, phone
        k.block((.10, .975, -.27), (.54, .035, .24), aged(WOOD, 0, .01), .006); k.plate([(-.36, .955), (-.36, .78), (-.18, .955)], .24, .265, SHELL); k.plate([(-.36, .955), (-.36, .78), (-.18, .955)], -.06, -.035, SHELL)
        body = rgb('B9B3A4'); k.block((.17, 1.20, -.285), (.23, .36, .14), body, .018, 'z', 1.12); k.block((.17, 1.345, -.205), (.20, .035, .05), body, .006, 'z'); k.board((.21, 1.27, -.212), .10, .05, rgb('5D6A62'))
        for r0 in range(3):
            for c0 in range(3): k.board((.178 + c0 * .032, 1.20 - r0 * .032, -.2125), .021, .020, SOOT)
        k.board((.20, 1.075, -.2125), .11, .035, shade(SOOT, .7)); H = SHELL; x = .075; k.rod([(x, 1.11, -.205), (x, 1.135, -.185), (x, 1.31, -.185), (x, 1.335, -.205)], .016, H, 5, True)          # handset and cord
        for y in (1.115, 1.33): k.box((x, y, -.203), (.05, .05, .035), H, 0)
        k.rod([(x, 1.09, -.20), (.045, 1.00, -.175), (.06, .90, -.13), (.125, .93, -.14), (.14, 1.045, -.215)], .007, SOOT, 3)
    c = .035; S = ([(.44, y1), (.475, 1.885), (.475, 1.915), (.45, 1.925), (.45, 2.185), (.465, 2.195), (.465, 2.225), (.40, 2.275)] if not far else [(.47, y1), (.46, 2.20), (.40, 2.275)])
    tower(S, [lit(paint, 1.15), paint, lit(paint, 1.3), paint, lit(paint, 1.2), pale, pale] if not far else [paint, pale], 0 if far else c)
    k.fan(sq(.40, 2.275, 0 if far else c), (0, 2.30, 0), pale); k.face(sq(.44, y1, 0 if far else c)[::-1], rgb('E8DEC4'))
    g = K('signs', 'glow_sign')
    for n, r in dirs:
        n, r = V(n), V(r); o = .478 if far else .4505; g.board(n * o + V((0, 2.055, 0)), .70, .165, (1, 1, 1), tuple(n), True)
        if not far:
            A = [n * .4505 + r * a * .35 + V((0, 2.055 + b * .0825, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; E = [n * .463 + r * a * .372 + V((0, 2.055 + b * .1045, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; k.strip(E, A, lit(paint, .8), True); k.strip([p - n * .0125 for p in E], E, lit(paint, 1.1), True)
    if not far:
        g.face([(x, y1 - .022, z) for x, z in ((-.12, .12), (-.12, -.12), (.12, -.12), (.12, .12))], (1, 1, 1), [(.5, .5)] * 4); k.strip(sq(.12, y1 - .022), sq(.14, y1), BONE, True)
        gl = K('glass', 'dream_glass')
        for i, (n, r) in enumerate(dirs):
            for u, w in ((((-.175), .26), (.175, .26)) if i == 0 else ((0, .73),)): gl.board(V(n) * (W - .026) + V(r) * u + V((0, 1.015, 0)), w, 1.49, (1, 1, 1), n)

# ---------- television
def tv(K, far):
    k = K('dream_tv'); zf, zc = .195, -.02; w, y0, y1 = .36, .045, .60; case = aged(CASE, y0, .30, TAUPE, .45)
    sx, sy, sw, sh = -.085, .330, .222, .208                                         # middle and half size of the screen
    if far:
        k.box((0, .0225, .0), (.60, .045, .34), SOOT, 0, 'y'); k.box((0, (y0 + y1) / 2, (zf + zc) / 2), (.72, y1 - y0, zf - zc), case); k.box((0, .335, -.105), (.66, .46, .17), SHELL, 0, 'Z')
        k.board((sx, sy, zf + .002), sw * 2 + .05, sh * 2 + .05, SHELL); K('screen', 'glow_screen').board((sx, sy, zf + .006), sw * 2, sh * 2, (1, 1, 1), (0, 0, 1), True); k.board((.255, .33, zf + .002), .12, .42, shade(SHELL, .8))
    else:
        k.block((0, .0185, .005), (.62, .053, .34), SOOT, .008, 'y', 1.5)
        O = soft([(-w, y0), (w, y0), (w, y1), (-w, y1)], .035, 2); I = grow(O, -.016); hole = soft([(sx - sw - .026, sy - sh - .026), (sx + sw + .026, sy - sh - .026), (sx + sw + .026, sy + sh + .026), (sx - sw - .026, sy + sh + .026)], .05, 2); side = [(.192, .096), (.328, .096), (.328, .564), (.192, .564)]
        ring = lambda P, z: [(x, y, z) for x, y in P]
        k.strip(ring(O, zc), ring(O, zf - .016), case, True); k.strip(ring(O, zf - .016), ring(I, zf), lit(case, 1.18), True); k.strip(ring(grow(O, -.016), zc - .012), ring(O, zc), lit(case, .9), True)
        fill(k, I, [hole, side], (), lambda x, y: (x, y, zf), case)
        k.face(ring(grow(O, -.016), zc - .012)[::-1], shade(SHELL, .8))
        N = len(hole); scr = soft([(sx - sw, sy - sh), (sx + sw, sy - sh), (sx + sw, sy + sh), (sx - sw, sy + sh)], .055, 2)           # dark mask, then the bulging tube
        k.strip(ring(hole, zf), ring(grow(hole, -.012), zf - .018), shade(SHELL, .75), True); k.strip(ring(grow(hole, -.012), zf - .018), ring(scr, zf - .020), shade(SOOT, 1.3), True)
        bulge = lambda x, y: zf - .020 + .034 * max(0, 1 - ((x - sx) / sw) ** 2 * .55 - ((y - sy) / sh) ** 2 * .45) ** .8
        g = K('screen', 'glow_screen'); g.paint = True; rr = [[(sx + (x - sx) * f, sy + (y - sy) * f) for x, y in scr] for f in (1, .62)]; uv = lambda p: ((p[0] - sx + sw) / (2 * sw), (p[1] - sy + sh) / (2 * sh)); z3 = lambda p, e=False: (*p, zf - .020 if e else bulge(*p))
        for i in range(len(scr)):
            j = (i + 1) % len(scr); a, b, c, d = rr[0][i], rr[0][j], rr[1][j], rr[1][i]; g.face((z3(a, 1), z3(b, 1), z3(c), z3(d)), [(.42, .50, .52)] * 2 + [(1, 1, 1)] * 2, [uv(q) for q in (a, b, c, d)]); m = (sx, sy); g.face((z3(d), z3(c), z3(m)), (1, 1, 1), [uv(q) for q in (d, c, m)])
        k.strip(ring(side, zf), ring(grow(side, -.008), zf - .008), SOOT, True); k.face(ring(grow(side, -.008), zf - .008), rgb('8B7B6B')); cx = .26; z = zf - .008
        for cy, r in ((.495, .034), (.405, .034), (.140, .012), (.140, -.012)):       # two dials, two small knobs
            x = cx if abs(r) > .02 else cx + math.copysign(.026, r); r = abs(r); n = 9 if r > .02 else 5; c = lambda q, d: [(x + q * math.cos(a), cy + q * math.sin(a), z + d) for a in (i * math.tau / n for i in range(n))]
            if r > .02: k.strip(c(r * 1.18, .001), c(r * 1.1, .007), CHROME, True); k.face(c(r * 1.1, .007), CHROME)
            k.strip(c(r * .85, .007 if r > .02 else 0), c(r * .70, .030), SOOT, True); k.face(c(r * .70, .030), shade(SOOT, 1.7))
            if r > .02: k.box((x, cy, z + .034), (.008, r * 1.25, .010), CHROME, 0, 'z')
        for i in range(7): k.board((cx, .325 - i * .021, z + .001), .095, .009, shade(SOOT, .6))
        A, D = soft([(-.335, .095), (.335, .095), (.335, .570), (-.335, .570)], .03, 1), soft([(-.285, .135), (.285, .135), (.285, .525), (-.285, .525)], .03, 1); z0, z1, z2 = zc - .012, zc - .105, zc - .170
        k.strip(ring(A, z1), ring(A, z0), SHELL, True); k.strip(ring(D, z2), ring(A, z1), lit(SHELL, .9), True); k.face(ring(D, z2)[::-1], shade(SHELL, .75))
        for i in range(5): k.board((0, .24 + i * .045, z2 - .001), .30, .016, shade(SOOT, .6), (0, 0, -1))
    k.turned([(.050, y1 - .002), (.046, y1 + .018), (.020, y1 + .034), (0, y1 + .038)], SHELL, 8 if not far else 4, (.06, .03))
    for a in (-1, 1):
        p, q = V((.06 + a * .01, y1 + .028, .03)), V((.06 + a * .135, y1 + .275, .0)); k.rod([p, q], .0055, CHROME, 3)
        if not far: k.turned([(0, q.y - .012), (.011, q.y), (0, q.y + .012)], SHELL, 5, (q.x, q.z))

# ---------- drinks machine
def vending(K, far):
    k = K('dream_vending'); w, d, y0, y1 = .475, .31, .075, 1.80
    def coral(p):
        """coral that has faded to a cold blue low on one side"""
        q = max(0, min(1, (1.05 - p.y) / .75)) * max(0, min(1, (p.x + .25) / .55)) * (1 if p.z > -.25 else .8); c = mix(CORAL, SKY, min(.95, q * 1.25 * wob(p, .8, 1.2))); return shade(mix(c, TAUPE, .30 * max(0, (.28 - p.y) / .22)), wob(p, .97, 1.04))
    px, py, pw, ph = -.105, 1.135, .29, .52                                          # the lit board: middle, half size
    if far:
        k.box((0, .0375, 0), (.84, .075, .54), SOOT, 0, 'yY'); k.box((0, (y0 + y1) / 2, 0), (.95, y1 - y0, .62), coral); K('panel', 'glow_panel').board((px, py, d + .006), pw * 2, ph * 2, (1, 1, 1), (0, 0, 1), True); k.board((px, .36, d + .004), .50, .16, SOOT); k.board((.33, 1.02, d + .004), .12, .42, SHELL); return
    for x in (-.40, .40):
        for z in (-.25, .25): k.box((x, .0375, z), (.07, .075, .07), SOOT, 0, 'yY')
    zd = .215; b = .018; ys = (y0, .30, .62, .95, 1.3, y1 - b)                       # cabinet, then the door in front of it with a dark gap
    for s in (1, -1): sheet(k, lambda z, y: (s * w, y, -s * z), (-zd, -.02, d - b), ys, coral) if s > 0 else sheet(k, lambda z, y: (-w, y, z), (-d + b, .02, zd), ys, coral)
    k.face([(x, y1, z) for x, z in ((-w + b, zd), (w - b, zd), (w - b, -d + b), (-w + b, -d + b))], lit(coral, 1.06))
    k.face([(w, y1 - b, zd), (w, y1 - b, -d + b), (w - b, y1, -d + b), (w - b, y1, zd)], lit(coral, 1.2)); k.face([(-w, y1 - b, -d + b), (-w, y1 - b, zd), (-w + b, y1, zd), (-w + b, y1, -d + b)], lit(coral, 1.2))
    back = [(w, y0), (w, y1 - b), (w - b, y1), (-w + b, y1), (-w, y1 - b), (-w, y0)]; k.face([(x, y, -d + b) for x, y in back[::-1]], aged(shade(CORAL, .8), y0, .8, TAUPE, .5)); k.face([(x, y, zd) for x, y in back], SOOT); k.face([(-w, y0, zd), (-w, y0, -d + b), (w, y0, -d + b), (w, y0, zd)], SOOT)
    for i in range(8): k.board((0, .30 + i * .045, -d + b - .002), .62, .018, SOOT, (0, 0, -1))
    k.board((0, 1.15, -d + b - .002), .80, .75, shade(CORAL, .72), (0, 0, -1))
    O = [(-w + .03, y0), (w - .03, y0), (w, y0 + .03), (w, y1 - .03), (w - .03, y1), (-w + .03, y1), (-w, y1 - .03), (-w, y0 + .03)]; I = grow(O, -.014); R = lambda P, z: [(x, y, z) for x, y in P]
    k.strip(R(O, zd + .012), R(O, d - .014), coral, True); k.strip(R(O, d - .014), R(I, d), lit(coral, 1.2), True); k.strip(R(grow(O, -.012), zd - .03), R(grow(O, -.012), zd + .012), SOOT, True); k.face(R(O, zd + .012)[::-1], SOOT)
    rect = lambda cx, cy, a, c, r=0: soft([(cx - a, cy - c), (cx + a, cy - c), (cx + a, cy + c), (cx - a, cy + c)], r, 2) if r else [(cx - a, cy - c), (cx + a, cy - c), (cx + a, cy + c), (cx - a, cy + c)]
    H = rect(px, py, pw + .028, ph + .028, .05); slot = rect(px, .365, .27, .085, .02); ctl = rect(.335, 1.03, .072, .24); kick = [(-.33, .115), (.33, .115), (.28, .165), (-.28, .165)]
    fill(k, I, [H, slot, ctl, kick], (.30, .62, .95, 1.3), lambda x, y: (x, y, d), coral)
    P = rect(px, py, pw, ph, .035); k.strip(R(H, d), R(grow(H, .0), d + .008), lit(coral, .8), True); k.strip(R(H, d + .008), R(P, d + .004), rgb('B9776B'), True)
    g = K('panel', 'glow_panel'); g.face(R(P, d + .004), (1, 1, 1), [((x - px + pw) / (2 * pw), (y - py + ph) / (2 * ph)) for x, y in P])
    for S, z in ((slot, .05), (kick, .03)): J = grow(S, -.008); k.strip(R(S, d), R(J, d - z), shade(SOOT, .7), True); k.face(R(J, d - z), shade(SOOT, .5))
    k.face([(px + x, y, z) for x, y, z in ((-.25, .315, d - .018), (.25, .315, d - .018), (.25, .435, d - .040), (-.25, .435, d - .040))], rgb('6D6660'))         # flap
    k.strip(R(ctl, d), R(grow(ctl, -.006), d - .010), SOOT, True); k.face(R(grow(ctl, -.006), d - .010), SHELL); z = d - .010
    k.board((.335, 1.205, z + .002), .085, .070, rgb('9CC79B'))
    for i in range(3): k.board((.335, 1.135 - i * .028, z + .002), .070, .014, CHROME)
    k.block((.335, .965, z + .008), (.085, .085, .016), CHROME, .004, 'z'); k.board((.335, .975, z + .017), .010, .045, SOOT); k.block((.335, .855, z + .008), (.085, .070, .016), SOOT, .004, 'z', 1.6)
    k.block((.335, .365, d + .003), (.085, .085, .012), SHELL, .003, 'z'); k.board((.335, .36, d + .010), .050, .045, shade(SOOT, .6))

# ---------- bench
def bench(K, far):
    k = K('dream_bench'); iron = aged(IRON, 0, .30, rgb('6B5A4A'), .5); L = .65
    back = [(-.27, .014), (-.235, .10), (-.215, .25), (-.205, .40), (-.235, .58), (-.285, .75), (-.312, .782)]
    front = [(.235, .014), (.215, .12), (.215, .30), (.245, .40), (.27, .445)]; arm = [(.27, .435), (.285, .52), (.26, .60), (.19, .635), (.09, .625), (-.02, .575), (-.12, .545), (-.225, .55)]
    seat = [(-.21, .375), (0, .365), (.235, .400)]; arch = [(-.25, .09), (-.16, .22), (0, .275), (.14, .22), (.222, .09)]; curl = [(.275, .50), (.20, .470), (.165, .525), (.215, .555)]
    for s in (1, -1):
        x = s * L
        if far:
            for p, t in (([back[0], back[3], back[6]], .045), ([front[0], front[2], arm[2], arm[4], arm[7]], .04)): k.ironwork(p, x, .05, t, iron)
            continue
        k.ironwork(back, x, .050, [.072, .052, .048, .056, .050, .044, .060], iron); k.ironwork(front, x, .050, [.072, .052, .048, .052, .050], iron); k.ironwork(arm, x, .046, [.046, .044, .044, .046, .042, .038, .038, .038], lit(iron, 1.1))
        k.ironwork(seat, x, .040, .034, iron); k.ironwork(arch, x, .034, .036, iron); k.ironwork(curl, x, .034, [.030, .028, .028, .034], lit(iron, 1.1))
        for z in (-.275, .24): k.box((x, .009, z), (.075, .018, .095), iron, 0, 'y')
    def slat(z, y, a, w, t, i):
        """plank along x, its broad side leaning a degrees from level"""
        wood = mix(WOOD, rgb('C2A283'), random.Random(i).random()); u, n = V((0, math.sin(rad(a)), math.cos(rad(a)))), V((0, math.cos(rad(a)), -math.sin(rad(a)))); c = V((0, y, z)); e = .007
        sec = [(-w / 2, 0), (w / 2, 0), (w / 2, t - e), (w / 2 - e, t), (-w / 2 + e, t), (-w / 2, t - e)] if not far else [(-w / 2, 0), (w / 2, 0), (w / 2, t), (-w / 2, t)]; xs = (-L + .015, .07 * (-1) ** i, L - .015) if not far else (-L + .01, L - .01)
        R = [[c + V((x, 0, 0)) + u * p + n * q for p, q in sec] for x in xs]
        col = lambda p: shade(wood, wob(p, .80, 1.12))
        for a1, b1 in zip(R, R[1:]): k.strip(b1, a1, col, True)
        k.face(R[-1][::-1], shade(wood, .8)); k.face(R[0], shade(wood, .8))
    S = ((-.135, .398), (-.045, .392), (.045, .394), (.135, .404), (.225, .418)) if not far else ((.04, .395),)
    for i, (z, y) in enumerate(S): slat(z, y, 0 if i < 3 else 5, .080 if not far else .44, .026, i)
    for i, (z, y) in enumerate(((-.190, .485), (-.210, .565), (-.233, .645), (-.256, .725)) if not far else ((-.222, .61),)): slat(z, y, 107, .077 if not far else .30, .024, i + 7)
    if not far: k.box((0, .386, .045), (.045, .018, .36), iron, 0, 'Yz')

# ---------- slide
def slide(K, far):
    k = K('dream_slide'); Y = .92; yel, red, teal = aged(MUSTARD, 0, .30, RUST, .45), aged(ROSE, 0, .35, TAUPE, .5), aged(TEAL, 0, .35, RUST, .45); W = .215; t = .035
    path = [(-.16, Y, 0), (-.03, Y - .015, .5), (.07, Y - .09, 1), (.30, .645, 1), (.53, .37, 1), (.68, .215, 1), (.80, .165, .9), (.98, .150, .75), (1.05, .147, .45)]      # z, height of the bed, how high the sides stand
    if far: path = [path[i] for i in (0, 2, 5, 7)]
    bed = lambda p: shade(mix(mix(MUSTARD, BONE, .25), rgb('86C2B4'), max(0, min(1, (.62 - p.y) / .30))), wob(p, .93, 1.06)); R = []
    for i, (z, y, h) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]; d = V((0, b[1] - a[1], b[0] - a[0])).normalized(); n = V((0, d.z, -d.y)); c = V((0, y, z)); up = n * (.04 + .09 * h)
        R.append([c + V((x, 0, 0)) + q for x, q in ((-W - t, -n * .045), (W + t, -n * .045), (W + t, up), (W, up), (W, n * 0), (-W, n * 0), (-W, up), (-W - t, up))])
    col = (lit(teal, .75), red, lit(red, 1.18), lit(red, .85), bed, lit(yel, .85), lit(yel, 1.18), yel)
    for a, b in zip(R, R[1:]):
        for i in range(8): j = (i + 1) % 8; k.face((a[i], b[i], b[j], a[j])[::-1], col[i])
    for r, f in ((R[0], -1), (R[-1], 1)):
        for q, c in (((0, 5, 6, 7), yel), ((0, 1, 4, 5), lit(teal, 1.1)), ((1, 2, 3, 4), red)): k.face([r[i] for i in q][::f], c)
    zb, zf = -.60, -.10; S = W + t
    k.block((0, Y - .025, (zb + zf) / 2), (S * 2 + .02, .05, zf - zb), red, .008 if not far else 0)
    for x in (-S + .03, S - .03):                                                    # two legs in front, ladder behind
        k.rod([(x, 0, -.13), (x, Y - .05, -.13)], .030, teal, 7 if not far else 4)
        s = 1 if x > 0 else -1; P = [(-.49, Y - .04), (-.59, Y - .04), (-1.05, 0), (-.95, 0)]; k.plate(P, x - .018, x + .018, red, lit(red, 1.15))
    for i in range(4 if not far else 2):
        q = (i + 1) / 5 if not far else (i + 1) / 3; y = Y * q; z = -1.0 + .40 * q; k.box((0, y, z), (S * 2 - .09, .030, .085), lit(teal, 1.05), 0)
    for s, c in ((-1, yel), (1, teal)):
        x = s * (S - .012); n = 6 if not far else 3; top = 1.48; r = .020
        loop = [(-.55, Y - .01), (-.55, top - .09), (-.52, top - .025), (-.46, top), (-.24, top), (-.18, top - .025), (-.15, top - .09), (-.15, Y - .01)] if not far else [(-.55, Y), (-.55, top), (-.15, top), (-.15, Y)]; k.rod([(x, y, z) for z, y in loop], r, c, n)
        if not far:
            for z in (-.45, -.35, -.25): k.rod([(x, Y - .01, z), (x, top - .004, z)], .013, c, 4)
        g = [(-.55, 1.24), (-.66, 1.27), (-.80, 1.14), (-1.06, .62), (-1.06, .50), (-.82, .40)] if not far else [(-.55, 1.24), (-.74, 1.22), (-1.06, .55), (-.82, .40)]; k.rod([(x + s * .012 * (i > 0), y, z) for i, (z, y) in enumerate(g)], .017, c, 5 if not far else 3, True)

# ---------- carousel horse
TORSO = [(-.50, 1.005, .0, .0), (-.465, .995, .115, .125), (-.35, .975, .182, .192), (-.10, .930, .178, .180), (.08, .925, .178, .185), (.24, .950, .180, .205), (.36, .985, .150, .195), (.44, 1.01, .090, .130), (.475, 1.02, 0, 0)]       # z, height, half width, half height
def torso(z):
    for a, b in zip(TORSO, TORSO[1:]):
        if z <= b[0]: q = (z - a[0]) / (b[0] - a[0]); return [x + (y - x) * q for x, y in zip(a[1:], b[1:])]
    return TORSO[-1][1:]
def hide(p, a, o): """point on the body at length p, angle a from the top (degrees, + = left), o above the skin"""; y, rx, ry = torso(p); return (math.sin(rad(a)) * (rx + o), y + math.cos(rad(a)) * (ry + o), p)
def horse(K, far):
    k = K('horse'); skin = lambda p: shade(mix(HIDE, rgb('C9B6A4'), max(0, min(.75, (.95 - p.y) / .5))), wob(p, .97, 1.03)); n = 9 if not far else 6
    T = TORSO if not far else [TORSO[i] for i in (0, 2, 3, 5, 6, 8)]
    k.tube([(0, y, z) for z, y, *_ in T], [(a, b) for *_, a, b in T], skin, n)
    # neck and head
    N = [(.24, .99, .125, .215), (.345, 1.16, .108, .180), (.425, 1.32, .084, .135), (.49, 1.47, .062, .080)]; N = N if not far else [N[i] for i in (0, 2, 3)]
    k.tube([(0, y, z) for z, y, *_ in N], [(a, b) for *_, a, b in N], skin, 7 if not far else 5)
    H = [(.420, 1.495, .045, .050), (.475, 1.470, .072, .096), (.550, 1.405, .077, .104), (.620, 1.315, .062, .080), (.685, 1.222, .055, .066), (.710, 1.182, .040, .048)]; H = H if not far else [H[i] for i in (0, 2, 3, 5)]
    k.tube([(0, y, z) for z, y, *_ in H], [(a, b) for *_, a, b in H], [skin] * (len(H) - 2) + [lambda p: mix(HIDE, SADDLE, .35)], 7 if not far else 5)
    legs = ((.085, [(.30, .93, .075, .110), (.42, .80, .062, .082), (.545, .695, .046, .050), (.535, .62, .036, .040), (.462, .47, .031, .033)], (.425, .385)),          # (height of the knee and so on)
            (-.085, [(.28, .90, .075, .110), (.315, .745, .060, .075), (.36, .61, .045, .048), (.325, .545, .035, .038), (.215, .432, .030, .032)], (.150, .365)),
            (.095, [(-.33, .93, .085, .145), (-.37, .78, .072, .105), (-.46, .665, .046, .058), (-.575, .60, .038, .046), (-.648, .435, .030, .033)], (-.700, .355)),
            (-.095, [(-.30, .92, .085, .145), (-.27, .76, .072, .100), (-.30, .635, .046, .056), (-.395, .55, .038, .046), (-.422, .39, .030, .033)], (-.455, .305)))
    for x, P, (hz, hy) in legs:
        P = (P if not far else [P[i] for i in (0, 2, 4)]) + [(hz, hy, P[-1][2] * 1.45, P[-1][3] * 1.5)]; w = lambda i: x * (1 if i else .86)
        k.tube([(w(i), y, z) for i, (z, y, *_) in enumerate(P)], [(a, b) for *_, a, b in P], [skin] * (len(P) - 2) + [HOOF], 6 if not far else 4, (False, True))
    skin_faces = [list(f) for f in k.F]
    # mane, forelock, tail
    lock = lambda p: shade(mix(MANE, rgb('F0DDB8'), max(0, min(1, (p.y - 1.05) / .5)) * .6), wob(p, .88, 1.1))
    if far:
        k.tube([(0, 1.55, .47), (0, 1.38, .33), (0, 1.12, .17)], [(.03, .03), (.075, .06), (.03, .02)], lock, 4); k.tube([(0, 1.08, -.46), (0, 1.13, -.60), (0, .92, -.70), (0, .70, -.80)], [.03, (.05, .06), (.05, .07), 0], lock, 4)
    else:
        for i, (z, y, zz, yy, r) in enumerate(((.450, 1.525, .385, 1.37, .042), (.395, 1.445, .305, 1.26, .050), (.330, 1.32, .225, 1.15, .052), (.265, 1.205, .145, 1.09, .044))):
            for s in (1, -1): k.tube([(s * .012, y, z), (s * (.062 + .010 * i), (y * .62 + yy * .38) + .005, z * .45 + zz * .55 - .01), (s * (.078 + .011 * i), yy, zz), (s * (.066 + .011 * i), yy - .055, zz - .035)], [(r * .5, r * .9), (r * .6, r * 1.45), (r * .45, r * 1.1), 0], lock, 4, (False, False))
        k.tube([(0, 1.545, .445), (.01, 1.565, .520), (.012, 1.490, .605), (.005, 1.43, .628)], [(.030, .020), (.036, .020), (.024, .014), 0], lock, 4)
        k.tube([(0, 1.085, -.455), (0, 1.135, -.545), (0, 1.11, -.655), (0, .96, -.715), (0, .80, -.725), (0, .69, -.80)], [(.026, .026), (.042, .044), (.056, .070), (.060, .080), (.046, .062), 0], lock, 6, (False, False))
        for s in (1, -1):
            k.tube([(s * .040, 1.525, .470), (s * .050, 1.575, .485), (s * .046, 1.628, .497)], [(.022, .018), (.020, .016), 0], [skin, lambda p: HIDE], 4, (False, False))                # ears
            e = V((s * .0775, 1.418, .566)); k.face([e + V((s * (.001 - abs(u) * .10), v - u * .5, u * .8)) for u, v in ((-.030, -.002), (-.014, .020), (.014, .021), (.030, -.002), (.012, -.018), (-.014, -.017))][::s], rgb('3A2B26')); k.face([e + V((s * .003, .010 + v, .006 + u)) for u, v in ((-.006, 0), (0, .007), (.006, 0), (0, -.007))][::s], BONE)
            e = V((s * .0520, 1.222, .690)); k.face([e + V((0, v, u)) for u, v in ((-.009, 0), (0, .010), (.009, 0), (0, -.010))][::s], rgb('8A5A55'))
        # bridle: three straps round the head, one along the cheek
        def strap(z, y, a, b, lean=.57, wide=.011, c=SADDLE): d = V((0, -lean, 1)).normalized(); p = V((0, y, z)); k.tube([p - d * wide, p + d * wide], [(a + .005, b + .005)] * 2, c, 7, (False, False))
        strap(.643, 1.282, .060, .077, 1.4); strap(.520, 1.431, .0755, .1005, .95)
        for s in (1, -1):
            A, C = V((s * .082, 1.415, .530)), V((s * .066, 1.285, .640)); u = V((0, .010, .006)); k.face([A - u, C - u, C + u, A + u][::-s], SADDLE)
            k.turned([(0, 1.269), (.016, 1.285), (0, 1.301)], GOLD, 4, (s * .064, .643))
            k.rod([(s * .066, 1.28, .643), (s * .135, 1.16, .40), (s * .07, 1.10, .10)], .007, SADDLE, 3)
    # cloth, saddle, girth, breast and rump straps
    m = 8 if not far else 5; ang = lambda top: [top * (-1 + 2 * i / (m - 1)) for i in range(m)]
    def wrap(z0, z1, top, o, c, cols, edge=0):
        f = lambda u, v: hide(u, v, o); sheet(k, lambda a, z: hide(z, a, o), ang(top), cols or (z0, z1), c, True)
    if not far: wrap(-.235, .155, 104, .012, GOLD, None)
    wrap(-.21, .13, 96, .017, CLOTH, None)
    lift = {-.185: .085, -.13: .055, -.05: .030, .04: .034, .095: .075} if not far else {-.185: .08, -.05: .03, .095: .07}; zs = sorted(lift)
    def seat(a, z):
        q = abs(a) / 78; o = .034 + lift[z] * max(0, 1 - q * 1.25) ** .8; p = V(hide(z * (1 - .32 * q ** 2) - .012, a, o)); return p
    sheet(k, seat, ang(78), zs, lambda p: shade(SADDLE, .88 + .25 * max(0, min(1, (p.y - 1.0) / .18))), True)
    for z, f in ((zs[0], 1), (zs[-1], -1)): E = [seat(a, z) for a in ang(78)]; D = [V(hide(z * (1 - .32 * (a / 78) ** 2) - .012, a, .012)) for a in ang(78)]; k.strip(*((E, D) if f > 0 else (D, E)), shade(SADDLE, .8))
    if not far:
        g = [hide(-.03, a, .015) for a in range(75, 290, 35)]; g2 = [hide(.02, a, .015) for a in range(75, 290, 35)]; k.strip(g2, g, shade(SADDLE, .8))
    tree = BVHTree.FromPolygons(*(lambda F: ([v for f in F for v in f], [tuple(range(sum(len(g) for g in F[:i]), sum(len(g) for g in F[:i + 1]))) for i in range(len(F))]))(skin_faces))
    def hoop(zc, front, ys, tassels):
        """strap round the chest (front = 1) or the rump (-1), laid on the real surface by rays from outside; gold drops hang from it"""
        for s in (1, -1):
            rows = []; m = len(ys)
            for dy in (-.024, .024):
                r = []
                for i, y in enumerate(ys):
                    a = math.pi / 2 * (1 - i / (m - 1)); d = V((s * math.sin(a), 0, front * math.cos(a))); c = V((0, y + dy, zc)); hit = tree.ray_cast(c + d * 2, -d)[0]; r.append((hit or c + d * .15) + d * (.021 if front > 0 or far else .013))
                rows.append(r)
            k.strip(*(rows if (s > 0) != (front > 0) else rows[::-1]), SADDLE)
            if not far:
                for i in tassels: p = (rows[0][i] + rows[0][i + 1]) / 2 + V((s * .006, .004, 0)); k.tube([p, p + V((s * .006, -.050, 0))], [.006, .019], GOLD, 3, (False, True))
    hoop(.14, 1, (1.02, 1.0, .98, .965, .95, .945, .945) if not far else (1.02, .98, .955, .945, .945), (1, 2)); hoop(-.20, -1, (1.00, .995, .985, .98, .98) if not far else (1.00, .995, .985, .98, .98), (0, 1))
    # foot and twisted pole: a light and a dark thread on six corners
    for f in k.F:                                                                    # the whole horse a size up, round its middle
        for v in f: v.x *= 1.12; v.y = .95 + (v.y - .95) * 1.14; v.z *= 1.14
    p = K('pole'); sides = 6 if not far else 4; brass = aged(BRASS, 0, .05, RUST, .3)
    p.turned([(.27, 0), (.27, .030), (.250, .045), (.080, .070), (.055, .105), (.030, .12)] if not far else [(.27, 0), (.25, .04), (.06, .08), (.03, .12)], brass, 10 if not far else 8)
    def turn(y0, y1, m):
        R = [[(.036 * math.sin(a), y0 + (y1 - y0) * j / m, .036 * math.cos(a)) for a in ((i + j * .6) * math.tau / sides for i in range(sides))] for j in range(m + 1)]
        for a, b in zip(R, R[1:]):
            for i in range(sides): c = lit(BRASS, (1.18, .96, .74)[i % 3]); j = (i + 1) % sides; p.face((a[i], a[j], b[j], b[i]), c)
    if far: p.rod([(0, .12, 0), (0, 2.08, 0)], .030, BRASS, 4)
    else: turn(.12, .74, 6); turn(.74, 1.03, 1); turn(1.03, 2.055, 10)
    p.turned([(.030, 2.045), (.050, 2.060), (.050, 2.080), (.036, 2.090), (.062, 2.130), (.050, 2.180), (0, 2.20)] if not far else [(.03, 2.08), (.058, 2.14), (0, 2.20)], lit(BRASS, 1.1), 7 if not far else 4)

# ---------- floor lamp
def lamp(K, far):
    k = K('dream_floor_lamp'); n = 14 if not far else 6; brass = aged(BRASS, 0, .06, RUST, .35)
    k.turned([(.205, 0), (.205, .022), (.190, .036), (.110, .048), (.060, .070), (.040, .078), (.040, .10), (.024, .115)] if not far else [(.205, 0), (.19, .035), (.03, .08), (.024, .115)], brass, n)
    y0, y1, r0, r1 = 1.255, 1.665, .285, .180
    k.turned([(.024, .115), (.021, 1.07), (.036, 1.082), (.036, 1.10), (.025, 1.115), (.044, 1.15), (.027, 1.195), (.022, 1.30)] if not far else [(.024, .115), (.022, 1.12), (.04, 1.15), (.022, 1.30)], [lit(BRASS, .95)] + [lit(BRASS, 1.15)] * 6, 8 if not far else 4)
    g = K('shade', 'glow_shade'); g.paint = True; m = 18 if not far else 8; ring = lambda r, y, d=0, off=0: [((r + (d if i % 2 else 0)) * math.sin(a), y, (r + (d if i % 2 else 0)) * math.cos(a)) for i, a in ((i, (i + off) * math.tau / (m * (2 if d else 1))) for i in range(m * (2 if d else 1)))]
    if far: g.strip(ring(r0, y0), ring(r1, y1), (1, 1, 1), True); g.face(ring(r1, y1), (.8, .8, .8)); g.face(ring(r0, y0)[::-1], (1, 1, 1)); return
    A, D = ring(r0, y0, .011), ring(r1, y1, .008)
    for i in range(len(A)): j = (i + 1) % len(A); a, b = (1, .68) if i % 2 else (.68, 1); g.face((A[i], A[j], D[j], D[i]), [(x, x * .97, x * .92) for x in (a, b, b, a)])
    g.strip(ring(r1 - .006, y1), ring(r0 - .006, y0), (1, 1, 1), True)
    for r, y, h in ((r0, y0, .018), (r1, y1 - .014, .016)):                           # trim at both edges
        d = .016; P, Q = ring(r + d, y - .004), ring(r + d - .004, y + h); k.strip(P, Q, lit(BRASS, 1.35), True); k.strip(ring(r - .013, y - .004), P, lit(BRASS, .9), True); k.strip(Q, ring(r - .013, y + h), lit(BRASS, 1.5), True)
    for i in range(3): a = i * math.tau / 3 + .4; k.rod([(.0, 1.655, .0), (r1 * math.sin(a), 1.655, r1 * math.cos(a))], .005, BRASS, 3)
    k.rod([(0, 1.30, 0), (0, 1.66, 0)], .007, BRASS, 3); k.turned([(.007, 1.655), (.018, 1.672), (.018, 1.685), (0, 1.70)], lit(BRASS, 1.1), 6)
    g.turned([(0, 1.375), (.030, 1.395), (.038, 1.43), (.022, 1.475), (.014, 1.50)], (1, 1, 1), 6)                                       # bulb
    k.rod([(.10, 1.33, .09), (.10, 1.06, .09)], .0045, BRASS, 3); k.rod([(.022, 1.29, .012), (.10, 1.33, .09)], .004, BRASS, 3); k.turned([(0, 1.020), (.015, 1.042), (0, 1.072)], lit(BRASS, 1.2), 5, (.10, .09))

# ---------- lights: suggested values for three.js physical lights at exposure 1, not measured in a game
def light(at, k, intensity, reach, aim=None, angle=None, color=None): return dict(name='light_1', at=list(at), **({'aim': list(aim)} if aim else {}), type='spot' if aim else 'point', kelvin=k, color=color or kelvin(k), intensity=intensity, range=reach, **({'angle': angle} if aim else {}))
LIGHTS = {'dream_door': light((.1, 1.25, -.25), 4000, 2.0, 3), 'dream_phone_booth': light((0, 1.78, 0), 3000, 2.5, 4), 'dream_tv': light((-.085, .335, .24), 7500, 2.5, 3, (0, 0, 1), 65, '#D2F0F2'),
          'dream_vending': light((-.105, 1.135, .36), 3800, 5, 4, (0, -.174, .985), 68), 'dream_bench': light((0, 2.6, .15), 2800, 14, 4, (0, -1, 0), 32), 'dream_slide': light((0, 2.9, .1), 2800, 16, 4.5, (0, -1, 0), 36),
          'dream_carousel_horse': light((0, 3.0, .6), 2700, 14, 4.5, (0, -.970, -.243), 30), 'dream_floor_lamp': light((0, 1.43, 0), 2700, 5, 5)}
MOOD = ('dream_door', 'dream_bench', 'dream_slide', 'dream_carousel_horse')          # these have no lamp of their own: the light is only a suggestion for the scene
MAKE = {'dream_door': door, 'dream_phone_booth': booth, 'dream_tv': tv, 'dream_vending': vending, 'dream_bench': bench, 'dream_slide': slide, 'dream_carousel_horse': horse, 'dream_floor_lamp': lamp}

def aimed(d):
    """rotation that turns -Z to d"""
    a, b = V((0, 0, -1)), V(d).normalized(); q = a.rotation_difference(b) if a.dot(b) > -.99999 else None; return [0, 1, 0, 0] if q is None else [round(x, 6) for x in (q.x, q.y, q.z, q.w)]
def finish(path, light, turn):
    g, blob = glb.load(path); g.pop('extensionsUsed', None) if not g.get('extensionsUsed') else None
    for n in g['nodes']:
        if n.get('name') in turn: a = rad(turn[n['name']]) / 2; n['rotation'] = [0, round(math.sin(a), 6), 0, round(math.cos(a), 6)]
    if light:
        n = {'name': light['name'], 'translation': light['at'], 'extras': {k: v for k, v in light.items() if k not in ('name', 'at', 'aim')}}
        if 'aim' in light: n['rotation'] = aimed(light['aim'])
        g['scenes'][g.get('scene', 0)]['nodes'].append(len(g['nodes'])); g['nodes'].append(n)
    glb.save(path, g, blob)

GLOW = dict(glow_sign=('C9BC98', 'FFE3A8', .62), glow_screen=('B4CFD0', 'BCE6E6', .58), glow_panel=('CFC3A4', 'FFE9BC', .66), glow_shade=('E6D8B8', 'FFDCA0', .42))       # colour, light, strength
def build(name, out, far):
    bpy.ops.wm.read_factory_settings(use_empty=True); made = {}
    def mats(n):
        if n not in made:
            made[n] = m = bpy.data.materials.new(n); m.use_backface_culling = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .68
            tint = n in ('dream_paint', 'glow_shade', 'glow_screen')
            if n == 'dream_glass': b.inputs['Base Color'].default_value = (*rgb('C6DEDC'), 1); b.inputs['Alpha'].default_value = .22; b.inputs['Roughness'].default_value = .1
            elif n in GLOW: c, e, k = GLOW[n]; b.inputs['Base Color'].default_value = (*rgb(c), 1); b.inputs['Roughness'].default_value = .45; b.inputs['Emission Color'].default_value = (*shade(rgb(e), k), 1); b.inputs['Emission Strength'].default_value = 1
            if tint:
                a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Color'
                if n == 'dream_paint': m.node_tree.links.new(a.outputs[0], b.inputs['Base Color'])
                else: x = m.node_tree.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; x.inputs[7].default_value = (*rgb(GLOW[n][0]), 1); m.node_tree.links.new(a.outputs[0], x.inputs[6]); m.node_tree.links.new(x.outputs[2], b.inputs['Base Color'])
        return made[n]
    K = Set(); MAKE[name](K, far); tris = {n: p.object(mats, 36, at) for n, (p, at) in K.parts.items()}
    os.makedirs(out, exist_ok=True); path = os.path.join(out, name + ('_far' if far else '') + '.glb'); bpy.ops.export_scene.gltf(filepath=path, export_format='GLB'); finish(path, None if far else LIGHTS[name], K.turn); print('STATS', os.path.basename(path), sum(tris.values()), tris)

if __name__ == '__main__':
    a = sys.argv[1:]; out = SHELF
    if a[:1] == ['-o']: out = a[1]; a = a[2:]
    for n in a or MAKE:
        for far in (False, True): build(n, out, far)
