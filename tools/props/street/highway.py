"""Parts of a motorway: concrete and steel barriers, sign gantries, blank green signs, kilometre and speed plates, tall lamps (#577).
  python3 tools/props/street/highway.py [name ...]          needs numpy; writes styles/modern/realistic/highway/ and its lines in index.json. Then tools/bake.py on the files and tools/catalog.py --update
Metres, ground at y = 0, the side the traffic sees is +z. Every part comes in three levels (none, _mid, _far) with the same joints. All shapes are written here, from the usual dimensions of such
things: nothing is traced, and no plate carries a word or a mark.
Joints: a barrier section is 4 m along x with its origin in the middle; whatever is longer is more sections. An end continues from x = 0 towards +x; turn it round for the other end.
  A gantry is a leg, bays of 2 m, a leg: all stand at the same height, so a wider road gets more bays and no bar is pulled.
  Plates hang with their origin (the back of their brackets) on the points `sign` of bay and cantilever; `head` is where a lamp's light leaves it.
Blank plates are nodes of their own, `face_front` and `face_back`, with a whole picture (0..1) across them: a game swaps the picture of SignFace there."""
import json, math, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.append(os.path.join(ROOT, 'tools'))
from base import glb
STYLE = os.path.join(ROOT, 'styles/modern/realistic'); KIND = 'highway'; PICTURES = '../../../../base/textures/railway/viaduct_parapet_1024_'
V = lambda *a: np.array(a, float); UP = V(0, 1, 0); unit = lambda v: v / np.linalg.norm(v)
lin = lambda h: V(*[(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))])
ZINC, ZINC_DARK, BOLT, GRIME = lin('#a9aeb0'), lin('#8b9092'), lin('#6c7072'), lin('#5d564a')
GREEN, WHITE, RED, AMBER, BACK = lin('#0b6b43'), lin('#eef0ec'), lin('#b3191c'), lin('#e08a12'), lin('#9da2a4')
LOOKS = {
    'Concrete': dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1, baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1)),
    'GalvanisedSteel': dict(pbrMetallicRoughness=dict(metallicFactor=.6, roughnessFactor=.5)),                     # as steel_cable: zinc seen from a few metres, nothing on it that a picture could show
    'SignFace': dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.4)),                            # smooth reflecting sheet
    'Lamp': dict(pbrMetallicRoughness=dict(baseColorFactor=[1, .96, .88, 1], metallicFactor=0, roughnessFactor=.35), emissiveFactor=[1, .9, .72]),
}

