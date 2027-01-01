#!/usr/bin/env python3
"""Fittings of a railway platform (#522): a section of platform gate, a blank red beam, an eight-sided window, a bench, a frame for an information board. Near, _mid and _far.
  python3 tools/props/fittings/station.py [name ...]      needs numpy, pillow, scipy and bpy (only for the shade); writes, bakes and lists them in index.json
Our own shapes, no operator's mark, no lettering. Metres, base at y = 0, +z is the side the passenger stands on, x along the platform.
  platform_gate         4.00 m from joint to joint. Nodes: gate_L, gate_R slide along x by -0.92 and +0.92 when open; they run behind the fixed panes
  station_beam_red      4.00 m from joint to joint, 0.45 high. Blank on both faces
  window_octagon        1.20 m across the flats, for an eight-sided hole of 1.12 m; the wall's middle is z = 0
  platform_bench        1.80 m wide
  info_board_frame      nodes face_front, face_back: blank sheets with the whole 0..1 picture, material InfoFace
Solid parts share one material (EnamelSteel, white) and take their colour from COLOR_0, so one model is one draw plus glass."""
import io, json, math, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../../..')); sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'tools/nature/sea')]
from kit import File, shade                              # noqa: E402
from base.paint import to_linear                         # noqa: E402
import bake                                              # noqa: E402

OUT = os.path.join(ROOT, 'styles/modern/realistic'); NEAR, MID, FAR = 0, 1, 2; ENDS = ('', '_mid', '_far')
hx = lambda h: to_linear(np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255)
GREY, GREY_D, STEEL, DARK, YELLOW, RED, LENS = hx('c3c8ca'), hx('8d9498'), hx('a9aeb0'), hx('25282a'), hx('e2ae22'), hx('a3181f'), hx('d9a24a')
STONE, BRONZE, LEG = hx('cfc6b2'), hx('3b342d'), hx('5b6266')
LOOK = {'EnamelSteel': dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.42)),
        'PaintRed': dict(pbrMetallicRoughness=dict(baseColorFactor=[*map(float, RED.round(4)), 1], metallicFactor=0, roughnessFactor=.4)),
        'InfoFace': dict(pbrMetallicRoughness=dict(baseColorFactor=[.86, .87, .86, 1], metallicFactor=0, roughnessFactor=.35)),
        'Glass': dict(pbrMetallicRoughness=dict(baseColorFactor=[.50, .66, .70, .36], metallicFactor=0, roughnessFactor=.06), alphaMode='BLEND', doubleSided=True),
        'WoodRaw': dict(pbrMetallicRoughness=dict(baseColorFactor=[.62, .46, .33, 1], metallicFactor=0, roughnessFactor=.62))}


