"""Crossbowman, archer, stone thrower (issue #57): new lamellar armour, helmet, belt and cloth for the bodies `Soldier` and `Cloth` of army_armor.glb, with one painted sheet.
  python3 tools/siege/army_kit.py <folder that holds the OLD army_armor.glb and tex/> <output folder>
Old files: git show 5c946e3:styles/three-kingdoms/realistic/characters/... (the armour must still be the strip version; faces and beards may differ).
Same method as the near sword soldier (issue #31), iron a little darker and warmer because the sky turns it blue in the shade: the old armour rows give the shape, the shading and the bone weights; every row is rebuilt as separate overlapping plates.
Body cloth keeps its shape and folds and gets a new weave. The robe, sleeves and skirt are painted pale grey: the game multiplies the team colour in (material `Cloth`). Faces that the armour hides are dropped.
Hand items (w_*), skin, beards, bones and clips are copied as they are. Everything here is painted by this file (CC0). Plate size, cord colour, helmet band, hook place and shoulder straps are guesses (推測)."""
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
SRC, OUT = sys.argv[1:3]; rng = np.random.default_rng(57); SW, SH = 2048, 1024     # one sheet, two 1024 squares side by side
PITCH, PITCH_NECK = .034, .026                  # width of one plate (m)
LAP, LIFT, THICK = .13, .0030, .0022            # share hidden under the next plate, height of the raised side, plate thickness (m)
AO = .25                                        # how much light the deepest corner of a plate keeps
JITTER = (.98, .10, .74, 1.22)                # brightness from plate to plate: middle, spread, least, most
lipped = lambda name: name[:4] not in ('neck', 'cui0', 'cui1', 'cui2', 'cui3')     # these rows overlap on one side only
tag = lambda: (MAT[0],)                   # a piece also says which mesh it goes to
noise, fbm, scratches, iron, cord, dome, gilt, leather, strap, belt, tape, plates, band, bronze, old_folds, cloth, hem, puttee, pants, scarf, trim, shoe = lend(KIT, lp.noise, lp.fbm, lp.scratches, lp.iron, lp.cord, lp.dome, lp.gilt, lp.leather, lp.strap, lp.belt, lp.tape, lp.plates, lp.band, lp.bronze, lp.old_folds, lp.cloth, lp.hem, lp.puttee, lp.pants, lp.scarf, lp.trim, lp.shoe)
acc, carry, put, grid, curve, uv, row, tube, shell, disc, helmet, pieces, keep = lend(KIT, lamellar.acc, lamellar.carry, lamellar.put, lamellar.grid, lamellar.curve, lamellar.uv, lamellar.row, lamellar.tube, lamellar.shell, lamellar.disc, lamellar.helmet, lamellar.pieces, lamellar.keep)

# ---------------------------------------------------------------- painting (x, y, width, height in pixels of the sheet, y down)
CELL = dict(skirt=(0, 0, 1024, 352), robe=(0, 352, 1024, 256), puttee=(0, 608, 512, 416), pants=(512, 608, 512, 416), sleeve=(1024, 512, 512, 512),
            plate=(1024, 0, 510, 510), dome=(1536, 0, 512, 144), band=(1536, 144, 512, 48), belt=(1536, 192, 512, 48), tape=(1536, 240, 512, 30), strap=(1536, 270, 512, 44), scarf=(1536, 314, 512, 120), trim=(1536, 434, 512, 76),
            shoe=(1536, 512, 512, 256), bronze=(1536, 768, 256, 64)); SS = 3
IRON, IRON2, SHINE, RUST, RUST2, SOOT = map(rgb, ('#4e4f4f', '#6c6c6a', '#c4c8c8', '#7d4a2c', '#4a2c1e', '#1c1a1a'))
CORD, CORD2, LEATHER, LEATHER2, GOLD, GOLD2 = map(rgb, ('#9a3224', '#451411', '#6b3f24', '#38200f', '#c79a4a', '#6e4d1e'))