class Mesh:
    """triangles by node and material"""
    def __init__(s, level): s.level, s.parts, s.node = level, {}, 'body'
    def pick(s, near, mid, far): return (near, mid, far)[s.level]
    def face(s, p, n, c, look='GalvanisedSteel', uv=None):
        """corners going round one flat face; n: its normal or one for every corner; turned so that its front is where that points"""
        p = np.array(p, float); k = len(p); n = np.broadcast_to(np.array(n, float), (k, 3)); c = np.broadcast_to(c, (k, 3)); uv = np.zeros((k, 2)) if uv is None else np.array(uv, float)
        rows = s.parts.setdefault((s.node, look), [])
        for i in range(1, k - 1):
            t = (0, i, i + 1); g = np.cross(p[i] - p[0], p[i + 1] - p[0])
            if g @ g < 1e-14: continue
            if g @ n.sum(0) < 0: t = (0, i + 1, i)
            rows += [np.concatenate([p[j], unit(n[j]), uv[j], c[j]]) for j in t]
    def box(s, lo, hi, c, skip='', look='GalvanisedSteel'):
        """skip: sides nobody sees, as 'x-', 'y+' ..."""
        lo, hi = V(*lo), V(*hi)
        for a in range(3):
            for e, name in ((0, 'xyz'[a] + '-'), (1, 'xyz'[a] + '+')):
                if name in skip: continue
                b, d = [i for i in range(3) if i != a]; P = []
                for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)): q = V(0, 0, 0); q[a] = (lo, hi)[e][a]; q[b] = (lo, hi)[i][b]; q[d] = (lo, hi)[j][d]; P.append(q)
                n = V(0, 0, 0); n[a] = 2 * e - 1; s.face(P, n, c, look)
    def pipe(s, path, r, k, c, turn=0., cap=''):
        """round bar along a path; r: one radius or one for every point; c: a colour or a function of the place; cap: a start, b end"""
        path = [np.array(p, float) for p in path]; n = len(path); r = np.broadcast_to(r, n); R = []; u = None
        for i, p in enumerate(path):
            d = unit(path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
            if u is None: u = unit(np.cross(d, UP if abs(d[1]) < .9 else V(0, 0, 1)))
            u = unit(u - d * (u @ d)); w = np.cross(d, u); R.append([(p + o * r[i], o) for o in (math.cos(a) * u + math.sin(a) * w for a in (2 * math.pi * j / k + turn for j in range(k)))])
        col = [c(p) if callable(c) else c for p in path]
        for i in range(n - 1):
            for j in range(k): q = [R[i][j], R[i][(j + 1) % k], R[i + 1][(j + 1) % k], R[i + 1][j]]; s.face([a for a, _ in q], [b for _, b in q], [col[i], col[i], col[i + 1], col[i + 1]])
        for e, i in (('a', 0), ('b', n - 1)):
            if e in cap: s.face([a for a, _ in R[i]], unit(path[i] - path[1 if i == 0 else n - 2]), col[i])
        return R
    def tris(s): return sum(len(v) for v in s.parts.values()) // 3
    def save(s, name, sockets=None):
        names = list(dict.fromkeys(n for n, _ in s.parts)); looks = list(dict.fromkeys(l for _, l in s.parts)); buf, views, acc, meshes = b'', [], [], []; lo, hi = V(9, 9, 9) * 99, -V(9, 9, 9) * 99
        for node in names:
            prims = []
            for (own, look), rows in s.parts.items():
                if own != node: continue
                A = np.array(rows); q = np.hstack([np.round(A[:, :3], 5), np.round(A[:, 3:6] * 127), np.round(A[:, 6:8], 5), np.round(np.c_[A[:, 8:], np.ones(len(A))].clip(0, 1) * 255)]); q, ix = np.unique(q, axis=0, return_inverse=True)
                lo, hi = np.minimum(lo, q[:, :3].min(0)), np.maximum(hi, q[:, :3].max(0)); at = len(acc); pictured = look in ('Concrete', 'SignFace')
                cols = [('POSITION', q[:, :3].astype('<f4'), 5126, 'VEC3', {}), ('NORMAL', np.c_[q[:, 3:6], np.zeros(len(q))].astype('i1'), 5120, 'VEC3', dict(normalized=True)), ('COLOR_0', q[:, 8:].astype('u1'), 5121, 'VEC4', dict(normalized=True))]
                if pictured: cols.append(('TEXCOORD_0', q[:, 6:8].astype('<f4'), 5126, 'VEC2', {}))
                for key, a, ct, t, more in cols + [(None, ix.reshape(-1).astype('<u2'), 5123, 'SCALAR', {})]:
                    views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes, target=34962 if key else 34963, **(dict(byteStride=4) if key == 'NORMAL' else {})))
                    acc.append(dict(bufferView=len(views) - 1, componentType=ct, count=len(a), type=t, **more, **(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if key == 'POSITION' else {}))); buf += a.tobytes(); buf += b'\0' * (-len(buf) % 4)
                prims.append(dict(attributes={c[0]: at + i for i, c in enumerate(cols)}, indices=at + len(cols), material=looks.index(look)))
            meshes.append(dict(name=node, primitives=prims))
        nodes = [dict(name=name, children=list(range(1, len(names) + 1)), **(dict(extras=dict(sockets=sockets)) if sockets else {}))] + [dict(name=n, mesh=i) for i, n in enumerate(names)]
        j = dict(asset=dict(version='2.0', generator='meshmoor tools/props/street/highway.py'), scene=0, scenes=[dict(nodes=[0])], nodes=nodes, materials=[dict(name=l, **LOOKS[l]) for l in looks], meshes=meshes, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))])
        if 'Concrete' in looks: j.update(images=[dict(uri=f'{PICTURES}{k}.webp') for k in ('c', 'n', 'orm')], textures=[dict(source=i, sampler=0) for i in range(3)], samplers=[dict(wrapS=10497, wrapT=10497, magFilter=9729, minFilter=9987)])
        glb.save(os.path.join(STYLE, KIND, name + '.glb'), j, buf); return s.tris(), [round(float(v), 2) for v in hi - lo]

# ---- barriers

