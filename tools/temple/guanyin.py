"""Seated Guanyin, painted and gilded wood (#440, second try). Original design, nobody's temple statue.
  python3 tools/temple/guanyin.py <cache dir> [--draft]      -> styles/taiwan/realistic/statues/guanyin_seated.glb, _mid, _far
Steps: sculpt (this file: every garment is its own shape, so skin, cloth and gold have real edges) -> statue_bake.py (few triangles, one painted atlas).
Head and hands are the library's own CC0 survivor_young_woman (MakeHuman body), reshaped; the rest is carved here. Metres, y up, +z front, 1.60 high."""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [HERE, os.path.join(ROOT, 'tools')]
from sdf import *
from base import glb
PERSON = os.path.join(ROOT, 'styles/taiwan/realistic/characters/people/survivor_young_woman.glb')
SIDES = (-1, 1)

# ---------------------------------------------------------------- borrowed anatomy
def person():
    j, b = glb.load(PERSON); m = next(j['meshes'][n['mesh']] for n in j['nodes'] if n['name'] == 'near'); p = m['primitives'][0]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]; w = {'VEC3': 3, 'SCALAR': 1}[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride')
        if s: return np.ndarray((a['count'], w), t, b, o, (s, int(t[2])))
        return np.frombuffer(b, t, a['count'] * w, o).reshape(-1, w)
    return np.array(acc(p['attributes']['POSITION']), np.float64), np.array(acc(p['indices'])).reshape(-1, 3).astype(int), m['extras']['parts']
def piece(P, F, lo, hi):
    F = F[((F >= lo) & (F < hi)).all(1)]; _, i, inv = np.unique(np.round(P * 1e5).astype(int), axis=0, return_index=True, return_inverse=True); F = inv.reshape(-1)[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; u, k = np.unique(F, return_inverse=True); return P[i][u], k.reshape(-1, 3)

HEAD = dict(s=1.56, w=1.035, eye=V(0, 1.512, .132), to=V(0, 1.232, .004), tilt=.10)            # the eyes of the source -> where they look from on the statue, a little down
def head_space(p):
    """statue -> the source head"""
    q = (p - HEAD['to']); c, s = np.cos(HEAD['tilt']), np.sin(HEAD['tilt']); q = np.stack([q[:, 0], c * q[:, 1] + s * q[:, 2], -s * q[:, 1] + c * q[:, 2]], -1); return (q / HEAD['s'] / V(HEAD['w'], 1, 1) + HEAD['eye']).astype(np.float32)
def head_out(q):
    q = (q - HEAD['eye']) * HEAD['s'] * V(HEAD['w'], 1, 1); c, s = np.cos(HEAD['tilt']), np.sin(HEAD['tilt']); return np.stack([q[:, 0], c * q[:, 1] - s * q[:, 2], s * q[:, 1] + c * q[:, 2]], -1) + HEAD['to']

class Grid:
    """a shape stored on a grid, read back smoothly"""
    def __init__(s, lo, h, D): s.lo, s.h, s.D = np.array(lo, np.float32), h, D.astype(np.float32)
    def __call__(s, p):
        from scipy.ndimage import map_coordinates
        q = (p - s.lo) / s.h; n = np.array(s.D.shape) - 1; c = np.clip(q, 0, n); return map_coordinates(s.D, c.T, order=1) + length((q - c) * s.h)
def head_grid(P, F, parts, h=.0011):
    import igl
    v, f = piece(P, F, *parts['head']); lo, hi = np.array([-.088, 1.372, -.085]), np.array([.088, 1.640, .165]); n = np.ceil((hi - lo) / h).astype(int)
    G = np.stack(np.meshgrid(*[lo[k] + np.arange(n[k]) * h for k in range(3)], indexing='ij'), -1).reshape(-1, 3)
    d = igl.signed_distance(G, v, f, sign_type=igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)[0]; return Grid(lo, h, d.reshape(n))

# ---------------------------------------------------------------- pose (statue's right = -x)
ARM = {-1: [(-.232, .925, -.215), (-.350, .560, -.090), (-.268, .705, .085)], 1: [(.232, .925, -.215), (.358, .520, -.100), (.168, .405, .135)]}
HAND = {-1: dict(M=np.array([[0, 0, 1.], [0, -1, 0], [1, 0, 0]]), s=1.30, at=V(-.264, .720, .098)), 1: dict(M=np.array([[0, 1., 0], [-1, 0, 0], [0, 0, 1]]), s=1.30, at=V(.150, .398, .150))}
VASE = V(.012, .418, .172)
def hand(P, F, parts, s):
    lo, hi = parts['hand']; v, f = piece(P, F, lo, hi); keep = (v[f][:, :, 0] * s > 0).all(1); u, k = np.unique(f[keep], return_inverse=True); v, f = v[u], k.reshape(-1, 3); wrist = v[v[:, 1] > v[:, 1].max() - .012].mean(0); H = HAND[s]; return ((v - wrist) @ H['M'].T * H['s'] + H['at']).astype(np.float32), f

def torso(p):
    return join(.07, ell(p, (0, .815, -.212), (.205, .215, .128)), ell(p, (0, .560, -.205), (.165, .25, .122)), ell(p, (0, .25, -.20), (.27, .20, .18)), cap(p, (-.200, .945, -.220), (.200, .945, -.220), .082, .082), ell(p, (0, .985, -.215), (.150, .075, .095)))
def neck(p): return cap(p, (0, .95, -.185), (0, 1.11, -.142), .094, .086)
def arm(p, s, a=.078, b=.050):
    S, E, W = ARM[s]; return smin(cap(p, S, E, a, a * .86), cap(p, E, W, a * .86, b), .03)
def shin(p, over): return cap(p, (-.43, .178, .12), (.085, .268, .252), .114, .060) if over else cap(p, (.43, .168, .12), (-.20, .105, .290), .112, .076)
def crossing(p):
    """> 0 on the leg that lies on top, in metres from the line where its skirt ends on the leg below; -1 away from there"""
    x, y, z = p.T; w = (shin(p, 0) - shin(p, 1)) * .7 + .004 * np.sin(x * 55); return np.where((x > -.40) & (x < .16) & (z > .14), w, -1)
def legs(p):
    d = [cap(p, (s * .13, .185, -.17), (s * .420, .178, .09), .130, .122) for s in SIDES]
    return join(.045, *d, shin(p, 1), shin(p, 0), ell(p, (0, .15, .02), (.30, .13, .22)))

# ---------------------------------------------------------------- garments
def lap(p):
    """the skirt without folds"""
    d = legs(p) - .012; seat = ell(p, (0, .0, -.01), (.520, .060, .425)); return smin(d, seat, .05)
def skirt(p):
    x, y, z = p.T; ax = np.abs(x); d = lap(p); near = np.abs(d) < .06; out = d.copy(); q = p[near]; x, y, z = q.T; ax = np.abs(x); s = np.sign(x)
    # drapes hang in arcs from the lap over each shin and round the knee
    C = np.stack([s * .17, np.full(len(q), .56), np.full(len(q), -.06)], -1).astype(np.float32); r = length(q - C) + .018 * noise(q, .17); a = np.arctan2(ax - .17, .56 - y)
    main = fold(r / .074 + .25 * a); fine = fold(r / .037 + .6 * a + .3)
    side = step(.03, .15, ax); f1 = (.020 * main + .006 * fine) * side
    # between the shins the cloth falls in a fan to the base
    th = np.arctan2(x, np.maximum(.52 - y, .05)); f2 = .017 * fold(th / .125 + .4 * noise(q, .2)) * (1 - side)
    # hem: waves that run out on the seat
    hem = step(.085, .015, y); th2 = np.arctan2(x, z + .05); w = fold(th2 / .21 + .9 * noise(q, .33), .35); f = (f1 + f2) * (1 - .55 * hem) + .020 * w * hem * step(-.25, -.05, z)
    c = crossing(q); out[near] = d[near] - f - .013 * step(0, .007, c) * step(-.40, -.30, x) * step(.16, .10, x) + .010; return np.maximum(out, -p[:, 1])

NY = np.array([-.1, .30, .36, .42, .50, .60, .70, .80, .90, .98, 1.03, 1.10, 1.16, 1.7], np.float32); NW = np.array([.40, .40, .34, .185, .112, .108, .112, .118, .120, .112, .116, .140, .30, .40], np.float32)
def opening(p):
    """> 0 where the white robe covers: everything but a long slit from the crown to the lap; the number is the distance from its hem"""
    x, y, z = p.T; w = np.interp(y, NY, NW) + .006 * np.sin(y * 31); back = np.interp(y, [-.1, .20, .30, .42, .55, 1.0, 1.08, 1.16, 1.30, 1.37, 1.44, 1.56, 1.7], [-.13, -.11, -.05, -.19, -.20, -.20, -.16, -.160, -.168, -.147, -.147, -.158, -.14]).astype(np.float32)
    low = step(.42, .30, y); back = back + low * (.035 * np.sin(np.abs(x) * 42 + 1)); return smax((np.abs(x) - w) * .95, (back - z) * .95, .03)
def hood(p): return join(.06, ell(p, (0, 1.320, -.185), (.186, .215, .175)), ell(p, (0, 1.470, -.175), (.104, .130, .108)), ell(p, (0, 1.12, -.205), (.185, .22, .135)))
def drop(p): return ell(p, (0, .18, -.215), (.375, .46, .215))
def sleeve(p, s):
    S, E, W = ARM[s]; d = arm(p, s, .098, .070); E, W = V(*E), V(*W)
    e, w = E + V(0, -.01, -.03), E + .84 * (W - E); A, B = ((-.405, .270, -.045), (-.285, .262, .095)) if s < 0 else ((.420, .270, -.060), (.275, .300, .135)); t = np.minimum(triangle(p, e, w, B), triangle(p, e, B, A)) - .036; web = triangle(p, (s * .16, .82, -.20), e, (s * .27, .28, -.16)) - .045; return join(.05, d, t, web)
def robe_body(p): return join(.07, smin(torso(p) - .020, hood(p), .09), drop(p), *[sleeve(p, s) for s in SIDES])
def robe(p):
    d = robe_body(p); near = np.abs(d) < .06; q = p[near]; out = d.copy(); x, y, z = q.T; ax = np.abs(x); o = opening(q); n1 = noise(q, .19)
    f = np.zeros(len(q), np.float32)
    # back: three swags hang from the shoulders, then straight pleats to the seat
    back = step(-.20, -.27, z); r = length(q - V(0, 1.20, -.30)) + .012 * n1; f += back * step(.46, .58, y) * step(1.12, .98, y) * .017 * fold(r / .088); f += back * step(.52, .38, y) * .018 * fold(np.arctan2(x, 1.2 - y) / .105 + .25 * n1)
    f += step(1.0, 1.12, y) * step(-.15, -.20, z) * .012 * fold(np.arctan2(x, -z - .02) / .30 + .2 * n1) * step(1.52, 1.38, y)                          # the veil: long soft pleats
    # front: folds run beside the hem
    fr = step(-.22, -.14, z) * step(.40, .46, y) * step(1.02, .92, y); f += fr * .014 * fold(np.maximum(o, 0) / .046 + .35 * n1) * step(.17, .10, ax - np.interp(y, NY, NW))
    for s in SIDES:
        S, E, W = ARM[s]; t, e = along(q, S, E); m = step(.155, .115, e) * (1 - fr * .8) * (1 - back * .7) * step(-.05, .2, t); k = .5 + .5 * noise(q + 3, .11); f += m * (.006 + .013 * k) * fold((y * .9 + .55 * z + .45 * ax) / .078 + .9 * n1)
        u, e = along(q, E, W); low = (s * x > .17) * step(.0, .03, np.interp(u, [0, 1], [E[1], W[1]]) - y) * step(.28, .2, e) * step(-.16, -.10, z); f += low * .018 * fold(e / .060 + .9 * u + .5 * n1)
    cuff = np.min([length(q - (V(*ARM[s][1]) + .80 * (V(*ARM[s][2]) - V(*ARM[s][1])))) for s in SIDES], 0); f = np.minimum(f, .024) * step(0, .035, o) * step(.085, .125, cuff); rim = .007 * step(0, .004, o) * step(.036, .032, o)                                               # a flat raised border along the hem
    out[near] = d[near] - f - rim + .008; d = smax(out, -opening(p), .008)
    for s in SIDES:
        S, E, W = ARM[s]; E, W = V(*E), V(*W); u = (W - E) / np.linalg.norm(W - E); d = smax(d, -cap(p, E + .62 * (W - E), W + .10 * u, .046, .075), .01)               # open cuffs
    return np.maximum(d, -p[:, 1])

def under(p):
    """the green cloth across the chest, tied at the waist"""
    x, y, z = p.T; d = torso(p) - .010; edge = (.795 + .30 * (x + .02)) - y + .0; n = noise(p, .15); f = .008 * fold((y + .30 * np.abs(x + .05) ** 1.0 - .2 * x) / .046 + .2 * n) * step(.0, .03, edge); rim = .006 * step(0, .003, edge) * step(.026, .023, edge)
    return np.maximum(smax(d - f - rim, -edge, .006), np.maximum(-.16 - z, y - 1.0))
def sash(p):
    x, y, z = p.T; c = .485 - .9 * x * x; b = np.abs(y - c) - .036; d = torso(p) - .026 - .006 * fold((y - c) / .024); return np.maximum(smax(d, b, .012), -.20 - z)
RIB = {s: [(s * .015, .470, .010), (s * .045, .395, .060), (s * .075, .335, .190), (s * .085, .255, .325), (s * .075, .16, .375), (s * .11, .065, .420), (s * .125, .012, .470)] for s in SIDES}
def ribbons(p):
    """two ends of the sash lie on the skirt"""
    d = lap(p); x, y, z = p.T; out = np.full(len(p), 1., np.float32)
    for s in SIDES:
        cx = s * (.072 + .060 * step(.20, .0, y) - .050 * step(.34, .47, y)) + .010 * np.sin(y * 26 + s); w = np.interp(y, [0, .3, .45], [.040, .032, .022]); b = (np.abs(x - cx) - w) * .95; out = np.minimum(out, smax(np.maximum(d - .030 - .007 * fold((x - cx) / .027), -(d - .004)), b, .008))
    return np.maximum(out, np.maximum(-p[:, 1], .02 - z))

def ankle(p):
    """the turned-up hem of the skirt round the ankle"""
    a, b = V(.075, .290, .258), V(.150, .306, .246); t, d = along(p, a, b); q = p - a; n = (b - a) / np.linalg.norm(b - a); u = q @ n; r = length(q - u[:, None] * n); R = .050 + .10 * np.maximum(u, 0) + .004 * np.cos(np.arctan2(q[:, 1], q[:, 2]) * 7)
    return np.maximum(np.abs(r - R + .006) - .008, np.maximum(-u - .03, u - .066)) * .9

# ---------------------------------------------------------------- face, hair, crown
def make_face(G):
    def face(p):
        q = head_space(p); ax = np.abs(q[:, 0]); q[:, 1] -= .0042 * np.exp(-((ax - .023) / .009) ** 2 - ((q[:, 1] - 1.4405) / .011) ** 2) * (q[:, 2] > .07); x, y, z = q.T; d = G(q); m = np.stack([ax, y, z], -1)
        d = smin(d, ell(m, (.032, 1.470, .088), (.031, .036, .035)), .030); d = smin(d, ell(q, (0, 1.418, .098), (.026, .018, .024)), .022)           # full cheeks and chin
        d = smin(d, ell(q, (0, 1.566, .060), (.062, .050, .062)), .020)                                                                             # a wide smooth brow
        # eyes almost shut: a lid like a bud, one long curved line under it
        lid = ell(m, (.0325, 1.5105, .1175), (.0205, .0125, .0150)); d = smin(d, lid, .007)
        t = np.clip((ax - .0125) / .0400, 0, 1); ly = 1.5045 - .0045 * np.sin(np.pi * t) + .0030 * t; slit = np.hypot((y - ly) * 1.25, np.maximum(np.abs(ax - .0325) - .0195, 0)) - .0013; d = smax(d, -np.maximum(slit, .100 - z), .0020)
        up = np.exp(-((y - (1.5225 + .006 * np.sin(np.pi * np.clip((ax - .012) / .042, 0, 1)))) / .0012) ** 2) * step(.010, .016, ax) * step(.056, .048, ax) * (z > .09); d = d + .0012 * up
        # brows: one clean arc from the nose
        by = 1.530 + .0125 * np.sin(np.pi * np.clip((ax - .004) / .060, 0, 1) ** .8); brow = np.exp(-((y - by) / .0032) ** 2) * step(.004, .012, ax) * step(.062, .046, ax) * (z > .05); d = d - .0016 * brow
        d = smin(d, cap(m, (.0035, 1.5260, .1350), (.0020, 1.4880, .1510), .0050, .0060), .010)                                                       # a straight high nose
        for yy, k in ((1.376, 1.), (1.392, .8)): d = d + .0022 * k * np.exp(-((y - yy - .10 * z + .012) / .0018) ** 2) * (z < .10) * (y < 1.41)              # the three rings of the neck
        # long ears
        d = smin(d, join(.006, cap(m, (.0735, 1.486, .020), (.0745, 1.440, .026), .0085, .0098), ell(m, (.0745, 1.432, .027), (.0085, .0150, .0115))), .008); d = smax(d, -cap(m, (.086, 1.452, .027), (.066, 1.438, .027), .0022, .0022), .002)
        nk = neck(p); nk = nk + sum(.0042 * np.exp(-((p[:, 1] - c - .28 * (p[:, 2] + .10)) / .0035) ** 2) for c in (1.030, 1.058)); nk = smin(torso(p) + .002, nk, .05); return smin(d * HEAD['s'] * .95, smax(nk, p[:, 1] - 1.14, .02), .025)
    return face
def bust(p): return smin(torso(p), neck(p), .05)
def hairline(q):
    """> 0 where hair grows (source head)"""
    x, y, z = q.T; ax = np.abs(x); th = np.arctan2(ax, z - .02); edge = np.interp(th, [0, .25, .6, .95, 1.15, 1.35, 1.6, 3.2], [1.5735, 1.5740, 1.5660, 1.545, 1.512, 1.480, 1.44, 1.40]) + .0016 * np.cos(th * 30) * (th < 1.1); return (y - edge).astype(np.float32)
def make_hair(G):
    def hair(p):
        q = head_space(p); x, y, z = q.T; ax = np.abs(x); e = hairline(q); d = smin(G(q), ell(q, (0, 1.566, .060), (.062, .050, .062)), .02); th = np.arctan2(ax, z - .02)
        lock = fold((th * 1.0 + 9 * (y - 1.57)) / .135, .3); d = d - .0120 * np.sqrt(step(0, .016, e)) - .0035 * lock * step(0, .012, e); d = smax(d, -e, .003); bun = ell(q, (0, 1.680, .012), (.036, .050, .036)) - .003 * fold((np.arctan2(x, z - .012) + 30 * (y - 1.68)) / .5)
        return smin(d, bun, .012) * HEAD['s'] * .9
    return hair
CROWN = dict(c=V(0, 1.352, -.152), rx=.148, rz=.158, lean=.11)
def crown_uv(p):
    """(angle from the front, height, radial distance outwards)"""
    q = p - CROWN['c']; c, s = np.cos(.10), np.sin(.10); y = c * q[:, 1] + s * q[:, 2]; z = -s * q[:, 1] + c * q[:, 2]; x = q[:, 0]; k = 1 + CROWN['lean'] * np.maximum(y, 0) / .15; r = np.hypot(x / CROWN['rx'], z / CROWN['rz']); return np.arctan2(x / CROWN['rx'], z / CROWN['rz']), y, (r - k) * .158
PETAL = [(0, .30, .205), (.60, .27, .150), (-.60, .27, .150), (1.13, .25, .112), (-1.13, .25, .112)]
def petals(a, y):
    """distance (metres) inside the nearest leaf of the crown, and which one"""
    best = np.full(len(a), -1., np.float32); who = np.zeros(len(a), int); U = np.zeros((len(a), 2), np.float32)
    for i, (c, w, h) in enumerate(PETAL):
        u = (a - c) * .158; t = np.clip((y - .030) / (h - .030), 0, 1.2); half = w * .158 * np.interp(t, [0, .15, .38, .62, .82, 1, 1.2], [.55, .74, .92, .78, .42, .0, -.4]); d = np.minimum((half - np.abs(u)) * .85, y - .02); k = d > best; best[k] = d[k]; who[k] = i; U[k] = np.stack([u, t], -1)[k]
    return best, who, U
def crown(p):
    a, y, r = crown_uv(p); d, who, U = petals(a, y); band = np.minimum(y + .002, .034 - y); 
    bead = np.hypot((((a * .158) / .0135 + .5) % 1 - .5) * .0135, y - .016); e = np.maximum(np.abs(r) - .0065 - .004 * (bead < .0052) * np.sqrt(np.clip(1 - (bead / .0052) ** 2, 0, 1)), -band); e = np.maximum(e, (np.abs(a) - 2.1) * .158)
    nest = fold(np.maximum(d - .004, 0) / .0088, 0); rim = step(.0075, .006, d); rel = np.where(who > 0, .0052 * np.maximum(nest * (d > .004), rim), .0055 * rim + .0040 * np.exp(-((np.hypot(U[:, 0], y - .118) - .0235) / .0026) ** 2)); jewel = np.hypot(U[:, 0], (U[:, 1] - .34) * .13); gem = .010 * np.sqrt(np.clip(1 - (jewel / .0125) ** 2, 0, 1)) * (who > 0)
    leaf = smax(np.abs(r - .002) - .0045 - np.where(r > 0, rel + gem, 0), -d, .002); best = np.minimum(e, leaf)
    # the small seated Amitabha in the middle leaf, the sign that tells Guanyin from the others
    q = np.stack([a * .158, y, r], -1).astype(np.float32); am = join(.003, ell(q, (0, .058, .010), (.034, .0085, .016)), ell(q, (0, .083, .007), (.0190, .0230, .0120)), ell(q, (0, .1180, .008), (.0108, .0130, .0115)), ell(q, (0, .1325, .007), (.0055, .0060, .0060)), *[cap(q, (s * .017, .096, .009), (s * .022, .074, .014), .0052, .0045) for s in SIDES], *[cap(q, (s * .022, .074, .014), (0, .067, .021), .0045, .0045) for s in SIDES])
    return np.minimum(best, am) * .8

# ---------------------------------------------------------------- jewels
def front(f, x, y, z0=.30):
    """z of the surface f seen from the front"""
    x = np.atleast_1d(np.asarray(x, np.float32)); y = np.broadcast_to(np.asarray(y, np.float32), x.shape); z = np.full(x.shape, z0, np.float32)
    for _ in range(60): z = z - np.clip(f(np.stack([x, y, z], -1)), -.05, .05) * .8
    return np.stack([x, y, z], -1)
def strand(pts, gap):
    """even points along a smooth curve through pts (2D)"""
    from scipy.interpolate import CubicSpline
    pts = np.array(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; c = CubicSpline(t, pts); u = np.linspace(0, t[-1], 400); q = c(u); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = max(2, round(L[-1] / gap)); return np.stack([np.interp(np.linspace(0, L[-1], n + 1), L, q[:, k]) for k in (0, 1)], -1)
def jewels():
    """[(centre, radius, kind)]; kind 0 gold, 1 coral, 2 jade; and the strands, for the low mesh"""
    base = lambda p: np.minimum(bust(p), under(p)); out, S = [], []
    def lay(pts, gap, r, kinds=(0,), lift=.3):
        q = front(base, *strand(pts, gap).T); q[:, 2] += r * lift; S.append((q, r)); out.extend((c, r * (1 if k == 0 else 1.12), k) for i, c in enumerate(q) for k in (kinds[i % len(kinds)],))
    def drops(at, rs, kinds):
        y = at[1]
        for r, k in zip(rs, kinds): c = front(base, at[0], y)[0]; c[2] += r * .35; out.append((c, r, k)); y -= r * 1.9
    collar = [(-.118, 1.005), (-.092, .948), (-.048, .908), (0, .895), (.048, .908), (.092, .948), (.118, 1.005)]; lay(collar, .0115, .0068); lay([(x * 1.06, y - .020 * np.cos(x * 12)) for x, y in collar], .019, .0098, (0, 1, 0, 2)); lay([(x * 1.10, y - .040 * np.cos(x * 12)) for x, y in collar], .0105, .0058)
    for x, y in ((-.072, .868), (-.038, .842), (.038, .842), (.072, .868)): drops((x, y), (.0085, .0065, .0095), (0, 0, 1 if abs(x) < .05 else 2))
    out.append((front(base, 0, .838)[0], .0210, 0)); out.append((front(base, 0, .838)[0] + V(0, 0, .012), .0125, 1)); drops((0, .806), (.0095, .0075, .0120), (0, 0, 2))
    for s in SIDES: lay([(s * .100, .930), (s * .088, .80), (s * .060, .68), (s * .022, .585), (0, .560)], .0125, .0064, (0, 0, 0, 1))
    c = front(base, 0, .548)[0]; out.append((c, .0230, 0)); out.append((c + V(0, 0, .014), .0125, 2)); return out, S
def make_beads(J):
    from scipy.spatial import cKDTree
    C = np.array([c for c, _, _ in J], np.float32); R = np.array([r for _, r, _ in J], np.float32); T = cKDTree(C)
    def beads(p):
        d, i = T.query(p, 6, workers=-1); return (d - R[i]).min(1).astype(np.float32)
    def which(p): d, i = T.query(p, 6, workers=-1); k = (d - R[i]).argmin(1); return np.array([k for _, _, k in J])[i[np.arange(len(p)), k]]
    return beads, which
def bangles(p):
    """gold rings on both wrists"""
    out = np.full(len(p), 1., np.float32)
    for s in SIDES:
        S, E, W = ARM[s]; E, W = V(*E), V(*W); n = (W - E) / np.linalg.norm(W - E); h = HAND[s]; c = W + n * .006; q = p - c; a = q @ n; r = length(q - a[:, None] * n)
        for o in (-.011, .011): out = np.minimum(out, np.hypot(r - .043, a - o) - .0075)
    return out
def forearms(p):
    return np.minimum(*[cap(p, V(*ARM[s][1]) + .5 * (V(*ARM[s][2]) - V(*ARM[s][1])), V(*ARM[s][2]) + .040 * (V(*ARM[s][2]) - V(*ARM[s][1])) / .2, .050, .037) for s in SIDES])

# ---------------------------------------------------------------- vase, willow, foot
VP = [(.0, 0), (.040, .001), (.043, .010), (.036, .022), (.048, .045), (.066, .080), (.070, .108), (.060, .138), (.038, .164), (.023, .184), (.020, .212), (.024, .226), (.038, .238), (.040, .244), (.034, .248), (.0, .248)]
def vase(p): return lathe(p, VASE, VP)
def willow():
    """stems and leaves as triangles: too thin to carve"""
    r = np.random.default_rng(7); T, top = [], VASE + V(0, .246, 0); stems = []
    for k, (dx, dz, h, bend) in enumerate(((.075, .030, .185, .055), (-.050, .045, .150, -.050), (.028, .070, .120, .030))):
        t = np.linspace(0, 1, 9)[:, None]; q = top + V(0, -.02, 0) + t * V(dx, h, dz) + t ** 2 * V(bend, -.050, .012) + t ** 3 * V(bend * .5, -.045, .0); stems.append(q.astype(np.float32))
    for q in stems:
        for i in range(2, 9):
            for side in (-1, 1) if i < 8 else (0,):
                d = q[i] - q[i - 1]; d /= np.linalg.norm(d); o = np.cross(d, V(0, .15, 1)); o /= np.linalg.norm(o); a = d * .75 + o * side * .75 + V(0, -.35, .18 * r.random()); a /= np.linalg.norm(a); L = .046 * (1 - .05 * i) * (.9 + .25 * r.random()); w = np.cross(a, V(0, 0, 1)); w /= np.linalg.norm(w); n = np.cross(w, a); B = q[i]; W = .0068
                T.append([B, B + a * L * .42 + w * W, B + a * L, B + a * L * .42 - w * W, B + a * L * .45 + n * .003])
    return stems, np.array(T, np.float32)
FOOT = dict(heel=V(.060, .318, .262), toe=V(.318, .322, .190))
def foot(p):
    """the right foot on the left thigh, sole up"""
    a, b = FOOT['heel'], FOOT['toe']; u = (b - a) / np.linalg.norm(b - a); n = V(.05, .80, .60); n -= u * (n @ u); n /= np.linalg.norm(n); w = np.cross(n, u); q = np.stack([(p - a) @ u, (p - a) @ n, (p - a) @ w], -1); L = np.linalg.norm(b - a) / .21; q = q / L
    d = join(.022, ell(q, (.016, .0, 0), (.038, .030, .032)), ell(q, (.075, -.006, .006), (.060, .028, .030)), ell(q, (.140, -.002, .0), (.038, .024, .044)))
    for i, (x, z, r) in enumerate(((.196, -.032, .0150), (.198, -.008, .0115), (.192, .010, .0105), (.183, .026, .0098), (.172, .040, .0090))): d = smin(d, cap(q, (x - .035, .0, z * .95), (x, .006, z), r * .85, r), .006)
    return d * L

# ---------------------------------------------------------------- paint: mineral colours on wood, gold leaf on a red ground, a century of lamp smoke
from base.paint import to_linear
rgb = lambda *c: to_linear(np.array(c, float) / 255)
IVORY, BLUE, LINING, VERMILION, GREEN, AZURE, SKIN, LIP, INK, HAIR = rgb(226, 212, 184), rgb(34, 72, 92), rgb(98, 140, 134), rgb(158, 42, 30), rgb(34, 102, 78), rgb(38, 78, 118), rgb(226, 180, 146), rgb(168, 58, 46), rgb(44, 34, 32), rgb(26, 30, 42)
GOLD, BOLE, SMOKE, CORAL, JADE, GLAZE, LEAF = rgb(222, 166, 70), rgb(116, 38, 24), rgb(70, 52, 38), rgb(188, 48, 34), rgb(66, 138, 100), rgb(190, 210, 198), rgb(70, 112, 50)
def mix(a, b, t): t = np.asarray(t)[..., None]; return a * (1 - t) + b * t
def flower(u, v, gap, r):
    """small gilt flowers, every other row shifted: 0..1"""
    j = np.floor(v / gap / .8); u = u + gap * .5 * (j % 2); x = (u / gap % 1 - .5) * gap; y = (v / gap / .8 % 1 - .5) * gap * .8; a = np.arctan2(y, x); q = np.hypot(x, y); petal = r * (.62 + .38 * np.abs(np.cos(3 * a))); return np.maximum(step(0, -.0022, q - petal) * step(.0045, .0065, q), step(.0036, .0020, q))
def sow(v, n, gap, seed=3):
    """spots about gap apart all over a cloth, each with its own flat frame, so a flower is never stretched or cut by a fold"""
    from scipy.spatial import cKDTree
    o = np.random.default_rng(seed).permutation(len(v))[:60000]; T = cKDTree(v[o]); free = np.ones(len(o), bool); C = []
    for i in range(len(o)):
        if free[i]: C.append(o[i]); free[T.query_ball_point(v[o[i]], gap)] = False
    C = np.array(C); T = cKDTree(v); N = np.array([n[T.query_ball_point(c, .030)].mean(0) for c in v[C]]); N /= np.linalg.norm(N, axis=1)[:, None]; U = np.cross([0, 1, .02], N); U /= np.linalg.norm(U, axis=1)[:, None]; return cKDTree(v[C]), v[C], U, np.cross(N, U)
def sown(p, F, r):
    T, C, U, W = F; i = T.query(p)[1]; q = p - C[i]; return flower((q * U[i]).sum(1) + 5, (q * W[i]).sum(1) + 4, 10, r) * (np.linalg.norm(q, axis=1) < r * 1.5)
def scroll(s, v, half):
    """gilt studs along a border, v from its middle"""
    x = (s / .046 % 1 - .5) * .046; return step(.0090, .0062, np.hypot(x * .8, v))
def border(C, g, o, s, width, ground):
    """a hem: coloured band, a gold line on either side, studs between"""
    inside = (o < width) & (o > -.02); C = np.where(inside[:, None], ground, C); g = np.where(inside, 0, g); line = np.maximum(step(.0070, .0052, np.abs(o - .0045)), step(.0052, .0036, np.abs(o - width + .003))); return C, np.maximum(g, np.maximum(line, scroll(s, o - width * .52, width * .30) * inside))
def make_paint(which, FLOWERS):
    def paint(k, p, n, ao, e):
        x, y, z = p.T; ax = np.abs(x); m = len(p); g = np.zeros(m); rough = np.full(m, .74); soot = .5; grain = noise(p * V(1, .12, 1), .0035); blot = fbm(p, .09); fine = noise(p, .012); f = np.abs(n[:, 2]) > np.abs(n[:, 0]); u = np.where(f, x, z); across = p[:, 0] * .0 + np.arctan2(x, z + .12) * .33
        full = lambda c: np.broadcast_to(c, (m, 3)).copy()
        if k == 'robe':
            C = full(IVORY); soot = .90; o = opening(p); g = sown(p, FLOWERS['robe'], .029); inner = (o < .004) | ((n[:, 2] > .55) & (y > 1.02) & (o < .03) & (z < -.15) & (ax < .15)); C, g = border(C, g, o, y + .5 * z, .036, BLUE)
            cuff = np.full(m, 9.)
            for s in SIDES: E_, W_ = V(*ARM[s][1]), V(*ARM[s][2]); r = along(p, E_, W_); cuff = np.minimum(cuff, np.where((r[1] < .105) & (r[0] > .45), np.abs(.93 - r[0]) * length(W_ - E_), 9))
            C, g = border(C, g, np.where(o > .036, cuff, 9), y - x, .026, BLUE); foot = np.where((o > .036) & (z < 0), y, 9); C, g = border(C, g, foot, across, .034, BLUE); C = np.where(inner[:, None], LINING, C); g = np.where(inner, 0, g)
        elif k == 'skirt':
            C = full(VERMILION); g = sown(p, FLOWERS['skirt'], .027); hem = y - .004 - .005 * np.sin(across * 40); C = np.where((hem < .040)[:, None], GREEN, C); g = np.where(hem < .046, step(.0075, .0055, np.abs(hem - .040)), g); over = crossing(p); on = (over > 0) & (over < .030) & (hem > .046); C = np.where(on[:, None], GREEN, C); g = np.where(on | ((over > 0) & (over < .036)), np.maximum(step(.0062, .0044, np.abs(over - .005)), step(.0055, .0038, np.abs(over - .030))), g)
        elif k == 'under':
            edge = (.795 + .30 * (x + .02)) - y; C = full(GREEN); g = sown(p, FLOWERS['under'], .0185) * (edge > .03); C, g = border(C, g, edge, x, .027, VERMILION)
        elif k == 'ribbons':
            C = full(AZURE); cx = x - np.sign(x) * (.072 + .060 * step(.20, .0, y) - .050 * step(.34, .47, y)) - .010 * np.sin(y * 26 + np.sign(x)); w = np.interp(y, [0, .3, .45], [.040, .032, .022]); o = w - np.abs(cx); g = np.maximum(step(.0070, .0055, np.abs(o - .006)), flower(cx + .030, y, .060, .0145) * (o > .012))
        elif k == 'sash': C = full(VERMILION); c = .485 - .9 * x * x; g = np.maximum(step(.0125, .010, np.abs(np.abs(y - c) - .026)), flower(x, y - c + .0245, .049, .012)) * 1.
        elif k in ('face', 'bust', 'forearms', 'foot') or k.startswith('hand'):
            C = full(SKIN); rough[:] = .52; soot = .30
            if k == 'face':
                q = head_space(p); qx, qy, qz = np.abs(q[:, 0]), q[:, 1], q[:, 2]; fr = step(.055, .085, qz); blush = np.exp(-((qx - .040) / .018) ** 2 - ((qy - 1.478) / .016) ** 2) * fr; C = mix(C, rgb(206, 112, 88), .38 * blush)
                t = np.clip((qx - .0125) / .0400, 0, 1); ly = 1.5045 - .0045 * np.sin(np.pi * t) + .0030 * t; ly = np.where(qx > .052, ly + .25 * (qx - .052), ly); lash = step(.0019, .0010, np.abs(qy - ly)) * step(.0095, .0125, qx) * step(.0585, .0540, qx) * fr; lid = step(.0105, .0085, np.hypot((qx - .0325) * .5, qy - 1.5120)); C = mix(C, rgb(236, 198, 168), .5 * lid * fr)
                by = 1.5305 + .0125 * np.sin(np.pi * np.clip((qx - .004) / .060, 0, 1) ** .8); bw = .0023 * step(.004, .016, qx) * step(.066, .044, qx); brow = step(bw + .0006, bw - .0004, np.abs(qy - by)) * step(.006, .010, qx) * step(.064, .058, qx) * step(.03, .05, qz)
                my = 1.4395 + .0040 * np.exp(-((qx - .023) / .009) ** 2); lw = np.clip(1 - (qx / .0225) ** 2, 0, 1); up, lo = .0102 * lw ** .8 * (1 - .16 * np.exp(-(qx / .004) ** 2)), .0100 * lw ** .7; d = qy - my; lip = step(-.0008, .0008, np.where(d > 0, up - d, lo + d)) * (qx < .0225) * fr; C = mix(C, LIP, .88 * lip); C = mix(C, INK, .75 * step(.0010, .0004, np.abs(d)) * (qx < .021) * fr); C = mix(C, INK, np.maximum(lash, .82 * brow))
                urna = np.hypot(q[:, 0], qy - 1.5475); g = step(.0052, .0042, urna) * fr; C = mix(C, LIP, step(.0070, .0060, urna) * fr)
            elif k.startswith('hand'): C = mix(C, rgb(206, 120, 94), .25 * step(.0, .6, -e))
        elif k == 'hair': C = full(HAIR); C = mix(C, rgb(64, 78, 100), .5 * step(.1, .8, e)); rough[:] = .6; soot = .2
        elif k in ('crown', 'bangles', 'ankle', 'beads'):
            C = full(GOLD); g[:] = 1
            if k == 'beads': w = which(p); c = np.stack([GOLD, CORAL, JADE])[w]; C = np.where((w > 0)[:, None], c, C); g = (w == 0) * 1.; rough[:] = .30
            if k == 'crown':
                a, yy, r = crown_uv(p); d, who, U = petals(a, yy); gem = (np.hypot(U[:, 0], (U[:, 1] - .34) * .13) < .0120) & (who > 0) & (r > .004); back = r < -.002; C = np.where(gem[:, None], np.where((who % 4 < 2)[:, None], CORAL, JADE), C); g = np.where(gem, 0, g); rough[gem] = .25
                field = (who > 0) & (d > .009) & (e < -.15) & ~gem & (r > 0); C = np.where(field[:, None], BLUE, C); g = np.where(field, 0, g); halo = (who == 0) & (d > .009) & (e < .05) & (r < .0065) & (r > 0); C = np.where(halo[:, None], VERMILION, C); g = np.where(halo, 0, g)
        elif k == 'vase': C = mix(full(GLAZE), rgb(150, 182, 172), step(-.2, .6, blot)); h = y - VASE[1]; g = np.maximum(step(.0055, .0035, np.abs(h - .184)), np.maximum(step(.008, .006, np.abs(h - .244)), step(.008, .005, np.abs(h - .005)))); g = np.maximum(g, flower(np.arctan2(x - VASE[0], z - VASE[2]) * .068, h - .066, .061, .016) * (h > .07) * (h < .130)); rough[:] = .22; soot = .15
        elif k == 'willow': C = mix(full(LEAF), rgb(128, 158, 78), step(-.6, .8, fine)); rough[:] = .6; soot = .1
        # age: leaf rubbed through to the red ground on what sticks out, colour thin on ridges, smoke and dust in the valleys
        cloth = k in ('robe', 'skirt', 'under', 'ribbons', 'sash'); rub = step(.55, 1.15, fine * .6 + blot * .5 + .30 * np.clip(e, -1, 1.5)) * (.75 if g.mean() > .5 else .35); leaf = mix(mix(GOLD, rgb(246, 204, 116), step(-.5, .9, fine)), BOLE, rub); C = mix(C, leaf, g) if k not in ('face',) else mix(C, GOLD, g)
        C = C * (1 + .035 * grain + .05 * blot)[:, None]; C = mix(C, C * 1.22 + .012, .45 * step(.15, 1.1, e) * (1 - g) * cloth); chip = step(.92, 1.10, fbm(p + 5, .030) + .22 * np.clip(e, 0, 1.5)) * cloth * (1 - g); C = mix(C, rgb(132, 96, 64), .8 * chip)
        valley = np.clip(step(.05, 1.2, -e) * .70 + step(.80, .15, ao) * .75, 0, 1); C = mix(C, C * .28 + SMOKE * .10, valley * (soot + .25 * g)); dust = step(.5, .95, n[:, 1]) * step(-.4, .8, blot) * (.16 if cloth else .05); C = mix(C, rgb(168, 152, 128), dust)
        gg = g * (1 - rub); return np.clip(C, 0, 1), np.clip(rough * (1 - gg) + (.36 + .10 * fine) * gg + .10 * valley, .15, 1), .72 * gg
    return paint

# ---------------------------------------------------------------- build
NAME = 'guanyin_seated'
LEVELS = {'': (dict(face=1280, hair=360, crown=760, robe=1790, skirt=1180, under=200, sash=80, ribbons=260, ankle=40, hand=330, forearms=40, vase=210, foot=210), (640, 512, 256), (82, 78, 78), 1), '_mid': (dict(face=420, hair=150, crown=300, robe=560, skirt=430, under=90, sash=40, ribbons=110, ankle=20, hand=120, forearms=16, vase=90, foot=60), (384, 256, 128), (82, 82, 78), 2), '_far': (dict(face=190, hair=70, crown=110, robe=250, skirt=170, under=70, sash=20, ribbons=44, ankle=0, hand=30, forearms=0, vase=36, foot=22), (192, 128, 64), (82, 80, 76), 4)}
def sculpt(h):
    P, F, parts = person(); G = head_grid(P, F, parts); J, S = jewels(); beads, which = make_beads(J)
    box = {'skirt': (skirt, (-.62, -.01, -.5), (.62, .42, .5), h), 'robe': (robe, (-.55, -.01, -.5), (.55, 1.64, .25), h), 'under': (under, (-.26, .30, -.22), (.24, .98, 0), h * .7), 'sash': (sash, (-.24, .38, -.22), (.24, .56, .02), h * .6), 'ribbons': (ribbons, (-.2, -.01, 0), (.2, .5, .52), h * .6), 'face': (make_face(G), (-.155, .66, -.34), (.155, 1.49, .06), h * .5), 'hair': (make_hair(G), (-.16, 1.13, -.36), (.16, 1.62, .04), h * .5), 'crown': (crown, (-.24, 1.31, -.34), (.24, 1.62, .12), h * .4),
           'beads': (beads, (-.16, .5, -.2), (.16, 1.03, .05), h * .4), 'bangles': (bangles, (-.36, .3, -.05), (.3, .82, .22), h * .5), 'ankle': (ankle, (-.02, .2, .15), (.24, .4, .36), h * .5), 'forearms': (forearms, (-.4, .34, -.15), (.4, .8, .22), h), 'vase': (vase, VASE - .09, VASE + V(.09, .26, .09), h * .5), 'foot': (foot, (-.02, .2, .08), (.42, .42, .36), h * .5)}
    hi = {k: surface(*a) for k, a in box.items()}
    for s in SIDES: hi[f'hand{s}'] = hand(P, F, parts, s)
    hi['willow'] = leaves(1); return hi, S, J, which
def leaves(lod):
    _, T = willow(); T = T[::lod]; f = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [0, 2, 1], [0, 3, 2]] if lod < 2 else [[0, 1, 2], [0, 2, 3]]; return T.reshape(-1, 3).astype(np.float64), (np.array(f)[None] + np.arange(len(T))[:, None, None] * 5).reshape(-1, 3)
def jewel_strips(S, J, lod):
    """beads as a raised ribbon: the picture carries the rest"""
    v, f = [], []
    def add(a, b): o = len(v); v.extend(a); f.extend((np.array(b) + o).tolist())
    for q, r in S:
        n = max(6, round(len(q) * .42 / lod)); i = np.linspace(0, len(q) - 1, n + 1); q = np.stack([np.interp(i, np.arange(len(q)), q[:, k]) for k in range(3)], -1); t = np.gradient(q, axis=0); side = np.cross(t, V(0, 0, 1)); side /= np.linalg.norm(side, axis=1)[:, None]; side *= np.sign(side @ V(1, 0, 0) + 1e-9)[:, None] * 0 + 1; w = side * r * 1.15; z = V(0, 0, r)
        add(np.stack([q - w - z * .4, q + z * 1.05, q + w - z * .4], 1).reshape(-1, 3), [g for a in range(n) for k in (0, 1) for g in ((a * 3 + k, a * 3 + k + 1, a * 3 + k + 4), (a * 3 + k, a * 3 + k + 4, a * 3 + k + 3))])
    for c, r, _ in J:
        on = any(np.abs(q - c).sum(1).min() < 1e-6 for q, _ in S)
        if on or (r < .008 and lod > 1) or lod > 2: continue
        m = 6 if r > .015 else 4; a = np.arange(m) * 2 * np.pi / m; add([c + V(np.cos(b) * r * 1.2, np.sin(b) * r * 1.2, -r * .3) for b in a] + [c + V(0, 0, r)], [(i, (i + 1) % m, m) for i in range(m)])
    v, f = np.array(v, float), np.array(f); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f[n[:, 2] < 0] = f[n[:, 2] < 0][:, ::-1]; return v, f
def bangle_rings(lod):
    v, f, m = [], [], (10, 7, 6)[min(lod, 3) - 1 if lod < 4 else 2]
    for s in SIDES:
        S, E, W = ARM[s]; E, W = V(*E), V(*W); n = (W - E) / np.linalg.norm(W - E); c = W + n * .006; a = np.cross(n, V(0, 0, 1)); a /= np.linalg.norm(a); b = np.cross(n, a); o = len(v)
        for i in range(m): t = 2 * np.pi * i / m; d = a * np.cos(t) + b * np.sin(t); v += [c + d * r + n * h for r, h in ((.038, -.019), (.0515, -.012), (.0515, .012), (.038, .019))]
        f += [g for i in range(m) for k in range(3) for p, q in ((o + i * 4 + k, o + (i + 1) % m * 4 + k),) for g in ((p, q, q + 1), (p, q + 1, p + 1))]
    v, f = np.array(v, float), np.array(f); return v, f
def density(k, c, n):
    """texels where people look: the face first, the back last"""
    base = {'face': 2.3, 'crown': 1.5, 'beads': 1.5, 'hair': 1.0, 'bangles': .9, 'vase': 1.1, 'willow': .8, 'sash': 1.2, 'under': 1.1, 'ribbons': 1.0, 'bust': 1.0, 'foot': 1.5}.get(k, 1.5 if k.startswith('hand') else .95); w = np.full(len(c), base)
    if k in ('robe', 'hair', 'skirt', 'face'): w[(c[:, 2] < -.20) & (n[:, 2] < .2)] = base * (.45 if k != 'robe' else .62)
    if k == 'face': w[c[:, 1] < 1.05] = 1.2
    return w
def main(argv):
    import pickle, statue_bake as B
    cache = argv[0]; draft = '--draft' in argv; os.makedirs(cache, exist_ok=True); h = .005 if draft else .0026; store = f'{cache}/hi_{h}.pkl'        # the carving alone: delete it after changing a shape
    if not os.path.exists(store): hi, S, J, _ = sculpt(h); pickle.dump((hi, S, J), open(store, 'wb'))
    hi, S, J = pickle.load(open(store, 'rb')); which = make_beads(J)[1]
    for k, (v, f) in hi.items():
        if k not in ('willow',) and np.einsum('ij,ij->', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) < 0: hi[k] = (v, f[:, ::-1])
    hi = {k: B.tidy(np.asarray(v, np.float64), np.asarray(f, np.int64)[~(v[f][:, :, 1] < .003).all(1)]) for k, (v, f) in hi.items()};      # nothing is seen from under the seat
    o = np.cumsum([0] + [len(v) for v, _ in hi.values()]); scene = B.Scene(np.concatenate([v for v, _ in hi.values()]), np.concatenate([f + a for (_, f), a in zip(hi.values(), o)]))
    body = [k for k in hi if k not in ('beads', 'willow', 'vase', 'bangles')]; body = B.Scene(np.concatenate([hi[k][0] for k in body]), np.concatenate([hi[k][1] + a for k, a in zip(body, np.cumsum([0] + [len(hi[k][0]) for k in body]))]))      # what hides the rest: not the jewels, one sees past them
    paint = make_paint(which, {k: sow(hi[k][0], B.normals(*hi[k]), g) for k, g in (('robe', .125), ('skirt', .112), ('under', .072))})
    for tag, (n, sizes, quality, lod) in LEVELS.items():
        if '--near' in argv and tag: break
        n = {**n, **{f'hand{s}': n['hand'] for s in SIDES}}; use = {k: v for k, v in hi.items() if n.get(k, 1)}; ready = {'willow': leaves(lod), 'beads': jewel_strips(S, J, lod), 'bangles': bangle_rings(lod)}; low = B.lower(use, n, ready, body); print(tag or 'near', {k: len(f) for k, (_, f) in low.items()}); geo, pics = B.bake(use, low, paint, density, sizes, scene, over=2 if not draft else 1)
        y = geo[0][:, 1]; geo[0][:, 1] = np.maximum(y, 0); out = os.path.join(ROOT, 'styles/taiwan/realistic/statues' if '--out' not in argv else argv[argv.index('--out') + 1], NAME + tag + '.glb'); B.write(out, NAME, geo, pics, quality, {'surface_id': 'painted_gilt_wood', 'surface_mode': 'PBR', 'source': 'tools/temple/guanyin.py'}); print(out, os.path.getsize(out))

if __name__ == '__main__': main(sys.argv[1:])