class Parts:
    """flat pieces, each in a node and a material"""
    def __init__(self, level): self.level, self.list = level, []
    def add(self, P, F, colour=None, node='body', mat='EnamelSteel', N=None, T=None):
        P, F = np.asarray(P, float), np.asarray(F, int)
        if N is None:                                    # every triangle its own corners
            T = None if T is None else np.asarray(T, float)[F.ravel()]; P = P[F.ravel()]; F = np.arange(len(P)).reshape(-1, 3)
            g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N = np.repeat(g / np.linalg.norm(g, axis=1, keepdims=True), 3, 0)
        self.list.append(dict(P=P, N=np.asarray(N, float), F=F, T=None if T is None else np.asarray(T, float), col=np.ones(3) if colour is None else np.asarray(colour), node=node, mat=mat))
        return self.list[-1]
    def box(self, x0, x1, y0, y1, z0, z1, colour=None, bevel=.006, skip='', flush='', **k):
        """skip: sides nobody can see, out of 'xXyYzZ' (small letter = the lower side). flush: sides that touch the next section, closed but not rounded. Near: the edges are broken, with the flat faces' normals, so they catch the light"""
        lo, hi = np.array([x0, y0, z0], float), np.array([x1, y1, z1], float); S = {(a, s): 'xyz'[a] if s < 0 else 'XYZ'[a] for a in range(3) for s in (-1, 1)}
        b = min(bevel, (hi - lo).min() * .3) if self.level == NEAR else 0; P, N, F, at = [], [], [], {}
        for (a, s), side in S.items():
            u, v = (a + 1) % 3, (a + 2) % 3; n = np.zeros(3); n[a] = s
            for su in (-1, 1):
                for sv in (-1, 1):
                    p = np.zeros(3); p[a] = (lo, hi)[s > 0][a]
                    for w, t in ((u, su), (v, sv)): c = 0 if S[w, t] in skip + flush else b; p[w] = hi[w] - c if t > 0 else lo[w] + c      # a skipped side stays flush, so sections meet
                    sign = [0, 0, 0]; sign[a], sign[u], sign[v] = s, su, sv; at[a, tuple(sign)] = len(P); P.append(p); N.append(n)
        def quad(ids):
            q = [P[i] for i in ids]; g = np.cross(q[1] - q[0], q[2] - q[0]); m = sum(q) / len(q) - (lo + hi) / 2
            if g @ m < 0: ids = ids[::-1]
            F.extend([ids[0], ids[i], ids[i + 1]] for i in range(1, len(ids) - 1))
        for (a, s), side in S.items():
            if side in skip: continue
            u, v = (a + 1) % 3, (a + 2) % 3
            def key(su, sv): t = [0, 0, 0]; t[a], t[u], t[v] = s, su, sv; return at[a, tuple(t)]
            quad([key(-1, -1), key(1, -1), key(1, 1), key(-1, 1)])
        if b:
            for e in range(3):                           # the edges along axis e
                u, v = (e + 1) % 3, (e + 2) % 3
                for su in (-1, 1):
                    for sv in (-1, 1):
                        if S[u, su] in skip + flush or S[v, sv] in skip + flush: continue
                        def key(a, t): w = [0, 0, 0]; w[e], w[u], w[v] = t, su, sv; return at[a, tuple(w)]
                        quad([key(u, -1), key(u, 1), key(v, 1), key(v, -1)])
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        t = (sx, sy, sz)
                        if not any(S[a, t[a]] in skip + flush for a in range(3)): quad([at[a, t] for a in range(3)])
        used = np.unique(np.array(F)); new = {o: i for i, o in enumerate(used)}
        return self.add(np.array(P)[used], [[new[i] for i in f] for f in F], colour, N=np.array(N)[used], **k)
    def quad(self, a, b, c, d, colour=None, uv=False, **k):
        return self.add([a, b, c, d], [[0, 1, 2], [0, 2, 3]], colour, T=[[0, 1], [1, 1], [1, 0], [0, 0]] if uv else None, **k)
    def stud(self, c, r, h, colour, n=8, axis=2, sign=1, **k):
        """a short round boss standing on a face"""
        u, v = np.zeros(3), np.zeros(3); u[(axis + 1) % 3] = 1; v[(axis + 2) % 3] = 1; w = np.zeros(3); w[axis] = h * sign; a = np.arange(n) * 2 * np.pi / n
        low = np.array([np.array(c) + r * (math.cos(t) * u + math.sin(t) * v) for t in a]); top = low * 1 + w; top = np.array(c) + w + (top - np.array(c) - w) * .82; F = []
        for i in range(n): j = (i + 1) % n; F += [[i, j, n + j], [i, n + j, n + i]]
        F += [[n, n + i, n + i + 1] for i in range(1, n - 1)]; F = np.array(F); return self.add(np.concatenate([low, top]), F if sign > 0 else F[:, ::-1], colour, **k)


