"""A better head for anybody of person.py, body and clothes untouched (#984's follow-up; first on the uncle). Put `head=dict(...)` in the description:

    shape   sliders of MakeHuman for the face alone; age: 0..1 of the head alone (the body keeps its own)
    line    where hair starts: metres above the eyes at the angles ANG, from the front to the nape; None: skin.hairline
    skin    see face(); hair, beard: see STRANDS and strands()

What each step does: reshape() moves only what is above the collar. face() paints skin in layers: blotches, sun, blood under it, sockets, lids, wrinkles that are
also dents, lips, brows and stubble hair by hair. strands() grows strips of hair layer over layer: a flat undercoat that hides the scalp, locks, loose
hairs; the same for moustache, beard and brows. sheet() is their picture. All painted by numbers here, no photographs."""
import numpy as np, cv2, trimesh, body as b, cloth as c, ink
from ink import *
ANG = [0, .35, .60, .85, 1.02, 1.12, 1.22, 1.42, 1.75, 2.2, np.pi]
angle = lambda P: np.abs(np.arctan2(P[..., 0], P[..., 2] - .045))

# ---------------------------------------------------------------- shape
def reshape(o, X, J):
    """the head of o['head'] on the body X"""
    h = o['head']; raw = lambda age, face: sum_(b.macro(o.get('muscle', .5), o.get('weight', .5), age, o['sex']), face)
    def sum_(T, face):
        V = b.base()[0].copy()
        for n, w in {**T, **b.both(face)}.items(): i, d = b.target(n); V[i] += w * d
        return V
    A = raw(o.get('age', 0.), o.get('face', {})); B = raw(h.get('age', o.get('age', 0.)), h['shape']); used = np.unique(b.quads('body')[0]); D = (B - A) * o['height'] / np.ptp(A[used, 1]); ny = J[2][1]
    ring = used[np.abs(X[used, 1] - ny - .005) < .015]; ring = ring[np.abs(X[ring, 0]) < .08]; D = D - D[ring].mean(0); m = b.smooth(ny - .015, ny + .055, X[:, 1]); far = np.abs(X[:, 0]) > .16; m[far] = 0; return X + D * m[:, None]

# ---------------------------------------------------------------- landmarks and masks, shared by paint and hair
class Marks:
    def __init__(s, X, eyes, F):
        n = len(X); s.X = X; s.used = X[np.unique(F)]; s.ex, s.ey, s.ez, s.er = abs(eyes[0][0]), eyes[0][1], eyes[0][2], eyes[2]; s.eyes = eyes; s.lo, s.up = b.touched('mouth/mouth-lowerlip-volume-incr', n), b.touched('mouth/mouth-upperlip-volume-incr', n)
        lips = np.maximum(s.lo, s.up) > .6; s.mc = X[lips].mean(0); s.lip0, s.lip1 = X[lips, 1].min(), X[lips, 1].max(); u = s.used; f = u[(np.abs(u[:, 0]) < .004) & (u[:, 1] > s.mc[1] + .012) & (u[:, 1] < s.ey)]; s.nt = f[f[:, 2].argmax()]; s.top = u[:, 1].max(); q = u[(np.abs(u[:, 0]) < .012) & (u[:, 1] < s.lip0) & (u[:, 1] > s.lip0 - .06)]; s.chin = q[(q[:, 2] - .6 * q[:, 1]).argmax()]
    def line(s, P, ln): return P[..., 1] - s.ey - np.interp(angle(P), ANG, ln)
    def brow(s, P):
        """-> (0 at the nose .. 1 at the temple, -1..1 across, thickness in metres)"""
        t = (np.abs(P[..., 0]) - .0125) / .043; mid = s.ey + .0165 + np.interp(t, [0, .6, 1], [0, .0060, .0010]); th = .0050 * np.interp(t, [0, .12, .5, 1], [.70, 1., .85, .30]); return t, (P[..., 1] - mid) / th, th
    def beard(s, P):
        """0..1 where a beard grows: lip, chin, jaw, cheeks thinner"""
        th = np.abs(np.arctan2(P[..., 0], P[..., 2])); y = P[..., 1]; top = np.interp(th, [0, .22, .45, .75, 1.05, 1.25, 1.5, 3.2], [s.nt[1] - .010, s.nt[1] - .011, s.mc[1] + .001, s.mc[1] + .006, s.mc[1] + .032, s.ey - .010, s.ey - .02, s.mc[1] - .05]); return sm(.004, -.009, y - top) * sm(s.ey - .150, s.ey - .112, y) * sm(1.50, 1.15, th + 6 * np.maximum(s.mc[1] - .035 - y, 0)) * np.interp(th, [0, .5, .9, 1.3], [1, .82, .58, .72])

# ---------------------------------------------------------------- skin
def lines(H, C, m, depth, dark=(150, 104, 86)):
    """creases: m 0..1; a fine dark line in a dent"""
    m = np.clip(m, 0, 1); return H - depth * m, mix(C, C * col(*dark), np.clip(m, 0, 1))
