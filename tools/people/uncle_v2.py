"""The uncle with better clothes: a new file, uncle.glb stays as it is.

    MH_DATA=<makehuman/data> PEOPLE_CACHE=/tmp/cloth python3 tools/people/uncle_v2.py <out folder> [dense | cut | uncle_v2 ...]

dense: the old cut, twice the picture. cut: also the new cut, an open check shirt over a white undershirt, trousers that break on the shoes.
uncle_v2: also a belt, a hip bag, keys, a watch, a pen. Beside each lies what it wears when dead (`_dead.webp`); uncle_v2 also brings
`_dead_normal.webp` and `_dead_orm.webp`, on which the blood is thick, smooth and wet."""
import os, sys, numpy as np
from pathlib import Path
from scipy.ndimage import gaussian_filter as gf
import body as b, cloth as c, wardrobe as w, paint, people, person, ink, zombie
from ink import sm, mix, col, hexc, fbm, noise
from paint import G, seam, stitches, base, hem_of, pocket
S = b.smooth

# ---- the cut
def gap(k):
    """half the opening in front: the belly pushes the two sides apart"""
    return lambda y: .034 + .062 * S(1.32 * k, 1.05 * k, y) + .010 * S(1.05 * k, .84 * k, y)
def undershirt(tint):
    def make(fit, name):
        h = .945 * fit.k; p = w.top(fit, name, tint, h, .50, wide=.007, loose=.006, neck=.030, stiff=9, bend=.2, mass=.14, grow=.02, puff=.2); p['paint'] = vest(h); p['trim'] = {'crew': dict(high=.014)}; return p
    return make
def trousers(tint):
    def make(fit, name):
        for k in 'LR': fit.hits += [(s['V'], s['F']) for s in w.shoe(fit, k, '#ffffff', detail=.3)[:2]]                       # the legs break on the shoes
        a, e = 1.0 * fit.k, .030 * fit.k; p = w.trousers(fit, name, tint, a, e, wide=.017, leg=.083, grow=.075, bend=.6, stiff=12, mass=.28, frames=50); p['paint'] = slacks(e, a); return p
    return make
def open_shirt(tint, check):
    def make(fit, name):
        h, op = .775 * fit.k, gap(fit.k); p = w.top(fit, name, tint, h, .97, wide=.024, loose=.036, puff=.75, neck=.014, opening=op, stiff=9, bend=.35, mass=.2, grow=.05, frames=50); p['paint'] = checked(h, .97, op, check); p['trim'] = {'collar': dict(stand=.020, fall=.050)}; p['bare_edge'] = True; return p       # its hem is torn by holes in the picture when dead
    return make

# ---- the cloth
def vest(hem):
    """fine rib, old and yellow where one sweats"""
    def f(L):
        h, w_, k, v, H = base(L, .90, .8, 0, .2, 41); P = L['P']; X = np.mgrid[0:h, 0:w_][1] * L['mm']; r = np.sin(2 * np.pi * X / max(2.6, 2.6 * L['mm'])); k_ = L['k']
        A = G(v * (1 + .035 * r + .10 * L['cav'])); old = np.clip(sm(.10, .0, np.abs(P[..., 0])) * sm(1.12, 1.30, P[..., 1] / k_) + .5 * sm(.3, 1.5, fbm(h, w_, 45 * k)), 0, 1)
        A = mix(A, A * col(236, 222, 184), .55 * old); H = .28 * r - .5 * seam(L['edge'], 0, 2.); return np.clip(A, 0, 1), H, .90 + .03 * noise(h, w_, 3 * k)
    return f
