"""Wei spearman (issue #39): new lamellar armour, helmet, belt, spear, side sword and cloth for wei_spear.glb, with one painted sheet.
  python3 tools/siege/spearman.py <folder that holds the OLD wei_spear.glb> <output folder>
Old file: git show b3ae599:styles/three-kingdoms-realistic/wei_spear.glb (the armour must still be the strip version; faces and beards may differ).
Same method as the near sword soldier (issue #31): the old armour rows give the shape, the shading and the bone weights; every row is rebuilt as separate overlapping plates.
Body cloth keeps its shape and folds and gets a new weave. Faces that the armour hides are dropped to pay for the plates. Skin, beards, bones and clips are copied as they are.
Everything here is painted by this file (CC0). Plate size, cord colour, helmet band, shaft wrapping and the hook place are guesses (推測)."""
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
SRC, OUT = sys.argv[1:3]; rng = np.random.default_rng(39); SW, SH = 2048, 1024     # one sheet, two 1024 squares side by side
PITCH, PITCH_NECK = .039, .035                  # width of one plate (m)
LAP, LIFT, THICK = .13, .0030, .0022            # share hidden under the next plate, height of the raised side, plate thickness (m)
AO = .25                                        # how much light the deepest corner of a plate keeps
JITTER = (.98, .10, .74, 1.22)                # brightness from plate to plate: middle, spread, least, most
lipped = lambda name: name[:4] not in ('neck', 'cui0', 'cui1', 'cui2', 'cui3')     # these rows overlap on one side only
tag = lambda: ()
noise, fbm, scratches, iron, cord, dome, gilt, leather, strap, belt, tape, plates, band, bronze, old_folds, cloth, hem, puttee, pants, scarf, trim, shoe = lend(KIT, lp.noise, lp.fbm, lp.scratches, lp.iron, lp.cord, lp.dome, lp.gilt, lp.leather, lp.strap, lp.belt, lp.tape, lp.plates, lp.band, lp.bronze, lp.old_folds, lp.cloth, lp.hem, lp.puttee, lp.pants, lp.scarf, lp.trim, lp.shoe)
acc, carry, put, grid, curve, uv, row, tube, shell, disc, helmet, pieces, keep = lend(KIT, lamellar.acc, lamellar.carry, lamellar.put, lamellar.grid, lamellar.curve, lamellar.uv, lamellar.row, lamellar.tube, lamellar.shell, lamellar.disc, lamellar.helmet, lamellar.pieces, lamellar.keep)

# ---------------------------------------------------------------- painting (x, y, width, height in pixels of the sheet, y down)
CELL = dict(skirt=(0, 0, 1024, 320), robe=(0, 320, 1024, 256), sleeve=(0, 576, 512, 448), puttee=(512, 576, 512, 256), pants=(512, 832, 512, 192),
            plate=(1024, 0, 510, 510), dome=(1536, 0, 512, 144), band=(1536, 144, 512, 48), belt=(1536, 192, 512, 48), tape=(1536, 240, 512, 30), strap=(1536, 270, 512, 44), scarf=(1536, 314, 512, 120), trim=(1536, 434, 512, 76),
            shaft=(1024, 512, 1024, 64), wrap=(1024, 576, 512, 64), bind=(1536, 576, 256, 64), socket=(1792, 576, 256, 64), lacquer=(1024, 640, 512, 64), hilt=(1024, 704, 256, 64), bronze=(1280, 704, 256, 64), blade=(1536, 640, 512, 128), shoe=(1024, 768, 512, 256)); SS = 3
IRON, IRON2, SHINE, RUST, RUST2, SOOT = map(rgb, ('#3b4148', '#596067', '#c4c8c8', '#7d4a2c', '#4a2c1e', '#1c1a1a'))
CORD, CORD2, LEATHER, LEATHER2, GOLD, GOLD2 = map(rgb, ('#8c2c20', '#35100d', '#5f4029', '#33231a', '#c79a4a', '#6e4d1e'))