def face(X, F, uv, eyes, ao, size, sex='male', line=None, age=.7, tan=.5, red=.9, stubble=.8, brow=1.3, grey=.4, weather=.5, hair=(30, 25, 23), lids=.5, spots=.5, seed=5, base=((198, 153, 121), (174, 129, 99)), **_):
    """same call and results as skin.face. age: wrinkles, bags; tan: sun on what sticks out; red: blood under the skin; spots: moles and sun spots"""
    import skin; w = h = size; k = size / 1024; ink.seed(seed); r = np.random.default_rng(seed); g = Marks(X, eyes, F); n = len(X); fin = trimesh.Trimesh(X, F, process=False); cav = X.copy()
    for _ in range(3): cav = c.relax(cav, np.c_[F, F[:, 2]], 2, .5)
    N0 = c.normals(X, F); cav = np.clip(((X - cav) * N0).sum(1) / .0012, -1.5, 1.5)
    A = np.c_[X, g.lo, g.up, ao, b.touched('ears/*-ear-scale-incr', n), b.touched('eyes/*-eye-bag-incr', n), cav]; M, ok, _ = raster(uv * [w, h], A[F], w, h, np.hypot(X[:, 0], X[:, 2])[F]); M = fill(M, ok); P = M[..., :3]; x, y, z = np.moveaxis(P, -1, 0); ax = np.abs(x); lo, up, ao_, ear, bag, cv_ = [M[..., i] for i in range(3, 9)]
    ex, ey, ez, er, mc, nt = g.ex, g.ey, g.ez, g.er, g.mc, g.nt; no = lambda s_, q=0: noise(h, w, tuple(np.array(s_) * k) if np.ndim(s_) else s_ * k); fb = lambda s_: fbm(h, w, tuple(np.array(s_) * k) if np.ndim(s_) else s_ * k)
    D = lambda q, s_: np.exp(-(((x - q[0]) / s_[0]) ** 2 + ((y - q[1]) / s_[1]) ** 2 + ((z - q[2]) / s_[2]) ** 2)); D2 = lambda q, s_: D(q, s_) + D([-q[0], q[1], q[2]], s_); full = lambda v: np.broadcast_to(np.asarray(v, float), (h, w, 3)); front = sm(-.01, .03, z); H = np.zeros((h, w))
    # layers of skin
    C = mix(full(col(*base[0])), col(*base[1]), np.clip(.5 + .28 * fb(66) + .16 * fb(15), 0, 1)); C = C * (1 + .016 * no(1.1) + .020 * no(3.2) + .018 * no(9))[..., None]
    blood = .75 * D(nt, (.017, .013, .03)) + .60 * D2([.041, nt[1] + .007, nt[2] - .03], (.023, .018, .04)) + .65 * ear + .28 * D([0, mc[1] - .032, mc[2]], (.018, .012, .04)) + .22 * D([0, ey + .055, ez + .02], (.045, .014, .04)); C = mix(C, col(182, 98, 78), np.clip(blood * red * (.36 + .14 * fb(8)), 0, .62)); C = mix(C, col(172, 92, 78), np.clip(.34 * red * sm(1.0, 2.2, no((3.5, 3.0)) + .6 * no(14)), 0, .4) * (D2([.036, nt[1] + .004, nt[2] - .025], (.024, .018, .04)) + D(nt, (.016, .014, .03))))
    cool = sm(ey - .06, ey - .09, y) * front; C = mix(C, C * col(228, 236, 232), .35 * cool)                                   # jaw cooler, forehead yellower
    C = mix(C, C * col(255, 247, 226), .5 * sm(ey + .030, ey + .055, y)); sun = np.clip(.60 * sm(ey - .035, ey + .05, y) + .70 * D(nt, (.016, .03, .03)) + .6 * D2([.045, ey - .025, ez - .005], (.024, .014, .04)) + .30, 0, 1.2) * front * (1 - .5 * sm(mc[1] - .030, mc[1] - .060, y)) + .75 * sm(mc[1] - .055, mc[1] - .085, y) * sm(-.02, .03, -z); C = mix(C, C * col(198, 166, 142), np.clip(tan * sun, 0, .95))
    sp = sm(2.0, 2.7, no(3.6)) * sm(-.2, 1., no(30)) + .8 * sm(2.55, 3.1, no(1.7)); C = mix(C, C * col(150, 106, 84), np.clip(.8 * spots * sp * sm(mc[1] - .06, ey, y + .05), 0, .8)); old = sm(.6, 1.9, fb(8)) * sm(.0, .06, y - ey + .03); C = mix(C, C * col(204, 168, 142), .45 * age * old)
    C = mix(C, C * col(188, 140, 120), np.clip(-cv_, 0, 1) * .40); C = mix(C, np.clip(C * 1.07, 0, 1), np.clip(cv_, 0, 1) * .5)               # hollows hold colour, ridges are rubbed pale
    # round the eyes
    eyed = np.minimum(np.linalg.norm(P - eyes[0], axis=-1), np.linalg.norm(P - eyes[1], axis=-1)); dx = ax - ex; above = sm(ey - .0030, ey + .0010, y)
    sock = D2([ex * .86, ey + .004, ez + .012], (.021, .012, .03)); C = mix(C, C * col(196, 146, 128), .55 * np.clip(sock, 0, 1)); C = mix(C, C * col(182, 140, 132), (.40 + .35 * age) * np.clip(bag, 0, 1) * sm(ey + .004, ey - .006, y))
    C = mix(C, col(192, 116, 102), .60 * sm(er + .0020, er + .0004, eyed) * (1 - above)); C = mix(C, col(40, 26, 22), .85 * sm(er + .0017, er + .0004, eyed) * above)
    lid = bump(eyed, er + .0050 + .0012 * age, .0009) * sm(ey + .002, ey + .005, y) * sm(.020, .013, np.abs(dx)); H, C = lines(H, C, lids * (lid + .55 * bump(eyed, er + .0078, .0010) * sm(ey + .003, ey + .007, y) * sm(.017, .006, dx) * age), .20)
    # wrinkles: age makes them longer and deeper. Each wavers, breaks off and has company
    wv = .0010 * no((50, 60)); brk = lambda s_=(14, 26): .62 + .38 * np.clip(no(s_), -1.4, 1); cr = np.zeros((h, w))
    for i, (yy, a, len_) in enumerate(((.0385, .55, .030), (.0465, 1., .042), (.0545, .9, .046), (.0620, .6, .036))): cr = cr + a * bump(y, ey + yy + wv + (.0010 * np.sin(x * (52 + 9 * i) + i * 2)) - (.5 + .2 * i) * x * x + .0009 * (x > 0) * (i % 2), .00085) * sm(len_, len_ * .45, ax) * brk()
    for q, a, lean in ((.0052, 1., .10), (-.0064, .75, -.04)): cr = cr + a * np.exp(-((x - q - np.sign(q) * lean * (y - ey - .018)) / .0008) ** 2) * sm(ey + .009, ey + .014, y) * sm(ey + .031, ey + .021, y) * front
    cr = cr + .5 * bump(y, ey + .0045 + .0004 * no(20), .0008) * sm(.0085, .003, ax) * front                                         # across the bridge
    d2 = dx - .0195
    for i, a in ((-1.5, .7), (-.6, 1.), (.25, .9), (1.1, .55)): cr = cr + a * bump(y, ey - .0005 + i * .0040 + i * (.38 + .1 * np.sin(i * 5)) * d2 + .0005 * no(26) + (.0010 if i > 0 else 0) * (x > 0), .00075) * sm(-.001, .004, d2) * sm(.024 - .003 * abs(i), .008, d2)
    for i, (dn, a) in enumerate(((.0125, 1.), (.0165, .6))): cr = cr + a * bump(y, ey - dn + (11 + 2 * i) * (dx + .002) ** 2 + .0004 * no(22), .00085) * sm(.017, .008, np.abs(dx + .002)) * brk((14, 18))          # under the bags
    t = np.clip((nt[1] + .004 - y) / .043, 0, 1); inn = ax - (.0172 + .0150 * t ** .8); fold = np.exp(-(inn / (.0011 + .0006 * t)) ** 2) * sm(nt[1] + .006, nt[1] - .002, y) * sm(mc[1] - .016, mc[1] - .003, y) * (z > mc[2] - .04); wide = np.exp(-((inn + .002) / .0045) ** 2) * sm(nt[1] + .006, nt[1] - .002, y) * sm(mc[1] - .018, mc[1] - .004, y) * (z > mc[2] - .04)
    t2 = np.clip((mc[1] - .003 - y) / .026, 0, 1); mar = np.exp(-((ax - .0262 - .0030 * t2) / .0010) ** 2) * sm(mc[1] - .001, mc[1] - .006, y) * sm(mc[1] - .030, mc[1] - .015, y) * (z > mc[2] - .05)      # corners of the mouth down
    for q, a in ((.0545, .7), (.0660, 1.), (.0780, .8)): cr = cr + a * .8 * bump(y, mc[1] - q - .030 + 2.2 * x * x + .0016 * no(60), .0012) * sm(.06, .02, ax) * front * .55 * brk()                                                       # the neck
    cheek = sum(a * np.exp(-((ax - q - .22 * (y - mc[1]) - .0008 * no(24)) / .0009) ** 2) for q, a in ((.044, .5), (.051, .35))) * sm(mc[1] - .012, mc[1] + .002, y) * sm(mc[1] + .034, mc[1] + .018, y) * sm(.6, .9, age)
    cr = gf(cr * (.25 + .75 * age) + cheek * .6, .35 * k); H, C = lines(H, C, 1.0 * cr, .34); H, C = lines(H, C, (.35 + .45 * age) * fold + .50 * age * mar, .42, (156, 106, 88)); C = mix(C, C * col(206, 162, 142), .55 * age * wide); H += .5 * age * np.exp(-((inn - .0055) / .004) ** 2) * sm(nt[1], nt[1] - .01, y) * sm(mc[1] - .010, mc[1] + .004, y)
    # lips: thin, dry, near the colour of the skin, with cracks down them
    yl = mc[1]; lip = np.clip(np.maximum(lo, up), 0, 1); L = sm(.32, .72, lip + .05 * no(3)); lc = mix(full(col(172, 112, 96)), col(136, 82, 72), np.clip(.45 + .30 * no((1.4, 5)) + .5 * sm(yl - .001, yl + .003, y), 0, 1)); C = mix(C, lc, (.78 - .22 * age) * L); H += .07 * L * no((.9, 7)); H, C = lines(H, C, .5 * L * sm(.9, 2., no((1., 8))), .10)
    sl = bump(y, yl - .0006 * np.cos(x * 220), .0011) * sm(.027, .020, ax) * (z > mc[2] - .03); C = mix(C, col(64, 32, 28), .85 * sl); C = mix(C, C * col(170, 128, 112), .55 * bump(y, g.lip0 - .003, .0032) * sm(.022, .008, ax) * (z > mc[2] - .03))
    nos = D2([.0078, nt[1] - .0085, nt[2] - .010], (.0044, .0026, .008)); C = mix(C, col(52, 28, 24), np.clip(.92 * nos, 0, .9)); wing = np.exp(-((ax - .0168) / .0016) ** 2) * sm(nt[1] - .010, nt[1] - .004, y) * sm(nt[1] + .010, nt[1] + .003, y) * front; C = mix(C, C * col(166, 108, 90), .35 * wing)
    # pores, deepest on nose and cheeks; the crumpled grain of older skin
    big = np.clip(D2([.030, nt[1] + .006, nt[2] - .02], (.026, .026, .05)) + D(nt, (.02, .02, .03)), 0, 1); po = sm(.9, 2.1, no(1.25)); H += .020 * no(.9) + .012 * fb(3) - (.035 + .075 * big) * po + (.010 + .020 * age) * no((3.2, 2.0)) + .030 * age * no((9, 3.)) * sm(ey + .02, ey - .01, y); C = mix(C, C * col(196, 150, 130), np.clip(.45 * big * po, 0, .5))
    if spots:                                                                                                                             # two moles that stand up
        for q in ((.034, mc[1] + .018), (-.022, ey + .047)): d = np.hypot(x - q[0], y - q[1]) + .0002 * no(3); on = sm(.0021, .0012, d) * front; C = mix(C, col(84, 54, 44), .8 * spots * on); H += .5 * spots * gf(on, .5 * k)
    # beard under the skin, and what came out of it since the last shave
    gone = 1 - sm(.12, .45, lip); bd = np.clip(g.beard(P), 0, 1) * gone
    if stubble and sex != 'female':
        C = mix(C, mix(full(C * col(150, 150, 156)), C * col(196, 196, 198), np.array(.6 * grey)), np.clip(.80 * stubble * bd * (.80 + .20 * no(14)), 0, .85)); q = r.random((h, w)); pts = np.argwhere(q < .042 / k / k * bd * 4); im = np.zeros((h, w), np.float32); gr = np.zeros((h, w), np.float32); sh = r.random(len(pts)) < grey; an = r.normal(0, .45, len(pts)); ln = r.uniform(.9, 2.2, len(pts)) * k
        for (j, i), a, l_, white in zip(pts, an, ln, sh): cv2.line(gr if white else im, (int(i * 16), int(j * 16)), (int((i + np.sin(a) * l_) * 16), int((j + np.cos(a) * l_) * 16)), float(.70), max(1, int(round(k))), cv2.LINE_AA, 4)
        C = mix(C, col(38, 31, 29), np.clip(im * stubble, 0, .85)); C = mix(C, col(178, 172, 164), np.clip(gr * stubble * .8, 0, .8)); H += .10 * gf(im + gr, .5 * k)
    # brows: roots drawn here, longer hairs on top are strips
    ha = np.zeros((h * 2, w * 2), np.float32); hw = np.zeros_like(ha); at = lambda q: skin.head_uv(q, skin.face.y0, skin.face.y1) * [w * 2, h * 2]; from scipy.spatial import cKDTree; f3 = g.used[g.used[:, 2] > .03]; tr = cKDTree(f3[:, :2])
    m = int(620 * brow); t = np.tile(r.random(m) ** .9, 2); sx = np.repeat([1, -1], m); o = r.uniform(-1, 1, 2 * m) * r.uniform(.6, 1.12, 2 * m); bx = .0125 + .043 * t; probe = np.stack([bx, 0 * bx, 0 * bx], 1); th = g.brow(probe)[2] * min(1.25, .55 + .45 * brow); by = ey + .0165 + np.interp(t, [0, .6, 1], [0, .0060, .0010]) + o * th + np.where(sx > 0, .0011, 0); a = np.radians(np.interp(t, [0, .2, .7, 1], [78, 36, 4, -24]) - o * 17 + r.normal(0, 9, 2 * m)); l_ = r.uniform(.0042, .0082, 2 * m)
    p0 = np.stack([sx * bx, by], 1); p1 = p0 + np.stack([sx * np.cos(a), np.sin(a)], 1) * l_[:, None]; zf = lambda q: np.c_[q, f3[tr.query(q)[1], 2]]; q0, q1 = at(zf(p0)), at(zf(p1)); wh = r.random(2 * m) < grey * .7
    for a_, c_, v, white in zip(q0, q1, r.uniform(.45, 1., 2 * m), wh): cv2.line(hw if white else ha, tuple(int(q * 16) for q in a_), tuple(int(q * 16) for q in c_), float(v), max(1, int(round(r.uniform(.8, 1.8) * k))), cv2.LINE_AA, 4)
    sz = lambda I: np.clip(cv2.resize(I, (w, h), interpolation=cv2.INTER_AREA), 0, 1); ha, hw = sz(ha), sz(hw); C = mix(C, C * col(146, 112, 98), np.clip(gf(ha + hw, 3.5 * k) * 1.2, 0, .65)); C = mix(C, col(*hair), .92 * ha); C = mix(C, col(150, 142, 134), .85 * hw); H += .14 * (ha + hw)
    # scalp under the hair: roots thin out towards the line, so no edge shows between the strips
    hl = g.line(P, line) if line is not None else skin.hairline(P, ey, sex); s = sm(-.003, .013, hl + .0035 * no((2, 6))) * (1 - np.clip(gf(b.on_ear(X, P).astype(float), 3 * k), 0, 1)); st = no((.8, 12)); hb = mix(full(col(*hair) * 1.15), np.array(col(120, 114, 108)), np.clip(grey * sm(.3, 1.4, no((.8, 14)) + sm(.045, .0, y - ey)), 0, 1)); C = mix(C, hb, np.clip(s * (.93 + .05 * st), 0, .97)); H += .2 * s * st
    dirt = sm(.3, 2., fb(44) + .3 * fb(8)); C = mix(C, C * col(188, 160, 136), .5 * weather * dirt * (1 - s)); C = C * (.62 + .38 * np.clip(ao_, 0, 1))[..., None] * mix(full(col(226, 186, 170)), np.ones(3), np.clip(ao_ * 1.25, 0, 1))
    oil = D(nt, (.018, .03, .03)) + .6 * sm(ey + .025, ey + .045, y) * front + .4 * D2([.040, ey - .022, ez], (.02, .012, .03)); ro = np.clip(.60 + .05 * fb(18) - .15 * oil * (1 - s) + .14 * s - .14 * L - .08 * np.clip(sock, 0, 1) + .10 * bd + .06 * np.clip(cr, 0, 1), .32, .92)
    return np.clip(C, 0, 1), nrm(H, .36 / k), ro, np.clip(ao_, 0, 1), P