def slacks(end, waist):
    def f(L):
        h, w_, k, v, H = base(L, .80, .9, .8, .9, 37); P = L['P']; y, x = P[..., 1], np.abs(P[..., 0]); J = L['fit'].J; k_ = L['k']; cx = np.interp(y, [J[5][1], J[4][1], J[3][1]], [-J[5][0], -J[4][0], -J[3][0]]); e = L['edge']; al = y * 1000
        st = stitches(e, al, 6, L['mm']); H += -1. * seam(e, 0, 1.8) + .5 * sm(9, 7, e); d = (y - end) * 1000; H += .5 * sm(26, 24, d); st = st + stitches(d, P[..., 0] * 1000 + P[..., 2] * 700, 24, L['mm'])
        r = seam((x - cx) * 1000, 0, 3.) * sm(.9 * k_, .75 * k_, y); H += .7 * r; v = v * (1 + .05 * r) * (1 + .13 * L['cav']); knee = sm(.10, .03, np.abs(y - J[4][1])) * sm(.07, .02, np.abs(x - cx)); A = G(v * (1 + .10 * knee))
        if L['chart'] in (0, 2):                                                       # slanted pockets
            t = ((waist - .05 - y) * .32 + .125 * k_ - x) * 1000; on = sm(waist - .055, waist - .058, y) * sm(waist - .20, waist - .197, y); A = A * (1 - .4 * on * seam(t, 0, 2.2))[..., None]; H += .9 * on * sm(1, -1, t) - .5 * on * seam(t, 1.5, 1.5); st = st + on * stitches(t, al, -5, L['mm'])
        elif L['chart'] in (1, 3):                                                     # welts behind
            q = pocket(np.stack([x, y], -1), .085 * k_, .875 * k_, .12, .012); A = A * (1 - .4 * np.exp(-np.maximum(-q, 0) / 2.2) * (q < 0))[..., None]; H += .8 * sm(0, 1.5, q); st = st + stitches(q, x * 1000, -4, L['mm'])
        A = mix(A, A * col(176, 158, 132), .55 * sm(.22, .04, y / k_) * np.clip(.6 + .4 * fbm(h, w_, 30 * k), 0, 1)); wb = (waist - .040 - y) * 1000; H += .8 * sm(0, -1.5, wb); return np.clip(A + (.07 * st)[..., None], 0, 1), H + .28 * st, np.clip(.80 + .05 * noise(h, w_, 3 * k), 0, 1)
    return f
def checked(hem, sleeve, op, check):
    """a check woven of coloured yarn: where two stripes cross it is darker, and every thread shows close up"""
    def f(L):
        h, w_, k, v, H = base(L, .88, .9, .8, .7, 17); P = L['P']; k_ = L['k']; d, al = hem_of(L, hem, sleeve); X = np.mgrid[0:h, 0:w_][1] * L['mm']; Y = np.mgrid[0:h, 0:w_][0] * L['mm']; front = L['chart'] in (0, 4)
        u = P[..., 0] + P[..., 2] * .6 if L['chart'] > 1 and not front else P[..., 0]; tw = np.sin(2 * np.pi * (X + Y) / max(1.8, 3 * L['mm'])) * .5 + .5; A = G(v)
        for c_, wd, q, at in check:
            for z, thread in ((u, tw), (P[..., 1], 1 - tw)): s = q * 1000; on = sm(wd / 2 + .35, wd / 2 - .35, np.abs((z * 1000 + at + s / 2) % s - s / 2)); A = mix(A, A * hexc(c_) / .88, on * (.42 + .38 * thread))
        st = stitches(d, al, 14, L['mm']) + stitches(d, al, 2.5, L['mm']); H += .6 * sm(17, 15, d) - .5 * seam(d, 17, 1.4); e = L['edge']; H -= .7 * seam(e, 0, 1.8); st = st + stitches(e, al, 5, L['mm']) * (d > 17); A = A * (1 - .14 * seam(d, 17, 1.4))[..., None]
        if front:
            x = np.abs(P[..., 0]); z = (x - op(P[..., 1])) * 1000; H += .9 * sm(31, 29, z); A = A * (1 - .22 * seam(z, 31, 1.3))[..., None]; st = st + stitches(z, P[..., 1] * 1000, 27, L['mm']) + stitches(z, P[..., 1] * 1000, 4, L['mm'])
            for i in range(7):                                                         # buttons on one side, holes on the other
                yy = (P[..., 1] - L['fit'].neck + .085 + i * .085) * 1000
                if L['chart'] == 4: r = np.hypot(z - 15, yy); A = mix(A, col(222, 214, 196), sm(5.6, 5, r)); H += 1.6 * sm(5.6, 4.6, r) - .6 * sm(1.7, 1, np.hypot(np.abs(z - 15) - 1.6, yy)); A = A * (1 - .45 * seam(r, 6.3, .9))[..., None]
                else: r = np.maximum(np.abs(z - 15), np.abs(yy) / 6); A = A * (1 - .55 * sm(1.4, .6, r))[..., None]; H -= .7 * sm(1.4, .6, r); st = st + .7 * seam(r, 1.9, .5)
            if L['chart'] == 4:
                q = pocket(np.stack([x, P[..., 1]], -1), .112 * k_, 1.225 * k_, .100, .112, .010); H += 1. * sm(0, 1.4, q); A = A * (1 - .55 * np.exp(-np.maximum(-q, 0) / 3.) * (q < 0))[..., None]; st = st + stitches(q, (x + P[..., 1]) * 1000, 3.5, L['mm']); top_ = (P[..., 1] - 1.255 * k_) * 1000; H += .5 * sm(0, 1, q) * sm(0, 2, top_)
        if L['chart'] == 1: y = (P[..., 1] - 1.31 * k_) * 1000 + 300 * P[..., 0] ** 2; H += .8 * sm(0, 2, y); st = st + stitches(y, P[..., 0] * 1000, 4, L['mm']); A = A * (1 - .25 * seam(y, -1, 1.6))[..., None]; y2 = seam(P[..., 0] * 1000, 14, 1.5) + seam(P[..., 0] * 1000, -14, 1.5); H -= .5 * y2 * (y < 0)
        A = A * (1 + .13 * L['cav'] - .05 * sm(.2, 1.6, fbm(h, w_, 60 * k)))[..., None]; return np.clip(A + (.08 * st)[..., None], 0, 1), H + .3 * st, np.clip(.82 + .05 * noise(h, w_, 3 * k), 0, 1)
    return f
