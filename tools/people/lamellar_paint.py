"""Paint of the lamellar soldiers (soldiers/army_kit.py, spearman.py, armor.py): iron plates, cords, gilt bronze, leather, silk edging, hand-spun cloth.
Every function takes the script that paints as `kit` and reads its generator, colours and plate size there, so the order of the random draws stays the script's own.
A script takes them with `lend`; one it paints differently it simply writes itself."""
from functools import partial
import numpy as np, cv2
from scipy.ndimage import gaussian_filter as gf
from base import paint
from base.paint import step, normals as nrm

def lend(kit, *functions):
    """the shared functions, working for this script"""
    return [partial(f, kit) for f in functions]

rgb = lambda s: np.array([int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)])
mix = lambda a, b, t: a + (b - a) * np.asarray(t)[..., None]
def noise(kit, h, w, s): return paint.noise(kit.rng, h, w, s)
def fbm(kit, h, w, s, o=4): return paint.fbm(kit.rng, h, w, s, o)
def scratches(kit, h, w, n, L, ang, spread):
    s = np.zeros((h, w), np.float32)
    for _ in range(n): x, y, a, l = kit.rng.uniform(0, w), kit.rng.uniform(0, h), kit.rng.normal(ang, spread), kit.rng.uniform(.2, 1) * L; cv2.line(s, (int(x), int(y)), (int(x + l * np.cos(a)), int(y + l * np.sin(a))), float(kit.rng.uniform(.2, .9)), 1, cv2.LINE_AA)
    return s
def iron(kit, h, w, edge, near, tone, px):
    """forged iron: edge = mm from the rim, near = 0..1 dirt around holes and cords"""
    A = mix(np.broadcast_to(kit.IRON, (h, w, 3)), kit.IRON2, np.clip(.35 + .5 * tone + .16 * kit.fbm(h, w, 9 / px) + .05 * kit.noise(h, w, .8 / px), 0, 1))
    rust = step(.95, 2.1, kit.fbm(h, w, 6 / px) + .9 * np.exp(-np.maximum(edge, 0) / 1.4) + .9 * near - .3 * tone); A = mix(A, mix(np.broadcast_to(kit.RUST, (h, w, 3)), kit.RUST2, np.clip(.5 + .4 * kit.noise(h, w, 1.5 / px), 0, 1)), .75 * rust)
    grime = np.clip(.75 * near + .10 * step(.2, 1.6, kit.fbm(h, w, 12 / px)), 0, 1); A = mix(A, kit.SOOT, .75 * grime)
    wear = np.exp(-((edge - .9) / .55) ** 2) * step(-1.1, .6, kit.noise(h, w, 3 / px)); A = mix(A, kit.SHINE, .75 * wear * (1 - .7 * rust)); sc = kit.scratches(h, w, int(h * w * px * px / 90), 14 / px, 1.2, .8); A = mix(A, kit.SHINE, .30 * sc)
    return A, np.clip(.41 + .38 * rust + .30 * grime - .12 * wear + .04 * kit.noise(h, w, 3 / px), .2, .95), np.clip(.50 * (1 - rust) * (1 - .8 * grime), 0, 1), .10 * kit.fbm(h, w, 5 / px) + .025 * kit.noise(h, w, 1. / px) - .05 * sc
def cord(kit, X, Y, x0, y0, x1, y1, r):
    """height 0..1 and twist of a cord drawn from one point to another (mm)"""
    d = np.array([x1 - x0, y1 - y0]); L = np.hypot(*d); d = d / L; s = (X - x0) * d[0] + (Y - y0) * d[1]; t = (X - x0) * -d[1] + (Y - y0) * d[0]; q = np.clip(s, 0, L); D = np.hypot(s - q, t); return np.sqrt(np.clip(1 - (D / r) ** 2, 0, 1)), np.sin((s + np.abs(t) * 1.0) * 3.6)