HALF = ((-.15, .305), (.075, .305), (.33, .125), (.81, .075))       # half the outline of the New Jersey shape, from below the ground up: height, half its width
TILE = 4.0                                                          # metres of wall one picture covers, along; upwards it has the streaks of rain just below its lid
def concrete(m, rings, ends=''):
    """rings: [(x, height of the top, where the picture is read)]; the foot stays as it is when the top comes down"""
    take = (0, 1, 2, 3) if m.level < 2 else (0, 2, 3); half = [HALF[i] for i in take]; dark = [(.62, .78, .96, 1.)[i] for i in take]; v = [(.58, .47, .32, .125)[i] for i in take]
    ring = lambda top: [V(0, y if y <= .075 else .075 + (y - .075) * (top - .075) / .735, w) for y, w in half]; tint = lambda d: V(1, .99, .97) * d
    for (x0, t0, u0), (x1, t1, u1) in zip(rings, rings[1:]):
        A, B = [p + V(x0, 0, 0) for p in ring(t0)], [p + V(x1, 0, 0) for p in ring(t1)]
        for side in (1, -1):
            f = V(1, 1, side)
            for i in range(len(half) - 1):
                p = [A[i] * f, B[i] * f, B[i + 1] * f, A[i + 1] * f]; n = np.cross(p[1] - p[0], p[3] - p[0]); m.face(p, n if n[2] * side > 0 else -n, [tint(dark[i])] * 2 + [tint(dark[i + 1])] * 2, 'Concrete', [(u0, v[i]), (u1, v[i]), (u1, v[i + 1]), (u0, v[i + 1])])
        a, b = A[-1], B[-1]; back = V(1, 1, -1); m.face([a, b, b * back, a * back], UP + V((t0 - t1) / (x1 - x0), 0, 0), V(1, 1, 1), 'Concrete', [(u0, .03), (u1, .03), (u1, .09), (u0, .09)])
    if ends: x, t, u = rings[-1]; R = [p + V(x, 0, 0) for p in ring(t)]; P = [*R, *[p * V(1, 1, -1) for p in R[::-1]]]; m.face(P, V(1, 0, 0), V(.9, .9, .88), 'Concrete', [(.75 + p[2] / TILE, .55 - .25 * p[1]) for p in P])

def concrete_barrier(m):
    concrete(m, [(-2, .81, .5), (0, .81, .96), (2, .81, .5)] if m.level < 2 else [(-2, .81, .5), (2, .81, 1)])      # the picture has a joint at .5 and at 1: there and back, and a section has one at each end only
    if m.level: return
    for x in (-1, 1):                                                # reflectors on the top, one way amber, the other white
        for e, c in ((1, AMBER), (-1, WHITE)): m.face([(x + .05 * e, .81, -.05), (x + .05 * e, .81, .05), (x + .02 * e, .865, .04), (x + .02 * e, .865, -.04)], V(e, .4, 0), c)
        m.face([(x + .02, .865, -.04), (x + .02, .865, .04), (x - .02, .865, .04), (x - .02, .865, -.04)], UP, ZINC_DARK)
        for e in (1, -1): m.face([(x - .05, .81, .05 * e), (x + .05, .81, .05 * e), (x + .02, .865, .04 * e), (x - .02, .865, .04 * e)], V(0, .2, e), ZINC_DARK)

def concrete_barrier_end(m): concrete(m, m.pick([(0, .81, .5), (.4, .81, .59), (2.9, .32, .96), (3, .27, .98)], [(0, .81, .5), (.4, .81, .59), (3, .3, .98)], [(0, .81, .5), (3, .3, .98)]), 'b')

RAIL, FRONT, POST = .6, .20, .07                                    # the middle of the steel beam over the ground, its back before the middle of the posts, their radius
WAVE = ([(.156, .014), (.138, 0), (.116, .022), (.097, .083), (.063, .083), (.024, 0), (-.024, 0), (-.063, .083), (-.097, .083), (-.116, .022), (-.138, 0), (-.156, .014)],
        [(.152, 0), (.108, .083), (.056, .083), (0, 0), (-.056, .083), (-.108, .083), (-.152, 0)], [(.152, .03), (-.152, .03)])
def zinc(p): t = .5 * max(0, 1 - p[1] / .3) ** 1.3; return ZINC * (1 - t) + GRIME * t

