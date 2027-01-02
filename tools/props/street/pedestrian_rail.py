"""Plain steel railing that keeps people on the sidewalk: a section, a round corner, an end post, each in three levels.
  python3 tools/props/street/pedestrian_rail.py        needs numpy; writes styles/modern/realistic/street/pedestrian_rail*.glb. Then tools/bake.py and tools/catalog.py --update
Joined the same way as fantasy_barrier, so a game can swap them: a section is 2 m along x with the origin in its middle and carries only its left post (x = -1); the corner starts at its own post, the origin,
runs along +x and turns 90 degrees to -z on a radius of 1 m; the last place gets the end post. Metres, ground at y = 0, top at 1.1.
Surface: smooth paint over steel (registry id paint_smooth), factors only. The paint is nearly white, for games to tint; dirt, welds and bolts are in COLOR_0."""
import math, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); OUT = os.path.join(ROOT, 'styles/modern/realistic/street')
sys.path.append(os.path.join(ROOT, 'tools')); from base import glb
V = lambda *a: np.array(a, float); UP = V(0, 1, 0); unit = lambda v: v / np.linalg.norm(v)
PAINT, BOLT, GRIME, AMBER = V(.57, .59, .58), V(.20, .20, .20), V(.25, .185, .12), V(.80, .24, .02)
TOP, HIGH, LOW = 1.075, .925, .13                    # heights of the handrail and the two rails that hold the bars (middle)

class Mesh:
    def __init__(s): s.P, s.N, s.C = [], [], []
    def quad(s, p, n, c):
        """four corners going round, their normals, one colour or four; turned so that its front is where the normals point"""
        p, n = np.array(p, float), np.array(n, float); c = np.broadcast_to(c, (4, 3)); flip = np.cross(p[1] - p[0], p[2] - p[0]) @ n.sum(0) < 0
        for t in ((0, 1, 2), (0, 2, 3)): t = t[::-1] if flip else t; s.P += [p[i] for i in t]; s.N += [n[i] for i in t]; s.C += [c[i] for i in t]
    def fan(s, p, n, c):
        p = np.array(p, float); flip = np.cross(p[1] - p[0], p[2] - p[0]) @ n < 0
        for i in range(1, len(p) - 1): t = (0, i + 1, i) if flip else (0, i, i + 1); s.P += [p[k] for k in t]; s.N += [n] * 3; s.C += [c] * 3
    def pipe(s, path, r, k, col, flat=False, turn=0., ry=None):
        """tube along a path that stays level or goes straight up; flat: sharp edges (k = 4 is a box, r and ry its half sides)"""
        path = [np.array(p, float) for p in path]; n = len(path); R = []; r = np.broadcast_to(r, n); c = [col(p) if callable(col) else col for p in path]
        for i, p in enumerate(path):
            d = unit(path[min(i + 1, n - 1)] - path[max(i - 1, 0)]); v = UP if abs(d[1]) < .9 else V(0, 0, 1); u = unit(np.cross(d, v)); bend = 1 if i in (0, n - 1) else 1 / max(.5, d @ unit(path[i] - path[i - 1]))
            R.append([(p, math.cos(a) * u * bend * math.sqrt(2 if flat else 1) * r[i] + math.sin(a) * v * math.sqrt(2 if flat else 1) * (ry or r[i])) for a in (2 * math.pi * (j + .5 * flat) / k + turn for j in range(k))])
        for i in range(n - 1):
            for j in range(k):
                q = [R[i][j], R[i][(j + 1) % k], R[i + 1][(j + 1) % k], R[i + 1][j]]; N = [unit(o) for _, o in q]
                if flat: a = unit(N[0] + N[1]); b = unit(N[2] + N[3]); N = [a, a, b, b]
                s.quad([p + o for p, o in q], N, [c[i], c[i], c[i + 1], c[i + 1]])
        return [[p + o for p, o in row] for row in R]
    def tris(s): return len(s.P) // 3
    def save(s, name):
        P, N, C = (np.array(x) for x in (s.P, s.N, s.C)); N = N / np.linalg.norm(N, axis=1, keepdims=True); q = np.hstack([np.round(P, 5), np.round(N * 127), np.round(np.c_[C, np.ones(len(C))].clip(0, 1) * 255)])
        q, ix = np.unique(q, axis=0, return_inverse=True); ix = ix.reshape(-1).astype('<u2'); parts = [q[:, :3].astype('<f4'), np.c_[q[:, 3:6], np.zeros(len(q))].astype('i1'), q[:, 6:].astype('u1'), ix]; buf, views = b'', []
        for a, t in zip(parts, (34962, 34962, 34962, 34963)): views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes, target=t)); buf += a.tobytes(); buf += b'\0' * (-len(buf) % 4)
        views[1]['byteStride'] = 4; n = len(q)
        acc = [dict(bufferView=0, componentType=5126, count=n, type='VEC3', min=parts[0].min(0).tolist(), max=parts[0].max(0).tolist()), dict(bufferView=1, componentType=5120, normalized=True, count=n, type='VEC3'), dict(bufferView=2, componentType=5121, normalized=True, count=n, type='VEC4'), dict(bufferView=3, componentType=5123, count=len(ix), type='SCALAR')]
        glb.save(os.path.join(OUT, name + '.glb'), dict(asset=dict(version='2.0', generator='meshmoor tools/props/street/pedestrian_rail.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)], materials=[dict(name='painted_steel', pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.42))],
                 meshes=[dict(name=name, primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, COLOR_0=2), indices=3, material=0)])], accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))]), buf)
        print(f'{name:28} {s.tris():4} triangles', np.round(np.ptp(P, 0), 3).tolist())

