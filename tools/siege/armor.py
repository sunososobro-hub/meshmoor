"""Near Wei sword-and-shield soldier (issue #31): new helmet, lamellar armour and belt for wei_sword.glb, with painted textures.
  python3 tools/siege/armor.py <folder that holds the OLD wei_sword.glb and tex/> <output folder>
Old files: git show e8d7ef2:styles/three-kingdoms-realistic/... (the armour must still be the strip version; faces, beards, sword and shield may differ).
The old armour rows give the shape, the shading and the bone weights; every row is rebuilt as separate overlapping plates. Everything else in the file is copied as it is.
Everything here is painted by this file (CC0). Plate size, cord colour, brow band, belt hook place and shoulder straps are guesses (推測)."""
import json, os, struct, sys, numpy as np, cv2
from scipy.ndimage import gaussian_filter as gf
from scipy.spatial import cKDTree
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from base import paint, shape
from base.paint import step, normals as nrm
from base.shape import even, relax as smooth
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'people')); import lamellar, lamellar_paint as lp
from lamellar import FU, FV, FF, XZ, C0
from lamellar_paint import lend, rgb, mix
KIT = sys.modules[__name__]                     # the shared functions read this script's names when they are called
SRC, OUT = sys.argv[1:3]; rng = np.random.default_rng(31)
PITCH, PITCH_NECK = .034, .024                  # width of one plate (m)
LAP, LIFT, THICK = .13, .0030, .0022            # share hidden under the next plate, height of the raised side, plate thickness (m)
AO = .45                                        # how much light the deepest corner of a plate keeps
JITTER = (1, .11, .72, 1.25)                # brightness from plate to plate: middle, spread, least, most
lipped = lambda name: True
tag = lambda: ()
SW, SH = 2048, 1024
noise, fbm, scratches, iron, cord, dome, gilt, leather, strap, belt, tape, plates = lend(KIT, lp.noise, lp.fbm, lp.scratches, lp.iron, lp.cord, lp.dome, lp.gilt, lp.leather, lp.strap, lp.belt, lp.tape, lp.plates)
acc, carry, put, grid, curve, uv, row, tube, shell, disc = lend(KIT, lamellar.acc, lamellar.carry, lamellar.put, lamellar.grid, lamellar.curve, lamellar.uv, lamellar.row, lamellar.tube, lamellar.shell, lamellar.disc)

# ---------------------------------------------------------------- painting (left half of the sheet; y down, pixels of the final 2048 x 1024 sheet)
CELL = dict(plate=(0, 0, 510, 510), dome=(512, 0, 512, 144), band=(512, 144, 512, 48), belt=(512, 192, 512, 48), tape=(512, 240, 512, 30), petal=(0, 768, 128, 128), strap=(0, 896, 512, 44), bronze=(128, 768, 128, 128), hair=(256, 768, 128, 128)); SS = 3
IRON, IRON2, SHINE, RUST, RUST2, SOOT = map(rgb, ('#596067', '#757c83', '#c4c8c8', '#7d4a2c', '#4a2c1e', '#1c1a1a'))
CORD, CORD2, LEATHER, LEATHER2, GOLD, GOLD2 = map(rgb, ('#9a3224', '#451411', '#6b3f24', '#38200f', '#c79a4a', '#6e4d1e'))
def stroke(M, P, t, h, w): cv2.polylines(M, [np.round(np.array(P) * 16).astype(np.int32)], False, 1., t, cv2.LINE_AA, 4)
def band():
    """iron brow band, gilt edges, gilt cloud scroll (Han lacquer pattern) between; repeats left to right"""
    h, w = 48 * SS, 512 * SS; px = 34 / h; Y, X = np.mgrid[0:h, 0:w] * px; M = np.zeros((h, w), np.float32); n = 6; q = w / n
    for i in range(-1, n + 1):
        s = 1 if i % 2 else -1; x0 = i * q; t = np.linspace(0, 1, 40); stroke(M, np.stack([x0 + q * t * 1.0, h / 2 + s * h * .17 * np.sin(np.pi * (2 * t - 1) * .5) * -1], 1), 4 * SS, h, w)
        for sx, c in ((1, .30), (-1, .72)):
            a = np.linspace(0, 1, 60); r = h * .165 * (1 - .78 * a); th = (a * 8.2) * sx * s + (np.pi / 2 * s); stroke(M, np.stack([x0 + q * c + r * np.cos(th), h / 2 - s * sx * h * .10 + r * np.sin(th)], 1), 3 * SS, h, w)
    M = gf(np.clip(M, 0, 1), .6); e = np.minimum(Y, 34 - Y); rim = step(5.6, 5.0, e); bead = rim * (.55 + .45 * np.sin(X * 2 * np.pi / (px * w / 72))) * step(.4, 1.4, e); G = np.maximum(M, rim); R = np.maximum(M, .35 * rim + .65 * bead)
    near = np.clip(gf(G, 1. / px) * (1 - G) * 1.2, 0, 1); A, ro, me, bump = iron(h, w, np.full((h, w), 9.), near * .5, np.full((h, w), -.5), px); A = A * .62; B, r2, m2, g = gilt(h, w, px, R); lost = step(1.2, 1.7, fbm(h, w, 3 / px)) * (1 - rim) * .8; G = G * (1 - lost)
    ao = np.clip(1 - .5 * near, .3, 1); return mix(A, B, G) * (.6 + .4 * ao)[..., None], nrm(bump + 1.0 * R + .5 * rim, px), np.dstack([ao, ro + (r2 - ro) * G, me + (m2 - me) * G])
