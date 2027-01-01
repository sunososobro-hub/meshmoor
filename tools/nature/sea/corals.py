#!/usr/bin/env python3
"""Corals of shallow water off southern Taiwan: table, branching, brain and leather coral, near and far (#455). Written from scratch, CC0.
  python3 tools/nature/sea/corals.py [name ...] [--out folder]     (needs bpy, numpy, scipy, Pillow)
Metres, +y up, the origin where it stands; the foot goes 4 cm below that, for uneven ground. One mesh, one material, one picture; `COLOR_0` is shade and shifts of tone."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *                                        # noqa: F401,F403
TAU = 2 * np.pi
def steps(n, a=0, b=1): return np.linspace(a, b, n + 1)
def lit(colour, normal, k=.9):
    """the relief, lit from above, goes into the picture: these files carry no normal map"""
    return np.clip(colour * (1 + k * (normal[..., 1:2] * .7 + normal[..., 0:1] * .3)), 0, 1)
def canvas(S, c): return np.tile(rgb(c), (S, S, 1)), np.tile([0, 0, 1.], (S, S, 1))
def small(a, n):
    from PIL import Image
    return np.stack([np.asarray(Image.fromarray(a[..., k].astype(np.float32)).resize((n, n), Image.BOX)) for k in range(3)], -1)
SUNK = -.04

def cups(P, gap, seed, deep):
    """the little cups the animals sit in: (0..1 inside a cup, 0..1 on its wall, relief)"""
    rng = np.random.default_rng(seed); S = scatter(P[::3, ::3], gap, rng, 9000); _, d, e = cells(P, S); hole = step(gap * .30, gap * .12, d); wall = np.exp(-((d - gap * .38) / (gap * .14)) ** 2); return hole, wall, deep * (wall - hole * .7)

# ---- table coral: a thin plate on a short stalk, its top a lawn of small upright twigs ----
def table(far):
    rng = np.random.default_rng(71); S = 1024; top_c, pale, deep = rgb('#c2955c'), rgb('#f2e6c9'), rgb('#5a4026')
    lay = [dict(c=(0, 0), y=.40, r=.62, seed=1, tilt=(.04, -.06), b=(0, 0, .66, .66)), dict(c=(.30, .16), y=.245, r=.36, seed=2, tilt=(-.05, .05), b=(.66, 0, .34, .34))]
    def rim(p, a): Q = np.stack([np.sin(a), np.cos(a), 0 * a + p['seed'] * 5], -1); return p['r'] * (1 + .13 * noise(Q, .9, p['seed']) + .07 * noise(Q, .33, p['seed'] + 1) + .03 * noise(Q, .12, p['seed'] + 2))
    def plate(p, under):
        def at(u, v):
            a = u * TAU; r = np.clip(v, 0, 1) * rim(p, a); x, z = r * np.sin(a), r * np.cos(a); Q = np.stack([x, 0 * x, z + p['seed']], -1); q = np.clip(v, 0, 1)
            y = p['y'] + p['tilt'][0] * x + p['tilt'][1] * z + .050 * q ** 2 - .035 * (1 - q) ** 2 + .016 * noise(Q, .22, 9); y = y - under * (.012 + .055 * (1 - q) ** 1.5); return np.stack([p['c'][0] + x, y, p['c'][1] + z], -1)
        return at
    def paint_top(P, N, u, v):
        tw = scatter(P[::2, ::2], .0165, rng, 9000); n = fbm(P, .14, 3); f = fbm(P, .008, 4, 3); i, d, e = cells(P + .0022 * np.stack([f, 0 * f, n], -1), tw); t = step(.0115, .0005, d) * (.72 + .28 * np.cos(i * 2.4)); col = mix(deep, top_c, step(0, .75, t + .12 * f)); col = mix(col, pale, step(.45, .95, t) * .55); col = mix(col, rgb('#8f7a4a'), step(0, .9, n) * .35)
        edge_ = step(.84, 1.0, v + .03 * n); return mix(col, pale * (.72 + .28 * t)[..., None], edge_ * .75), .007 * t + .0006 * f
    def paint_under(P, N, u, v):
        rib = noise(np.stack([np.cos(u * TAU), np.sin(u * TAU), 0 * u], -1), .055, 5); n = fbm(P, .05, 6); col = mix(rgb('#5f4a2f'), rgb('#8d7450'), np.clip(.45 + .4 * rib + .4 * n, 0, 1)); return mix(col, pale, step(.90, 1, v) * .6), .003 * rib
    def twig(u, v): a = u * TAU; return np.stack([.009 * np.sin(a), v * .05, .009 * np.cos(a)], -1)
    def paint_twig(P, N, u, v):
        h, w, H = cups(P, .0032, 5, .0008); col = mix(mix(deep, top_c, step(-.4, .4, v)), pale, step(.35, .95, v) * .8); return col * (1 - .22 * h + .10 * w)[..., None], H
    def paint_stalk(P, N, u, v): n = fbm(P, .05, 8); g = fbm(P, .012, 9, 3); return mix(rgb('#57452e'), rgb('#8a7658'), np.clip(.5 + .6 * n + .3 * g, 0, 1)), .004 * n
    sheets, out = [], []
    for k, p in enumerate(lay):
        x, y, w, h = p['b']; T = Disc(f'top{k}', plate(p, 0), (x + .006, y + .006, w - .012, h - .012), paint_top, out=-1); U = Disc(f'under{k}', plate(p, 1), (.66 + .006, .34 + .006, .32 - .012, .32 - .012), paint_under, out=1); sheets += [T] + ([U] if k == 0 else [])
        n = (16, 11)[k] if far else (38, 24)[k]; vs = [0, .55, 1] if far else ([0, .22, .45, .66, .84, 1] if k == 0 else [0, .4, .75, 1]); out.append(T.grid(steps(n), np.array(vs))); out.append(U.grid(steps(n), np.array([0, .5, 1]) if far else np.array([0, .3, .65, 1])))
        if far: continue
        # real twigs where the outline shows them: thick near the rim, thin in the middle
        R = rng.random((3000, 2)); R[:, 1] = (.55 + .45 * R[:, 1]) ** .5; Q = T.at(R[:, 0], R[:, 1]); keep = []
        for i in range(len(Q)):
            if R[i, 1] < .985 and all(np.linalg.norm(Q[i] - Q[j]) > .033 for j in keep): keep.append(i)
            if len(keep) == (150, 50)[k]: break
        for i in keep:
            o = unit(Q[i] - Q[i] * [0, 1, 0] - np.array([p['c'][0], 0, p['c'][1]])); lean = .55 * R[i, 1] ** 3; d = unit(np.array([0, 1, 0]) + o * lean + rng.normal(0, .10, 3)); L = .018 + .016 * rng.random(); g = tube([Q[i] - d * .006, Q[i] + d * L], [.0125, .0080], 4, (.0, .70, .30, .14), (0, 1), True, rng.random() * 6); g['tone'] = .84 + .16 * rng.random(); out.append(g)
    sheets.append(Sheet('twig', twig, (.006, .70, .29, .14), paint_twig))
    def stalk(u, v): a = u * TAU; w = np.clip(v, 0, 1); r = (.13 * (1 - w) ** 2 + .065 + .15 * step(.55, 1, w) ** 2) * (1 + .18 * np.sin(a * 3 + 1) * (1 - w)); return np.stack([.05 * (1 - w) + r * np.sin(a), SUNK + w * (.40 - SUNK - .07), -.04 * (1 - w) + r * np.cos(a)], -1)
    K = Sheet('stalk', stalk, (.34, .70, .32, .28), paint_stalk); sheets.append(K); out.append(K.grid(steps(6 if far else 14), np.array([0, .5, 1]) if far else np.array([0, .15, .35, .6, .8, 1])))
    return sheets, out, S, '#8a6a44', .9

# ---- branching coral: antlers, pale at the growing ends ----
def branch(far):
    rng = np.random.default_rng(23); S = 512; body, pale, deep = rgb('#8f8a5a'), rgb('#eef0e2'), rgb('#4b4428')
    def bark(u, v): a = u * TAU; return np.stack([.016 * np.sin(a), v * .20, .016 * np.cos(a)], -1)
    def paint(P, N, u, v):
        h, w, H = cups(P, .0055, 5, .0014); n = fbm(P, .05, 3); col = mix(body, rgb('#a59b62'), np.clip(.5 + n, 0, 1)); col = mix(col, rgb('#9fb3c0'), step(.55, .86, v) * .75); col = mix(col, pale, step(.78, .97, v)); return mix(col * (1 + .14 * w)[..., None], deep, h * .55 * (1 - step(.8, 1, v) * .6)), H
    box_ = (.01, .01, .98, .98); out = []; ends = []
    def grow(p, d, r, L, level):
        bend = unit(d + rng.normal(0, .16, 3) + np.array([0, .30, 0])); m = p + d * L * .5; q = m + bend * L * .5; last = level == 0; r1 = r * (.62 if last else .80); n = (3 if level < 2 else 4) if far else (5 if level else 5)
        path, rad = ([p, q], [r, r1]) if far else ([p - d * r * .5, m, q], [r, (r + r1) / 2, r1]) if not last else ([p - d * r * .5, q], [r, r1]); g = tube(path, rad, n, box_, (0, 1) if last else (0, .55), last or True, rng.random() * 6); g['tone'] = (.72 + .28 * rng.random()) if last else .74; out.append(g); ends.append(q)
        if last: return
        kids = 2 if far or rng.random() < .55 else 3; spin = rng.random() * TAU; side = unit(np.cross(bend, [.3, 1, .2])); up = np.cross(bend, side)
        for k in range(kids): a = spin + TAU * k / kids; open_ = .62 + .25 * rng.random(); grow(q - bend * r1 * .4, unit(bend + open_ * (np.cos(a) * side + np.sin(a) * up)), r1 * .90, L * (.74 + .2 * rng.random()), level - 1)
    stems = 9 if far else 14
    for k in range(stems):
        a = TAU * (k + .3 * rng.random()) / (8 if not far else 7) if k < (9 if not far else 7) else rng.random() * TAU; lean = (.95 if k < (9 if not far else 7) else .36) * (.85 + .3 * rng.random()); o = np.array([np.sin(a), 0, np.cos(a)])
        grow(o * .035 * lean + np.array([0, .0, 0]), unit(o * lean + np.array([0, .85, 0])), .021, .215 if far else .165, 1 if far else 2)
    def foot(u, v): a = u * TAU; q = np.clip(v, 0, 1); r = .115 * q * (1 + .2 * np.sin(a * 3) + .1 * np.sin(a * 5 + 1)); return np.stack([r * np.sin(a), SUNK + .085 * (1 - q ** 2), r * np.cos(a)], -1)
    F = Disc('foot', foot, (.01, .01, .5, .5), None, out=-1); g = F.grid(steps(7 if far else 12), np.array([0, .6, 1])); g['T'] = np.stack([.01 + .98 * g['u'], .01 + .5 * g['v']], -1); g['tone'] = .42; out.append(g)
    return [Sheet('bark', bark, box_, paint)], out, S, '#8f8a5a', .8

# ---- brain coral: a lumpy dome with winding ridges ----
def brain(far):
    rng = np.random.default_rng(9); S = 1024; M = maze(1024, 21, rng); ridge, floor_, moss = rgb('#b79a63'), rgb('#3f5a3a'), rgb('#7d8a4c')
    def at(u, v):
        a = u * TAU; q = np.clip(v, 0, 1); th = q * 2.02; d = np.stack([np.sin(th) * np.sin(a), np.cos(th), np.sin(th) * np.cos(a)], -1); k = 1 + .13 * noise(d, .75, 4) + .05 * noise(d, .34, 5) + .016 * noise(d, .16, 6); P = d * k[..., None] * np.array([.50, .46, .44]); y = P[..., 1] + .17; low = np.minimum(y - .03, 0); return np.stack([P[..., 0], np.maximum(y, SUNK - .0 * low), P[..., 2]], -1)
    def paint(P, N, u, v):
        a = u * TAU; x = np.clip(((.5 + .497 * v * np.sin(a)) * 1024).astype(int), 0, 1023); y = np.clip(((.5 + .497 * v * np.cos(a)) * 1024).astype(int), 0, 1023); m = M[y, x]; n = fbm(P, .25, 11); f = fbm(P, .01, 12, 3); col = mix(floor_, mix(ridge, moss, step(-.2, .9, n) * .7), step(.25, .72, m)); col = mix(col, rgb('#d9c48d'), step(.86, 1, m) * .45) * (1 + .10 * f)[..., None]
        low = step(.10, .0, P[..., 1]); dead = step(.55, .75, fbm(P, .16, 15) + .0); col = mix(col, rgb('#6d5f48'), np.clip(low * .8 + dead * .5, 0, 1)); return col, .0055 * m * (1 - .6 * low)
    D = Disc('dome', at, (.002, .002, .996, .996), paint, out=-1); g = D.grid(steps(16 if far else 34), np.array([0, .22, .44, .66, .85, 1]) if far else np.sort(np.r_[steps(14), .965])); return [D], [g], S, '#7a7046', 1.0

# ---- leather coral: soft, a folded hat on a smooth stalk ----
def soft(far):
    rng = np.random.default_rng(31); S = 1024; skin, pale, shade_ = rgb('#c9a878'), rgb('#f0e3bf'), rgb('#8a6a48')
    caps = [dict(c=(0, 0), h=.30, r=.34, k=6, s=1, b=(0, 0, .62, .62)), dict(c=(.33, .17), h=.19, r=.20, k=5, s=2, b=(.62, 0, .38, .38)), dict(c=(-.20, .30), h=.15, r=.155, k=4, s=3, b=(.62, .38, .38, .38))]; sheets, out = [], []
    for i, p in enumerate(caps):
        def at(u, v, p=p):
            # v from the middle of the hat over its rim (.72) and back under to the stalk
            a = u * TAU; q = np.clip(v, 0, 1); ring = np.stack([np.sin(a), np.cos(a), 0 * a + p['s'] * 3], -1); wave = np.sin(a * p['k'] + 2.2 * noise(ring, .8, p['s'])) ; fine = np.sin(a * (p['k'] * 2 + 1) + 3 * noise(ring, .6, p['s'] + 5))
            o = np.clip(q / .72, 0, 1); under = np.clip((q - .72) / .28, 0, 1); R = p['r'] * (1 + .10 * noise(ring, .9, p['s'] + 2)); r = R * (o - .66 * step(0, 1, under)) * (1 - .17 * np.abs(wave) * o ** 3 * (1 - under)); fold = o ** 2.4 * (1 - under) ** 1.5
            y = p['h'] * (1 + .0 * o) + R * (.13 * o ** 2 + (.27 * wave + .08 * fine) * fold - .42 * o ** 6 * (1 - .4 * under) * .35) - .035 * step(0, .25, under) - R * .25 * under; return np.stack([p['c'][0] + r * np.sin(a), y, p['c'][1] + r * np.cos(a)], -1)
        def paint(P, N, u, v):
            h, w, H = cups(P, .0095, 3 + i, .0016); top = step(.76, .70, v); n = fbm(P, .09, 21); f = fbm(P, .012, 22, 3); base = mix(skin, rgb('#b58f63'), np.clip(.45 + .7 * n, 0, 1)) * (1 + .06 * f)[..., None]; col = mix(base, pale, (h * .85 + .15 * w) * top); col = mix(col, shade_, (1 - top) * .35); col = mix(col, pale, np.exp(-((v - .72) / .03) ** 2) * .5); return col, H * top + .0012 * n
        x, y, w, h = p['b']; D = Disc(f'cap{i}', at, (x + .005, y + .005, w - .01, h - .01), paint, out=-1); sheets.append(D); n = ((20, 12, 9) if far else (48, 30, 22))[i]; out.append(D.grid(steps(n), np.array([0, .36, .72, 1]) if far else np.array([0, .18, .34, .48, .60, .68, .73, .82, 1])))
        def stalk(u, v, p=p): a = u * TAU; q = np.clip(v, 0, 1); r = p['r'] * (.36 + .16 * (1 - q) ** 2 + .05 * np.sin(a * 2 + p['s'])); return np.stack([p['c'][0] * (.75 + .25 * q) + r * np.sin(a), SUNK + q * (p['h'] - SUNK + .0), p['c'][1] * (.75 + .25 * q) + r * np.cos(a)], -1)
        def paint_stalk(P, N, u, v): n = fbm(P, [.02, .2, .02], 24); return mix(rgb('#b39468'), rgb('#dcc79b'), np.clip(.5 + .6 * n, 0, 1)), .003 * n
        K = Sheet(f'stalk{i}', stalk, (.01, .64, .58, .34), paint_stalk)
        if i == 0: sheets.append(K)
        out.append(K.grid(steps((7, 6, 5)[i] if far else (18, 14, 12)[i]), np.array([0, 1]) if far else np.array([0, .3, .65, 1])))
    return sheets, out, S, '#c0a070', .7

KINDS = {'coral_table': (table, 'coral_table', .75), 'coral_branch': (branch, 'coral_branch', .75), 'coral_brain': (brain, 'coral_brain', .85), 'coral_soft': (soft, 'coral_soft', .80)}
def main():
    a = sys.argv[1:]; out = a[a.index('--out') + 1] if '--out' in a else os.path.join(ROOT, 'styles/modern/realistic/nature/sea'); os.makedirs(out, exist_ok=True)
    for name in [n for n in KINDS if n in a] or KINDS:
        make, mat, rough = KINDS[name]
        for far in (False, True):
            sheets, ps, S, base, k = make(far)
            if not far:
                c, n = canvas(S, base)
                for s in sheets: s.draw(c, n)
                c = lit(c, n, k)
                if os.environ.get('SHOW'):
                    from PIL import Image
                    Image.fromarray((c * 255).astype(np.uint8)).save(f"{os.environ['SHOW']}/{name}.png")
            shade(ps, 32, .35, floor=0)
            def tone(g, ao): t = np.concatenate([np.full(len(p['P']), p.get('tone', 1.)) for p in g]); return np.repeat(((.30 + .70 * ao) * t)[:, None], 3, 1)
            write(os.path.join(out, name + ('_far' if far else '') + '.glb'), name, mat, ps, webp(small(c, 256 if far else 512), 80 if far else 84), rough=rough, tone=tone)
if __name__ == '__main__': main()