def beam(m, path):
    """the waved plate along a path on the ground: [(place, where its front looks)], seen from both sides"""
    W = WAVE[m.level]
    def ring(p, d): return [p + UP * (RAIL + y) + d * z for y, z in W]
    shade = lambda i: ZINC * (.72 + .28 * W[i][1] / .083 if m.level < 2 else .92) * (1 if W[i][0] > 0 else .9)
    for (p, d), (q, e) in zip(path, path[1:]):
        A, B = ring(V(*p), unit(V(*d))), ring(V(*q), unit(V(*e)))
        for i in range(len(W) - 1):
            n = np.cross(B[i] - A[i], A[i + 1] - A[i]); n = n if n @ (V(*d) + V(*e)) > 0 else -n; f = [A[i], B[i], B[i + 1], A[i + 1]]; c = [shade(i), shade(i), shade(i + 1), shade(i + 1)]
            m.face(f, unit(n), c); m.face(f, -unit(n), [k * .8 for k in c])

def bolt(m, x, y, z, r=.018): c = V(x, y, z + .016); R = [V(x + r * a, y + r * b, z) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))]; [m.face([R[i], R[(i + 1) % 4], c], (R[i] + R[(i + 1) % 4]) / 2 - V(x, y, z - .01), BOLT) for i in range(4)]
def post(m, x):
    k = m.pick(8, 5, 3); m.pipe([(x, -.5, 0), (x, .1, 0), (x, .74, 0)] if m.level == 0 else [(x, -.5, 0), (x, .74, 0)], POST, k, zinc, cap='b' if m.level < 2 else '', turn=.3)
    if m.level == 2: return
    m.box((x - .05, RAIL - .1, .05), (x + .05, RAIL + .1, FRONT), ZINC_DARK, 'z+z-' if m.level == 0 else 'z+z-y-')
    if m.level == 0: bolt(m, x, RAIL, FRONT, .024)

def steel_guardrail(m):
    beam(m, [((-2, 0, FRONT), (0, 0, 1)), ((2, 0, FRONT), (0, 0, 1))])
    for x in (-2, 0): post(m, x)
    if m.level: return
    x = -1.78                                                        # where two plates lie over each other: an edge and its bolts
    for i in range(len(WAVE[0]) - 1): (ya, za), (yb, zb) = WAVE[0][i:i + 2]; m.face([(x, RAIL + ya, FRONT + za + .004), (x + .018, RAIL + ya, FRONT + za + .004), (x + .018, RAIL + yb, FRONT + zb + .004), (x, RAIL + yb, FRONT + zb + .004)], V(0, 0, 1), ZINC * .45)
    for dx in (-.07, -.16):
        for y in (.08, -.08): bolt(m, x + dx, RAIL + y, FRONT + .083)
    for e, c in ((1, WHITE), (-1, AMBER)): m.face([(1 + .045 * e, RAIL - .04, FRONT + .002), (1 + .045 * e, RAIL + .04, FRONT + .002), (1, RAIL + .03, FRONT + .07), (1, RAIL - .03, FRONT + .07)], V(e, 0, .6), c)      # a reflector in the hollow

def steel_guardrail_end(m):
    """the plate runs on past the last post and is rolled back round it"""
    post(m, 0); n = m.pick(7, 4, 2); r = .2; c = V(.55, 0, FRONT - r); P = [((0, 0, FRONT), (0, 0, 1)), ((.55, 0, FRONT), (0, 0, 1))]
    for i in range(1, n + 1): a = math.pi * 1.08 * i / n; d = V(math.sin(a), 0, math.cos(a)); P.append((tuple(c + d * r), tuple(d)))
    beam(m, P)

# ---- gantries