# cloth: folds come from the old picture, thread and age are new
OI = {}
INDIGO = ('#4c5f76', '#33425a', '#7f8d99')
MUD_OF = lambda c: '#6f5b41'
def skirt():
    f, n = old_folds(1024, 544, 512, 352, 2048, 640, 1.4); h, w = f.shape; Y = np.linspace(0, 1, h)[:, None] * np.ones(w); return hem(cloth(h, w, .33, .70, f, n * .9, *INDIGO, mud=step(.62, 1.02, Y + .05 * noise(h, w, 40)) * .9), h * .955, .7)
def robe():
    h, w = 512, 2048; F = fbm(h, w, (30, 70), 3); return cloth(h, w, .27, .60, np.clip(.62 + .22 * F, 0, 1), np.dstack([-np.gradient(F, axis=1), np.gradient(F, axis=0)]) * 5, *INDIGO)
def sleeve():
    f, n = old_folds(512, 1024, 512, 512, 1024, 896, 1.6); return cloth(896, 1024, .36, .53, np.clip(.34 + .68 * f, 0, 1), n, *INDIGO, mud=.5 * step(.75, 1.05, np.linspace(0, 1, 896)[:, None] * np.ones(1024)))

# spear and side sword; in strips the left end of the shaft is at the hand
def wood(h, w, sx, sy, a='#432f1d', b='#7c5d3f'):
    g = noise(h, w, (1.6, 90)) * .55 + noise(h, w, (4, 200)) * .55 + noise(h, w, (.7, 26)) * .3; return mix(np.broadcast_to(rgb(a), (h, w, 3)), rgb(b), np.clip(.45 + .26 * g, 0, 1)), g
def shaft():
    """ash pole: long grain, dark pores, hand polish near the grip, knocks and dirt further out"""
    h, w = 64 * SS, 1024 * SS; A, g = wood(h, w, 1, 1); X = np.linspace(0, 1, w)[None] * np.ones((h, 1)); pore = step(1.2, 2.0, noise(h, w, (.8, 22))); A = A * (1 - .5 * pore)[..., None]; hand = step(.30, .02, X + .03 * fbm(h, w, (30, 120))); A = mix(A, A * rgb('#cda37c') * 1.18, .7 * hand); dirt = step(.2, 1.5, fbm(h, w, (30, 160))) * (1 - hand); A = mix(A, rgb('#3a2a1c'), .5 * dirt)
    k = np.zeros((h, w), np.float32)
    for _ in range(46): x, y = rng.uniform(.2, 1) * w, rng.uniform(0, h); cv2.line(k, (int(x), int(y)), (int(x + rng.normal(0, 22)), int(y + rng.uniform(6, 26))), 1., int(rng.integers(1, 5)), cv2.LINE_AA)
    k = gf(k, .8); A = mix(A, rgb('#b39c7a'), .4 * k); return A, nrm(.12 * g - .25 * pore - .5 * k, .38), np.dstack([np.ones((h, w)), np.clip(.62 - .32 * hand + .15 * dirt + .1 * k, .2, 1), np.zeros((h, w))])
def cords(h, w, p, slope, dark, light, r=.9):
    """a cord wound side by side; x along the pole"""
    Y, X = np.mgrid[0:h, 0:w].astype(float); q = X / p + Y / h * slope; t = q % 1; co = np.sqrt(np.clip(1 - ((t - .5) / (.5 * r)) ** 2, 0, 1)); tw = np.sin((Y + (t - .5) * p * 1.2) * 2 * np.pi / (h / 11)); tone = rng.random(999)[np.floor(q).astype(int) % 999]; A = mix(np.broadcast_to(rgb(dark), (h, w, 3)), rgb(light), np.clip(.15 + .6 * co + .18 * tw * co + .25 * (tone - .5) + .1 * fbm(h, w, 30), 0, 1)); return A, co, tw
def wrap():
    """hemp cord over the grip, shiny and dark with sweat in the middle"""
    h, w = 64 * SS, 512 * SS; A, co, tw = cords(h, w, w / 100, 1, '#2a1e14', '#8c7455'); X = np.linspace(-1, 1, w)[None] * np.ones((h, 1)); s = np.clip(np.exp(-(X / .55) ** 2) + .15 * fbm(h, w, (30, 90)), 0, 1); A = mix(A, A * rgb('#8f7058') * 1.1, .8 * s); return A * (.45 + .55 * co)[..., None], nrm(1.1 * co + .2 * tw * co, .28), np.dstack([.5 + .5 * co, np.clip(.85 - .33 * s * co, 0, 1), np.zeros((h, w))])