# ---------------------------------------------------------------- hair
COLS, CUT = 8, .66                                                       # the picture: eight locks side by side; above CUT hair, below it bristles. 0-3 dark, 4-5 going grey, 6 loose dark hairs, 7 loose grey ones
def sheet(s, dye=(30, 25, 23), grey=.4, silver=(176, 170, 162)):
    """-> colour, normal, roughness, alpha of the hair picture (s x s)"""
    K = 2; W = s * K; r = np.random.default_rng(9); al, tone, wh = [np.zeros((W, W), np.float32) for _ in range(3)]; cw = W / COLS
    def draw(x0, y0, y1, bend, wd, v, white, wob):
        t = np.linspace(0, 1, 10); x = x0 + bend * t ** 1.6 + wob * np.sin(t * 4 + x0) * t; p = np.stack([x, y0 + (y1 - y0) * t], 1) * 16
        for i in range(9): q = max(1, int(round(wd * (1.15 - .75 * i / 8)))); a_, b_ = tuple(p[i].astype(int).tolist()), tuple(p[i + 1].astype(int).tolist()); cv2.line(al, a_, b_, 1., q, cv2.LINE_AA, 4); cv2.line(tone, a_, b_, float(v), q, cv2.LINE_AA, 4); cv2.line(wh, a_, b_, float(white), q, cv2.LINE_AA, 4)
    for q in range(COLS):
        loose = q >= 6; share = [grey * .7, grey * .5, grey * .9, grey * .6, grey * 1.35, grey * 1.6, grey * .5, .9][q]
        for row, (y0, y1, n) in enumerate(((0, CUT - .02, 26 if loose else 150), (CUT + .01, 1., 16 if loose else 46))):
            for i in range(n):
                u = r.random(); edge = min(1, min(u, 1 - u) / .28); x0 = (q + .08 + .84 * u) * cw; L = (y1 - y0) * W * (.40 + .60 * r.random() ** .6) * (.55 + .45 * edge); start = y0 * W + (r.uniform(0, .10) * W * (y1 - y0) * (1.2 - edge)); mid = (q + .5) * cw - x0; draw(x0, start, min(start + L, y1 * W - 4), mid * r.uniform(-.05, .55 if row == 0 else .25) + r.normal(0, .05) * cw, r.choice([1.6, 2.2, 3.0]) * s / 1024 * K / 2 * (1.25 if row else 1), r.uniform(.25, 1), r.random() < share, .02 * cw)
    f = lambda I: cv2.resize(I, (s, s), interpolation=cv2.INTER_AREA); al, tone, wh = f(al), f(tone), f(wh); near = al > .25; un = lambda I: fill(np.where(near, I / np.maximum(al, .05), 0.), near); t, g = un(tone), un(wh)
    A = mix(col(*dye) * (.55 + .95 * t)[..., None] + .012, col(*silver) * (.62 + .45 * t)[..., None], np.clip(g, 0, 1)); return np.clip(A, 0, 1), nrm(.45 * gf(t, .6), .35), np.clip(.80 - .10 * t, .3, .95), np.clip(al * 1.2, 0, 1)