# ---------------------------------------------------------------- the five
def platform_gate(level):
    K = Parts(level); near = level == NEAR; B = K.box
    for s in (-1, 1):
        X = lambda a, b: (min(s * a, s * b), max(s * a, s * b)); inner, outer = ('x', 'X') if s > 0 else ('X', 'x')
        B(*X(1.94, 2.0), 0, 1.30, -.09, .09, GREY, skip='y', flush=outer)                               # half a post: the next section brings the other half
        B(*X(.98, 1.08), 0, 1.30, .0, .09, GREY, skip='y')                                               # jamb; the leaf passes behind it
        B(*X(1.08, 1.94), 0, .24, .0, .09, GREY, skip='yxX')                                             # skirt in front of the motor
        B(*X(1.08, 1.94), 1.20, 1.30, .0, .09, GREY, skip='xX')
        B(*X(1.0, 1.94), .0, .30, -.09, -.078, GREY_D, .003, skip='y')                                   # skirt on the track side
        B(*X(1.0, 1.94), 1.25, 1.30, -.09, .0, GREY, skip='Z' + outer)                 # cover over the slot of the leaf
        K.quad((X(1.08, 1.94)[0], .24, .045), (X(1.08, 1.94)[1], .24, .045), (X(1.08, 1.94)[1], 1.20, .045), (X(1.08, 1.94)[0], 1.20, .045), mat='Glass')
        if level < FAR:
            B(*X(1.10, 1.92), .255, .262, .038, .052, DARK, .0, skip='yxX'); B(*X(1.10, 1.92), 1.18, 1.20, .036, .054, DARK, .0, skip='YxX')       # glazing gasket
            B(*X(1.0, 1.06), 1.30, 1.335, .02, .07, DARK, .008, skip='y'); B(*X(1.008, 1.052), 1.306, 1.328, .07, .0735, LENS, 0, skip='z')         # signal lamp, not lit
            B(*X(1.22, 1.80), .07, .17, .09, .0925, GREY_D, 0, skip='z')                                 # hatch of the motor
        if near:
            for x in (1.245, 1.775):
                for y in (.09, .15): K.stud((s * x, y, .0925), .007, .003, STEEL, 6)
            K.stud((s * 1.03, .96, .09), .017, .004, DARK, 10); K.stud((s * 1.03, .96, .0935), .010, .003, STEEL, 8)        # key switch
        # the leaf: 1 m wide, closed it reaches the middle
        n = 'gate_R' if s > 0 else 'gate_L'; w = .055; y0, y1 = .025, 1.235; z = (-.066, -.020)
        B(*X(.012, .012 + w), y0, y1, *z, STEEL, node=n); B(*X(1.0 - w, 1.0), y0, y1, *z, STEEL, node=n)
        B(*X(.012 + w, 1.0 - w), y0, .25, *z, STEEL, skip='xX', node=n); B(*X(.012 + w, 1.0 - w), 1.165, y1, *z, STEEL, skip='xX', node=n)
        B(*X(.0, .012), y0, y1, -.058, -.028, DARK, .003, skip=outer, node=n)                              # rubber edge
        for zz, sk in ((-.020, 'z'), (-.0685, 'Z')): B(*X(.085, .93), .175, .215, zz, zz + .0025, YELLOW, 0, skip=sk, node=n)
        K.quad((X(.06, .95)[0], .25, -.043), (X(.06, .95)[1], .25, -.043), (X(.06, .95)[1], 1.165, -.043), (X(.06, .95)[0], 1.165, -.043), mat='Glass', node=n)
        if level < FAR: B(*X(.10, .125), .62, .94, -.020, .0, GREY_D, .006, skip='z', node=n)              # grip to push it open by hand
    B(-.98, .98, 0, .02, -.085, .085, GREY_D, .004, skip='yxX')                                            # sill
    if near:
        for z in (.03, .05, .07): B(-.97, .97, .02, .0225, z - .005, z + .005, DARK, 0, skip='y')         # grooves against slipping
    return K

def station_beam_red(level):
    K = Parts(level); m = dict(mat='PaintRed'); h = .45
    K.box(-2, 2, .05, h - .05, -.055, .055, skip='yY', bevel=0, **m)
    for y0, y1 in ((0, .05), (h - .05, h)): K.box(-2, 2, y0, y1, -.085, .085, bevel=.007, flush='xX', **m)
    if level < FAR:
        for s in (-1, 1):
            x = (1.93, 2.0) if s > 0 else (-2.0, -1.93)
            for z in (1, -1): K.box(*x, .05, h - .05, *sorted((z * .055, z * .063)), bevel=.003, skip=('z' if z > 0 else 'Z') + 'yY', flush='X' if s > 0 else 'x', **m)   # joint plate
            if level == NEAR:
                for z in (1, -1):
                    for y in (.10, .225, .35): K.stud((s * 1.963, y, z * .063), .012, .008, None, 6, sign=z, **m)
    return K

def octagon(r, z):
    """corners of an octagon with r from the middle to a flat side, a flat side down"""
    R = r / math.cos(math.pi / 8); return [np.array([R * math.cos(math.pi / 8 + k * math.pi / 4), R * math.sin(math.pi / 8 + k * math.pi / 4) + .60, z]) for k in range(8)]