def petal():
    """one quarter of the four-petal (柿蒂) mount round the helmet top: x = round, y = from the top down"""
    h = w = 128 * SS; px = 46 / h; Y, X = np.mgrid[0:h, 0:w].astype(float) / h; x = np.abs(X - .5) * 2; ed = np.interp(Y, [0, .30, .42, .62, .80, .93, 1], [1.1, 1.05, .42, .80, .66, .22, -.1]); d = ed - x; R = step(0, .12, d) * (1 - .55 * step(.10, .2, d) * step(.36, .28, d)); R = np.maximum(R, step(.10, .04, x) * step(.9, .8, Y) * .9); A, ro, me, _ = gilt(h, w, px, R); out = step(.02, -.02, d); I, r2, m2, b2 = iron(h, w, np.full((h, w), 9.), np.exp(-np.abs(d) / .06) * .6, np.zeros((h, w)), px); ao = 1 - .45 * np.exp(-np.maximum(-d, 0) / .06) * out
    return mix(A, I * .8, out) * ao[..., None], nrm(1.4 * step(-.03, .05, d) + .7 * R + b2 * out, px), np.dstack([ao, ro + (r2 - ro) * out, me + (m2 - me) * out])
def bronze(): h = w = 128 * SS; px = 60 / h; Y = np.mgrid[0:h, 0:w][0] / h; R = .72 + .28 * np.sin(Y * 2 * np.pi * 9); A, ro, me, _ = gilt(h, w, px, R * .8); return A, nrm(.35 * R + .05 * noise(h, w, 2), px), np.dstack([np.ones((h, w)), ro, me])
def hair():
    h = w = 128 * SS; s = noise(h, w, (60, 1.3)) * .6 + noise(h, w, (90, 4)) * .7; Y = np.mgrid[0:h, 0:w][0] / h; A = mix(np.broadcast_to(rgb('#5a1410'), (h, w, 3)), rgb('#c03a26'), np.clip(.5 + .33 * s, 0, 1)); A = A * (.72 + .28 * step(0, .4, Y))[..., None]; return A, nrm(s * .8, .4), np.dstack([np.ones((h, w)), np.full((h, w), .62), np.zeros((h, w))])
def sheet():
    I = {k: cv2.imread(f'{SRC}/tex/wei_sword_{k}.jpg') for k in ('base', 'normal', 'orm')}; assert I['base'].shape == (1024, 2048, 3)
    for n, (x, y, w, h) in CELL.items():
        B, N, O = globals()[{'plate': 'plates'}.get(n, n)](); f = lambda a: cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA); N = f(N); N /= np.linalg.norm(N, axis=-1, keepdims=True)
        for k, a in (('base', f(B)), ('normal', N * .5 + .5), ('orm', f(O))): I[k][y:y + h, x:x + w] = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1]
    for k, q in (('base', 91), ('normal', 90), ('orm', 86)): cv2.imwrite(f'{OUT}/tex/wei_sword_{k}.jpg', I[k], [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])