LOW, TALL, DEEP, BAY = 6.6, 7.8, .35, 2.0                           # heights of the bars of the truss, half its depth, one bay
LEVEL = (LOW + TALL) / 2; HANG = DEEP + .07                          # where a plate hangs on it
def truss(m, x0, x1, bays, last=False):
    """four bars in a square, held by uprights and slanted bars"""
    k, t = m.pick((8, 6), (5, 4), (3, 3)); step = (x1 - x0) / bays
    for y in (LOW, TALL):
        for z in (DEEP, -DEEP): m.pipe([(x0, y, z), (x1, y, z)], .065, k, ZINC * (1 if y == TALL else .9), turn=math.pi / 2)
    for i in range(bays + last):
        x = x0 + i * step
        if m.level < 2 or i == bays:
            for z in (DEEP, -DEEP): m.pipe([(x, LOW, z), (x, TALL, z)], .035, t, ZINC * .92)
            for y in (LOW, TALL): m.pipe([(x, y, -DEEP), (x, y, DEEP)], .035, t, ZINC * .85)
        if i == bays: break
        h = x + step / 2; e = x + step
        for z in (DEEP, -DEEP) if m.level < 2 else (DEEP,):
            m.pipe([(x, LOW, z), (h, TALL, z)], .03, t, ZINC * .92); m.pipe([(h, TALL, z), (e, LOW, z)], .03, t, ZINC * .92)
        if m.level < 2:
            for y in (LOW, TALL): m.pipe([(x, y, -DEEP), (e, y, DEEP)], .025, t, ZINC * .85)

def column(m, r, high):
    k = m.pick(14, 8, 5); foot = .3
    m.pipe([(0, 0, 0), (0, 1.1, 0), (0, high, 0)] if m.level == 0 else [(0, 0, 0), (0, high, 0)], r, k, lambda p: zinc(p * V(1, .35, 1)), cap='b')
    w = r + .34; top = foot if m.level < 2 else .02
    for a, b, n in (((-w, w), (w, w), (0, 0, 1)), ((w, w), (w, -w), (1, 0, 0)), ((w, -w), (-w, -w), (0, 0, -1)), ((-w, -w), (-w, w), (-1, 0, 0))):
        if m.level < 2: m.face([(a[0], -.6, a[1]), (b[0], -.6, b[1]), (b[0], foot, b[1]), (a[0], foot, a[1])], n, [V(.6, .58, .54)] * 2 + [V(.95, .95, .93)] * 2, 'Concrete', [(0, .6), (w / 2, .6), (w / 2, .2), (0, .2)])
    if m.level < 2: m.face([(-w, foot, -w), (-w, foot, w), (w, foot, w), (w, foot, -w)], UP, V(.95, .95, .93), 'Concrete', [(0, .2), (0, .5), (w / 2, .5), (w / 2, .2)])
    if m.level: return
    g = r + .16; m.box((-g, foot, -g), (g, foot + .035, g), ZINC_DARK, 'y-')                                   # plate, gussets and bolts
    for i in range(8):
        a = math.pi * i / 4; d = V(math.cos(a), 0, math.sin(a)); s = V(-d[2], 0, d[0]) * .01; q = [d * (r - .01) + UP * .335, d * (r + .13) + UP * .335, d * (r + .13) + UP * .37, d * (r - .01) + UP * .62]
        if i % 2 == 0: m.face([p + s for p in q], s, ZINC_DARK); m.face([p - s for p in q], -s, ZINC_DARK); m.face([q[2] + s, q[2] - s, q[3] - s, q[3] + s], d + UP * .5, ZINC)
        else: p = V(math.copysign(g - .06, d[0]), .335, math.copysign(g - .06, d[2])); m.pipe([p, p + UP * .07], .022, 6, BOLT, cap='b')
    m.box((-.09, .95, r - .02), (.09, 1.3, r + .015), ZINC * .8, 'z-')                                       # the lid of the wiring

def knee(m, r):
    """the bars lie on cross pieces through the column"""
    t = m.pick(6, 4, 3)
    for y in (LOW, TALL): m.pipe([(0, y, -DEEP - .05), (0, y, DEEP + .05)], .08, m.pick(8, 5, 3), ZINC * .9, cap='ab')
    for z in (DEEP, -DEEP): m.pipe([(0, LOW, z), (0, TALL, z)], .035, t, ZINC * .92)

def gantry_leg(m): column(m, .21, 8.1); knee(m, .21)
def gantry_bay(m): truss(m, -BAY / 2, BAY / 2, 1)
def sign_cantilever(m):
    column(m, .26, 8.1); knee(m, .26); truss(m, -6, 0, 3); d = m.pick(6, 4, 3)
    for z in (DEEP, -DEEP): m.pipe([(-6, LOW, z), (-6, TALL, z)], .035, d, ZINC * .92)
    for y in (LOW, TALL): m.pipe([(-6, y, -DEEP), (-6, y, DEEP)], .035, d, ZINC * .85)

# ---- plates

