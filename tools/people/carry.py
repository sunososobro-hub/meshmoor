"""The big things somebody carries, which show from some way off (#984 T1: the hip bag at 8 m; keys, a watch or a pen only close up, so those stay
with whoever wants them, see uncle_v2.py). `belt_and_bag` is the `gear` of a description, `PAINT` its `gear_paint`."""
import numpy as np
from scipy.ndimage import gaussian_filter as gf
import body as b, wardrobe as w, ink
from ink import sm, mix, col, fbm, noise
from paint import G, seam, stitches
def around_waist(p, y, n, band=.012):
    """a smooth ring of points on the trousers at one height"""
    V = p['V'][np.abs(p['V'][:, 1] - y) < band]; ctr = np.array([0, y, (V[:, 2].max() + V[:, 2].min()) / 2]); a = np.linspace(-np.pi, np.pi, n, endpoint=False); av = np.arctan2(V[:, 0], V[:, 2] - ctr[2]); r = np.hypot(V[:, 0], V[:, 2] - ctr[2]); R = np.array([r[np.abs((av - q + np.pi) % (2 * np.pi) - np.pi) < 2.5 * np.pi / n].max(initial=0) for q in a]); R = np.where(R > 0, R, np.interp(a, a[R > 0], R[R > 0])); R = gf(R, 1., mode='wrap'); return np.stack([np.sin(a), 0 * a, np.cos(a)], 1), ctr, R, a
def block(name, at, right, up, out, size, W, tint, chart, n=9, round_=.24, soft=5.):
    """a cushion: a sheet that swells out of the plane and has its edge all round on it"""
    wd, hi, deep = size; t = np.linspace(-1, 1, n); X, Y = np.meshgrid(np.sign(t) * np.abs(t) ** .7, np.sign(t) * np.abs(t) ** .7); corner = 1 - round_ * (X * Y) ** 2 * .5; z = (np.clip(1 - np.abs(X) ** soft, 0, 1) * np.clip(1 - np.abs(Y) ** soft, 0, 1)) ** .45
    V = at + (X * corner)[..., None] * right * wd / 2 - (Y * corner)[..., None] * up * hi / 2 + z[..., None] * out * deep; q = w.strip(name, V, np.tile(W, (n, 1)), tint, False, chart); U = np.stack([(X + 1) / 2 * (wd + deep), (Y + 1) / 2 * (hi + deep)], -1).reshape(-1, 2); q['U'] = U[q['F']]; return w.facing(q, n // 2, np.tile(out, (n, 1)))
def belt_and_bag(fit, P, level):
    """gear of person.py: a belt with its buckle and a hip bag hung on it, for anybody whose trousers are P['jeans']"""
    k_ = fit.k; B = np.eye(15); fine = level == 0; j = P['jeans']; y0 = 1.0 * k_ - .021; out = []
    # belt: it goes under the trousers where the shirt hides it, or it would come through the shirt
    d, ctr, R, a = around_waist(j, y0, 56 if fine else 24); under = .010 * sm(.34, .46, np.abs(a)); ring = lambda o, dy: ctr + d * (R + o - under)[:, None] + [0, dy, 0]; hip = np.tile(B[0], (len(d), 1)); out.append(w.facing(w.strip('belt', np.array([ring(.001, .0165), ring(.0050, .0160), ring(.0052, 0), ring(.0050, -.0160), ring(.001, -.0165)]), hip, '#3a2a20', True, 'belt'), 2, np.concatenate([d, d[:1]])))
    at = lambda ang, o: (lambda i: (np.array([np.sin(ang), 0, np.cos(ang)]), ctr + np.array([np.sin(ang), 0, np.cos(ang)]) * (np.interp(ang, a, R) + o)))(0)
    n, p = at(.0, .004); right = np.cross([0, 1., 0], n); out.append(block('buckle', p, right, np.array([0, 1., 0]), n, (.046, .038, .006), B[0], '#b9b2a0', 'buckle', 5, .1))
    # hip bag, hung on the belt in front of one hip
    n, p = at(.62, .003); n = n + [0, -.10, 0]; n /= np.linalg.norm(n); right = np.cross([0, 1., 0], n); right /= np.linalg.norm(right); up = np.cross(n, right); W = B[0] * .85 + B[b.BI['Thigh.R']] * .15
    out.append(block('bag', p + [0, -.062, 0], right, up, n, (.185, .130, .056), W, '#4a3626', 'bag', 13 if fine else 7)); out.append(block('bag', p + [0, -.078, 0] + n * .050, right, up, n, (.150, .078, .020), W, '#4a3626', 'bag', 9 if fine else 5))
    return out
def leather(seed_, zips=()):
    def f(w_, h, e, mm, o):
        ink.seed(seed_); X, Y = np.meshgrid((np.arange(w_) + .5) * mm, (np.arange(h) + .5) * mm); k = 1 / mm; g = fbm(h, w_, 2.2 * k); A = G(.80 + .05 * g + .07 * fbm(h, w_, 25 * k)); d = np.minimum(np.minimum(X, e[0] * 1000 - X), np.minimum(Y, e[1] * 1000 - Y)); worn = sm(16, 4, d) * np.clip(.5 + .5 * fbm(h, w_, 8 * k), 0, 1); A = mix(A, A * col(255, 236, 208) * 1.2, .7 * worn); st = stitches(d, X + Y, 17, mm); H = .35 * g + .5 * st - .8 * seam(d, 20, 1.5)
        for y in zips: z = Y - y * e[1] * 1000; on = sm(18, 22, d); A = mix(A, col(40, 36, 32), .85 * on * sm(6, 5, np.abs(z))); tooth = on * sm(2.6, 2, np.abs(z)) * (np.sin(2 * np.pi * X / max(2.6, 3 * mm)) > -.2); A = mix(A, col(214, 196, 150), tooth); H += -1.2 * on * sm(6, 5, np.abs(z)) + 1.8 * tooth
        return np.clip(A + .12 * G(st), 0, 1), H, np.clip(.52 + .10 * g + .2 * worn, .2, 1)
    return f
def metal(seed_, rough=.34):
    def f(w_, h, e, mm, o): ink.seed(seed_); s = noise(h, w_, (.7, 6)); return G(np.clip(.84 + .05 * s, 0, 1)), .05 * s, np.clip(rough + .06 * s, .1, 1)
    return f
PAINT = dict(belt=leather(51), bag=leather(52, (.36,)), buckle=metal(53))