def check_collar(check):
    def f(w_, h, e, mm, o):
        A, H, r = paint.collar(w_, h, e, mm, o); A = A * 1.14; Y, X = np.mgrid[0:h, 0:w_] * mm
        for c_, wd, q, at in check:
            for z in (X, Y): s = q * 1000; A = mix(A, A * hexc(c_) / .88, .6 * sm(wd / 2 + .35, wd / 2 - .35, np.abs((z + at + s / 2) % s - s / 2)))
        return np.clip(A, 0, 1), H, r
    return f

# ---- what one carries
def around_waist(p, y, n, band=.012):
    """a smooth ring of points on the trousers at one height"""
    V = p['V'][np.abs(p['V'][:, 1] - y) < band]; ctr = np.array([0, y, (V[:, 2].max() + V[:, 2].min()) / 2]); a = np.linspace(-np.pi, np.pi, n, endpoint=False); av = np.arctan2(V[:, 0], V[:, 2] - ctr[2]); r = np.hypot(V[:, 0], V[:, 2] - ctr[2]); R = np.array([r[np.abs((av - q + np.pi) % (2 * np.pi) - np.pi) < 2.5 * np.pi / n].max(initial=0) for q in a]); R = np.where(R > 0, R, np.interp(a, a[R > 0], R[R > 0])); R = gf(R, 1., mode='wrap'); return np.stack([np.sin(a), 0 * a, np.cos(a)], 1), ctr, R, a