# ---------------------------------------------------------------- the old file
d = open(f'{SRC}/wei_sword.glb', 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); BIN = d[28 + n:]
PR = next(m for m in J['meshes'] if m['name'] == 'Soldier')['primitives'][0]; OLD = {k: acc(i) for k, i in PR['attributes'].items()}; IDX = acc(PR['indices']).reshape(-1); WP = J['scenes'][0]['extras']['weapons']; S0 = min(w['start'] for w in WP); BODY = IDX[:S0].reshape(-1, 3); ARMS = IDX[S0:]
P, C, UV = OLD['POSITION'].astype(float), OLD['COLOR_0'][:, :3] / 65535, OLD['TEXCOORD_0'] / 65535 * [4096, 2048]   # UV in pixels of the old 2048 gear sheet
W = np.zeros((len(P), 15)); np.add.at(W, (np.arange(len(P))[:, None], OLD['JOINTS_0']), OLD['WEIGHTS_0'] / 255.)
fu = UV[BODY].mean(1); fp = P[BODY].mean(1); inr = lambda x, y, w, h: (fu[:, 0] >= x) & (fu[:, 0] < x + w) & (fu[:, 1] >= y) & (fu[:, 1] < y + h)
LAM = inr(1024, 0, 1024, 320); HELM = inr(1024, 320, 1024, 224); IRO = inr(1792, 1280, 256, 256); PLUME = inr(1024, 1728, 256, 128); LEA = inr(1024, 1280, 512, 256); CHIN = LEA & (fp[:, 1] > 1.48) & (fp[:, 1] < 1.60); CLOTH = inr(1024, 896, 1024, 128)
assert LAM.sum() > 2000 and HELM.sum() > 300, 'this file already has the new armour'
KEEP = ~(LAM | HELM | IRO | PLUME | (LEA & ~CHIN)); av = np.unique(BODY[LAM]); vv = (UV[:, 1] % 160) / 160
near = cKDTree(P[av])

# ---------------------------------------------------------------- mesh pieces
PARTS = []
HEAD = [i for i, x in enumerate(J['skins'][0]['joints']) if J['nodes'][x]['name'] == 'Head'][0]

NP = [0]; EDGE = {}
def armour():
    lo, xc, zc, arm, hd, thigh = lamellar.strips(KIT, LAM, 1.0)
    tor = LAM & ~arm & ~hd & ~thigh; Y = lambda a, b: (lo > a) & (lo < b)
    for i, (a, b) in enumerate(((1.0, 1.03), (1.05, 1.075), (1.10, 1.13), (1.155, 1.18), (1.20, 1.225))): row(f'cui{i}', tor & Y(a, b), C0, XZ)
    row('fr0', tor & Y(1.25, 1.29) & (zc > 0), C0, XZ); row('fr1', tor & Y(1.305, 1.33) & (zc > 0), C0, XZ)
    for i, (a, b) in enumerate(((1.25, 1.29), (1.30, 1.33), (1.35, 1.38))): row(f'bk{i}', tor & Y(a, b) & (zc < 0), C0, XZ)
    for s in (1, -1):
        for i, (a, b) in enumerate(((.95, .98), (.90, .93), (.845, .88), (.79, .82), (.73, .765))): row(f'tas{s}{i}', LAM & thigh & (xc * s > 0) & Y(a, b), C0, XZ, flip=s < 0)
        lamellar.arm_rows(KIT, arm, xc, lo, s, ((1.30, 1.33), (1.255, 1.28), (1.20, 1.23), (1.14, 1.17)))
    for i, (a, b) in enumerate(((1.615, 1.64), (1.575, 1.60), (1.54, 1.57), (1.505, 1.53))): row(f'neck{i}', LAM & hd & Y(a, b), np.array([0, 1.6, .02]), XZ, PITCH_NECK, lift=.6)