def round_rect(w, h, r, n):
    """going round from the lower right, n points for a corner"""
    P = []
    for cx, cy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(n): a = math.radians(a0 + (90 * i / (n - 1) if n > 1 else 45)); k = r if n > 1 else r * math.sqrt(2); P.append((cx * (w / 2 - r) + k * math.cos(a), cy * (h / 2 - r) + k * math.sin(a)))
    return P

def rim(m, rings, colours, c, z, n, face, e=1):
    """flat rings inside each other, and in the middle the blank for the game's picture. e: -1 looks to the back"""
    R = [[V(c[0] + x * e, c[1] + y, z) for x, y in r] for r in rings]; N = V(0, 0, e)
    for a, b, col in zip(R, R[1:], colours):
        for i in range(len(a)): j = (i + 1) % len(a); m.face([a[i], a[j], b[j], b[i]], N, col, 'SignFace')
    xy = np.array(rings[-1]); lo, hi = xy.min(0), xy.max(0); m.node = face; m.face(R[-1], N, colours[-1], 'SignFace', [((x - lo[0]) / (hi[0] - lo[0]), 1 - (y - lo[1]) / (hi[1] - lo[1])) for x, y in xy]); m.node = 'body'

def plate(m, w, h, c, z, depth=.03, brackets=()):
    """a green plate with a white line round it; c: its middle, z: its front. brackets: heights of the rails on its back, which end at z - .12"""
    n = m.pick(4, 2, 1); r = min(w, h) * .07; a = .018 * h; b = a + .022 * h
    rings = [round_rect(w - 2 * d, h - 2 * d, r - d, n) for d in (0, a, b)]; rim(m, rings, [GREEN, WHITE, GREEN], c, z, n, 'face_front')
    O = [V(c[0] + x, c[1] + y, z) for x, y in rings[0]]; B = [p - V(0, 0, depth) for p in O]; m.face(B, V(0, 0, -1), BACK)
    if m.level == 2: return
    for i in range(len(O)): j = (i + 1) % len(O); o = (O[i] + O[j]) / 2 - V(*c, z); q = O[j] - O[i]; s = V(q[1], -q[0], 0); m.face([O[i], O[j], B[j], B[i]], s if s @ o > 0 else -s, BACK * .9)
    for y in brackets: m.box((c[0] - w * .46, y - .04, z - depth - .05), (c[0] + w * .46, y + .04, z - depth), ZINC_DARK, 'z+')
    if m.level or not brackets: return
    for x in (-w * .3, w * .3): m.box((c[0] + x - .05, min(brackets) - .12, z - .12), (c[0] + x + .05, max(brackets) + .12, z - depth - .05), ZINC_DARK, 'z+')

def hung(w, h): return lambda m: plate(m, w, h, (0, 0), .12, brackets=(-.6, .6) if h < 3 else (-.6, .6, h * .42, -h * .42) if m.level == 0 else (-.6, .6))
sign_green_large, sign_green_medium = hung(4.8, 3.2), hung(3.6, 2.4)
def stand(m, x, top, r, z=0., foot=.35): m.pipe([(x, -.5, z), (x, top, z)] if m.level else [(x, -.5, z), (x, foot, z), (x, top, z)], r, m.pick(8, 5, 3), zinc, cap='b' if m.level < 2 else '')

def sign_green_exit(m):
    for x in (-.68, .68): stand(m, x, 2.95, .057)
    plate(m, 2.1, 1.4, (0, 2.3), .135, brackets=(1.9, 2.7) if m.level < 2 else ())
    if m.level == 0:
        for x in (-.68, .68): [m.box((x - .03, y - .05, .04), (x + .03, y + .05, .06), BOLT, 'z+z-') for y in (1.9, 2.7)]

def kilometre_plate(m):
    stand(m, 0, 1.205, .038); w, h, c = .5, .7, (0, 1.55); n = m.pick(3, 1, 1); R = [round_rect(w - 2 * d, h - 2 * d, .04 - d * .5, n) for d in (0, .012, .026)]
    for e, face in ((1, 'face_front'), (-1, 'face_back')): rim(m, R, [GREEN, WHITE, GREEN], c, .014 * e, n, face, e)
    if m.level < 2:
        O = R[0]
        for i in range(len(O)): (xa, ya), (xb, yb) = O[i], O[(i + 1) % len(O)]; s = V(yb - ya, xa - xb, 0); m.face([(xa, ya + c[1], .014), (xb, yb + c[1], .014), (xb, yb + c[1], -.014), (xa, ya + c[1], -.014)], s, BACK)