def block(name, at, right, up, out, size, W, tint, chart, n=9, round_=.24, soft=5.):
    """a cushion: a sheet that swells out of the plane and has its edge all round on it"""
    wd, hi, deep = size; t = np.linspace(-1, 1, n); X, Y = np.meshgrid(np.sign(t) * np.abs(t) ** .7, np.sign(t) * np.abs(t) ** .7); corner = 1 - round_ * (X * Y) ** 2 * .5; z = (np.clip(1 - np.abs(X) ** soft, 0, 1) * np.clip(1 - np.abs(Y) ** soft, 0, 1)) ** .45
    V = at + (X * corner)[..., None] * right * wd / 2 - (Y * corner)[..., None] * up * hi / 2 + z[..., None] * out * deep; q = w.strip(name, V, np.tile(W, (n, 1)), tint, False, chart); U = np.stack([(X + 1) / 2 * (wd + deep), (Y + 1) / 2 * (hi + deep)], -1).reshape(-1, 2); q['U'] = U[q['F']]; return w.facing(q, n // 2, np.tile(out, (n, 1)))
def gear(fit, P, level):
    k_, J = fit.k, fit.J; B = np.eye(15); fine = level == 0; j = P['jeans']; y0 = 1.0 * k_ - .021; out = []
    # belt: it goes under the trousers where the shirt hides it, or it would come through the shirt
    d, ctr, R, a = around_waist(j, y0, 56 if fine else 24); under = .010 * sm(.34, .46, np.abs(a)); ring = lambda o, dy: ctr + d * (R + o - under)[:, None] + [0, dy, 0]; hip = np.tile(B[0], (len(d), 1)); out.append(w.facing(w.strip('belt', np.array([ring(.001, .0165), ring(.0050, .0160), ring(.0052, 0), ring(.0050, -.0160), ring(.001, -.0165)]), hip, '#3a2a20', True, 'belt'), 2, np.concatenate([d, d[:1]])))
    at = lambda ang, o: (lambda i: (np.array([np.sin(ang), 0, np.cos(ang)]), ctr + np.array([np.sin(ang), 0, np.cos(ang)]) * (np.interp(ang, a, R) + o)))(0)
    n, p = at(.0, .004); right = np.cross([0, 1., 0], n); out.append(block('buckle', p, right, np.array([0, 1., 0]), n, (.046, .038, .006), B[0], '#b9b2a0', 'buckle', 5, .1))
    # hip bag, hung on the belt in front of one hip
    n, p = at(.62, .003); n = n + [0, -.10, 0]; n /= np.linalg.norm(n); right = np.cross([0, 1., 0], n); right /= np.linalg.norm(right); up = np.cross(n, right); W = B[0] * .85 + B[b.BI['Thigh.R']] * .15
    out.append(block('bag', p + [0, -.062, 0], right, up, n, (.185, .130, .056), W, '#4a3626', 'bag', 13 if fine else 7)); out.append(block('bag', p + [0, -.078, 0] + n * .050, right, up, n, (.150, .078, .020), W, '#4a3626', 'bag', 9 if fine else 5))
    # keys on the other side of the buckle
    n, p = at(-.29, .008); right = np.cross([0, 1., 0], n); up = np.array([0, 1., 0]); W = B[0] * .7 + B[b.BI['Thigh.L']] * .3
    if fine:
        t = np.linspace(0, 2 * np.pi, 12, endpoint=False); rg = lambda r, o: p + [0, -.038, 0] + right * (np.cos(t) * r)[:, None] + up * (np.sin(t) * r)[:, None] + n * o; out.append(w.facing(w.strip('keys', np.array([rg(.0165, .006), rg(.0150, .008), rg(.0135, .006)]), np.tile(W, (12, 1)), '#c9c4b4', True, 'keys'), 1, np.tile(n, (13, 1))))
    for i, (tilt, tint) in enumerate(((-.28, '#c9a85a'), (.02, '#c2beb2'), (.30, '#b8b4aa'))): r_ = right * np.cos(tilt) + up * np.sin(tilt); u_ = np.cross(n, r_); out.append(block('keys', p + [0, -.050, 0] - u_ * .028 + n * (.004 + .003 * i), r_, u_, n, (.017, .054, .003), W, tint, 'keys', 5 if fine else 3, .3))
    # watch on the wrist on +X, outside
    e, h_ = J[b.BI['Forearm.R']], J[b.BI['Grip.R']]; ax = (h_ - e) / np.linalg.norm(h_ - e); c0 = e + (h_ - e) * .90; X = fit.X[np.unique(b.quads('body')[0])]; q = X[(np.abs((X - c0) @ ax) < .012) & (np.linalg.norm(X - c0, axis=1) < .07)]; mid = q.mean(0); o1 = np.array([1., 0, 0]) - ax * ax[0]; o1 /= np.linalg.norm(o1); o2 = np.cross(ax, o1); av = np.arctan2((q - mid) @ o2, (q - mid) @ o1); rv = np.linalg.norm((q - mid) - ((q - mid) @ ax)[:, None] * ax, axis=1); m_ = 20 if fine else 10; t = np.linspace(-np.pi, np.pi, m_, endpoint=False); M = np.stack([np.cos(i * t) for i in range(3)] + [np.sin(i * t) for i in (1, 2)], 1); Q = np.stack([np.cos(i * av) for i in range(3)] + [np.sin(i * av) for i in (1, 2)], 1); rr = M @ np.linalg.lstsq(Q, rv, rcond=None)[0]; dd = np.cos(t)[:, None] * o1 + np.sin(t)[:, None] * o2; rg = lambda o, s: mid + dd * (rr + o)[:, None] + ax * s; Wg = np.tile(B[b.BI['Forearm.R']], (m_, 1)); out.append(w.facing(w.strip('watch', np.array([rg(.0005, -.0095), rg(.0032, -.0090), rg(.0032, .0090), rg(.0005, .0095)]), Wg, '#2a2724', True, 'strap'), 1, np.concatenate([dd, dd[:1]])))
    r0 = rr[np.argmin(np.abs(t))]; out.append(block('watch', mid + o1 * (r0 + .001), o2, ax, o1, (.037, .037, .0095), Wg[0], '#cfcac0', 'dial', 7 if fine else 5, .9, 8.))
    # a pen in the chest pocket: rides on the shirt
    if fine:
        s = P['jacket']; V, F = s['V'][:s['n'][1]], s['F'][1]; N = c.normals(V, F); V0 = s['V0s'][:s['n'][1]]; i = np.argmin(np.linalg.norm(V0 - [.130 * k_, 1.250 * k_, V0[:, 2].max() - .03], axis=1) + (N[:, 2] < .2)); nn = N[i]; up = np.array([-.06, 1., 0]) - nn * (nn @ [-.06, 1., 0]); up /= np.linalg.norm(up); out.append(block('pen', V[i] + nn * .001, np.cross(up, nn), up, nn, (.0075, .044, .007), s['W'][i], '#27406e', 'pen', 5, .2, 3.))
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
def dial(w_, h, e, mm, o):
    yy, xx = (np.mgrid[0:h, 0:w_] + .5) / [[[h]], [[w_]]] * 2 - 1; r = np.hypot(xx, yy); a = np.arctan2(yy, xx); A = G(.80 + 0 * r); A = mix(A, col(236, 232, 218), sm(.66, .62, r)); A = mix(A, col(30, 28, 26), sm(.66, .62, r) * sm(.46, .50, r) * (np.cos(a * 12) > .90)); hand = lambda t, ln, wd: sm(wd, wd * .5, np.abs(xx * np.sin(t) - yy * np.cos(t))) * ((xx * np.cos(t) + yy * np.sin(t)) > -.05) * (r < ln); A = mix(A, col(24, 22, 20), np.clip(hand(-2.2, .34, .07) + hand(.5, .5, .05), 0, 1)); return A, 1.2 * seam(r, .72, .05), np.where(r < .64, .12, .3)
GEAR = dict(belt=leather(51), bag=leather(52, (.36,)), buckle=metal(53), keys=metal(54), strap=leather(55), dial=dial, pen=metal(56, .25))

# ---- the three steps
CHECK = [('#e6e0c8', 5.5, .046, 0), ('#33504c', 11., .046, 23), ('#a8503c', 1.6, .046, 12)]
def describe(step):
    o = people.describe('uncle'); o.update(name=step, size=2048, dead=False, dens_={'hand': 1.05, 'arm': .8, 'sleeves': .30, 'mask': .6, 'sole': .5, 'shoe': 1.0, 'lip': .2})
    if step == 'dense': return o
    tint = '#6f8a7a'; o.update(split=int(os.environ.get('SPLIT', 3)), mesh_levels=[1, 0], sleeve=.97, tee_margin=.05, tee_within=.115, wear=dict(tee=undershirt('#e6e3d8'), jeans=trousers('#6b6455'), jacket=open_shirt(tint, CHECK)), gear_paint=dict(collar=check_collar(CHECK)),
        dyes=dict(jacket=o['dyes']['tee'], jeans=o['dyes']['jeans'], tee=['#e6e3d8', '#d6d2c4', '#c8ccca']))
    if step == 'cut': return o
    o.update(gear=gear, gear_paint={**o['gear_paint'], **GEAR}); return o

if __name__ == '__main__':
    import dead_wet; out = sys.argv[1]
    for step in sys.argv[2:] or ['uncle_v2']: o = describe(step); D = int(os.environ.get('DRAW', 4096)); person.build(o, out, D); dead_wet.dress(Path(out) / f'{step}.glb', step == 'uncle_v2', {k: [x / D for x in v] for k, v in o['places'].items()})