CZ, RX, RZ, Y0, H0 = .0425, .0975, .1195, 1.655, .108       # helmet: centre, half width, half depth, rim height, dome height (the old one's box)
def helmet():
    lamellar.helmet_plates(KIT); lamellar.helmet_rim(KIT, 40)
    # gilt four-petal mount, socket and hair
    ap = np.array([0, Y0 + H0, CZ])
    for q in range(4):
        a = np.linspace(q, q + 1, 5) * np.pi / 2 + np.pi / 4; t = np.array([.985, .90, .80, .70]); A, T_ = np.meshgrid(a, t); V, _ = shell(A, T_, np.array([.006, .0060, .0052, .0046])[:, None] * np.ones(5)); grid(V, uv('petal', np.linspace(0, 1, 5)[None] * np.ones((4, 1)), np.array([.05, .38, .70, .99])[:, None] * np.ones(5)), np.array([0, Y0, CZ]), 1.)
    prof = np.array([(.003, .0165), (.008, .0150), (.012, .0085), (.017, .0075), (.0195, .0115), (.0225, .0115), (.025, .0070)]); a = np.linspace(0, 2 * np.pi, 11); V = ap + np.stack([prof[:, 1:] * np.sin(a), prof[:, :1] * np.ones(11), prof[:, 1:] * np.cos(a)], -1); grid(V, uv('bronze', np.linspace(0, 1, 11)[None] * np.ones((7, 1)), np.linspace(0, .8, 7)[:, None] * np.ones(11)), ap + [0, .012, 0], 1.)
    base = ap + [0, .021, 0]; top = 1.883 - base[1]
    a = np.linspace(0, 2 * np.pi, 12); prof = np.array([(0, .0045), (.012, .0075), (.034, .0165), (.056, .0190), (.078, .0125), (.092, .003)]); wob = 1 + .16 * np.sin(a * 5) * np.array([0, .3, .8, 1, 1, .5])[:, None]
    V = base + np.stack([prof[:, 1:] * wob * np.sin(a), prof[:, :1] * np.ones(12), prof[:, 1:] * wob * np.cos(a)], -1); grid(V, uv('hair', np.linspace(0, 1, 12)[None] * np.ones((6, 1)), np.linspace(0, .9, 6)[:, None] * np.ones(12)), base + [0, .05, 0], np.repeat([.25, .35, .5, .6, .6, .6], 12))   # horse hair: a core ...
    for r in range(24):                         # ... and locks that rise, spread and fall
        a = r * 2.39996; k = ((r + .5) / 24) ** .8; h = top * (1 - .30 * k) * rng.uniform(.95, 1.); s = np.array([0, .35, .62, .85, 1.]); R = .004 + (.005 + .027 * k) * s ** 1.5 * rng.uniform(.9, 1.1); y = h * np.interp(s, [0, .35, .62, .85, 1], [0, .55, .93, 1 - .10 * k, .97 - .42 * k]); q = a + rng.normal(0, .25) * s
        dr = np.stack([np.sin(q), 0 * q, np.cos(q)], 1); sd = np.stack([np.cos(q), 0 * q, -np.sin(q)], 1); wd = np.array([.0025, .0058, .0062, .0045, .0003]); V = base + np.stack([dr * R[:, None] + np.outer(y, [0, 1, 0]) + sd * (wd * e)[:, None] for e in (-1, 1)], 1); u0 = rng.uniform(0, .8); N = np.stack([dr + sd * .7 * e + [0, .15, 0] for e in (-1, 1)], 1)
        put(V.reshape(-1, 3), N.reshape(-1, 3), uv('hair', np.tile([u0, u0 + .18], 5), np.repeat(s, 2)), [f for i in range(4) for f in ((2 * i, 2 * i + 2, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 1))], np.repeat([.3, .5, .7, .75, .8], 2) * rng.uniform(.8, 1.1))
def trimmings():
    bi, ring, y0, y1 = lamellar.waist(KIT, 1.2); tb = cKDTree(P[bi])
    lamellar.buckle(KIT, ring, lambda V: carry(V, tb, bi)[0], (y1 - y0) / 2, 48)
    lamellar.straps(KIT, BODY[CLOTH & (fp[:, 1] > 1.15)], .104, .006, 1.25)
    lamellar.edging(KIT)

# ---------------------------------------------------------------- write
def save():
    ub, inv = np.unique(BODY[KEEP], return_inverse=True); A = {k: [v[ub]] for k, v in OLD.items()}; F = [inv.reshape(-1)]; n = len(ub)
    for V, N, U, f, c, w in PARTS:
        for k, v in lamellar.vertices(V, N, U, c, w): A[k].append(v)
        F.append(f.reshape(-1) + n); n += len(V)
    ua, ia = np.unique(ARMS, return_inverse=True); [A[k].append(v[ua]) for k, v in OLD.items()]; s0 = sum(map(len, F)); F.append(ia.reshape(-1) + n); n += len(ua); assert n < 65535
    for w in WP: w['start'] += s0 - S0
    new = lambda m, p: ({k: np.concatenate(v) for k, v in A.items()}, np.concatenate(F)) if p is PR else None
    lamellar.rewrite(KIT, f'{OUT}/wei_sword.glb', new)
    tri = sum(J['accessors'][p['indices']]['count'] // 3 for m in J['meshes'] for p in m['primitives']); print('plates', NP[0], 'triangles', tri, 'vertices', n, 'KB', os.path.getsize(f'{OUT}/wei_sword.glb') // 1024)
if __name__ == '__main__':
    os.makedirs(f'{OUT}/tex', exist_ok=True); armour(); helmet(); trimmings(); save(); sheet()