# cloth: folds come from the old picture, thread and age are new
OI = {}
UNDYED = ('#cfcbc2', '#87837c', '#f6f1e6'); MUD = '#c0a67c'
MUD_OF = lambda c: MUD if c == UNDYED[0] else '#6f5b41'      # mud shows lighter on undyed cloth
def skirt():
    f, n = old_folds(1024, 544, 512, 352, 2048, 640, 1.4); h, w = f.shape; Y = np.linspace(0, 1, h)[:, None] * np.ones(w); return hem(cloth(h, w, .33, .70, .22 + .80 * f, n * .9, *UNDYED, mud=step(.66, 1.02, Y + .05 * noise(h, w, 40)) * 1.1), h * .955, .7)
def robe():
    h, w = 512, 2048; F = fbm(h, w, (30, 70), 3); return cloth(h, w, .27, .60, np.clip(.62 + .22 * F, 0, 1), np.dstack([-np.gradient(F, axis=1), np.gradient(F, axis=0)]) * 5, *UNDYED)
def sleeve():
    f, n = old_folds(512, 1024, 512, 512, 1024, 896, 1.6); return cloth(896, 1024, .36, .53, np.clip(.34 + .68 * f, 0, 1), n, *UNDYED, mud=.5 * step(.75, 1.05, np.linspace(0, 1, 896)[:, None] * np.ones(1024)))