def window_octagon(level):
    K = Parts(level); far = level == FAR
    # the frame is one profile carried round eight sides: (distance of the flat side from the middle, z)
    prof = [(.50, -.075), (.50, .075), (.60, .075), (.60, .06), (.56, .06), (.56, -.06), (.60, -.06), (.60, -.075)]
    if level == NEAR: prof = [(.50, -.075), (.50, .068), (.507, .075), (.590, .078), (.60, .071), (.60, .06), (.56, .06), (.56, -.06), (.60, -.06), (.60, -.071), (.590, -.078), (.507, -.075)]
    if far: prof = [(.50, -.075), (.50, .075), (.60, .075), (.60, -.075)]
    rings = [octagon(r, z) for r, z in prof]; n = len(prof)
    for i in range(n):
        a, b = rings[i], rings[(i + 1) % n]; r = (prof[i][0], prof[(i + 1) % n][0])
        if r == (.56, .56): continue                                                                      # inside the wall
        for k in range(8): j = (k + 1) % 8; K.add([a[k], a[j], b[j], b[k]], [[0, 2, 1], [0, 3, 2]], STONE)
    w = .019; zz = (-.030, .030); c = .60
    half = lambda t: .5 if abs(t) <= .5 * math.tan(math.pi / 8) else .5 - (abs(t) - .5 * math.tan(math.pi / 8))      # where a bar meets the frame
    L = .185; e = half(L) + .006
    for s in (-1, 1): K.box(s * L - w, s * L + w, c - e, c + e, *zz, BRONZE, .005, skip='yY')
    for s in (-1, 1):
        for x0, x1 in ((-e, -L - w), (-L + w, L - w), (L + w, e)): K.box(x0, x1, c + s * L - w, c + s * L + w, *(t * .9 for t in zz), BRONZE, .005, skip='xX')
    if not far:
        for s in (-1, 1):                                                                                  # a small lozenge in the middle
            for t in (-1, 1):
                a, b = np.array([s * .166, c]), np.array([0, c + t * .166]); d = (b - a) / np.linalg.norm(b - a); q = np.array([-d[1], d[0]]) * .011; z = .022
                C = [np.array([*p, zq]) for zq in (-z, z) for p in (a - q, b - q, b + q, a + q)]; F = [[4, 5, 6], [4, 6, 7], [0, 2, 1], [0, 3, 2], [0, 1, 5], [0, 5, 4], [3, 7, 6], [3, 6, 2]]
                K.add(C, F, BRONZE)
    g = octagon(.505, 0); K.add(g, [[0, i, i + 1] for i in range(1, 7)], mat='Glass')
    return K

def platform_bench(level):
    K = Parts(level); far = level == FAR; rng = np.random.default_rng(522)
    def slat(y0, y1, z0, z1, lean=0):
        o = len(K.list); k = {} if far else dict(mat='WoodRaw'); p = K.box(-.9, .9, y0, y1, z0, z1, hx('9a7550') if far else None, .007, **k)
        off = rng.uniform(.0, .55), rng.uniform(0, .08)
        if not far:                                                                                         # grain along the slat; one picture is 2 m, half a picture of it across four slats
            P, N = p['P'], p['N']; across = np.where(np.abs(N[:, 1]) > .7, P[:, 2] - z0, P[:, 1] - y0 + (z1 - z0)); p['T'] = np.stack([off[0] + across * .9, off[1] + (P[:, 0] + .9) / 2 ], 1)
            end = np.abs(N[:, 0]) > .7; p['T'][end, 1] = off[1] + (P[end, 0] + .9) / 2 * 1 + (P[end, 1] - y0) * .05
        if lean:
            c, s = math.cos(lean), math.sin(lean); O = np.array([0, .44, -.19]); R = np.array([[1, 0, 0], [0, c, s], [0, -s, c]]); p['P'] = (p['P'] - O) @ R.T + O; p['N'] = p['N'] @ R.T
        return p
    if far: slat(.415, .445, -.20, .22)
    else:
        for i in range(4): slat(.415, .445, -.20 + i * .107, -.20 + i * .107 + .097)
    LEAN = -.16                                                                                            # the back leans away by about 9 degrees
    for i in range(1 if far else 2): slat(.60 + i * .125, (.825 if far else .70) + i * .125, -.245, -.22, LEAN)
    for s in (-1, 0, 1):
        x = s * .72; w = .022
        K.box(x - w, x + w, .37, .415, -.255, .215, LEG); K.box(x - w, x + w, .012, .37, -.16, -.11, LEG, skip='yY'); K.box(x - w, x + w, .012, .37, .12, .17, LEG, skip='yY')
        b = K.box(x - w, x + w, .38, .84, -.285, -.246, LEG); c, q = math.cos(LEAN), math.sin(LEAN); O = np.array([0, .44, -.19]); R = np.array([[1, 0, 0], [0, c, q], [0, -q, c]]); b['P'] = (b['P'] - O) @ R.T + O; b['N'] = b['N'] @ R.T
        if far: continue
        K.box(x - .05, x + .05, 0, .012, -.19, -.08, LEG, .003, skip='y'); K.box(x - .05, x + .05, 0, .012, .09, .20, LEG, .003, skip='y')
        K.box(x - w * .8, x + w * .8, .445, .62, .13, .155, LEG, skip='y'); K.box(x - w, x + w, .62, .645, -.20, .165, LEG)                                                # arm rests
        if level == NEAR:
            for z in (-.18, .17): 
                for t in (-.035, .035): K.stud((x + t, .012, z - .01 if z > 0 else z + .01), .008, .006, STEEL, 6, axis=1)
            for i in range(4): K.stud((x, .445, -.20 + i * .107 + .0485), .008, .003, STEEL, 6, axis=1)
    return K