def strands(M, look, on, gap, way, length, seed, seg=3, w=.010, lift=.2, off=(.0008, .004), weight=.1, mess=.15, cols=(0, 1, 2, 3), row=0, curl=0., fade=None):
    """Strips on the head M (trimesh). on(P) 0..1 chance to grow; way(P, N) direction; length(P) metres; off: how far strips lie above the skin, lowest and highest
    layer; cols: number or function(P, random) of the lock in the picture; row 0 hair, 1 bristles. -> V, quads, corner values, normals, shade"""
    r = np.random.default_rng(seed); P, f = trimesh.sample.sample_surface(M, 90000, seed=seed)[:2]; N = trimesh.triangles.points_to_barycentric(M.triangles[f], P); N = (M.vertex_normals[M.faces[f]] * N[..., None]).sum(1); ok = r.random(len(P)) < on(P); P, N = P[ok], N[ok]; G, keep = {}, []
    for q in r.permutation(len(P)):
        k = tuple((P[q] // gap).astype(int)); near = [G.get((k[0] + a, k[1] + d, k[2] + e)) for a in (-1, 0, 1) for d in (-1, 0, 1) for e in (-1, 0, 1)]
        if all(n is None or np.sum((P[n] - P[q]) ** 2) > gap * gap for n in near): G[k] = q; keep.append(q)
    P, N = P[keep], N[keep]; n = len(P); L = length(P) * r.uniform(.75, 1.15, n); lay = r.uniform(*off, n); D = way(P, N); D = D - N * (D * N).sum(1, keepdims=True); D /= np.linalg.norm(D, axis=1, keepdims=True) + 1e-9; D = D + r.normal(0, mess, D.shape); D = D + N * (lift(P) if callable(lift) else np.full(n, lift))[:, None]
    Q = P - N * .0008; path, nor = [Q], [N]; bend = np.cross(N, D) * r.normal(0, curl, n)[:, None]
    for s in range(seg):
        D /= np.linalg.norm(D, axis=1, keepdims=True) + 1e-9; Q = Q + D * (L / seg)[:, None]; near, _, tri = look.on_surface(Q); m = M.face_normals[tri]; bc = trimesh.triangles.points_to_barycentric(M.triangles[tri], near); m = (M.vertex_normals[M.faces[tri]] * np.clip(bc, 0, 1)[..., None]).sum(1); m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9; sd = ((Q - near) * m).sum(1); want = lay * min(1, (s + 1) / 1.4); Q = np.where((sd < want)[:, None], near + m * want[:, None], Q); path.append(Q); nor.append(m)
        D = D - m * np.clip((D * m).sum(1, keepdims=True), None, 0) * .9 + bend + np.array([0, -1, 0]) * weight * (.5 + s / seg)
    path, m = np.array(path).transpose(1, 0, 2), np.array(nor).transpose(1, 0, 2); g = np.gradient(path, axis=1); g /= np.linalg.norm(g, axis=2, keepdims=True) + 1e-9; a = np.cross(m, g); a /= np.linalg.norm(a, axis=2, keepdims=True) + 1e-9; tw = r.normal(0, .22, n)[:, None, None]; a = a * np.cos(tw) + np.cross(g, a) * np.sin(tw); taper = np.interp(np.linspace(0, 1, seg + 1), [0, .35, 1], [.8, 1, .75]); wd = ((w(P) if callable(w) else np.full(n, w)) * r.uniform(.7, 1.25, n))[:, None, None] * taper[None, :, None] / 2
    V = np.stack([path - a * wd, path + a * wd], 2).reshape(-1, 3); j = (np.arange(n)[:, None] * (seg + 1) * 2 + np.arange(seg) * 2).reshape(-1); F = np.stack([j, j + 1, j + 3, j + 2], 1); cl = (cols(P, r) if callable(cols) else r.choice(cols, n)).astype(float)[:, None, None]; e = np.where(r.random(n)[:, None, None] < .5, [[.05, .95]], [[.95, .05]]) * np.ones((n, seg + 1, 2)); v = np.linspace(.004, CUT - .02, seg + 1) if row == 0 else np.linspace(CUT + .012, .996, seg + 1); U = np.stack([(cl + e) / COLS, np.broadcast_to(v[None, :, None], (n, seg + 1, 2))], -1).reshape(-1, 2)
    nn = np.repeat(m[:, :, None], 2, 2).reshape(-1, 3) + np.stack([-a, a], 2).reshape(-1, 3) * .30; nn /= np.linalg.norm(nn, axis=1, keepdims=True); q = V[F]; back = (np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0]) * nn[F].mean(1)).sum(1) < 0; F[back] = F[back][:, ::-1]        # every strip faces out: the light is even
    depth = (lay - off[0]) / max(off[1] - off[0], 1e-6); shade = np.repeat((.70 + .30 * depth) * r.uniform(.90, 1.06, n), (seg + 1) * 2) * np.tile(np.repeat(np.linspace(.74, 1, seg + 1), 2), n); return V, F, U[F], nn, np.clip(shade, 0, 1)

