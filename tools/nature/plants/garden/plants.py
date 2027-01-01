"""Plants of gardens, temple yards and streets as they look, made to be drawn by the thousand.
  python3 tools/nature/plants/garden/atlas.py && python3 tools/nature/plants/garden/plants.py [names] && THREE_DIR=<three package> node tools/nature/plants/forest/bake.mjs garden && python3 tools/nature/plants/garden/plants.py far [names]      then tools/bake.py on the files and tools/catalog.py --update
Same rules as ../forest/trees.py and ../farm/plants.py (vertex fields, _mid, _far, which side is the front), so a game draws them with the same code; the picture is another one: materials `Garden` and `GardenFar`.
The first five fill the outer box of the low-poly plant they replace (BOX), so they can take its place."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import importlib.util as _u
def _load(name, *p): s = _u.spec_from_file_location(name, os.path.join(HERE, *p)); m = _u.module_from_spec(s); s.loader.exec_module(m); return m
A = _load('garden_atlas', 'atlas.py'); T = _load('garden_parts', '..', 'farm', 'plants.py')        # the farm's tube, sheet, card and bow, a copy of our own that looks things up in our picture
T.A.STRIP.clear(); T.A.STRIP.update(A.STRIP); T.A.CELL.clear(); T.A.CELL.update(A.CELL)
F, Mesh, V, UP, nz, uv, tube, sheet, card, bow, OUT = T.F, T.Mesh, T.V, T.UP, T.nz, T.uv, T.tube, T.sheet, T.card, T.bow, A.OUT
FAR, FAR_S = 256, 2048                                 # the far picture is 2048 wide and 1024 high
BOX = {'shrub_round': ((-3.89, -.56, -3.05), (3.744, 1.526, 2.943)), 'cherry_tree': ((-2.75, 0, -2.53), (2.75, 5.76, 2.53)), 'pine': ((-1.34, 0, -1.546), (1.34, 3.9, 1.546)), 'court_tree': ((-1.962, 0, -1.962), (2.116, 10.5, 1.962)), 'tree_round': ((-1.62, 0, -1.9), (1.62, 4.22, 1.9))}

def save(m, name, far=False):
    """written by the wood's own writer, then pointed at the garden's pictures"""
    f = f'{OUT}/{name}.glb'; F.save(m, name, f, far); d = open(f, 'rb').read(); n = int.from_bytes(d[12:16], 'little'); j = json.loads(d[20:20 + n]); b = d[28 + n:]
    for i in j['images']: i['uri'] = i['uri'].replace('forest_', 'garden_')
    for q in j['materials']: q['name'] = q['name'].replace('Forest', 'Garden')
    j['asset']['generator'] = 'meshmoor garden'; F.save_glb(f, j, b[:j['buffers'][0]['byteLength']])
def fit(m, name, same=None):
    """stretched to the box of the low-poly one; what is under the ground stays there. same = the near one: then the very same stretch, so that stems and clumps stay where they were"""
    lo, hi = (np.array(q, float) for q in BOX[name]); P = np.concatenate(m.P); a, b = P.min(0), P.max(0); k = (hi - lo) / (b - a); k[1] = hi[1] / b[1]
    if same: k, a = same.k, same.raw
    for p in m.P: p[:, 0] = lo[0] + (p[:, 0] - a[0]) * k[0]; p[:, 2] = lo[2] + (p[:, 2] - a[2]) * k[2]; p[:, 1] *= k[1]
    m.k, m.raw = k, a; return m
def inside(m, lo, hi):
    """what still sticks out is drawn in"""
    for p in m.P: np.clip(p, V(lo[0], -9, lo[2]), hi, out=p)

# ---------- clipped shrub ----------
MOUNDS = [(-1.95, -2.02, .98, 1.40), (-2.86, -.98, 1.02, 1.36), (-1.50, .12, .78, 1.12), (.12, 1.52, 1.16, 1.50), (2.26, .02, 1.26, 1.46), (1.86, -1.28, 1.02, 1.34), (1.34, 1.90, .62, .92), (-.66, 2.44, .46, .70)]      # x, z, radius, height: the low-poly one's own
def shrub(kind):
    """eight round bushes, clipped, grown together in two groups. Each is covered with pieces of a clipped face, every leaf in them to be seen, laid over one another like scales round a dark heart; some shoots stand out of it, and under its skirt are the stems it grows from"""
    m, near = Mesh(), kind == ''
    def deep(p, i): return min((np.linalg.norm((p - V(x, h * .46, z)) / V(r, h * .54, r)) for j, (x, z, r, h) in enumerate(MOUNDS) if j != i), default=9)     # < 1: inside a neighbour
    for i, (x, z, r, h) in enumerate(MOUNDS):
        g = np.random.default_rng((5, i)); big = r > .7; n = 6 if near and big else 5 if big else 4; c = V(x, h * .46, z); ext = V(r, h * .54, r); a0 = g.uniform(0, 6.28); X, N, U, I = [], [], [], []
        for j, (y, q) in enumerate(((-.42, .80), (.46, .86))):                          # the heart
            for s in range(n): a = a0 + 2 * math.pi * (s + .5 * j) / n; o = V(math.cos(a) * q, y, math.sin(a) * q); X.append(c + o * ext * (.92 if near else 1.)); N.append(nz(o + UP * .3)); U.append(uv('shrub_mat', .5 + (.10, .37)[j] * math.cos(a), .5 + (.10, .37)[j] * math.sin(a)))
        X.append(c + UP * ext[1] * 1.0); N.append(UP); U.append(uv('shrub_mat', .5, .5)); I = [t for s in range(n) for t in ((s, (s + 1) % n, n + s), ((s + 1) % n, n + (s + 1) % n, n + s), (2 * n, n + s, n + (s + 1) % n))]; m.add(X, N, U, [(.08, .5)] * len(X), np.array([.24] * n + [.74] * n + [.96]), I)
        for s in range((5 if big else 2) if near else 0):               # stems under the skirt
            a = a0 + s * (1.257 if big else 2.5) + g.uniform(-.3, .3); o = V(math.cos(a), 0, math.sin(a)); w = .026 if near else .045; tube(m, [V(x, -.56, z) + o * r * (.22 + .3 * (s % 2)), c + o * r * .78 - UP * ext[1] * .40], [w * 1.3, w * .7], 3, 'smooth', [.92, .62], s * .3)
        def lay(p, out, turn, lift, H, cell, lit, flip, ph, stiff):
            tang = nz(UP - out * out[1] + np.cross(out, UP) * turn + V(.01, 0, .02)); d = nz(tang + out * lift); card(m, p - d * H * .5, d, np.cross(d, out), H, H, cell, lambda p, up, s, f: nz(nz((p - c) / ext) + UP * .22), lit, ph, stiff=stiff, flip=flip)
        k = (18 if r > 1.1 else 16 if big else 9) if near else (6 if big else 3); H0 = (.98 if big else .70) * (1 if near else 1.32)
        for s in range(k):
            y = 1.0 - 1.22 * (s / (k - 1)) ** .95; a = a0 + s * 2.39996 + g.uniform(-.15, .15); w = math.sqrt(max(0, 1 - y * y)); o = V(math.cos(a) * w, y, math.sin(a) * w); p = c + o * ext * (g.uniform(.90, .97) if near else .90); dd = deep(p, i); flip, ph, tint, turn, lift, sz = g.random() < .5, g.random(), g.uniform(.90, 1.08), g.uniform(-.7, .7), g.uniform(-.05, .12), g.uniform(.92, 1.1)
            if dd < .86: continue
            lay(p, nz(o / ext), turn, lift, H0 * sz, 'shrub_mat', lambda p, v, u: np.clip(1.14 * (.46 + .56 * np.clip(p[1] / h * 1.15, 0, 1) ** .9) * min(1, .5 + .5 * (dd - .86) / .3) * tint, .15, 1), flip, ph, (.10, .22))
        for s in range((7 if big else 3) if near else (1 if big else 0)):                # shoots the shears have missed
            a = a0 + s * 2.39996 + 1.; y = g.uniform(.05, .97); w = math.sqrt(1 - y * y); o = V(math.cos(a) * w, y, math.sin(a) * w); H = g.uniform(.46, .60) * (1 if big else .8) * (1 if near else 1.5); p = c + o * ext * 1.0; turn, lift, ph, flip = g.uniform(-.6, .6), g.uniform(.5, 1.1), g.random(), g.random() < .5
            if deep(p, i) < 1: continue
            lay(p + nz(o / ext) * H * .10, nz(o / ext), turn, lift, H, 'shrub_tip', lambda p, v, u: .62 + .38 * v, flip, ph, (.10, .55))
    return m
def shrub_round(kind):
    m = fit(shrub(kind), 'shrub_round', fit(shrub(''), 'shrub_round') if kind else None); inside(m, *BOX['shrub_round']); return m

# name: Chinese name, how to make it, is it a tree, does it stand in for a low-poly one (and where that is)
KINDS = {'shrub_round': ('矮樹叢（寫實）', shrub_round, False)}
ORDER = ['shrub_round', 'cherry_tree', 'pine', 'court_tree', 'tree_round', 'shell_ginger', 'hibiscus']

# ---------- far ----------
def far_cell(i, j): return (i * 4 + j) % (FAR_S // FAR), (i * 4 + j) // (FAR_S // FAR)
def far(name):
    """the wood's own far plant, with the garden's places in the picture"""
    F.KINDS[name] = KINDS[name][:3]; old = F.far_cell, F.FAR_S; F.far_cell, F.FAR_S = far_cell, FAR_S
    try:
        m = F.far(ORDER.index(name), name, KINDS[name][2])
        for u in m.U: u[:, 1] *= 2                     # the lower half of the square is not kept
        return m
    finally: F.far_cell, F.FAR_S = old; del F.KINDS[name]
def index():
    f = os.path.join(OUT, '../../index.json'); J = json.load(open(f, encoding='utf8')); it = J['categories']['nature']['items']
    for name, (zh, make, tree) in KINDS.items():
        a, b, c = make(''), make('_mid'), far(name); P = np.concatenate(a.P); it[name] = dict(zh=zh, file=f'nature/garden/{name}.glb', mid=f'nature/garden/{name}_mid.glb', far=f'nature/garden/{name}_far.glb', tris=a.tris(), tris_mid=b.tris(), tris_far=c.tris(), size=[round(float(v), 2) for v in np.ptp(np.maximum(P, [-99, 0, -99]), 0)], parts=[])
    open(f, 'w', encoding='utf8').write(json.dumps(J, ensure_ascii=False, indent=1) + '\n')
if __name__ == '__main__':
    only = [a for a in sys.argv[1:] if a in KINDS] or list(KINDS); J = {}
    for name in only:
        if 'far' in sys.argv: f = far(name); save(f, name + '_far', True); print(name + '_far', f.tris()); continue
        a, b = KINDS[name][1](''), KINDS[name][1]('_mid'); save(a, name); save(b, name + '_mid'); P = np.concatenate(a.P); k = getattr(a, 'k', V(1, 1, 1)); print(f'{name:12} near {a.tris():5} mid {b.tris():4}  stretched {k.round(2)}  box {P.min(0).round(2)} {P.max(0).round(2)}')
    if 'far' in sys.argv: index()
    else:
        for name, (zh, make, tree) in KINDS.items(): R, H, x, z = F.box(make('')); J[name] = dict(R=R, H=H, x=x, z=z, tree=tree, cells=[far_cell(ORDER.index(name), j) for j in range(4)])
        json.dump(J, open('/tmp/garden_far.json', 'w'))