def speed_plate(m):
    stand(m, 0, 3.15, .05); c, n, R = (0, 2.7), m.pick(28, 16, 9), .6
    ring = lambda r: [(r * math.cos(2 * math.pi * (i + .5) / n - math.pi / 2), r * math.sin(2 * math.pi * (i + .5) / n - math.pi / 2)) for i in range(n)]
    rim(m, [ring(R), ring(.585), ring(.47)], [WHITE, RED, WHITE], c, .12, n, 'face_front'); O = [V(x, y + c[1], .1) for x, y in ring(R)]; m.face(O, V(0, 0, -1), BACK)
    if m.level == 2: return
    for i in range(n): a, b = O[i], O[(i + 1) % n]; z = V(0, 0, .02); d = lambda p: p * V(1, 1, 0) - UP * c[1]; m.face([a, b, b + z, a + z], [d(a), d(b), d(b), d(a)], BACK)
    for y in (2.4, 3.0): m.box((-.3, y - .025, .05), (.3, y + .025, .1), ZINC_DARK, 'z+')

# ---- lamps

MAST, OUT = 12.0, 2.5                                                # metres: the top of the mast, how far out the head is
def mast(m, arms):
    k = m.pick(8, 5, 3); m.pipe(m.pick([(0, -.3, 0), (0, .9, 0), (0, MAST, 0)], [(0, -.3, 0), (0, MAST, 0)], [(0, -.3, 0), (0, MAST, 0)]), m.pick([.115, .108, .055], [.115, .055], [.115, .055]), k, lambda p: zinc(p * V(1, .4, 1)), cap='b' if m.level < 2 else '')
    if m.level == 0:
        g = .2; m.box((-g, 0, -g), (g, .03, g), ZINC_DARK, 'y-'); m.box((-.05, .55, -.125), (.05, .95, -.09), ZINC * .8, 'z+')
        for a in (-1, 1):
            for b in (-1, 1): m.pipe([(a * .15, .03, b * .15), (a * .15, .09, b * .15)], .018, 5, BOLT, cap='b')
    for e in arms:
        tip = V(0, MAST + .42, e * (OUT - .55)); n = m.pick(5, 2, 1)
        P = [V(0, MAST - .25 + (tip[1] - MAST + .25) * math.sin(t * math.pi / 2), tip[2] * (1 - math.cos(t * math.pi / 2)) ** .8) for t in (i / n for i in range(n + 1))]
        m.pipe(P, [.045 - .012 * i / n for i in range(n + 1)], m.pick(6, 4, 3), ZINC)
        # the head: a flat case, thin in front, with its light below
        a, b, y = e * (OUT - .62), e * (OUT + .18), tip[1]; w = .15; top = [(-w, y + .07, a), (w, y + .07, a), (w * .8, y + .035, b), (-w * .8, y + .035, b)]; low = [(-w, y - .035, a), (w, y - .035, a), (w * .8, y - .02, b), (-w * .8, y - .02, b)]
        m.face(top, UP, ZINC * .9); m.face(low, -UP, ZINC * .55)
        for i in range(4): j = (i + 1) % 4; m.face([top[i], top[j], low[j], low[i]], V(0, 0, -e) if i == 0 else V(1, 0, 0) if i == 1 else V(0, 0, e) if i == 2 else V(-1, 0, 0), ZINC * .8)
        z0, z1 = e * (OUT - .38), e * (OUT + .1); m.face([(-.11, y - .041, z0), (.11, y - .041, z0), (.1, y - .032, z1), (-.1, y - .032, z1)], -UP, V(1, 1, 1), 'Lamp')
        if m.level == 0: [m.box((-.1, y + .05, e * (OUT - .5 + .1 * i) - .008), (.1, y + .09, e * (OUT - .5 + .1 * i) + .008), ZINC * .7, 'y-') for i in range(4)]     # cooling ribs
def highway_lamp(m): mast(m, (1,))
def highway_lamp_double(m): mast(m, (1, -1))