def soil(p, k=1.):                                   # the paint, splashed with mud and a little rust near the ground
    t = .62 * max(0, 1 - p[1] / .26) ** 1.2; return (PAINT * (1 - t) + GRIME * t) * k

def post(m, x, z, level, light=True):
    """round post on a bolted plate; the handrail lies on top of it"""
    k = (10, 6, 4)[level]; o = V(x, 0, z); m.pipe([o + UP * .012, o + UP * .2, o + UP * 1.06] if level == 0 else [o, o + UP * 1.06], .032, k, soil)
    if level == 2: return
    h = .075; T = [o + V(a * h, .014, b * h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; m.fan(T, UP, soil(UP * .05, .8))                           # plate
    for i in range(4): a, b = T[i], T[(i + 1) % 4]; n = unit((a + b) / 2 - o - UP * .014); m.quad([a, b, b * V(1, 0, 1), a * V(1, 0, 1)], [n] * 4, soil(UP * 0, .6))
    if level: return
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):                                                                                             # bolts
        c = o + V(a * .053, 0, b * .053); R = m.pipe([c + UP * .014, c + UP * .03], .0125, 5, BOLT, turn=a * .5 + b); m.fan(R[1], UP, BOLT * 1.3)
    if light:                                        # an amber reflector on the side of the road and one on the side of the walkers
        for e in (1, -1):
            q = [o + V(.021 * math.cos(t), .80 + .021 * math.sin(t), e * .036) for t in (math.pi * i / 3 for i in range(6))]; m.fan(q, V(0, 0, e), AMBER)

def rails(m, path, level):
    """handrail and the two flat rails along a path on the ground"""
    at = lambda h: [p + UP * h for p in path]
    m.pipe(at(TOP), .025, (8, 6, 4)[level], PAINT, turn=math.pi / 4 if level == 2 else 0.)
    for h in (HIGH, LOW): m.pipe(at(h), .011, 4, PAINT * .97 if h == HIGH else soil(UP * h, .9), flat=True, ry=.02)

def bars(m, spots, level, sides=6):
    r, k = ((.0095, sides), (.0105, 3), (.015, 3))[level]; a, b = LOW + .012, HIGH - .012
    for i, (p, d) in enumerate(spots):
        if level == 2 and i % 2: continue
        m.pipe([p + UP * a, p + UP * b], r, k, lambda q: soil(q, .86 if q[1] < .5 else .98), turn=math.atan2(d[2], d[0]))

N, GAP = 17, .11                                     # a child's head does not pass between two bars

def pedestrian_rail(level):
    m = Mesh(); post(m, -1, 0, level); rails(m, [V(-1, 0, 0), V(1, 0, 0)], level); step = 2 / (N + 1); bars(m, [(V(-1 + step * (i + 1), 0, 0), V(1, 0, 0)) for i in range(N)], level)
    if level == 0:
        for h in (HIGH, LOW):                        # welded brackets where the flat rails meet the post
            for e in (1, -1): m.quad([V(-1 + e * .030, h - .032, .013), V(-1 + e * .062, h - .02, .013), V(-1 + e * .062, h + .02, .013), V(-1 + e * .030, h + .032, .013)], [V(0, 0, 1)] * 4, PAINT * .8); m.quad([V(-1 + e * .030, h - .032, -.013), V(-1 + e * .062, h - .02, -.013), V(-1 + e * .062, h + .02, -.013), V(-1 + e * .030, h + .032, -.013)], [V(0, 0, -1)] * 4, PAINT * .8)
    return m

def pedestrian_rail_corner(level):
    m = Mesh(); post(m, 0, 0, level); arc = lambda t: V(math.sin(t), 0, math.cos(t) - 1); n = (5, 4, 3)[level]; rails(m, [arc(math.pi / 2 * i / n) for i in range(n + 1)], level)
    # the rails are straight between two corners of the path: a bar stands on that line, not on the true circle
    def spot(f): i = min(n - 1, int(f * n)); a, b = arc(math.pi / 2 * i / n), arc(math.pi / 2 * (i + 1) / n); return a + (b - a) * (f * n - i), unit(b - a)
    k = 13; bars(m, [spot((i + 1) / (k + 1)) for i in range(k)], level, 5); return m

def pedestrian_rail_end(level):
    """also closes the open end of the handrail"""
    m = Mesh(); post(m, 0, 0, level); k = (8, 6, 4)[level]; t0 = math.pi / 4 if level == 2 else 0.; R = [(0, .025), (.014, .0215), (.023, .011)] if level == 0 else [(0, .025), (.018, .016)]
    for (x0, r0), (x1, r1) in zip(R, R[1:]):
        for j in range(k):
            A = [2 * math.pi * (j + e) / k + t0 for e in (0, 1)]; d = [V(0, math.sin(a), math.cos(a)) for a in A]; n = lambda x, e: unit(d[e] * .025 + V(x * 1.3, 0, 0)); o = V(0, TOP, 0)
            m.quad([o + V(x0, 0, 0) + d[0] * r0, o + V(x0, 0, 0) + d[1] * r0, o + V(x1, 0, 0) + d[1] * r1, o + V(x1, 0, 0) + d[0] * r1], [n(x0, 0), n(x0, 1), n(x1, 1), n(x1, 0)], PAINT)
    x, r = R[-1]; m.fan([V(x, TOP + math.sin(2 * math.pi * j / k + t0) * r, math.cos(2 * math.pi * j / k + t0) * r) for j in range(k)], V(1, 0, 0), PAINT); return m

if __name__ == '__main__':
    for f in (pedestrian_rail, pedestrian_rail_corner, pedestrian_rail_end):
        for level, suffix in enumerate(('', '_mid', '_far')): f(level).save(f.__name__ + suffix)