def plates(kit):
    nx, ny = 6, 3; w, h = kit.CELL['plate'][2] * kit.SS // nx, kit.CELL['plate'][3] * kit.SS // ny; mw, mh = kit.PITCH * 1e3 * (1 + kit.LAP), 64.; Bo, No, Oo = [np.zeros((h * ny, w * nx, 3)) for _ in range(3)]; px = mw / w; Y, X = np.mgrid[0:h, 0:w] * [[[mh / h]], [[mw / w]]]
    for k in range(nx * ny):
        cu, cv = .18 * mw, .10 * mh; dx = np.minimum(X, mw - X); db = mh - Y; e = np.minimum(np.minimum(dx, db), (dx * cv + db * cu - cu * cv) / np.hypot(cu, cv)); e = e + .12 * kit.noise(h, w, 4 / px)
        holes = np.zeros((h, w)); co = np.zeros((h, w)); tw = np.zeros((h, w)); j = lambda: kit.rng.normal(0, .35)
        def tie(xa, ya, xb, yb, r):
            nonlocal holes, co, tw; c, t = kit.cord(X, Y, xa + j(), ya, xb + j(), yb, r); tw = np.where(c > co, t, tw); co = np.maximum(co, c)
            for x, y in ((xa, ya), (xb, yb)): holes = np.maximum(holes, 1 - step(1.0, 1.7, np.hypot(X - x, Y - y)))
        for cx in (.32, .68): tie(cx * mw, 19, cx * mw, 32, 1.55)                       # hanging cords, the row above ends at about 13 mm
        tie(.50 * mw, 48, .50 * mw, 57, 1.45)
        tie(-1, 41, .12 * mw, 42, 1.15)                          # side ties to the neighbour
        near = np.clip(1.5 * gf(np.maximum(co > .05, holes).astype(float), 1.3 / px), 0, 1); A, ro, me, bump = kit.iron(h, w, e, near * .75, np.full((h, w), kit.rng.normal(0, .55)), px)
        Hh = 1.0 * step(-.2, 1.7, e) + .9 * np.sin(np.pi * np.clip(X / mw, 0, 1)) + bump - 1.0 * holes; Hh = np.where(co > .05, Hh * .25 + .75 * gf(Hh, 2 / px) + 1.35 * co + .16 * tw * co, Hh)
        c = np.clip(co * 4, 0, 1); A = A * (1 - .8 * holes)[..., None]; A = mix(A, mix(np.broadcast_to(kit.CORD2, (h, w, 3)), kit.CORD, np.clip(.25 + .75 * co * (.65 + .35 * tw) + .1 * kit.noise(h, w, 1 / px), 0, 1)), c); ro = ro + (.9 - ro) * c; me = me * (1 - c) * (1 - holes)
        ao = np.clip(1 - .55 * near * (1 - c) - .45 * np.exp(-np.maximum(Y - 11, 0) / 3.) - .22 * np.exp(-np.maximum(mw - X - kit.LAP * mw * .8, 0) / 2.), .25, 1); A = A * (kit.AO + (1 - kit.AO) * ao)[..., None]
        s = np.s_[k // nx * h:(k // nx + 1) * h, k % nx * w:(k % nx + 1) * w]; Bo[s], No[s], Oo[s] = A, nrm(Hh, px), np.dstack([ao, ro, me])
    return Bo, No, Oo
def dome(kit):
    """4 long helmet plates; the picture keeps the plate's width everywhere, the mesh narrows it to the top"""
    w, h = 128 * kit.SS, 144 * kit.SS; px = 112 / h; T = []; Y, X = np.mgrid[0:h, 0:w].astype(float); Y *= px; u = X / w
    for k in range(4):
        e = np.minimum(u, 1 - u) * 46; riv = np.zeros((h, w)); 
        for y in (14, 38, 62, 86): riv = np.maximum(riv, np.sqrt(np.clip(1 - (((u - .115) * 46) ** 2 + (Y - y) ** 2) / 2.3 ** 2, 0, 1)))
        near = np.clip(1.3 * gf((riv > 0).astype(float), 1.6 / px) * (riv == 0), 0, 1); A, ro, me, bump = kit.iron(h, w, e, near * .7, np.full((h, w), kit.rng.normal(.15, .35)), px); ridge = np.exp(-((u - .55) / .035) ** 2)
        A = mix(A, kit.SHINE, .35 * ridge * step(-1, 1, kit.noise(h, w, 3 / px))); A = mix(A, kit.IRON2 * 1.1, .6 * (riv > 0)); Hh = 1.2 * step(-.2, 1.8, e) + bump + 1.7 * riv + 1.5 * ridge + .35 * kit.noise(h, w, 7 / px) * .5
        ao = np.clip(1 - .5 * near - .35 * np.exp(-(1 - u) * 46 / 2.5) - .45 * np.exp(-(112 - Y) / 5.), .3, 1); T.append((A * (.5 + .5 * ao)[..., None], nrm(Hh, px), np.dstack([ao, ro - .04, me])))
    return [np.concatenate(x, 1) for x in zip(*T)]
def gilt(kit, h, w, px, relief, tone=0.):
    """bronze with gold left on the high parts; relief 0..1"""
    A = mix(np.broadcast_to(kit.GOLD2, (h, w, 3)), kit.GOLD, np.clip(.25 + .75 * relief + .14 * kit.fbm(h, w, 6 / px) + tone, 0, 1)); g = step(.8, 2., kit.fbm(h, w, 5 / px) - 1.2 * relief + .6); A = mix(A, rgb('#46604e'), .45 * g); A = mix(A, rgb('#f0d08a'), .35 * step(.7, 1, relief) * step(-.6, .8, kit.noise(h, w, 2 / px)))
    return A, np.clip(.38 + .35 * g + .15 * (1 - relief), .2, .9), .5 * (1 - g), g
def band(kit):
    """black lacquered brow band: two gilt lines, a row of domed bronze studs"""
    h, w = 48 * kit.SS, 512 * kit.SS; px = 34 / h; Y, X = np.mgrid[0:h, 0:w] * px; e = np.minimum(Y, 34 - Y); p = w * px / 16; r = np.hypot((X % p) - p / 2, Y - 17); stud = np.sqrt(np.clip(1 - (r / 4.6) ** 2, 0, 1)); line = step(1., .5, np.abs(e - 5.2)); G = np.maximum(line, step(4.7, 4.3, r)); near = np.clip(gf(G, 1.2 / px) * (1 - G) * 1.4, 0, 1)
    A = mix(np.broadcast_to(rgb('#2a1a17'), (h, w, 3)), rgb('#4a2a22'), np.clip(.4 + .3 * kit.fbm(h, w, 9 / px), 0, 1)); wear = np.exp(-e / 1.0) * step(-.6, .8, kit.noise(h, w, 3 / px)); A = mix(A, kit.IRON2, .7 * wear); B, r2, m2, _ = kit.gilt(h, w, px, np.maximum(stud, .6 * line)); lost = step(1.3, 1.8, kit.fbm(h, w, 3 / px)) * line * .8; G = G * (1 - lost); ao = 1 - .5 * near
    return mix(A, B, G) * ao[..., None], nrm(2.6 * stud + .5 * line + .6 * step(-.2, 1.5, e) + .05 * kit.noise(h, w, 2 / px), px), np.dstack([ao, .38 + .25 * wear + (r2 - .38) * G, m2 * G + .3 * wear])
def leather(kit, h, w, px, edge):
    A = mix(np.broadcast_to(kit.LEATHER, (h, w, 3)), kit.LEATHER2, np.clip(.35 + .28 * kit.fbm(h, w, 10 / px) + .10 * kit.noise(h, w, .6 / px), 0, 1)); cr = np.abs(kit.noise(h, w, (1.2 / px, .5 / px))); cr = step(.10, 0, cr) * step(0, 1, kit.fbm(h, w, 8 / px)); wear = np.exp(-np.maximum(edge, 0) / 1.6) * step(-.6, .8, kit.noise(h, w, 3 / px)); A = mix(A, rgb('#a87a50'), .55 * wear); A = A * (1 - .45 * cr)[..., None]; return A, .62 + .15 * cr - .12 * wear, .9 * step(-.2, 2.4, edge) + .10 * kit.noise(h, w, .7 / px) - .35 * cr
def strap(kit): return kit.belt(False)
def belt(kit, studs=True):
    h, w = (48 if studs else 44) * kit.SS, 512 * kit.SS; mh, mw = (50., 262.) if studs else (35., 400.); Y, X = np.mgrid[0:h, 0:w] * [[[mh / h]], [[mw / w]]]; px = mw / w; e = np.minimum(Y, mh - Y); A, ro, H = kit.leather(h, w, px, e); d = np.abs(e - (5. if studs else 4.)); p = mw / round(mw / 6.55); sx = (X % p) / p; st = np.sqrt(np.clip(1 - (d / .8) ** 2, 0, 1)) * step(.10, .2, sx) * step(.80, .7, sx)
    groove = np.exp(-(d / 1.2) ** 2); A = A * (1 - .45 * groove)[..., None]; A = mix(A, rgb('#c8a878'), np.clip(st * 1.5, 0, 1)); H = H - .6 * groove + 1.1 * st; c = (X % 65.5) - 32.75; r = np.hypot(c, Y - 25); R = np.zeros((h, w)); G = step(9.6, 9.0, r) * studs; R = np.where(r < 9.6, np.maximum(np.sqrt(np.clip(1 - (r / 5.) ** 2, 0, 1)), step(1.3, .5, np.abs(r - 8))), 0)
    B, r2, m2, _ = kit.gilt(h, w, px, R); near = np.clip(gf(G, 1.4 / px) * (1 - G) * 1.5, 0, 1); ao = 1 - .5 * near; A = mix(A, B, G) * ao[..., None]; return A, nrm(H * (1 - G) + G * (1.3 + 1.3 * R), px), np.dstack([ao, ro + (r2 - ro) * G, m2 * G])
def tape(kit):
    """woven silk edging: red ground, small ochre lozenges"""
    h, w = 30 * kit.SS, 512 * kit.SS; px = 18 / h; Y, X = np.mgrid[0:h, 0:w] * px; c = (X % (px * w / 24)) - px * w / 48; z = np.abs(c) / 5.4 + np.abs(Y - 9) / 5.6; P = np.maximum(step(1.0, .9, z) * step(.62, .72, z), step(.34, .26, z)); P = np.maximum(P, step(.7, .5, np.abs(np.minimum(Y, 18 - Y) - 1.9)))
    wv = np.sin(X * 2 * np.pi / 1.1) * np.sin(Y * 2 * np.pi / 1.1); A = mix(np.broadcast_to(rgb('#8c3024'), (h, w, 3)), rgb('#c39a58'), P); A = A * (.86 + .09 * wv + .09 * kit.fbm(h, w, 6 / px))[..., None]; return A, nrm(.14 * wv + .12 * P, px), np.dstack([np.ones((h, w)), np.full((h, w), .88), np.zeros((h, w))])
def bronze(kit): h, w = 64 * kit.SS, 256 * kit.SS; px = 30 / h; Y = np.mgrid[0:h, 0:w][0] / h; R = .7 + .3 * np.sin(Y * 2 * np.pi * 4); A, ro, me, _ = kit.gilt(h, w, px, R * .8); return A, nrm(.3 * R + .05 * kit.noise(h, w, 2), px), np.dstack([np.ones((h, w)), ro, me])
def old_folds(kit, x, y, w, h, W_, H_, soft):
    """brightness of the folds (0 deep .. 1 ridge) and their slope, from a cell of the old 2048 sheet"""
    g = kit.OI['base'][y + 2:y + h - 2, x + 2:x + w - 2].mean(-1); g = gf(g, soft); lo, hi = np.percentile(g, [3, 97]); n = kit.OI['normal'][y + 2:y + h - 2, x + 2:x + w - 2, :2] * 2 - 1; n = np.dstack([gf(n[..., k], soft) for k in (0, 1)]); r = lambda a: cv2.resize(a.astype(np.float32), (W_, H_), interpolation=cv2.INTER_CUBIC); return np.clip(r((g - lo) / (hi - lo + 1e-6)), 0, 1), r(n)
def cloth(kit, h, w, mx, my, f, n, C0_, dark, pale, pitch=2.3, mud=None, holes=0):
    """plain weave of uneven hand-spun thread; mx, my = mm per pixel; mud = 0..1 map"""
    Y, X = np.mgrid[0:h, 0:w]; wob = gf(kit.rng.standard_normal((h, w)), 14); wob = wob / wob.std() * .22; i, j = X * mx / pitch + wob, Y * my / pitch + wob.T[:h, :w] if h == w else Y * my / pitch + np.roll(wob, 31, 1); ii, jj = np.floor(i).astype(int), np.floor(j).astype(int); fi, fj = i - ii, j - jj; on = (ii + jj) % 2 == 0
    R1, R2 = kit.rng.random(4096), kit.rng.random(4096); slub = lambda s: kit.noise(h, w, s); a, b = R1[ii % 4096] + .35 * slub((14, 1.5)), R2[jj % 4096] + .35 * slub((1.5, 14)); th = np.where(on, a, b); prof = np.where(on, np.sin(np.pi * fi) ** .8 * (.45 + .55 * np.sin(np.pi * fj)), np.sin(np.pi * fj) ** .8 * (.45 + .55 * np.sin(np.pi * fi)))
    s = np.array([1 / my, 1 / mx]); n1, n2 = kit.fbm(h, w, 38 * s), kit.fbm(h, w, 11 * s); A = mix(np.broadcast_to(rgb(C0_), (h, w, 3)), rgb(dark), .60 * step(.50, .0, f)); A = mix(A, rgb(pale), .75 * step(.45, 1.05, f + .20 * n2)); A = mix(A, rgb(pale), .18 * step(.1, 1.3, n1)); A = mix(A, rgb(dark), .22 * step(.2, 1.4, -n1))
    A = A * (.62 + .50 * prof + .20 * (th - .5))[..., None]; m = np.clip(.25 * step(.5, 1.5, .7 * n1 + .6 * n2) + (0 if mud is None else mud * (.65 + .4 * n2)), 0, 1); A = mix(A, rgb(kit.MUD_OF(C0_)) * (.7 + .4 * prof)[..., None], .6 * m); st = step(1.45, 1.75, kit.fbm(h, w, 17 * s)); A = mix(A, rgb('#3a2c20'), .18 * st)
    H = .42 * prof + .12 * th; N = nrm(H, (mx + my) / 2); N = np.dstack([N[..., :2] * .8 + n, N[..., 2]]); N /= np.linalg.norm(N, axis=-1, keepdims=True); ao = np.clip(.45 + .55 * step(-.1, .55, f), 0, 1); return A * (.55 + .45 * ao)[..., None], N, np.dstack([ao, np.clip(.90 - .04 * prof + .04 * m, 0, 1), np.zeros((h, w))])
def hem(kit, R, y, px, col='#8f8a78'):
    """a turned hem: a ridge and a row of running stitch, y = rows from the top of the cell"""
    A, N, O = R; h, w = A.shape[:2]; Y, X = np.mgrid[0:h, 0:w]; d = (Y - y) * px; A *= (1 - .40 * np.exp(-(d / 1.3) ** 2))[..., None]; s = step(1., .6, np.abs(d + 3)) * step(.2, .3, np.abs((X * px / 9) % 1 - .5)); A = mix(A, rgb(col), .7 * s); return A, N, O
def puttee(kit):
    f, n = kit.old_folds(1408, 1024, 640, 256, 1024, 512, .8); h, w = f.shape; Y = np.linspace(0, 1, h)[:, None] * np.ones(w); return kit.cloth(h, w, .40, .68, f, n * 1.5, '#a2917a', '#5d4e3c', '#c2b69c', 2.5, mud=step(.45, 1.1, Y + .08 * kit.fbm(h, w, 60)))
def pants(kit):
    f, n = kit.old_folds(1024, 1024, 384, 256, 1024, 384, 1.4); return kit.cloth(384, 1024, .45, .72, f, n, '#7d6f59', '#473c2e', '#9c8f78', 2.6)
def scarf(kit):
    h, w = 240, 1024; F = kit.fbm(h, w, (14, 60), 3); return kit.cloth(h, w, .5, .6, np.clip(.6 + .28 * F, 0, 1), np.dstack([-np.gradient(F, axis=1), np.gradient(F, axis=0)]) * 4, '#84402f', '#54221a', '#a06a55')
def trim(kit): h, w = 152, 1024; R = kit.cloth(h, w, .33, .36, np.full((h, w), .6), np.zeros((h, w, 2)), '#7b3a2d', '#54221a', '#9c6250'); return kit.hem(kit.hem(R, 12, .36, '#c09a5a'), h - 12, .36, '#c09a5a')
def shoe(kit):
    h, w = 512, 1024; px = .35; A, ro, H = kit.leather(h, w, px, np.full((h, w), 9.)); A = mix(A * .55, rgb('#40352b'), .6); d = step(.2, 1.6, kit.fbm(h, w, 30 / px)); A = mix(A, rgb('#85704f'), .5 * d); return A, nrm(H, px), np.dstack([np.ones((h, w)), np.clip(ro + .15 + .1 * d, 0, 1), np.zeros((h, w))])