SIGN = lambda *x: dict(sign=[[v, LEVEL, HANG] for v in x]); HEAD = lambda *e: dict(head=[[0, MAST + .36, s * (OUT - .14)] for s in e])
SOLID = '混凝土用 base/textures/railway/viaduct_parapet_1024_*；'
PARTS = {
    'concrete_barrier': ('混凝土護欄（紐澤西型）', None, '沿 x 長 4 m、原點在中間，頭尾直接接；兩面一樣，中央和橋邊共用。底下多 0.15 m 埋進路面。' + SOLID + '頂上的反光片只有近景有'),
    'concrete_barrier_end': ('混凝土護欄端頭', None, '從 x = 0 接著護欄往 +x 斜下 3 m，另一頭轉 180 度。' + SOLID.rstrip('；')),
    'steel_guardrail': ('鋼板護欄', None, '沿 x 長 4 m、原點在中間，鋼板朝 +z（車道那側），柱子在 x = −2、0（間距 2 m），最後一格接端頭。z = 0 是柱心，柱子多 0.5 m 埋進土裡'),
    'steel_guardrail_end': ('鋼板護欄端頭', None, '最後一根柱子在原點，鋼板往 +x 過柱子後捲到背面；起點那頭用鏡射（x 縮放 −1），鋼板才會同樣朝車道'),
    'gantry_leg': ('門架立柱', None, '立在原點，兩根之間沿 x 擺 gantry_bay；轉 180 度也一樣。底座多 0.6 m 埋進土裡'),
    'gantry_bay': ('門架橫梁（一格）', SIGN(0), '沿 x 長 2 m、原點在地面正中（梁在 6.6～7.8 m 高），頭尾直接接：3 車道約 8 格、4 車道約 10 格，加格數不拉長。sockets 的 sign 是掛牌的位置'),
    'sign_cantilever': ('單邊懸臂門架', SIGN(-4, -3.6), '柱子在原點（面對牌子時在右邊），臂往 −x 伸 6 m。sockets 的 sign：大牌、中牌各掛哪裡'),
    'sign_green_large': ('綠底指示牌空板（大）', None, '4.8 × 3.2 m，原點在背後支架中心，掛在 sockets 的 sign。face_front 是空白牌面，整張 0..1 UV'),
    'sign_green_medium': ('綠底指示牌空板（中）', None, '3.6 × 2.4 m，原點在背後支架中心，掛在 sockets 的 sign。face_front 是空白牌面，整張 0..1 UV'),
    'sign_green_exit': ('出口小牌空板', None, '2.1 × 1.4 m，自己有兩根柱子，立在分流的三角區。face_front 是空白牌面，整張 0..1 UV'),
    'kilometre_plate': ('里程牌空板', None, '0.5 × 0.7 m，一根柱子，兩面都有：face_front、face_back 各是整張 0..1 UV'),
    'speed_plate': ('速限圓牌空板', None, '直徑 1.2 m、紅邊白底，中心高 2.7 m。face_front 是紅圈裡的白底，整張 0..1 UV'),
    'highway_lamp': ('國道高桿路燈（單臂）', HEAD(1), '桿高 12 m，臂往 +z 伸 2.5 m；sockets 的 head 是光源位置，發光面是材質 Lamp'),
    'highway_lamp_double': ('國道高桿路燈（雙臂）', HEAD(1, -1), '桿高 12 m，兩臂往 ±z 各 2.5 m；sockets 的 head 有兩個光源位置，發光面是材質 Lamp'),
}

if __name__ == '__main__':
    index = os.path.join(STYLE, 'index.json'); data = json.load(open(index, encoding='utf8')); items = data['categories'].setdefault(KIND, {'zh': '國道設施', 'items': {}})['items']; os.makedirs(os.path.join(STYLE, KIND), exist_ok=True)
    for name, (zh, sockets, note) in PARTS.items():
        if sys.argv[1:] and name not in sys.argv[1:]: continue
        line = {'zh': zh, 'file': f'{KIND}/{name}.glb'}; got = []
        for level, end in enumerate(('', '_mid', '_far')):
            m = Mesh(level); globals()[name](m); got.append(m.save(name + end, sockets))
        line.update(tris=got[0][0], size=got[0][1], parts=[n for n in dict.fromkeys(k for k, _ in m.parts) if n != 'body'], note=note, mid=f'{KIND}/{name}_mid.glb', far=f'{KIND}/{name}_far.glb', tris_mid=got[1][0], tris_far=got[2][0]); items[name] = line
        print(f'{name:24} {[g[0] for g in got]} {got[0][1]}')
    with open(index, 'w', encoding='utf8') as f: json.dump(data, f, ensure_ascii=False, indent=1); f.write('\n')