v3 = lambda x, y, z: np.array([x, y, z], float)
def back_and_side(g, ln, grey=.4, long=.044, sides=.0105, thin=.0):
    """an older man's hair: combed back and over, short at the sides, corners gone, grey from the temples up. -> list of keyword sets for strands()"""
    H = lambda P: np.clip((P[:, 1] - g.ey) / (g.top - g.ey), -1, 1); C = np.array([.012, g.top, g.used[:, 2].min() + .065]); ears = lambda P: ~b.on_ear(g.X, P, 1.06)
    up = lambda P: sm(.48, .74, H(P)); fr = lambda P: sm(C[2] - .01, C[2] + .07, P[:, 2]); hl = lambda P: g.line(P, ln)
    def way(P, N): t = up(P)[:, None]; f = fr(P)[:, None]; top = v3(.55, 0, -1.) * f + (P - C) * [9, 0, 9] * (1 - f); side = v3(0, -1., -.55) * np.ones((len(P), 1)); return top * t + side * (1 - t)
    size = lambda P: (sides * np.interp(H(P), [-.7, -.3, .2, .48], [.55, .75, 1., 1.35]) * (1 - up(P)) + long * up(P)) * np.interp(hl(P), [0, .012], [.55, 1])
    dark = lambda P, r: np.where(r.random(len(P)) < np.clip(grey * 1.5 * sm(.55, .0, H(P)) + grey * .35, 0, .92), r.integers(4, 6, len(P)), r.integers(0, 4, len(P))); loose = lambda P, r: np.where(r.random(len(P)) < grey, 7, 6); crown = lambda P: 1 - thin * np.exp(-np.sum((P - C) ** 2, 1) / .035 ** 2)
    base = dict(way=way, weight=.20)
    return [dict(base, on=lambda P: sm(.000, .008, hl(P)) * ears(P), gap=.0068, length=lambda P: np.clip(size(P) * .9, .010, .022), seg=2, w=.0132, lift=.05, off=(.0006, .0016), mess=.10, cols=dark),
            dict(base, on=lambda P: sm(.002, .012, hl(P)) * ears(P) * crown(P), gap=.0063, length=size, seg=3, w=lambda P: .0064 + .0056 * up(P), lift=lambda P: .06 + .10 * up(P), off=(.0012, .0065), mess=.10, cols=dark),
            dict(base, on=lambda P: sm(.003, .012, hl(P)) * ears(P), gap=.0106, length=lambda P: size(P) * 1.1, seg=3, w=.0085, lift=lambda P: .10 + .12 * up(P), off=(.0016, .0085), mess=.17, cols=loose)]