def sheet():
    out = {k: np.full((SH, SW, 3), v, np.float32) for k, v in dict(base=(.3, .3, .3), normal=(.5, .5, 1.), orm=(1., .8, 0.)).items()}
    for n, (x, y, w, h) in CELL.items():
        B, N, O = globals()[{'plate': 'plates'}.get(n, n)](); f = lambda a: cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA); N = f(N); N /= np.linalg.norm(N, axis=-1, keepdims=True); O = f(O)
        for k, a in (('base', f(B)), ('normal', N * .5 + .5), ('orm', O)): out[k][y:y + h, x:x + w] = a
    for k, q in (('base', 90), ('normal', 86), ('orm', 84)):
        I = (np.clip(out[k], 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1]; f = f'{OUT}/tex/army_kit_{k}.jpg'; cv2.imwrite(f, I, [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); print(k, os.path.getsize(f) // 1024, 'KB')

# ---------------------------------------------------------------- the old file: `Cloth` and `Soldier` are read as one body
d = open(f'{SRC}/army_armor.glb', 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); BIN = d[28 + n:]
PRS = {m['name']: m['primitives'][0] for m in J['meshes'] if m['name'] in ('Cloth', 'Soldier')}; two = [{k: acc(i) for k, i in PRS[n]['attributes'].items()} for n in ('Cloth', 'Soldier')]; OLD = {k: np.concatenate([t[k] for t in two]) for k in two[0]}
BODY = np.concatenate([acc(PRS['Cloth']['indices']).reshape(-1, 3).astype(int), acc(PRS['Soldier']['indices']).reshape(-1, 3).astype(int) + len(two[0]['POSITION'])])
for k in ('base', 'normal', 'orm'): OI[k] = cv2.resize(cv2.imread(f'{SRC}/tex/gear_{k}.jpg'), (2048, 2048), interpolation=cv2.INTER_CUBIC)[..., ::-1] / 255.
P, C, UV = OLD['POSITION'].astype(float), OLD['COLOR_0'][:, :3] / 65535, OLD['TEXCOORD_0'].astype(float) / 65535 * 2048   # UV in pixels of the old 2048 sheet
W = np.zeros((len(P), 15)); np.add.at(W, (np.arange(len(P))[:, None], OLD['JOINTS_0']), OLD['WEIGHTS_0'] / 255.)
fu = UV[BODY].mean(1); fp = P[BODY].mean(1); inr = lambda x, y, w, h: (fu[:, 0] >= x) & (fu[:, 0] < x + w) & (fu[:, 1] >= y) & (fu[:, 1] < y + h)
LAM = inr(1024, 0, 1024, 320); HELM = inr(1024, 320, 1024, 224); IRO = inr(1792, 1280, 256, 256); LEA = inr(1024, 1280, 512, 256); CHIN = LEA & (fp[:, 1] > 1.44) & (fp[:, 1] < 1.56); CLOTH = inr(1024, 896, 1024, 128)
assert LAM.sum() > 1000 and HELM.sum() > 300, 'this file already has the new armour'
av = np.unique(BODY[LAM]); vv = (UV[:, 1] % 160) / 160
near = cKDTree(P[av])

# ---------------------------------------------------------------- mesh pieces
PARTS = []; MAT = ['Soldier']                 # the mesh the next pieces go to
HEAD = [i for i, x in enumerate(J['skins'][0]['joints']) if J['nodes'][x]['name'] == 'Head'][0]

NP = [0]; EDGE = {}
def armour():
    lo, xc, zc, arm, hd, thigh = lamellar.strips(KIT, LAM, .97)
    tor = LAM & ~arm & ~hd & ~thigh; Y = lambda a, b: (lo > a) & (lo < b)
    for i, (a, b) in enumerate(((.99, 1.01), (1.04, 1.06), (1.09, 1.11), (1.14, 1.165), (1.19, 1.215))): row(f'cui{i}', tor & Y(a, b), C0, XZ)
    row('fr0', tor & Y(1.24, 1.27) & (zc > 0), C0, XZ); row('fr1', tor & Y(1.29, 1.315) & (zc > 0), C0, XZ)
    for i, (a, b) in enumerate(((1.24, 1.27), (1.29, 1.315), (1.34, 1.365))): row(f'bk{i}', tor & Y(a, b) & (zc < 0), C0, XZ)
    for s in (1, -1):
        for i, (a, b) in enumerate(((.94, .96), (.89, .91), (.835, .86), (.78, .80), (.72, .75))): row(f'tas{s}{i}', LAM & thigh & (xc * s > 0) & Y(a, b), C0, XZ, flip=s < 0)
    for i, (a, b) in enumerate(((1.59, 1.615), (1.555, 1.58), (1.52, 1.545), (1.485, 1.51))): row(f'neck{i}', LAM & hd & Y(a, b), np.array([0, 1.58, .02]), XZ, PITCH_NECK, lift=.6)

CZ, RX, RZ, Y0, H0 = .0415, .0960, .1185, 1.640, .100       # helmet: centre, half width, half depth, rim height, dome height (the old one's box)
def trimmings():
    bi = np.unique(BODY[LEA & (fp[:, 1] < 1.1)]); Q = P[bi]; f = BODY[LEA & (fp[:, 1] < 1.1)]; E = np.concatenate([P[f[:, a]] * (1 - t) + P[f[:, b]] * t for a, b in ((0, 1), (1, 2), (2, 0)) for t in np.linspace(0, .9, 10)]); a = np.arctan2(E[:, 0], E[:, 2] + .005); r = np.hypot(E[:, 0], E[:, 2] + .005); G = np.linspace(-np.pi, np.pi, 73); rr = np.array([r[np.abs((a - g + np.pi) % (2 * np.pi) - np.pi) < .11].max() for g in G]); rr[-1] = rr[0]; rr = gf(rr[:-1], 1.2, mode='wrap'); rr = np.r_[rr, rr[:1]]; tb = cKDTree(Q); y0, y1 = Q[:, 1].min(), Q[:, 1].max()
    def ring(k): g = (k + np.pi) % (2 * np.pi) - np.pi; o = np.stack([np.sin(k), 0 * k, np.cos(k)], 1); return o * np.interp(g, G, rr)[:, None] + [0, (y0 + y1) / 2, -.005], o
    lamellar.buckle(KIT, ring, lambda V: carry(V, tb, bi)[0], (y1 - y0) / 2, 32)
    lamellar.straps(KIT, max(pieces(CLOTH), key=len), .100, .004, 1.23)
    lamellar.edging(KIT)
    # bound arm holes: silk edging where the end of a row is not under the row above it
    ang = lambda E: np.arctan2(E[:, 0], E[:, 2] + .005)
    for low, high in (('cui4', ('fr0', 'bk0')), ('fr0', ('fr1',)), ('bk0', ('bk1',)), ('bk1', ('bk2',))):
        E, _ = even(EDGE[low][0], 161); a = ang(E); free = np.ones(161, bool)
        for h in high: b = ang(EDGE[h][1]); m = 0 if h[0] == 'f' else np.pi; d = lambda x: (x - m + np.pi) % (2 * np.pi) - np.pi; free &= ~((d(a) > d(b).min() + .06) & (d(a) < d(b).max() - .06))
        for g in np.split(np.arange(161), np.flatnonzero(np.diff(free)) + 1):
            if not free[g[0]] or len(g) < 3: continue
            Q, L = even(E[g], 7); o = Q - [0, 0, -.005]; o[:, 1] = 0; o /= np.linalg.norm(o, axis=1, keepdims=True); V = np.stack([Q + o * a_ + [0, y, 0] for a_, y in ((-.004, -.010), (-.003, .0035), (.0040, .0035), (.0062, -.0125))]); grid(V, uv('tape', np.linspace(0, min(L / .25, .98), 7)[None] * np.ones((4, 1)), np.array([.0, .1, .25, 1])[:, None] * np.ones(7)), lambda V: (V - [0, 1.2, -.005]) * [1, .3, 1], .85, carry(V.reshape(-1, 3))[0])

# ---------------------------------------------------------------- body cloth: old shape, new place on the sheet
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
def body():
    MAT[0] = 'Cloth'
    for f in pieces(CLOTH):
        if len(f) > 1000: keep(f[(P[f][..., 1].max(1) > 1.215) | (np.abs(P[f][..., 0]).max(1) > .13)], 'robe', fold=True)
    q = P[BODY]; sk = inr(1024, 544, 1024, 352); keep(BODY[sk & ~((q[..., 1].min(1) > .815) & (np.abs(q[..., 0]).min(1) > .075))], 'skirt', fold=True, whole=(1024, 544, 1024, 352))
    for f in pieces(inr(512, 1024, 512, 512)): keep(f, 'sleeve', whole=(512, 1024, 512, 512))
    MAT[0] = 'Soldier'
    for f in pieces(CLOTH):
        if len(f) < 1000: keep(f, 'scarf' if len(f) > 200 else 'trim')
    for f in pieces(inr(1024, 1024, 384, 256)): keep(f, 'pants', whole=(1024, 1024, 384, 256))
    for f in pieces(inr(1408, 1024, 640, 256)): keep(f, 'puttee', whole=(1408, 1024, 640, 256))
    for f in pieces(inr(1536, 1280, 256, 256)): keep(f, 'shoe', gain=.95)
    keep(BODY[CHIN], 'strap')

# ---------------------------------------------------------------- write
def joined(mesh):
    A = {k: [] for k in OLD}; F = []; n = 0
    for V, N, U, f, c, w, m in PARTS:
        if m != mesh: continue
        for k, v in lamellar.vertices(V, N, U, c, w): A[k].append(v)
        F.append(f.reshape(-1) + n); n += len(V)
    A = {k: np.concatenate(v) for k, v in A.items()}; F = np.concatenate(F); u, F = np.unique(F, return_inverse=True); assert len(u) < 65535; print(mesh, len(F) // 3); return {k: v[u] for k, v in A.items()}, F.reshape(-1)
def save():
    lamellar.use_sheet(KIT, PRS)                                        # the old `Soldier` material stays for the hand items
    lamellar.rewrite(KIT, f'{OUT}/army_armor.glb', lambda m, p: joined(m['name']) if m['name'] in PRS else None)
    tri = sum(J['accessors'][p['indices']]['count'] // 3 for m in J['meshes'] for p in m['primitives']); print('plates', NP[0], 'triangles', tri, 'KB', os.path.getsize(f'{OUT}/army_armor.glb') // 1024)

if __name__ == '__main__': os.makedirs(f'{OUT}/tex', exist_ok=True); armour(); helmet(); trimmings(); body(); save(); sheet()
