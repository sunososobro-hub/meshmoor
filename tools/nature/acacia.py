"""Taiwan acacia (相思樹), third round. Replaces `acacia` in tropics.py.
  python3 tools/nature/acacia.py <folder with the old files>      needs numpy
Vertex colours only. One plan of clumps for all three levels, so the crown does not jump; every file is stretched to the outer box of its old one.
Every clump is a dome of drooping leaf skirts, closed below; sickle leaves grow out of the points of the skirts, yellow flower balls sit on top."""
import json, math, os, random, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coast import A, OUT, Part, UP, around, unit
from countryside import box, fit
from crowns import frame, hides
from tropics import C, save, stem

DARK, LEAF, TIP, GOLD = C(.012, .042, .014), C(.038, .125, .028), C(.105, .235, .042), C(.80, .50, .035)
WOOD = [C(.075, .055, .04), C(.13, .10, .075), C(.10, .075, .055)]
# (x, y, z, across, up): a wide umbrella, low at the rim, with one shoulder higher than the other
CLUMPS = [(-1.75, 4.95, .35, 1.05, .74), (-.95, 5.05, 1.55, 1.0, .70), (.75, 4.85, 1.65, 1.05, .72), (1.75, 5.15, .25, 1.0, .74), (1.05, 4.95, -1.50, 1.02, .72), (-.85, 5.20, -1.45, 1.05, .74),
          (-.80, 6.05, .25, 1.12, .80), (.80, 6.30, .35, 1.10, .78), (.15, 6.10, -.80, 1.05, .74), (.10, 6.72, .05, .95, .62)]
CORE = ((0, 5.30, .05), (2.05, .80, 1.95))              # dark heart: closes the crown from below and fills its shadow

def shade(p):
    """how much sky a point of the crown sees"""
    return min(1.15, max(.5, .62 + .24 * (p[1] - 4.6)))

def skirts(p, c, r, axis, n, rows, rnd, bury):
    """returns the points that still show, each with the way it hangs"""
    u, d, w = frame(axis); c, r = A(*c), A(*r); spin = rnd.uniform(0, 6.28); ends = []; tint = rnd.uniform(.86, 1.16)
    at = lambda th, a, k: c + (u * math.cos(a) * math.sin(th) + w * math.sin(a) * math.sin(th) + d * math.cos(th)) * r * k
    for i, (t0, t1) in enumerate(rows):
        m = n if i else max(4, n - 2); t0, t1 = math.radians(t0), math.radians(t1); g = p.group(); s = spin + i * math.pi / m; T, N, B = [], [], []; last = i == len(rows) - 1
        for k in range(m):
            a = s + 2 * math.pi * k / m + rnd.uniform(-.16, .16); b = s + 2 * math.pi * (k + .5) / m
            T.append(at(t1 * rnd.uniform(.90, 1.07), a, 1 + .16 * rnd.uniform(.4, 1.4))); N.append(at(t0 + (t1 - t0) * rnd.uniform(.60, .74), b, .99)); B.append(at(t0, a, 1 - .035 * i))
        k0, k1, k2 = [v * tint * (.62 if last else 1) for v in (DARK * .6 + LEAF * .4, LEAF, TIP)]; top = at(0, 0, 1.03); f = lambda col, q: col * shade(q)
        for k in range(m):
            o = (k + 1) % m
            F = [((B[k], T[k], N[k]), (k0, k2, k1)), ((B[k], N[k], B[o]), (k0, k1, k0)), ((B[o], N[k], T[o]), (k0, k1, k2))] if i else [((top, T[k], N[k]), (k1, k2, k1)), ((top, N[k], T[o]), (k1, k1, k2))]
            for P, K in F:
                if not all(bury(q, c) for q in P): p.tri(*P, g, [f(x, q) for x, q in zip(K, P)], out=np.mean(P, 0) - c)
            if not last and not bury(T[k], c): ends.append((T[k], unit((T[k] - c) / r), k2 * shade(T[k])))
    return ends

def tuft(p, c, r, n, rnd, bury):
    """far level: one shell with a jagged hem, corners shared between its rows"""
    c, r = A(*c), A(*r); s = rnd.uniform(0, 6.28); g = p.group(); tint = rnd.uniform(.86, 1.16)
    at = lambda th, a, k=1: c + (UP * math.cos(th) + around(a) * math.sin(th)) * r * k
    X = [at(.95, s + 2 * math.pi * k / n, rnd.uniform(.97, 1.08)) for k in range(n)]; T = [at(rnd.uniform(1.95, 2.25), s + 2 * math.pi * k / n, 1.12) for k in range(n)]; N = [at(1.55, s + 2 * math.pi * (k + .5) / n, 1.0) for k in range(n)]
    top = at(0, 0, 1.02); a, b, d = (TIP * .55 + LEAF * .45) * tint, LEAF * 1.15 * tint, DARK * 1.5 * tint
    for k in range(n):
        o = (k + 1) % n
        for P, K in (((top, X[k], X[o]), (a, b, b)), ((X[k], T[k], N[k]), (b, d, d)), ((X[k], N[k], X[o]), (b, d, b)), ((X[o], N[k], T[o]), (b, d, d))):
            if not all(bury(v, c) for v in P): p.tri(*P, g, [k * shade(v) for k, v in zip(K, P)], out=np.mean(P, 0) - c)

