"""The new cut, as steps anybody can wear (#984 T1: it shows the most, even at 15 m): an open check shirt over a white undershirt, trousers that
break on the shoes. upgrade.py puts it on a person of people.py. `wide`, `leg`: how roomy the shirt and each trouser leg are cut."""
import numpy as np
import wardrobe as w, paint
from body import smooth as S
from ink import sm, mix, col, hexc, fbm, noise
from paint import G, seam, stitches, base, hem_of, pocket
# three stripes of the yarn: colour, width mm, repeat m, offset mm
CHECK = [('#e6e0c8', 5.5, .046, 0), ('#33504c', 11., .046, 23), ('#a8503c', 1.6, .046, 12)]
def gap(k):
    """half the opening in front: the belly pushes the two sides apart"""
    return lambda y: .034 + .062 * S(1.32 * k, 1.05 * k, y) + .010 * S(1.05 * k, .84 * k, y)
def undershirt(tint):
    def make(fit, name):
        h = .945 * fit.k; p = w.top(fit, name, tint, h, .50, wide=.007, loose=.006, neck=.030, stiff=9, bend=.2, mass=.14, grow=.02, puff=.2); p['paint'] = vest(h); p['trim'] = {'crew': dict(high=.014)}; return p
    return make
def trousers(tint, leg=.083, waist=1.0, end=.030):
    def make(fit, name):
        for k in 'LR': fit.hits += [(s['V'], s['F']) for s in w.shoe(fit, k, '#ffffff', detail=.3)[:2]]                       # the legs break on the shoes
        a, e = waist * fit.k, end * fit.k; p = w.trousers(fit, name, tint, a, e, wide=.017, leg=leg, grow=.075, bend=.6, stiff=12, mass=.28, frames=50); p['paint'] = slacks(e, a); return p
    return make
def open_shirt(tint, check=CHECK, sleeve=.97, **fit_):
    def make(fit, name):
        h, op = .775 * fit.k, gap(fit.k); p = w.top(fit, name, tint, h, sleeve, **{**dict(wide=.024, loose=.036, puff=.75, neck=.014, opening=op, stiff=9, bend=.35, mass=.2, grow=.05, frames=50), **fit_}); p['paint'] = checked(h, sleeve, op, check); p['trim'] = {'collar': dict(stand=.020, fall=.050)}; p['bare_edge'] = True; return p       # its hem is torn by holes in the picture when dead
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
def check_collar(check=CHECK):
    def f(w_, h, e, mm, o):
        A, H, r = paint.collar(w_, h, e, mm, o); A = A * 1.14; Y, X = np.mgrid[0:h, 0:w_] * mm
        for c_, wd, q, at in check:
            for z in (X, Y): s = q * 1000; A = mix(A, A * hexc(c_) / .88, .6 * sm(wd / 2 + .35, wd / 2 - .35, np.abs((z + at + s / 2) % s - s / 2)))
        return np.clip(A, 0, 1), H, r
    return f