def info_board_frame(level):
    K = Parts(level); far = level == FAR; W, y0, y1 = .62, .78, 2.02
    for s in (-1, 1):
        K.box(s * .66 - .035, s * .66 + .035, .02, 2.12, -.035, .035, GREY, skip='y')
        if not far: K.box(s * .66 - .09, s * .66 + .09, 0, .02, -.16, .16, GREY_D, .005, skip='y')
        if level == NEAR:
            for x in (-.06, .06):
                for z in (-.125, .125): K.stud((s * .66 + x, .02, z), .011, .010, STEEL, 6, axis=1)
    K.box(-.625, .625, y0 - .05, y0, -.045, .045, GREY_D, skip='xX'); K.box(-.625, .625, y1, y1 + .05, -.045, .045, GREY_D, skip='xX')
    if not far:
        for s in (-1, 1): x = sorted((s * .625, s * .595)); K.box(*x, y0, y1, -.045, .045, GREY_D, skip='yY' + ('X' if s > 0 else 'x'))
        K.box(-.74, .74, 2.12, 2.145, -.13, .13, GREY); K.box(-.56, .56, 2.071, 2.088, -.09, -.06, LENS * .9 + .1, .004, skip='Y'); K.box(-.56, .56, 2.071, 2.088, .06, .09, LENS * .9 + .1, .004, skip='Y')    # roof, strip lamps (not lit)
        for s in (-1, 1): x = sorted((s * .58, s * .56)); K.box(*x, 2.07, 2.12, -.09, .09, GREY_D, .003, skip='yY')
    else: K.box(-.74, .74, 2.12, 2.145, -.13, .13, GREY)
    q = .595 if not far else .625; z = .028
    K.quad((-q, y0, z), (q, y0, z), (q, y1, z), (-q, y1, z), uv=True, node='face_front', mat='InfoFace'); K.quad((q, y0, -z), (-q, y0, -z), (-q, y1, -z), (q, y1, -z), uv=True, node='face_back', mat='InfoFace')
    return K


# ---------------------------------------------------------------- files
def wood(size):
    """surface/wood_raw (ambientCG Wood096, CC0), made smaller, for the slats"""
    out = []
    for e, q in (('c', 80), ('n', 84)):
        b = io.BytesIO(); Image.open(f'{ROOT}/base/textures/surface/wood_raw_1024_{e}.webp').convert('RGB').resize((size, size), Image.LANCZOS).save(b, 'WEBP', quality=q, method=6); out.append(b.getvalue())
    return out