def bind():
    h, w = 64 * SS, 256 * SS; A, co, tw = cords(h, w, w / 22, 1, '#2e0b08', '#a83a28'); return A * (.45 + .55 * co)[..., None], nrm(1.2 * co + .15 * tw * co, .3), np.dstack([.5 + .5 * co, np.full((h, w), .7), np.zeros((h, w))])
def socket():
    """iron socket: a ring at each end, a rivet, file marks"""
    h, w = 64 * SS, 256 * SS; px = .45; Y, X = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]; ring = np.maximum(step(.10, .085, X), step(.03, .02, np.abs(X - .80))); r = np.hypot((X - .3) * 115, (Y - .5) * 80); riv = np.sqrt(np.clip(1 - (r / 4.5) ** 2, 0, 1)); near = np.clip(gf(np.maximum(ring, riv > 0), 1.5 / px) * (1 - ring) * (riv == 0) * 1.4, 0, 1); A, ro, me, b = iron(h, w, np.full((h, w), 9.), near, np.full((h, w), .2), px); A = mix(A, SHINE, .35 * ring); return A * (1 - .4 * near)[..., None], nrm(b + 1.5 * ring + 1.8 * riv, px), np.dstack([1 - .5 * near, ro, me])
def blade():
    """one face of the spear head: x from socket to point, y across, sharp edge top and bottom"""
    h, w = 128 * SS, 512 * SS; px = .15; Y, X = np.mgrid[0:h, 0:w]; v = np.abs(Y / h - .5) * 2; u = X / w; A, ro, me, b = iron(h, w, np.full((h, w), 9.), .55 * step(.25, .0, u), np.full((h, w), .5), px * 2.2); lay = np.sin((Y + 10 * fbm(h, w, (20, 260))) * .16) * .5 + .5 * noise(h, w, (1.2, 60)); A = A * (1 + .06 * lay)[..., None]
    ed = step(.60, .68, v + .03 * fbm(h, w, (8, 90))); gr = noise(h, w, (18, .9)); A = mix(A, rgb('#d5d9da') * (1 + .06 * gr)[..., None], .85 * ed); nick = step(1.9, 2.3, noise(h, w, 9)) * step(.86, .96, v); A = mix(A, SOOT, .7 * nick); ridge = np.exp(-(v / .035) ** 2); A = mix(A, SHINE, .5 * ridge); return A, nrm(b * .6 + .03 * lay + .02 * gr * ed, .3), np.dstack([np.ones((h, w)), np.clip(ro * (1 - ed) + ed * (.27 + .03 * gr), .15, 1), np.clip(me + .15 * ed, 0, 1)])
def lacquer():
    """scabbard: black-red lacquer over wood with fine gold bands, rubbed through on the edges"""
    h, w = 64 * SS, 512 * SS; px = 1.3 / SS; Y, X = np.mgrid[0:h, 0:w]; u = X / w; A = mix(np.broadcast_to(rgb('#6a1a13'), (h, w, 3)), rgb('#3a0f0c'), np.clip(.4 + .3 * fbm(h, w, (30, 90)), 0, 1)); g = np.zeros((h, w))
    for c in (.03, .055, .30, .325, .62, .645, .94, .965): g = np.maximum(g, step(.0042, .003, np.abs(u - c)))
    z = np.abs(((u * 34) % 1) - .5) * 2 + np.abs((Y / h * 4) % 1 - .5) * 2; inb = np.maximum.reduce([step(.0, .001, u - a) * step(.0, .001, b - u) for a, b in ((.06, .125), (.33, .395), (.65, .715))]); g = np.maximum(g, inb * step(.95, .8, np.abs(z - .75) * 3.2)); A = mix(A, GOLD, .85 * g * step(1.9, 1.4, fbm(h, w, 14))); w0 = step(1.1, 1.8, fbm(h, w, (10, 40))); wd, _ = wood(h, w, 1, 1); A = mix(A, wd, .7 * w0); return A, nrm(.35 * g - .5 * w0 + .04 * noise(h, w, 3), px), np.dstack([np.ones((h, w)), np.clip(.30 + .35 * w0 + .06 * noise(h, w, 8), .15, 1), .25 * g])