def moustache_and_chin(g, grey=.4, lip=.0085, chin=.011, jaw=0.):
    """short and trimmed: over the lip outwards and down, on the chin down; jaw > 0 joins them up to the ears"""
    x = lambda P: np.abs(P[:, 0]); y0, y1 = g.lip1 + .0015, g.nt[1] - .0105; cols = lambda P, r: np.where(r.random(len(P)) < grey * 1.1, r.integers(4, 6, len(P)), r.integers(0, 4, len(P))); loose = lambda P, r: np.where(r.random(len(P)) < grey, 7, 6); fr = lambda P: P[:, 2] > g.mc[2] - .035
    drop = lambda P: 5.5 * np.maximum(x(P) - .012, 0) ** 1.5; on_lip = lambda P: fr(P) * sm(y0 - .0045 - drop(P), y0 - .002 - drop(P), P[:, 1]) * sm(y1 + .001 - .22 * x(P), y1 - .002 - .22 * x(P), P[:, 1]) * sm(.031, .024, x(P)) * (1 - .55 * sm(.0028, .0008, x(P)))
    under = g.lip0 - .0070; on_chin = lambda P: (P[:, 2] > g.chin[2] - .034) * sm(under + .002, under - .003, P[:, 1]) * sm(g.chin[1] - .026, g.chin[1] - .016, P[:, 1]) * sm(.024, .014, x(P) - .10 * (under - P[:, 1])); tuft = lambda P: fr(P) * sm(.0065, .0035, x(P)) * sm(g.lip0 - .012, g.lip0 - .009, P[:, 1]) * sm(g.lip0 - .001, g.lip0 - .003, P[:, 1])
    way_l = lambda P, N: np.stack([np.sign(P[:, 0]) * np.interp(x(P), [0, .02], [.45, 1.]), -np.interp(x(P), [0, .02], [1., .75]), 0 * P[:, 0]], 1); way_c = lambda P, N: np.stack([-P[:, 0] * 12, -np.ones(len(P)), .15 + 0 * P[:, 0]], 1); out = []
    for on, way, L, lf in ((on_lip, way_l, lip, .16), (lambda P: np.maximum(on_chin(P), .8 * tuft(P)), way_c, chin, .22)): out += [dict(on=on, way=way, gap=.0031, length=lambda P, L=L: np.full(len(P), L * .8), seg=2, w=.0070, lift=lf * .4, off=(.0004, .0010), weight=.05, mess=.12, cols=cols, row=1), dict(on=on, way=way, gap=.0034, length=lambda P, L=L: np.full(len(P), L), seg=2, w=.0056, lift=lf, off=(.0010, .0026), weight=.10, mess=.20, cols=cols, row=1), dict(on=on, way=way, gap=.0040, length=lambda P, L=L: np.full(len(P), L * 1.25), seg=2, w=.0050, lift=lf * 1.5, off=(.0012, .0036), weight=.10, mess=.32, cols=loose, row=1)]
    if jaw: out += [dict(on=lambda P: jaw * g.beard(P) * (P[:, 1] < g.lip0), way=way_c, gap=.0036, length=lambda P: np.full(len(P), chin * .7), seg=2, w=.006, lift=.10, off=(.0005, .0016), weight=.05, mess=.18, cols=cols, row=1)]
    return out
