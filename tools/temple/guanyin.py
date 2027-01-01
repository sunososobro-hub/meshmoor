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
def legs(p):
    d = [cap(p, (s * .13, .185, -.17), (s * .420, .178, .09), .130, .122) for s in SIDES]
    return join(.045, *d, cap(p, (-.43, .178, .12), (.085, .268, .252), .114, .060), cap(p, (.43, .168, .12), (-.20, .105, .290), .112, .076), ell(p, (0, .15, .02), (.30, .13, .22)))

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
    out[near] = d[near] - f + .010; return np.maximum(out, -p[:, 1])

NY = np.array([-.1, .30, .36, .42, .50, .60, .70, .80, .90, .98, 1.03, 1.10, 1.16, 1.7], np.float32); NW = np.array([.40, .40, .34, .185, .112, .108, .112, .118, .120, .112, .116, .140, .30, .40], np.float32)
def opening(p):
    """> 0 where the white robe covers: everything but a long slit from the crown to the lap; the number is the distance from its hem"""
    x, y, z = p.T; w = np.interp(y, NY, NW) + .006 * np.sin(y * 31); back = np.interp(y, [-.1, .20, .30, .42, .55, 1.0, 1.08, 1.16, 1.30, 1.44, 1.56, 1.7], [-.13, -.11, -.05, -.19, -.20, -.20, -.16, -.160, -.172, -.190, -.170, -.14]).astype(np.float32)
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
        q = head_space(p); ax = np.abs(q[:, 0]); q[:, 1] -= .0034 * np.exp(-((ax - .023) / .009) ** 2 - ((q[:, 1] - 1.455) / .011) ** 2) * (q[:, 2] > .07); x, y, z = q.T; d = G(q); m = np.stack([ax, y, z], -1)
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
        nk = neck(p); nk = nk + sum(.0042 * np.exp(-((p[:, 1] - c - .28 * (p[:, 2] + .10)) / .0035) ** 2) for c in (1.030, 1.058)); return smin(d * HEAD['s'] * .95, smax(nk, p[:, 1] - 1.14, .02), .025)
    return face
def bust(p): return smin(torso(p), neck(p), .05)
def hairline(q):
    """> 0 where hair grows (source head)"""
    x, y, z = q.T; ax = np.abs(x); th = np.arctan2(ax, z - .02); edge = np.interp(th, [0, .25, .6, .95, 1.15, 1.35, 1.6, 3.2], [1.5735, 1.5740, 1.5660, 1.545, 1.512, 1.480, 1.44, 1.40]) + .0016 * np.cos(th * 30) * (th < 1.1); return (y - edge).astype(np.float32)
def make_hair(G):
    def hair(p):
        q = head_space(p); x, y, z = q.T; ax = np.abs(x); e = hairline(q); d = smin(G(q), ell(q, (0, 1.566, .060), (.062, .050, .062)), .02); th = np.arctan2(ax, z - .02)
        lock = fold((th * 1.0 + 9 * (y - 1.57)) / .135, .3); d = d - .0085 * np.sqrt(step(0, .012, e)) - .0035 * lock * step(0, .012, e); d = smax(d, -e, .003); bun = ell(q, (0, 1.680, .012), (.036, .050, .036)) - .003 * fold((np.arctan2(x, z - .012) + 30 * (y - 1.68)) / .5)
        return smin(d, bun, .012) * HEAD['s'] * .9
    return hair
CROWN = dict(c=V(0, 1.352, -.152), rx=.153, rz=.160, lean=.13)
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
    return np.minimum(*[cap(p, V(*ARM[s][1]) + .5 * (V(*ARM[s][2]) - V(*ARM[s][1])), ARM[s][2], .050, .040) for s in SIDES])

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

if __name__ == '__main__':
    import statue_bake
    statue_bake.main(sys.argv[1:])
