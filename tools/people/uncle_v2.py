"""The uncle with better clothes: a new file, uncle.glb stays as it is.

    MH_DATA=<makehuman/data> PEOPLE_CACHE=/tmp/cloth python3 tools/people/uncle_v2.py <out folder> [dense | cut | uncle_v2 ...]

dense: the old cut, twice the picture. cut: also the new cut (cuts.py). uncle_v2: also a belt and a hip bag (carry.py), and keys, a watch, a pen
of his own. The steps themselves are in upgrade.py, for the others too."""
import sys, numpy as np
import body as b, cloth as c, wardrobe as w, upgrade
from ink import sm, mix, col
from paint import G, seam
from carry import belt_and_bag, around_waist, block, leather, metal

# ---- his own small things
def gear(fit, P, level):
    k_, J = fit.k, fit.J; B = np.eye(15); fine = level == 0; j = P['jeans']; y0 = 1.0 * k_ - .021; out = belt_and_bag(fit, P, level)
    d, ctr, R, a = around_waist(j, y0, 56 if fine else 24); at = lambda ang, o: (np.array([np.sin(ang), 0, np.cos(ang)]), ctr + np.array([np.sin(ang), 0, np.cos(ang)]) * (np.interp(ang, a, R) + o))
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
def dial(w_, h, e, mm, o):
    yy, xx = (np.mgrid[0:h, 0:w_] + .5) / [[[h]], [[w_]]] * 2 - 1; r = np.hypot(xx, yy); a = np.arctan2(yy, xx); A = G(.80 + 0 * r); A = mix(A, col(236, 232, 218), sm(.66, .62, r)); A = mix(A, col(30, 28, 26), sm(.66, .62, r) * sm(.46, .50, r) * (np.cos(a * 12) > .90)); hand = lambda t, ln, wd: sm(wd, wd * .5, np.abs(xx * np.sin(t) - yy * np.cos(t))) * ((xx * np.cos(t) + yy * np.sin(t)) > -.05) * (r < ln); A = mix(A, col(24, 22, 20), np.clip(hand(-2.2, .34, .07) + hand(.5, .5, .05), 0, 1)); return A, 1.2 * seam(r, .72, .05), np.where(r < .64, .12, .3)
PAINT = dict(keys=metal(54), strap=leather(55), dial=dial, pen=metal(56, .25))

def describe(step):
    o = upgrade.fine('uncle'); o['name'] = step
    if step == 'dense': return o
    upgrade.new_cut(o)
    if step == 'uncle_v2': upgrade.hip_bag(o, gear, PAINT)
    return o

if __name__ == '__main__':
    for step in sys.argv[2:] or ['uncle_v2']: upgrade.build(describe(step), sys.argv[1], wet=step == 'uncle_v2')