def brows(g, grey=.3):
    def way(P, N): t = np.clip(g.brow(P)[0], 0, 1); a = np.radians(np.interp(t, [0, .2, .7, 1], [70, 34, 4, -22])); return np.stack([np.sign(P[:, 0]) * np.cos(a), np.sin(a), 0 * a], 1)
    def on(P): t, o, _ = g.brow(P); return (P[:, 2] > g.ez) * sm(-.02, .06, t) * sm(1.02, .80, t) * sm(1.0, .5, np.abs(o))
    return [dict(on=on, way=way, gap=.0028, length=lambda P: np.full(len(P), .0085), seg=2, w=.0040, lift=.12, off=(.0004, .0014), weight=.02, mess=.10, cols=lambda P, r: np.where(r.random(len(P)) < grey * .5, 5, np.where(r.random(len(P)) < .4, 6, 4)), row=1)]
STYLES = dict(back=back_and_side, short_beard=moustache_and_chin, brows=brows)
def grow(X, F, eyes, o):
    """all strips of o['head']['hair'], a dict style -> its values. X: points of the body, F: quads of the head"""
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; i, inv = np.unique(T, return_inverse=True); M = trimesh.Trimesh(X[i], inv.reshape(-1, 3), process=False); look = trimesh.proximity.ProximityQuery(M); g = Marks(X, eyes, T); out = []
    for q, (name, kw) in enumerate(o['head']['hair'].items()):
        for j, s in enumerate(STYLES[name](g, *([o['head']['line']] if name == 'back' else []), **kw)): out.append(strands(M, look, seed=o.get('seed', 1) * 100 + q * 10 + j, **s)); print('  ', name, j, len(out[-1][1]) * 2, 'triangles', flush=True)
    return out

