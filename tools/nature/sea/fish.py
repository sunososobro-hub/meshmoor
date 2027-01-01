#!/usr/bin/env python3
"""Reef fish off southern Taiwan: vagabond butterflyfish, sergeant major, bullethead parrotfish, Moorish idol; near and far (#455). Written from scratch, CC0.
  python3 tools/nature/sea/fish.py [name ...] [--out folder]     (needs bpy, numpy, scipy, Pillow)
Nose +z, back +y, real size in metres, the middle of the length at the origin: as partmoor `shoal` wants them. No bones: the shader beats the tail. One mesh, one material (two-sided: fins are single sheets), one picture, seen from the side and worn by both flanks."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *                                        # noqa: F401,F403
TAU = 2 * np.pi; W, H = 512, 512

def scales(s, y, size):
    """rows of scales: how near the rim of its scale a point is, 0..1, and a number per scale"""
    r = np.floor(y / size * 1.15); k = s / size + .5 * np.mod(r, 2); c = np.floor(k); dx = k - c - .5; dy = y / size * 1.15 - r - .5; d = np.hypot(dx + .18, dy); q = np.stack([c, r, 0 * c], -1).astype(np.int64)
    from kit import _hash
    return step(.34, .60, d), _hash(q, 3)
def bar(x, at, wide, soft=.008): return step(wide / 2 + soft, wide / 2 - soft, np.abs(x - at))
def eye(c, s, y, es, ey, r, iris):
    d = np.hypot(s - es, y - ey); c = mix(c, rgb('#16120e'), step(r * 1.22, r * 1.05, d)); c = mix(c, iris, step(r * 1.02, r * .88, d)); c = mix(c, rgb('#050505'), step(r * .62, r * .52, d)); return mix(c, np.ones(3), step(r * .24, r * .12, np.hypot(s - es + r * .22, y - ey - r * .28)))

# Everything below in parts of the length: s from the nose (0) to the end of the tail (1), y up.
# body: s, line of the back, line of the belly, half the thickness. fins: (points on the body, points of the edge), both as (s, y)
class Butterfly:
    zh, size, box = '漂浮蝴蝶魚', .18, (-.02, 1.02, -.42, .46)
    S = [0, .035, .085, .15, .24, .35, .47, .59, .69, .77, .83, .87]; T = [-.030, -.008, .030, .115, .225, .285, .292, .255, .180, .095, .056, .054]; B = [-.036, -.060, -.085, -.130, -.200, -.250, -.262, -.235, -.170, -.090, -.056, -.054]; X = [.003, .014, .027, .046, .063, .070, .066, .053, .037, .022, .012, .006]
    fins = [([(.25, .20), (.38, .26), (.52, .26), (.64, .20), (.73, .12), (.79, .07)], [(.23, .26), (.36, .345), (.52, .362), (.66, .345), (.775, .285), (.815, .115)]), ([(.50, -.24), (.60, -.21), (.68, -.15), (.75, -.09), (.79, -.06)], [(.53, -.300), (.64, -.325), (.735, -.290), (.795, -.205), (.815, -.090)]),
            ([(.84, .050), (.84, .017), (.84, -.017), (.84, -.050)], [(.985, .128), (1.0, .045), (1.0, -.045), (.985, -.128)]), ([(.27, -.19), (.33, -.22)], [(.42, -.345), (.44, -.31)])]
    fin = (.335, -.055, .15); eye_at = (.118, .022, .026)
    @staticmethod
    def paint(s, y, body):
        c = np.tile(rgb('#f4f0dc'), (*s.shape, 1)); c = mix(c, rgb('#e9dfae'), step(.5, .9, s) * .5); edge = .52 + .42 * (.18 - y)        # two sets of fine lines meet along a slant
        a = (y + .86 * s) / .036; b = (y - .80 * s) / .036; up = step(edge + .004, edge - .004, s * 1.0 + .0 * y); la = step(.24, .10, np.abs(np.mod(a, 1) - .5)); lb = step(.24, .10, np.abs(np.mod(b, 1) - .5)); c = mix(c, rgb('#4d4658'), (lb * up + la * (1 - up)) * .72 * step(.17, .21, s) * step(.80, .76, s) * (body | (np.abs(y) < .30)))
        rear = step(.70, .76, s + .28 * np.abs(y)); c = mix(c, rgb('#f2b21c'), rear * step(.0, .05, np.abs(y) - .07 + .4 * (s > .84))); c = mix(c, rgb('#17130f'), bar(s + .42 * np.maximum(np.abs(y) - .03, 0) + .0, .815, .035, .006) * (s < .86))
        c = mix(c, rgb('#17130f'), bar(s + .10 * (y - .02) ** 2, .120, .040, .005) * step(-.17, -.13, y)); c = mix(c, rgb('#f2b21c'), step(.855, .865, s)); c = mix(c, rgb('#17130f'), bar(s + .25 * y * y, .945, .016, .004)); c = mix(c, rgb('#e8e4d4'), step(.975, .99, s + .25 * y * y))
        return mix(c, rgb('#17130f'), step(.33, .35, y - .10 * (s - .5)) * step(.45, .6, s) * .9)
class Sergeant:
    zh, size, box = '條紋豆娘魚', .16, (-.02, 1.02, -.36, .40)
    S = [0, .03, .08, .15, .24, .35, .46, .57, .66, .73, .78, .82]; T = [.0, .035, .085, .145, .200, .228, .222, .182, .128, .080, .058, .056]; B = [-.006, -.035, -.072, -.118, -.168, -.200, -.202, -.170, -.118, -.074, -.056, -.054]; X = [.004, .022, .040, .056, .068, .072, .066, .051, .036, .024, .015, .007]
    fins = [([(.24, .18), (.36, .20), (.48, .19), (.58, .15), (.66, .10), (.72, .06)], [(.22, .220), (.34, .300), (.48, .290), (.60, .285), (.735, .270), (.745, .100)]), ([(.50, -.18), (.58, -.15), (.66, -.10), (.72, -.06)], [(.52, -.255), (.63, -.285), (.735, -.245), (.745, -.090)]),
            ([(.79, .052), (.79, .018), (.79, -.018), (.79, -.052)], [(.995, .175), (.900, .035), (.900, -.035), (.995, -.175)]), ([(.25, -.15), (.32, -.18)], [(.41, -.300), (.43, -.26)])]
    fin = (.300, -.030, .17); eye_at = (.105, .032, .027)
    @staticmethod
    def paint(s, y, body):
        r, k = scales(s, y, .030); c = mix(rgb('#dfe7e6'), rgb('#b7cfd6'), k * .6) * (1 - .17 * r)[..., None]; c = mix(c, rgb('#e6c93a'), step(.06, .19, y) * step(.14, .24, s) * step(.76, .68, s) * .85); c = mix(c, rgb('#f4f5f0'), step(-.06, -.17, y) * .6); c = mix(c, rgb('#9fb0b0'), step(.10, .0, s) * .35)
        for at, w in ((.225, .050), (.355, .056), (.485, .054), (.605, .048), (.715, .038)): c = mix(c, rgb('#14161c'), bar(s - .10 * y, at, w * (1 + .9 * np.clip(y, -.16, .18)), .007) * step(-.215, -.15, y) * .96)
        out = ~body & (np.abs(y) > .05); c = np.where((out & (s < .78))[..., None], mix(c, rgb('#5d6a6c'), .45), c); return mix(c, mix(rgb('#8f9c9c'), rgb('#3b4449'), step(.06, .15, np.abs(y))), step(.79, .82, s) * .9)
class Parrot:
    zh, size, box = '綠鸚哥魚', .32, (-.02, 1.02, -.28, .30)
    S = [0, .02, .055, .11, .19, .30, .42, .55, .67, .76, .82, .86]; T = [.005, .040, .078, .118, .152, .170, .168, .145, .108, .078, .064, .064]; B = [-.022, -.045, -.072, -.104, -.138, -.158, -.158, -.138, -.104, -.076, -.062, -.062]; X = [.010, .026, .040, .056, .070, .076, .073, .059, .042, .029, .019, .009]
    fins = [([(.25, .15), (.38, .155), (.52, .14), (.64, .11), (.75, .07)], [(.24, .190), (.38, .222), (.53, .215), (.67, .190), (.795, .150)]), ([(.50, -.14), (.60, -.115), (.68, -.09), (.75, -.07)], [(.52, -.190), (.62, -.190), (.71, -.168), (.795, -.145)]),
            ([(.83, .060), (.83, .020), (.83, -.020), (.83, -.060)], [(1.0, .135), (.965, .040), (.965, -.040), (1.0, -.135)]), ([(.26, -.13), (.33, -.14)], [(.42, -.235), (.44, -.20)])]
    fin = (.285, -.012, .15); eye_at = (.128, .052, .019)
    @staticmethod
    def paint(s, y, body):
        r, k = scales(s, y, .046); c = mix(rgb('#1f9c8c'), rgb('#3fb7a0'), k); c = mix(c, rgb('#e07f86'), r * .72 * step(.18, .26, s) * step(.86, .74, s)); c = mix(c, rgb('#74c6a4'), step(-.06, -.14, y) * .5); c = mix(c, rgb('#e3c24d'), np.exp(-((s - .745) / .05) ** 2 - (y / .05) ** 2) * .75)
        head = step(.255, .20, s + .25 * np.abs(y)); c = mix(c, mix(rgb('#d9895f'), rgb('#3aa58f'), step(.0, .07, y)), head * .88)
        for o, t in ((-.030, .10), (.055, .02)): c = mix(c, rgb('#1d8fb0'), bar(y - o + t * s * 1.2, 0, .013, .004) * head * step(.02, .05, s))
        c = mix(c, rgb('#e9f0dc'), step(.032, .022, s + .15 * np.abs(y + .008)) * .95); c = mix(c, rgb('#1d7f9c'), bar(s + .15 * np.abs(y + .008), .040, .010, .003) * .9)
        d = np.maximum(y - .0, 0); up = ~body & (y > .05) & (s < .83); dn = ~body & (y < -.05) & (s < .83); lim = np.where(y > 0, .215 - .35 * np.maximum(s - .5, 0) ** 2 * 2, .190 - .45 * np.maximum(s - .62, 0)); f = np.abs(y) / lim
        fin = mix(rgb('#e48a6c'), rgb('#1c86b4'), step(.90, .95, f)); c = np.where((up | dn)[..., None], fin * (.93 + 0 * d)[..., None], c); tail = step(.835, .87, s); t = mix(rgb('#2aa39a'), rgb('#e39a72'), np.exp(-((np.abs(y) - .060) / .022) ** 2) * .7); t = mix(t, rgb('#1c86b4'), step(.95, .985, s - .15 * np.abs(y)) * .8 + step(.10, .125, np.abs(y)) * .6); return mix(c, t, tail)
class Idol:
    zh, size, box = '角蝶魚', .20, (-.02, 1.20, -.44, .74)
    S = [0, .03, .07, .11, .16, .24, .34, .45, .57, .67, .76, .82, .86]; T = [-.030, -.016, .000, .030, .100, .200, .258, .268, .235, .170, .095, .054, .052]; B = [-.042, -.056, -.068, -.092, -.140, -.205, -.245, -.255, -.230, -.170, -.095, -.054, -.052]; X = [.005, .013, .019, .026, .038, .052, .058, .054, .043, .031, .019, .010, .005]
    fins = [([(.30, .20), (.40, .24), (.52, .22), (.64, .17), (.74, .09), (.79, .06)], [(.33, .340), (.43, .520), (.56, .500), (.66, .370), (.76, .250), (.805, .110)]), ([(.46, -.23), (.57, -.20), (.68, -.14), (.79, -.06)], [(.50, -.335), (.62, -.385), (.74, -.270), (.805, -.100)]),
            ([(.83, .048), (.83, .016), (.83, -.016), (.83, -.048)], [(.985, .125), (1.0, .045), (1.0, -.045), (.985, -.125)]), ([(.25, -.19), (.31, -.22)], [(.40, -.360), (.42, -.32)]), ([(.400, .44), (.43, .50), (.50, .50)], [(.47, .600), (.47, .600), (.52, .575)]), ([(.45, .575), (.60, .655), (.80, .675), (1.0, .620), (1.15, .510)], [(.51, .545), (.62, .625), (.80, .655), (.995, .608), (1.15, .508)])]
    fin = (.315, -.060, .14); eye_at = (.170, .052, .021)
    @staticmethod
    def paint(s, y, body):
        c = mix(rgb('#f6f2e2'), rgb('#f3d84a'), step(.40, .66, s - .12 * np.abs(y)) * .95); fil = (y > .50) | ((y > .30) & (s > .80)); c = np.where(fil[..., None], rgb('#f8f6ee'), c); up = np.maximum(y, 0)
        c = mix(c, rgb('#15120f'), step(.135, .150, s + .10 * y) * step(.345, .325, s - .18 * up - .05 * y) * (y < .40)); c = mix(c, rgb('#9fc3d6'), bar(s - .05 * y, .300, .007, .002) * step(.20, .16, np.abs(y)) * .8); c = mix(c, rgb('#15120f'), step(.660, .676, s + .10 * np.abs(y)) * step(.800, .786, s) * (~fil)); c = mix(c, rgb('#f8f6ee'), bar(s, .812, .020, .004) * .9)
        c = mix(c, rgb('#15120f'), step(.822, .832, s) * (y < .2)); c = mix(c, rgb('#eef3f2'), step(.972, .982, s + .15 * y * y) * (np.abs(y) < .2)); c = mix(c, rgb('#15120f'), step(.026, .016, s)); return mix(c, rgb('#e98f2c'), np.exp(-((s - .080) / .022) ** 2 - ((y + .015) / .020) ** 2) * .95)
KINDS = {'fish_butterfly': Butterfly, 'fish_sergeant': Sergeant, 'fish_parrot': Parrot, 'fish_idol': Idol}
PEC = (.0, .0, .17, .17)                                  # the corner of the picture for the breast fins (u, v, width, height)

def picture(K):
    s0, s1, y0, y1 = K.box; px = (s1 - s0) / W; S, Y = np.meshgrid(s0 + (np.arange(W) + .5) * px, y1 - (np.arange(H) + .5) * (y1 - y0) / H); T, B = curve(K.S, K.T), curve(K.S, K.B); top, low = T(np.clip(S, 0, K.S[-1])), B(np.clip(S, 0, K.S[-1])); body = (Y < top) & (Y > low) & (S > -.01) & (S < K.S[-1])
    c = np.array(K.paint(S, Y, body)); Q = np.stack([S, Y, 0 * S], -1); n = fbm(Q, .09, 3); f = fbm(Q, .012, 4, 3); c = c * (1 + .05 * n + .05 * f)[..., None]
    r, _ = scales(S, Y, .026); c = np.where(body[..., None], c * (1 - .09 * r)[..., None], c)
    # rays of the fins: fans out of the tail root, slanted on the back and the belly
    ang = np.arctan2(Y, S - K.S[-1] + .10); ray = np.where(S > K.S[-2], np.sin(ang * 110), np.sin((S - .55 * np.abs(Y)) * 330)); c = np.where(body[..., None], c, c * (.94 + .07 * ray)[..., None])
    h = np.clip((Y - low) / np.maximum(top - low, 1e-3), 0, 1); round_ = 1 - .30 * step(.86, 1.0, h) - .34 * step(.14, 0, h); c = np.where(body[..., None], c * round_[..., None], c * .93)     # the flank turns away
    gill = np.exp(-((S - K.fin[0] + .055 + .9 * (Y - .0) ** 2) / .006) ** 2) * step(.13, .08, np.abs(Y + .02)); c = mix(c, c * .62, gill * body); es, ey, er = K.eye_at; c = eye(c, S, Y, es, ey, er, rgb('#caa24a')); mouth = np.exp(-((Y - T(.0) * .5 - B(.0) * .5 + .25 * S) / .004) ** 2) * step(.045, .02, S); c = mix(c, c * .35, mouth * .8 * body)
    # breast fin: a clear-looking leaf with rays
    m = int(PEC[2] * W) + 4; V, U = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, m), indexing='ij'); base = c[int((y1 - K.fin[1]) / (y1 - y0) * H), int((K.fin[0] - s0) / px)]; leaf = np.clip(np.tile(base * .72 + .24 * rgb('#f0e6c8'), (m, m, 1)) * (.92 + .09 * np.sin(np.arctan2(V - .5, U + .25) * 46))[..., None], 0, 1); c[:m, :m] = leaf
    return np.clip(c, 0, 1)

def build(K, far):
    L = K.size; s0, s1, y0, y1 = K.box; T, B, X = curve(K.S, K.T), curve(K.S, K.B), curve(K.S, K.X)
    uv = lambda s, y: np.stack([(s - s0) / (s1 - s0), (y1 - y) / (y1 - y0)], -1); at = lambda s, y, x: np.stack([x * L, y * L, (.5 - s) * L], -1); out = []
    st = np.array([0, .06, .15, .30, .50, .70, K.S[-1]]) if far else np.array([0, .02, .05, .09, .14, .20, .28, .37, .47, .57, .66, .74, .80, K.S[-1]]); n = 6 if far else 12; a = np.linspace(0, TAU, n + 1)
    def skin(u, v):
        s = np.clip(v, 0, 1) * K.S[-1]; t, b, x = T(s), B(s), np.maximum(X(s), 0); c = np.cos(u * TAU); return at(s, (t + b) / 2 + (t - b) / 2 * c, x * np.sign(np.sin(u * TAU)) * np.abs(np.sin(u * TAU)) ** .85)
    G = Sheet('body', skin, (0, 0, 1, 1), None, out=1); g = G.grid(a / TAU, st / K.S[-1]); g['T'] = uv(.5 - g['P'][:, 2] / L, g['P'][:, 1] / L); mid = np.stack([0 * g['P'][:, 0], g['P'][:, 1] * 0 + ((T(.5 - g['P'][:, 2] / L) + B(.5 - g['P'][:, 2] / L)) / 2 * L), g['P'][:, 2]], -1)
    if ((g['P'] - mid) * g['N']).sum() < 0: g['N'] = -g['N']; g['F'] = g['F'][:, ::-1]
    out.append(g)
    for base, edge in K.fins:
        b, e = np.array(base), np.array(edge)
        if not far: k = np.linspace(0, 1, 2 * len(b) - 1); q = np.linspace(0, 1, len(b)); b, e = [np.stack([curve(q, p[:, i])(k) for i in (0, 1)], -1) for p in (b, e)]
        rows = np.stack([b, e]) if far or len(base) == 2 else np.stack([b, b * .45 + e * .55, e]); P = at(rows[..., 0], rows[..., 1], 0 * rows[..., 0]).reshape(-1, 3); r, c = rows.shape[:2]; i = np.arange(r * c).reshape(r, c); A, Bq, C, D = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); F = np.concatenate([np.stack([A, Bq, C], 1), np.stack([A, C, D], 1)])
        ar = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1); F = F[ar > 1e-10]; N = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        F[N[:, 0] < 0] = F[N[:, 0] < 0][:, ::-1]; out.append(dict(P=P, N=np.tile([1., 0, 0], (len(P), 1)), T=uv(rows[..., 0], rows[..., 1]).reshape(-1, 2), F=F, sheet='fin'))
    s, y, size = K.fin; x = float(X(s)) * .93; R = [(0, .030), (0, -.030), (.60, .065), (.60, -.065), (1.0, .020), (1.0, -.045)]; d = unit(np.array([.62, -.16, -.78])); u = np.array([0, 1, 0]); P = at(np.array(s), np.array(y), np.array(x)) + L * (np.array([[q[0] * size] for q in R]) * d + np.array([[q[1]] for q in R]) * u)
    F = np.array([(0, 1, 2), (1, 3, 2), (2, 3, 4), (3, 5, 4)]); N = np.tile(unit(np.cross(u, -d)), (6, 1)); N = N * np.sign(N[0, 0]); t = np.array([(PEC[0] + .01 + PEC[2] * .9 * q[0], PEC[1] + .01 + PEC[3] * .9 * (.5 - q[1] / .14)) for q in R]); w = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]) @ N[0]; F[w < 0] = F[w < 0][:, ::-1]
    p = dict(P=P, N=N, T=t, F=F, sheet='breast'); out += [p, mirrored(p)]; return out

def main():
    from PIL import Image
    a = sys.argv[1:]; out = a[a.index('--out') + 1] if '--out' in a else os.path.join(ROOT, 'styles/modern/realistic/nature/sea'); os.makedirs(out, exist_ok=True)
    for name in [n for n in KINDS if n in a] or KINDS:
        K = KINDS[name]; c = picture(K)
        if os.environ.get('SHOW'): Image.fromarray((c * 255).astype(np.uint8)).save(f"{os.environ['SHOW']}/{name}.png")
        for far in (False, True):
            ps = build(K, far); n = 128 if far else 512; im = np.stack([np.asarray(Image.fromarray(c[..., k].astype(np.float32)).resize((n, n), Image.BOX)) for k in range(3)], -1)
            write(os.path.join(out, name + ('_far' if far else '') + '.glb'), name, 'fish_skin', ps, webp(im, 80 if far else 85), rough=.45, two_sided=True)
if __name__ == '__main__': main()