def heart(p, n, m):
    c, r = A(*CORE[0]) + UP * (.3 if m == 3 else 0), A(*CORE[1]) * (1, 1.45 if m == 3 else 1, 1); g = p.group(); ring = [[c + (UP * math.cos(t) + around(2 * math.pi * (k + .5 * i) / n) * math.sin(t)) * r for k in range(n)] for i, t in enumerate(math.pi * j / m for j in range(1, m))]; K = DARK * 1.1
    for k in range(n):
        o = (k + 1) % n; p.tri(c + UP * r[1], ring[0][k], ring[0][o], g, [LEAF * .6] * 3, UP); p.tri(c - UP * r[1] * .8, ring[-1][k], ring[-1][o], g, [K] * 3, -UP)
        for i in range(m - 2): p.quad(ring[i][k], ring[i + 1][k], ring[i + 1][o], ring[i][o], g, [K] * 4, (ring[i][k] + ring[i + 1][o]) / 2 - c)

def sickle(p, q, d, l, w, col, rnd):
    """one narrow curved leaf from q, seen from both sides: out along d, then hanging"""
    s = unit(np.cross(d, UP) + UP * rnd.uniform(-.2, .2)); m = q + (d * .62 + s * rnd.uniform(-.3, .3)) * l * .6 + UP * .02; e = q + d * l * .8 + s * rnd.uniform(-.35, .35) * l - UP * l * rnd.uniform(.45, .8)
    for a, b, c, k in ((q - s * w * .4, m + s * w, e, 1), (e, m + s * w, q - s * w * .4, .7)): p.tri(a, b, c, None, [col * k * .75, col * k, col * k * 1.3])

def pompom(p, c, r):
    """flower ball: a little pyramid, no floor"""
    g = p.group(); R = [c + around(2 * math.pi * i / 3 + c[0] * 9) * r for i in range(3)]
    for i in range(3): p.tri(c + UP * r * 1.3, R[i], R[(i + 1) % 3], g, [GOLD * 1.15, GOLD * .8, GOLD * .8])

def acacia(q):
    p = Part(); n = (8, 5, 3)[q]; fork = A(-.04, 2.75, 0)
    trunk = [A(0, 0, 0), A(.03, .22, .01), A(.17, 1.45, .05), fork]; R = [.33, .235, .175, .15]
    if q: trunk, R = [trunk[0], trunk[2], trunk[3]], [.27, .175, .15]
    stem(p, trunk, R, n, [WOOD[0] * .7, WOOD[1], WOOD[1], WOOD[2]][-len(R):] if not q else [WOOD[0], WOOD[1], WOOD[2]])
    for i, (x, y, z, r, h) in enumerate(CLUMPS[:6]):      # boughs run right up into the clump they carry
        if q == 2 and i % 2: continue
        e = A(x * .86, y - h * .25, z * .86); b = fork - UP * .12 * (i % 3); m = b * .45 + e * .55 - UP * .22
        stem(p, [b, m, e] if q < 2 else [b, e], [.105, .075, .035] if q < 2 else [.10, .05], (5, 3, 3)[q], [WOOD[2], WOOD[1], WOOD[0]][:3 if q < 2 else 2])
    L = [((x, y, z), (r, h, r)) for x, y, z, r, h in CLUMPS]; bury = hides(L + [CORE], (.88, .92, .9)[q])
    rows = [[(0, 42), (25, 70), (50, 98), (80, 142)], [(0, 50), (31, 86), (65, 138)], None][q]
    heart(p, (12, 9, 6)[q], (5, 4, 3)[q])
    for i, (c, r) in enumerate(L):
        rnd = random.Random(60 + i)
        if q == 2: tuft(p, c, r, 5, rnd, bury); continue
        E = skirts(p, c, r, A(c[0], 0, c[2]) * .32 + UP, (9, 7)[q], rows, rnd, bury)
        for k in range((38, 11)[q]):
            t, d, col = E[k % len(E)] if E else (None,) * 3
            if t is None: break
            d = unit(d * A(1, .5, 1) + around(rnd.uniform(0, 6.28)) * (.75 if k >= len(E) else .3)); sickle(p, t - d * .05, d, (.34, .46)[q] * rnd.uniform(.75, 1.2), (.035, .06)[q], col * rnd.uniform(.8, 1.15), rnd)
        if q < 2:                                        # sprays of three or two flower balls where the crown sees the sky
            for _ in range((5, 3)[q]):
                a, t = rnd.uniform(0, 6.28), rnd.uniform(.25, 1.05); s = A(math.cos(a) * math.sin(t), math.cos(t), math.sin(a) * math.sin(t)); f = A(*c) + s * r * 1.05
                if hides(L, 1.0)(f, A(*c)): continue
                for j in range((4, 2)[q]): pompom(p, f + A(rnd.uniform(-.13, .13), rnd.uniform(-.01, .05), rnd.uniform(-.13, .13)), (.05, .075)[q])
    return p

def small(path):
    """8-bit colours (docs/refine.md); at a distance the coarser darks do not show"""
    import struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); blob = b[28 + n:]; a = j['accessors'][3]; v = j['bufferViews'][3]; o = v['byteOffset']
    c = np.frombuffer(blob[o:o + v['byteLength']], '<u2'); raw = np.round(c / 257).astype('u1').tobytes(); blob = blob[:o] + raw; v['byteLength'] = len(raw); a['componentType'] = 5121; j['buffers'][0]['byteLength'] = len(blob)
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)

if __name__ == '__main__':
    path = os.path.join(OUT, '../index.json'); text = open(path).read(); index = json.loads(text)
    for q, tail in enumerate(('', '_mid', '_far')):
        p = acacia(q); print('stretch', fit(p, *box(f'{sys.argv[1]}/acacia{tail}.glb'), True).round(3), end=' '); tris, size = save('acacia' + tail, p); small(f'{OUT}/acacia{tail}.glb') if q == 2 else None
        if q == 0: index['categories']['nature']['items']['acacia'].update(tris=tris, size=size)
    open(path, 'w').write(json.dumps(index, ensure_ascii=False, indent=1) + ('\n' if text.endswith('\n') else ''))