# ---------------------------------------------------------------- dead
def dead(path, wound=1.):
    """what the skin, eyes and hair of a finished GLB look like some days after: waxy, blood sunk to where it was lowest, clouded eyes, blood from the mouth and a torn
    brow that runs past the features and not over them. -> colour picture RGBA 0..1 (clothes as they were), 0..1 where blood lies on skin"""
    import zombie as Z
    V, U, T, parts, A = Z.read(path); S = A.shape[0]; C = A[..., :3].copy(); B = np.zeros((S, S)); lay = Z.lay; nz, fb = Z.noise, Z.fbm; e = V[slice(*parts['eye'])]; eyes = [e[e[:, 0] < 0].mean(0), e[e[:, 0] > 0].mean(0)]; mid = (eyes[0] + eyes[1]) / 2; hd = V[slice(*parts['head'])]; f = hd[(np.abs(hd[:, 0]) < .006) & (hd[:, 1] < mid[1] - .052) & (hd[:, 1] > mid[1] - .088)]
    my = mid[1] - .068; mz = f[:, 2].max(); own = np.zeros((S, S), bool)
    for name, (a, b_) in parts.items():
        t = T[(T[:, 0] >= a) & (T[:, 0] < b_)]
        if not len(t) or name not in ('head', 'arm', 'hand', 'eye', 'hair'): continue
        M, ok, _ = raster(U[t] * S, V[t], S, S); own |= ok; ys, xs = np.nonzero(ok); P = M[ys, xs]; c = C[ys, xs]; x, y, z = P.T; lum = c @ [.35, .55, .10]; m = np.zeros(len(c))
        if name in ('head', 'arm', 'hand'):
            c = lay(c, lum[:, None] * col(216, 220, 208) * 1.12 + .015, np.full(len(c), .84)); c = lay(c, c * col(206, 214, 190), .7 * sm(.42, .66, fb(P, .09, 3)))
            low = sm(my - .015, my - .075, y) if name == 'head' else sm(1.05, .80, y); side = sm(.02, -.05, z) if name == 'head' else 0 * y; pool = sm(.46, .68, fb(P, .050, 5) + .24 * np.maximum(low, side) - .12); c = lay(c, c * col(160, 118, 142), .75 * pool); c = lay(c, c * col(140, 98, 126), .5 * sm(.58, .74, fb(P, .022, 7) + .14 * low - .04))          # livor: where the blood sank
            vein = np.exp(-((fb(P, .045, 9) - .5) / .010) ** 2) * sm(.45, .62, fb(P, .10, 10)); c = lay(c, c * col(122, 128, 138), .50 * vein); c = lay(c, c * col(150, 124, 96), .45 * sm(.56, .70, fb(P, .030, 11)))
        if name == 'head':
            for q in eyes: d = np.linalg.norm((P - q - [0, -.002, 0]) / [.029, .023, .05], axis=1); c = lay(c, c * col(96, 62, 76), .84 * sm(1.25, .45, d))
            lip = sm(1.15, .75, np.hypot(x / .027, (y - my) / .0105)) * (z > mz - .03); c = lay(c, c * col(120, 88, 104), .85 * lip); front = sm(mz - .075, mz - .045, z)
            inn = sm(1.15, .80, np.hypot(x / .033, (y - my + .007) / .0165) + (fb(P, .014, 13) - .5) * 1.7); m = np.maximum(m, inn * front)                               # wet between the lips
            way = nz(P * [1, .05, 1], .0062, 15) * .75 + nz(P * [1, .08, 1], .016, 16) * .25; foot = my - .045 - .085 * nz(P * [1, 0, 0], .010, 17); run = sm(.47, .55, way) * sm(.036, .026, np.abs(x + .004)) * sm(my + .001, my - .004, y) * sm(foot - .004, foot + .004, y) * front; m = np.maximum(m, run)
            smear = sm(.55, .66, nz(np.stack([x * .5 + y * .9, y - x * .4, z * .3], 1), .0050, 18)) * sm(1.1, .5, np.hypot((x - .038) / .022, (y - my - .006) / .017)) * front; m = np.maximum(m, .38 * smear)          # wiped across one cheek
            if wound:
                q0, q1 = np.array([.030, mid[1] + .050]), np.array([.052, mid[1] + .024]); v = q1 - q0; u = np.clip(((x - q0[0]) * v[0] + (y - q0[1]) * v[1]) / (v @ v), 0, 1); d = np.hypot(x - q0[0] - u * v[0], y - q0[1] - u * v[1]) + (nz(P, .004, 19) - .5) * .004; on = sm(mid[2] - .06, mid[2] - .03, z); c = lay(c, col(74, 16, 16) * np.ones_like(c), wound * sm(.0042, .0022, d) * on); c = lay(c, c * col(150, 92, 100), wound * .8 * sm(.013, .004, d) * on)
                trail = .050 + .004 * np.sin((y - mid[1]) * 70) + .05 * np.maximum(mid[1] - y, 0); w1 = np.abs(x - trail - (nz(P * [0, 1, 0], .012, 20) - .5) * .003); m = np.maximum(m, wound * on * np.maximum(sm(.0034, .0018, d + .0012 * nz(P, .003, 33)), sm(.0010 + .0014 * nz(P * [0, 1, 0], .009, 32), .0004, w1) * sm(mid[1] + .032, mid[1] + .026, y) * sm(my + .012, my + .030, y)))
            m = np.maximum(m, .9 * sm(.80, .83, nz(P, .0042, 21) * .62 + fb(P, .05, 22) * .50) * sm(mid[1] - .02, my, y))                                              # drops
            neck = sm(.52, .60, fb(P * [1, .35, 1], .040, 23) + .10 * sm(my - .10, my - .16, y)) * sm(my - .070, my - .100, y) * sm(-.05, .02, z); m = np.maximum(m, .9 * neck)
        if name == 'hand': m = sm(.47, .55, fb(P, .040, 24) * .8 + nz(P, .008, 25) * .2 + .04)
        if name == 'arm': m = np.maximum(sm(.60, .65, fb(P * [1, .5, 1], .070, 26) * .8 + nz(P, .010, 27) * .2), sm(.82, .84, nz(P, .006, 28) * .7 + fb(P, .06, 29) * .4))
        if name in ('head', 'arm', 'hand'): thick = sm(.35, .70, fb(P, .012, 30)); red = lay(col(118, 16, 12) * np.ones_like(c), col(62, 9, 8), thick); c = lay(c, c * col(168, 96, 84), .6 * sm(.02, .5, m)); c = lay(c, red * (.75 + .5 * lum[:, None]), .93 * sm(.18, .55, m)); B[ys, xs] = m
        if name == 'eye':
            q = np.where(x[:, None] < 0, eyes[0], eyes[1]); d = np.linalg.norm((P - q)[:, :2], axis=1); c = lay(c, col(186, 190, 180) * (.55 + .75 * lum[:, None]), .66 * sm(.0098, .0060, d)); c = lay(c, c * col(222, 168, 146), .8 * sm(.0050, .0100, d) * (.6 + .4 * nz(P, .0012, 31))); c = c * .86          # milk over the pupil, still a pupil
        if name == 'hair': c = lay(c, lum[:, None] * col(214, 204, 186), np.full(len(c), .5)) * .88; q = (np.stack([xs, ys], 1) / S - [.5, 0]) * 4; wet = (q[:, 1] > CUT) * (q[:, 0] * COLS < 4) * sm(.20, .75, (q[:, 1] - CUT) / (1 - CUT) + .5 * (nz(np.c_[q * [8, 2], 0 * x], .12, 34) - .5)); c = lay(c, col(74, 12, 10) * (.5 + 1.2 * lum[:, None]), .85 * wet); m = wet; B[ys, xs] = wet          # bristles of the beard hold blood; the brows use other locks
        C[ys, xs] = np.clip(c, 0, 1)
    j = edt(~own, return_distances=False, return_indices=True); d = edt(~own); near = (~own) & (d < 6); C[near] = C[j[0], j[1]][near]; B[near] = B[j[0], j[1]][near]; return np.dstack([C, A[..., 3]]), B
