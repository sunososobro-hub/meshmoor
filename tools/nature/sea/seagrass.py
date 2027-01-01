#!/usr/bin/env python3
"""What the turtle eats: a patch of turtle grass (Thalassia) and a bush of sargassum, near and far (#455). Written from scratch, CC0.
  python3 tools/nature/sea/seagrass.py [name ...] [--out folder]     (needs numpy, scipy, Pillow)
Metres, +y up, the origin on the sea bed in the middle; what is rooted goes 3 cm below. Leaves are single sheets (two-sided material) of solid triangles: no cut-out picture is needed. `COLOR_0` is the shade between the leaves, darkest at the foot."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *                                        # noqa: F401,F403
TAU = 2 * np.pi; S = 512

def strip(path, wide, side, box, tone):
    """a flat leaf along the points, `wide` metres at each, lying across `side`; it wears `box` (x, y, width, height), root at the top"""
    Q, w = np.asarray(path, float), np.asarray(wide, float)[:, None]; d = unit(np.gradient(Q, axis=0)); b = unit(side - d * (d @ side)[:, None]); tip = w[-1, 0] < 1e-5; L, R = Q - b * w / 2, Q + b * w / 2; n = unit(np.cross(d, b)); n = n * (-1 if n[:, 1].sum() < 0 else 1); n = unit(n + np.array([0, .35, 0]))
    f = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; v = box[1] + box[3] * f / f[-1]; k = len(Q); P = np.concatenate([L, R]); T = np.stack([np.r_[np.full(k, box[0]), np.full(k, box[0] + box[2])], np.r_[v, v]], 1); i = np.arange(k - 1); F = np.concatenate([np.stack([i, i + k, i + k + 1], 1), np.stack([i, i + k + 1, i + 1], 1)])
    if tip: T[[k - 1, 2 * k - 1], 0] = box[0] + box[2] / 2; F = F[:-1]
    m = np.concatenate([n, n]); g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = F if (g * m[F[:, 0]]).sum() > 0 else F[:, ::-1]      # the front is the side that looks up
    return dict(P=P, N=np.concatenate([n, n]), T=T, F=F, ao=np.r_[tone, tone], sheet='leaf')

def grass(far):
    rng = np.random.default_rng(12); out = []; R = .42; shoots = []
    while len(shoots) < (30 if far else 62):
        p = rng.uniform(-R, R, 2); r = np.hypot(*p) / (R * (.82 + .18 * np.sin(3 * np.arctan2(*p) + 1)))
        if r < 1 and all(np.hypot(*(p - q)) > (.05 if far else .035) for q in shoots): shoots.append(p)
    for p in shoots:
        edge_ = np.hypot(*p) / R; face = rng.random() * TAU
        for k in range(2 if far else rng.integers(3, 6)):
            a = face + (k % 2) * np.pi + rng.normal(0, .45); out_ = np.array([np.sin(a), 0, np.cos(a)]); L = (.20 + .12 * rng.random()) * (1 - .28 * edge_ ** 2); bend = (.25 + .55 * rng.random()) * (1 + .3 * (k > 2)); drift = np.array([.10, 0, .05]) * rng.uniform(.5, 1.3); n = 2 if far else 4; t = np.linspace(0, 1, n + 1); w = (.023 if far else .0135) * rng.uniform(.85, 1.15)
            path = np.array([p[0], -.03, p[1]]) + np.outer(t, [0, L + .03, 0]) + np.outer(t ** 1.8, out_ * L * bend + drift * L * 2) - np.outer(t ** 3, [0, L * .30 * bend, 0]); wide = w * np.array([.75, 1, .55]) if far else w * np.array([.72, .95, 1, .92, .42])
            j = rng.integers(0, 6); g = strip(path, wide, np.array([np.cos(a), 0, -np.sin(a)]), (.01 + j * .0825, .01, .0655, .98), (.38 + .62 * step(-.1, .7, t)) * rng.uniform(.82, 1)); out.append(g)
    return out

def weed(far):
    rng = np.random.default_rng(40); out = []; leaf = lambda: (.51 + .12 * rng.integers(0, 3), .01, .10, .46)
    for k in range(7 if far else 10):
        a = TAU * k / (7 if far else 10) + rng.normal(0, .3); lean = .14 + .42 * rng.random(); H = (.62 - .55 * lean) * rng.uniform(.8, 1.08); d = np.array([np.sin(a), 0, np.cos(a)]); side = np.array([np.cos(a), 0, -np.sin(a)]); t = np.linspace(0, 1, 4 if far else 8); wob = .018 * np.sin(t * 7 + k); stem = np.outer(t, [0, H + .03, 0]) - [0, .03, 0] + np.outer(t ** 1.4, d * lean * H) + np.outer(wob * t, side) + d * .02; at = lambda x: np.array([np.interp(x, t, stem[:, i]) for i in range(3)])
        out.append(strip(stem, np.full(len(t), .012 if far else .008) * (1 - .6 * t), side, (.88, .01, .05, .98), .35 + .55 * t)); m = 10 if far else 34
        for i in range(m):
            h = .10 + .90 * (i + rng.random() * .6) / m; b = i * 2.4 + k; o = np.array([np.sin(b), 0, np.cos(b)]); L = (.145 if far else .085) * (1.08 - .5 * h) * rng.uniform(.8, 1.2); q = at(min(h, 1)); rise = rng.uniform(.35, .9); path = q + np.outer([0, .5, 1], o * L) + np.outer([0, .5, .85], [0, L * rise, 0]); w = L * (.34 if far else .25)
            tone = (.48 + .48 * step(0, .8, h)) * np.array([.72, .95, 1.06]) * rng.uniform(.85, 1); path = path[[0, 1, 2]]; out.append(strip(path, [w * .25, w, 0], unit(np.cross(o, [0, 1, 0])), leaf(), np.minimum(tone, 1)))
            if not far and i % 4 == 1:                    # the little floats that hold it up: a diamond is enough at 8 mm
                c = q + o * .016 + [0, .006, 0]; r = .0052; V = np.array([[r, 0, 0], [0, 0, r], [-r, 0, 0], [0, 0, -r], [0, r * 1.2, 0], [0, -r * 1.2, 0]]); F = np.array([[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0], [1, 5, 0], [2, 5, 1], [3, 5, 2], [0, 5, 3]]); F = F[:, ::-1]; out.append(dict(P=c + V, N=unit(V), T=np.tile([.96, .5], (6, 1)) + V[:, :2] * 2, F=F, ao=np.full(6, .55 + .4 * h), sheet='float'))
    return out

def picture():
    """left half: six blades of turtle grass, root at the top; right half: three leaves of sargassum over its stem and floats"""
    x, y = np.meshgrid((np.arange(S) + .5) / S, (np.arange(S) + .5) / S); Q = np.stack([x, y, 0 * x], -1); c = np.tile(rgb('#4f7a33'), (S, S, 1))
    i = np.floor((x - .00) / .0825); u = np.clip((x - .01 - i * .0825) / .0655, 0, 1); j = np.stack([i, 0 * i, 0 * i], -1); f = fbm(Q, [.004, .09, 1], 5, 3); n = fbm(Q + j * 3, [.05, .16, 1], 6); g = mix(rgb('#4f8434'), rgb('#9cbd52'), np.clip(.35 + .25 * np.sin(i * 2.1) + .5 * n, 0, 1)); g = g * (1 + .14 * np.sin(u * TAU * 5) * .6 + .12 * f)[..., None]; g = mix(g, rgb('#2f5522'), np.exp(-((u - .5) / .06) ** 2) * .35); g = mix(g, rgb('#c9c58e'), step(.10, .0, y) * .8)
    old = step(.74 + .05 * i % .2, .98, y + .10 * n); g = mix(g, rgb('#9a7a3c'), old * .75); _, d, _ = cells(Q, np.concatenate([np.random.default_rng(2).random((520, 2)) * [.5, 1], np.zeros((520, 1))], 1)); g = mix(g, rgb('#d9d8bd'), step(.0042, .0022, d) * step(.35, .8, y) * .7)
    s = np.floor((x - .50) / .12); u2 = np.clip((x - .51 - s * .12) / .10, 0, 1); v = np.clip((y - .01) / .46, 0, 1); m = fbm(Q, .05, 8); b = mix(rgb('#85712a'), rgb('#b9a047'), np.clip(.45 + .3 * np.sin(s * 2) + .5 * m, 0, 1)); vein = np.exp(-((u2 - .5) / .05) ** 2) + .5 * step(.35, .1, np.abs(np.mod((v + np.abs(u2 - .5) * .7) * 9, 1) - .5)); b = mix(b, rgb('#5b4216'), np.clip(vein, 0, 1) * .5); b = mix(b, rgb('#d9bb5e'), step(.40, .5, np.abs(u2 - .5)) * .5)
    c = np.where((x < .5)[..., None], g, b); c = np.where((x > .87)[..., None], rgb('#7a5a20') * (1 + .18 * fbm(Q, [.006, .08, 1], 9))[..., None], c); return np.clip(np.where((x > .945)[..., None], rgb('#c7a84a') * (1 + .1 * m)[..., None], c), 0, 1)

KINDS = {'seagrass': grass, 'sargassum': weed}
def main():
    from PIL import Image
    a = sys.argv[1:]; out = a[a.index('--out') + 1] if '--out' in a else os.path.join(ROOT, 'styles/modern/realistic/nature/sea'); os.makedirs(out, exist_ok=True); c = picture()
    if os.environ.get('SHOW'): Image.fromarray((c * 255).astype(np.uint8)).save(f"{os.environ['SHOW']}/seagrass.png")
    for name in [n for n in KINDS if n in a] or KINDS:
        for far in (False, True):
            n = 128 if far else 512; im = np.stack([np.asarray(Image.fromarray(c[..., k].astype(np.float32)).resize((n, n), Image.BOX)) for k in range(3)], -1)
            # each file carries only its own half of the picture
            half = im[:, : n // 2] if name == 'seagrass' else im[:, n // 2:]; ps = KINDS[name](far)
            for g in ps: g['T'] = np.stack([g['T'][:, 0] * 2 - (0 if name == 'seagrass' else 1), g['T'][:, 1]], 1)
            write(os.path.join(out, name + ('_far' if far else '') + '.glb'), name, name, ps, webp(half, 80 if far else 84), rough=.6, two_sided=True)
if __name__ == '__main__': main()