def write(path, name, K, floor):
    solid = [g for g in K.list if g['mat'] not in ('Glass',)]; shade(solid, rays=40, reach=.22, floor=-.001 if floor else None)
    f = File(); j = f.j; mats, nodes = [], []; order = list(dict.fromkeys(g['node'] for g in K.list))
    meshes = []; dim = .15 if name == 'station_beam_red' else .5       # only corners carry shade: on the long plain web it would darken the whole face
    for node in order:
        prims = []
        for mat in sorted({g['mat'] for g in K.list if g['node'] == node}, key=lambda m: m == 'Glass'):
            G = [g for g in K.list if g['node'] == node and g['mat'] == mat]; k = 0; F = []
            for g in G: F.append(g['F'] + k); k += len(g['P'])
            cat = lambda key: np.concatenate([g[key] for g in G]); at = {'POSITION': f.put(cat('P').astype('<f4'), bounds=True), 'NORMAL': f.put(cat('N').astype('<f4'))}
            if all(g['T'] is not None for g in G): at['TEXCOORD_0'] = f.put(cat('T').astype('<f4'))
            if mat != 'Glass': c = np.concatenate([g['col'] * (1 - dim + dim * np.clip(g['ao'], 0, 1))[:, None] for g in G]); at['COLOR_0'] = f.put((np.c_[np.clip(c, 0, 1), np.ones(len(c))] * 255).round().astype('u1'), norm=True)
            if mat not in mats: mats.append(mat)
            prims.append({'attributes': at, 'indices': f.put(np.concatenate(F).ravel().astype('<u2'), 34963), 'material': mats.index(mat)})
        meshes.append({'name': node, 'primitives': prims}); nodes.append({'name': node, 'mesh': len(meshes) - 1})
    M = [{'name': m, **json.loads(json.dumps(LOOK[m]))} for m in mats]
    if 'WoodRaw' in mats:
        m = M[mats.index('WoodRaw')]; m['pbrMetallicRoughness']['baseColorTexture'] = {'index': 0}; m['normalTexture'] = {'index': 1}; m['extras'] = {'surface_id': 'wood_raw_01'}
        j.update(samplers=[{'magFilter': 9729, 'minFilter': 9987}], textures=[{'sampler': 0, 'extensions': {'EXT_texture_webp': {'source': i}}} for i in (0, 1)], images=[{'bufferView': f.view(b), 'mimeType': 'image/webp', 'name': n} for b, n in zip(wood(512 if K.level == NEAR else 256), ('wood_c', 'wood_n'))])
        j['extensionsUsed'] = j['extensionsRequired'] = ['EXT_texture_webp']
    if 'Glass' in mats: M[mats.index('Glass')]['extras'] = {'surface_id': 'glass_clear'}
    j.update(materials=M, meshes=meshes, nodes=[{'name': name, 'children': list(range(1, len(nodes) + 1))}] + nodes, scenes=[{'nodes': [0]}]); f.save(path); bake.bake_in_place(path)
    P = np.concatenate([g['P'] for g in K.list]); return sum(len(g['F']) for g in K.list), [round(float(v), 2) for v in np.ptp(P, 0)], order

JOBS = {'platform_gate': (platform_gate, 'fittings', '月台門一段（半高）', True, '左右每 4 m 接一段；gate_L、gate_R 沿 x 移 -0.92、+0.92 是全開'),
        'station_beam_red': (station_beam_red, 'interiors/structure', '紅色橫樑一段（空白）', False, '左右每 4 m 接一段；兩面中間 3.86 × 0.35 m 平面可貼字；改 PaintRed 顏色可換色'),
        'window_octagon': (window_octagon, 'fittings', '八角窗', False, '牆洞做 1.12 m 八角形，洞中心離零件底 0.60 m；牆厚中心在 z = 0，牆厚 12 cm 剛好'),
        'platform_bench': (platform_bench, 'furniture/leisure', '候車長椅', True, '木條椅面、三個扶手'),
        'info_board_frame': (info_board_frame, 'fittings', '候車資訊牌外框（空白）', True, 'face_front、face_back 是空白牌面 1.19 × 1.24 m，整張 0..1 UV，材質 InfoFace 換圖即可')}

if __name__ == '__main__':
    ix = f'{OUT}/index.json'; raw = open(ix, encoding='utf8').read(); J = json.loads(raw)
    for name in sys.argv[1:] or JOBS:
        make, shelf, zh, floor, note = JOBS[name]; got = {}
        for level, end in enumerate(ENDS):
            p = f'{OUT}/{shelf}/{name}{end}.glb'; tris, size, order = write(p, name, make(level), floor); got[end] = tris, size, order; print(f'{name + end:24} {tris:5} triangles {os.path.getsize(p):7} bytes {size} {order}')
        J['categories'][shelf]['items'][name] = {'zh': zh, 'file': f'{shelf}/{name}.glb', 'tris': got[''][0], 'size': got[''][1], 'parts': [n for n in got[''][2] if n != 'body'], 'note': note,
                                                 'mid': f'{shelf}/{name}_mid.glb', 'far': f'{shelf}/{name}_far.glb', 'tris_mid': got['_mid'][0], 'tris_far': got['_far'][0]}
    open(ix, 'w', encoding='utf8').write(json.dumps(J, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))