def hilt():
    h, w = 64 * SS, 256 * SS; A, co, tw = cords(h, w, w / 20, 2, '#140c09', '#5a3626', .85); return A * (.5 + .5 * co)[..., None], nrm(1.4 * co + .2 * tw * co, .4), np.dstack([.5 + .5 * co, np.full((h, w), .72), np.zeros((h, w))])
METAL = .75          # the game has a sun and a sky, nothing to mirror: full metal turns black
def sheet():
    out = {k: np.full((SH, SW, 3), v, np.float32) for k, v in dict(base=(.3, .3, .3), normal=(.5, .5, 1.), orm=(1., .8, 0.)).items()}
    for n, (x, y, w, h) in CELL.items():
        B, N, O = globals()[{'plate': 'plates'}.get(n, n)](); f = lambda a: cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA); N = f(N); N /= np.linalg.norm(N, axis=-1, keepdims=True); O = f(O) * [1, 1, METAL]
        for k, a in (('base', f(B)), ('normal', N * .5 + .5), ('orm', O)): out[k][y:y + h, x:x + w] = a
    r = {}
    for k, q in (('base', 90), ('normal', 86), ('orm', 84)):
        I = (np.clip(out[k], 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1]; r[k] = cv2.imencode('.jpg', I, [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])[1].tobytes(); print(k, len(r[k]) // 1024, 'KB')
    return r

# ---------------------------------------------------------------- the old file
d = open(f'{SRC}/wei_spear.glb', 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); BIN = d[28 + n:]
PR = next(m for m in J['meshes'] if m['name'] == 'Soldier')['primitives'][0]; OLD = {k: acc(i) for k, i in PR['attributes'].items()}; BODY = acc(PR['indices']).reshape(-1, 3)
for i in J['images'][:3]: v = J['bufferViews'][i['bufferView']]; OI[i['name'][:-4]] = cv2.imdecode(np.frombuffer(BIN, 'u1', v['byteLength'], v.get('byteOffset', 0)), 1)[..., ::-1] / 255.
P, C, UV = OLD['POSITION'].astype(float), OLD['COLOR_0'][:, :3] / 65535, OLD['TEXCOORD_0'].astype(float) * 2048   # UV in pixels of the old 2048 sheet
W = np.zeros((len(P), 15)); np.add.at(W, (np.arange(len(P))[:, None], OLD['JOINTS_0']), OLD['WEIGHTS_0'] / 255.)
fu = UV[BODY].mean(1); fp = P[BODY].mean(1); inr = lambda x, y, w, h: (fu[:, 0] >= x) & (fu[:, 0] < x + w) & (fu[:, 1] >= y) & (fu[:, 1] < y + h)
LAM = inr(1024, 0, 1024, 320); HELM = inr(1024, 320, 1024, 224); IRO = inr(1792, 1280, 256, 256); LEA = inr(1024, 1280, 512, 256); CHIN = LEA & (fp[:, 1] > 1.44) & (fp[:, 1] < 1.56); CLOTH = inr(1024, 896, 1024, 128)
SHAFT = inr(1024, 1536, 512, 64) | (IRO & (fp[:, 0] > .22)); SCAB = inr(1024, 1600, 512, 128); HILT = inr(1024, 1728, 256, 128); RINGS = IRO & (fp[:, 0] < -.19)
assert LAM.sum() > 2000 and HELM.sum() > 300, 'this file already has the new armour'
av = np.unique(BODY[LAM]); vv = (UV[:, 1] % 160) / 160
near = cKDTree(P[av])

# ---------------------------------------------------------------- mesh pieces
PARTS = []
HEAD = [i for i, x in enumerate(J['skins'][0]['joints']) if J['nodes'][x]['name'] == 'Head'][0]

NP = [0]; EDGE = {}
def armour():
    lo, xc, zc, arm, hd, thigh = lamellar.strips(KIT, LAM, .97)
    tor = LAM & ~arm & ~hd & ~thigh; Y = lambda a, b: (lo > a) & (lo < b)
    for i, (a, b) in enumerate(((.98, 1.01), (1.03, 1.06), (1.08, 1.11), (1.13, 1.16), (1.18, 1.21))): row(f'cui{i}', tor & Y(a, b), C0, XZ)
    row('fr0', tor & Y(1.23, 1.26) & (zc > 0), C0, XZ); row('fr1', tor & Y(1.28, 1.31) & (zc > 0), C0, XZ)
    for i, (a, b) in enumerate(((1.23, 1.26), (1.28, 1.31), (1.33, 1.36))): row(f'bk{i}', tor & Y(a, b) & (zc < 0), C0, XZ)
    for s in (1, -1):
        for i, (a, b) in enumerate(((.93, .96), (.88, .90), (.83, .85), (.775, .80), (.72, .745))): row(f'tas{s}{i}', LAM & thigh & (xc * s > 0) & Y(a, b), C0, XZ, flip=s < 0)
        lamellar.arm_rows(KIT, arm, xc, lo, s, ((1.28, 1.29), (1.235, 1.245), (1.18, 1.195), (1.125, 1.14)))
    for i, (a, b) in enumerate(((1.58, 1.60), (1.545, 1.56), (1.51, 1.525), (1.47, 1.49))): row(f'neck{i}', LAM & hd & Y(a, b), np.array([0, 1.56, .02]), XZ, PITCH_NECK, lift=.6)

CZ, RX, RZ, Y0, H0 = .0415, .0960, .1185, 1.622, .100       # helmet: centre, half width, half depth, rim height, dome height (the old one's box)
def trimmings():
    bi, ring, y0, y1 = lamellar.waist(KIT, 1.1); tb = cKDTree(P[bi])
    lamellar.buckle(KIT, ring, lambda V: carry(V, tb, bi)[0], (y1 - y0) / 2, 32)
    lamellar.straps(KIT, max(pieces(CLOTH), key=len), .092, .004, 1.23)
    lamellar.edging(KIT)

# ---------------------------------------------------------------- spear: same axis, length and place in the hand
A0, A1 = np.array([.2517, .6820, -.9391]), np.array([.2517, .8469, 1.7559]); LEN = np.linalg.norm(A1 - A0); AX = (A1 - A0) / LEN; SX = np.array([1., 0, 0]); SY = np.cross(AX, SX); GR = [i for i, x in enumerate(J['skins'][0]['joints']) if J['nodes'][x]['name'] == 'Grip.R'][0]
def lathe(name, S, R, U, k=8, col=1., v=(0., 1.)):
    """S = distance from the butt point, R = radius, U = place along the strip"""
    a = np.linspace(0, 2 * np.pi, k + 1); S, R, U = map(np.asarray, (S, R, U)); V = A0 + S[:, None, None] * AX + (R[:, None] * np.cos(a))[..., None] * SX + (R[:, None] * np.sin(a))[..., None] * SY; w = np.zeros((V.shape[0] * (k + 1), 15)); w[:, GR] = 1; grid(V, uv(name, U[:, None] * np.ones(k + 1), np.linspace(*v, k + 1)[None] * np.ones((len(S), 1))), lambda Q: Q - A0 - np.outer((Q - A0) @ AX, AX), np.repeat(np.broadcast_to(np.asarray(col, float), len(S)), k + 1), w)
def spear():
    g = float((np.linalg.inv(acc(J['skins'][0]['inverseBindMatrices'])[GR].reshape(4, 4).T)[:3, 3] - A0) @ AX); a, b = g - .20, g + .24; r = lambda s: np.interp(s, [.085, 2.40], [.0130, .0116]); top = 2.335       # g = the hand
    lathe('shaft', [.075, a], r([.075, a]), [(a - .075) / 1.2, 0]); lathe('shaft', [b, 1.62, top], r([b, 1.62, top]), [0, (1.62 - b) / 1.2, (top - b) / 1.2])
    lathe('wrap', [a - .004, a, b, b + .004], r([a, a, b, b]) + [-.001, .0014, .0014, -.001], [0, .01, .99, 1]); lathe('bind', [top - .062, top - .058, top + .004], r([top] * 3) + [-.0005, .0018, .0018], [0, .03, .98])
    lathe('socket', [top, top + .001, top + .010, top + .092, top + .125], [.0100, .0152, .0148, .0112, .0088], [0, .01, .09, .72, 1.])
    lathe('socket', [0, .024, .060, .094, .096], [.0004, .0085, .0145, .0152, .011], [.75, .6, .3, .02, 0])                                      # iron butt spike
    s = np.array([top + .118, top + .140, top + .175, top + .225, top + .310, LEN]); s = np.sort(np.minimum(s, LEN)); wd = np.array([.0085, .0190, .0245, .0225, .0135, .0003]); th = np.array([.0085, .0075, .0066, .0056, .0040, .0003]); u = (s - s[0]) / (s[-1] - s[0])      # leaf blade with a middle ridge
    for e in (1, -1):
        for q in (1, -1): V = np.stack([np.stack([A0 + x * AX + e * t_ * SY, A0 + x * AX + q * w_ * SX]) for x, w_, t_ in zip(s, wd, th)]); w = np.zeros((12, 15)); w[:, GR] = 1; N = np.array([e * SY * .97 + q * SX * .25, e * SY * .8 + q * SX * .6]); m = V.mean((0, 1)) - (e * SY * 2 + q * SX * .6) * .02; grid(V, uv('blade', u[:, None] * np.ones(2), .5 + q * np.array([0, .49]) * np.ones((6, 1))), m, 1., w)

# ---------------------------------------------------------------- body cloth and the side sword: old shape, new place on the sheet
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
def body():
    for f in pieces(CLOTH):
        q = P[f]; y0, y1 = q[..., 1].min(), q[..., 1].max(); big = len(f)
        if big > 1000: keep(f[q[..., 1].max(1) > 1.215], 'robe', fold=True)
        elif big > 200: keep(f, 'scarf')
        else: keep(f, 'trim')
    q = P[BODY]; sk = inr(1024, 544, 1024, 352); keep(BODY[sk & ~((q[..., 1].min(1) > .815) & (np.abs(q[..., 0]).min(1) > .075))], 'skirt', fold=True, whole=(1024, 544, 1024, 352))
    for f in pieces(inr(512, 1024, 512, 512)): keep(f, 'sleeve', whole=(512, 1024, 512, 512))
    for f in pieces(inr(1024, 1024, 384, 256)): keep(f, 'pants', whole=(1024, 1024, 384, 256))
    for f in pieces(inr(1408, 1024, 640, 256)): keep(f, 'puttee', whole=(1408, 1024, 640, 256))
    for f in pieces(inr(1536, 1280, 256, 256)): keep(f, 'shoe', gain=.95)
    keep(BODY[CHIN], 'strap'); keep(BODY[SCAB], 'lacquer', swap=True); keep(BODY[HILT], 'hilt')
    for f in pieces(RINGS): keep(f, 'bronze')

# ---------------------------------------------------------------- write
def save(img):
    A = {k: [] for k in OLD}; F = []; n = 0
    for V, N, U, f, c, w in PARTS:
        for k, v in lamellar.vertices(V, N, U, c, w): A[k].append(v)
        F.append(f.reshape(-1) + n); n += len(V)
    assert n < 65535
    new = lambda m, p: ({k: np.concatenate(v) for k, v in A.items()}, np.concatenate(F)) if p is PR else None
    def pictures(view):
        for i in J['images']:
            if 'bufferView' in i: i['bufferView'] = view(img[i['name'][:-4]])
    lamellar.rewrite(KIT, f'{OUT}/wei_spear.glb', new, pictures)
    tri = sum(J['accessors'][p['indices']]['count'] // 3 for m in J['meshes'] for p in m['primitives']); print('plates', NP[0], 'triangles', tri, 'vertices', n, 'KB', os.path.getsize(f'{OUT}/wei_spear.glb') // 1024)

if __name__ == '__main__': os.makedirs(OUT, exist_ok=True); armour(); helmet(); trimmings(); spear(); body(); save(sheet())
