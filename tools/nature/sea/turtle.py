#!/usr/bin/env python3
"""Green sea turtle (Chelonia mydas), grown: shell 1 m, bones and the clips swim, graze, breathe (#455). Written from scratch, CC0.
  python3 tools/nature/sea/turtle.py [folder]      -> green_turtle.glb, green_turtle_far.glb    (needs bpy, numpy, scipy, Pillow)
Nose +z, back +y, the middle of the shell at the origin: it swims, so it does not stand on y = 0. One mesh, one material; the rest pose has the flippers spread,
so a game that only reads the mesh can beat them in a shader (partmoor `shoal`, createManta with `rigid`)."""
import math, os, sys
import numpy as np
from scipy.interpolate import CubicSpline
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *                                        # noqa: F401,F403

rng = np.random.default_rng(455)
TAU = 2 * np.pi
# ---------------------------------------------------------------- the shell, seen from above ----
HALF = np.array([(0, .452), (.075, .462), (.165, .440), (.255, .375), (.330, .265), (.375, .130), (.388, -.010), (.372, -.150), (.326, -.285), (.252, -.400), (.160, -.487), (.072, -.536), (0, -.545)])
MID = np.array([0, .02])                                 # the top of the dome, a little before the middle
def _rim():
    P = np.concatenate([HALF, (HALF * [-1, 1])[-2:0:-1]]); a = np.unwrap(np.arctan2(P[:, 0], P[:, 1] - MID[1])); r = np.hypot(P[:, 0], P[:, 1] - MID[1]); return CubicSpline(np.r_[a, a[0] + TAU], np.r_[r, r[0]], bc_type='periodic')
RIM = _rim()
def polar(x, z):
    """(angle from the nose, part of the way to the rim)"""
    a = np.mod(np.arctan2(x, z - MID[1]), TAU); return a, np.hypot(x, z - MID[1]) / RIM(a)
def rim_y(a):                                            # the edge sweeps up over the neck and the tail
    return -.030 + .022 * np.cos(a) ** 2 + .006 * np.cos(a)
NOTCH = [TAU * k / 24 for k in range(24)]
def edge(a):
    """the rim with the small steps of the plates at the back"""
    back = step(.2, -.7, np.cos(a)); k = np.mod(a * 12 / np.pi, 1); return RIM(a) * (1 + .010 * back * (np.abs(k - .5) * 2 - .6))
TOP = .225
def dome(q, a, z):
    q = np.clip(q, 0, 1); y = (1 - q ** 2.35) ** .80; lip = .012 * step(.80, .97, q) * (1 - step(.985, 1, q)); keel = .007 * np.exp(-((np.sin(a) * q) / .22) ** 2) * (1 - q)
    return -.019 + (rim_y(a) + .019) * q ** 2 + TOP * y * (1 - .16 * step(.1, -.55, z)) + lip + keel
def over(x, z):
    a, q = polar(x, z); return np.stack([x, dome(q, a, z), z], -1)
def shell_at(u, v):
    a = u * TAU; q = np.clip(v, 0, 1) ** .8; r = q * edge(a); x, z = r * np.sin(a), MID[1] + r * np.cos(a); return np.stack([x, dome(q, a, z), z], -1)
# the underside: a short lip, the wall the limbs come out of, the flat plastron
LOW = curve([0, .35, .62, .76, .86, .93, 1.0001], [-.150, -.148, -.136, -.108, -.060, -.042, -.0])
def under_y(q, a):
    q = np.clip(q, 0, 1); return LOW(q) * (1 + 0 * a) + rim_y(a) * step(.72, .95, q) + .0
def under(x, z):
    a, q = polar(x, z); return np.stack([x, under_y(q, a), z], -1)
def belly_at(u, v):
    a = u * TAU; q = np.clip(v, 0, 1) ** .9; r = q * edge(a); x, z = r * np.sin(a), MID[1] + r * np.cos(a); return np.stack([x, under_y(q, a), z], -1)

IN = .855                                                # inside this part of the way lie the big plates, outside the ring of small ones
def on_ring(a, q=IN): r = RIM(a) * q; return np.array([r * np.sin(a), MID[1] + r * np.cos(a)])
def seams():
    """lines between the plates: pairs of points (x, z)"""
    zs = [.232, .062, -.122, -.300]; narrow = [.078, .080, .072, .060]; S = []
    wide = [(.150, .150), (.152, -.028), (.136, -.212), (.100, -.372)]; side = lambda p: [(p[0], p[1]), (-p[0], p[1])]
    def both(a, b): S.append((a, b)); S.append(((-a[0], a[1]), (-b[0], b[1])))
    for z, w in zip(zs, narrow): S.append(((-w, z), (w, z)))
    both(tuple(on_ring(.36)), (narrow[0], zs[0]))
    for k in range(4):
        both((narrow[k], zs[k]), wide[k])
        if k < 3: both(wide[k], (narrow[k + 1], zs[k + 1]))
    both(wide[3], tuple(on_ring(math.pi - .22)))
    for k, a in enumerate([1.16, 1.76, 2.24, 2.64]): both(wide[k], tuple(on_ring(a)))
    return np.array(S)
SEAMS = seams()
TICKS = np.array([.20, .52, .80, 1.06, 1.32, 1.57, 1.81, 2.05, 2.29, 2.53, 2.77, 2.98])      # where the ring's plates meet, from the nose to the tail, each side
def to_lines(x, z, S):
    p = np.stack([x, z], -1); best = np.full(x.shape, 9.)
    for a, b in S: d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); best = np.minimum(best, np.linalg.norm(p - a - t[..., None] * d, axis=-1))
    return best
def _plates():
    """number of the big plate at every centimetre fifth: what the seams fence in"""
    from scipy import ndimage
    X, Zz = np.meshgrid(np.arange(-.42, .42, .002), np.arange(-.58, .50, .002)); a, q = polar(X, Zz); free = (to_lines(X, Zz, SEAMS) > .0022) & (q < IN); L = ndimage.label(free)[0]; i = ndimage.distance_transform_edt(L == 0, return_distances=False, return_indices=True); L = L[tuple(i)]
    C = np.array([(0, 0)] + [(X[L == k].mean(), Zz[L == k].mean()) for k in range(1, L.max() + 1)]); return L, C
PLATES, CENTRES = _plates()
def plate_at(x, z): return PLATES[np.clip(((z + .58) / .002).round().astype(int), 0, PLATES.shape[0] - 1), np.clip(((x + .42) / .002).round().astype(int), 0, PLATES.shape[1] - 1)]

def paint_shell(P, N, u, v):
    x, z = P[..., 0], P[..., 2]; Q = np.stack([x, 0 * x, z], -1); wob = np.stack([noise(Q, .05, 3), noise(Q, .05, 4)], -1) * .0035; xw, zw = x + wob[..., 0], z + wob[..., 1]
    a, q = polar(xw, zw); m = np.minimum(a, TAU - a); inner = q < IN
    d_in = np.minimum(to_lines(xw, zw, SEAMS), np.abs(q - IN) * RIM(a)); tick = np.abs(m[..., None] - TICKS).min(-1) * RIM(a) * q; d_out = np.minimum(np.abs(q - IN) * RIM(a), tick); d = np.where(inner, d_in, d_out)
    # which plate: the big ones by their centres, the small ones by the tick they lie between
    big = plate_at(xw, zw); small = np.searchsorted(TICKS, m) + 20 + 20 * (xw < 0); plate = np.where(inner, big, small)
    c = np.where(inner[..., None], CENTRES[big] + np.array([0, -.030]), np.stack([np.sin(a) * RIM(a) * 1.02, MID[1] + np.cos(a) * RIM(a) * 1.02], -1))
    dx, dz = xw - c[..., 0], zw - c[..., 1]; ang = np.arctan2(dx, dz); far = np.hypot(dx, dz)
    # rays that run out from one point of every plate: the mark of this turtle
    R = np.stack([np.cos(ang) * 1.0, np.sin(ang) * 1.0, plate * 7.3 + 0 * ang], -1); ray = noise(R, [.20, .20, 1], 11) * .6 + noise(R + far[..., None] * .8, [.085, .085, 1], 12) * .55 + noise(np.concatenate([R[..., :2] * 1, (plate * 7.3 + far * 14)[..., None]], -1), [.11, .11, 1], 13) * .35
    blot = fbm(Q, .11, 21); fine = fbm(Q, .018, 22, 3); tint = _pick(plate, 5)
    dark, brown, olive, tan = rgb('#2b2312'), rgb('#6e4a20'), rgb('#857136'), rgb('#cfa557')
    col = mix(mix(brown, olive, np.clip(.5 + tint * .5 + blot * .55, 0, 1)), dark, step(.0, .75, ray * step(0, .06, far) + .25 * blot) * .74); col = mix(col, tan, step(.12, .85, -ray * step(0, .06, far) + .1 * fine) * .62)
    col = mix(col, rgb('#4c5326'), step(.25, .9, fbm(Q, .16, 31)) * .4)                         # a breath of algae
    col = col * (1 + .13 * fine + .05 * blot)[..., None]
    col = mix(col, dark, np.exp(-(d / .009) ** 2) * .55); col = mix(col, rgb('#b9a871'), np.exp(-(d / .0021) ** 2) * .62)
    col = mix(col, tan, step(.985, 1.0, q) * .55); col = mix(col, col * .8, step(.5, 0, q) * .25)
    rings = np.sin(far * 330 + noise(Q, .03, 41) * 2.2) * .5 + .5                                 # growth rings near the seams
    H = .0042 * step(0, .012, d) + .0006 * rings * step(.055, .008, d) + .0011 * fine + .0006 * ray
    return col, H
def _pick(i, seed):
    return _h(np.stack([np.asarray(i, np.int64)] * 3, -1), seed) * 2 - 1
from kit import _hash as _h                              # noqa: E402

PL = np.array([.30, .115, -.065, -.245, -.385])          # seams across the plastron
def paint_belly(P, N, u, v):
    x, z = P[..., 0], P[..., 2]; Q = np.stack([x, 0 * x, z], -1); a, q = polar(x, z); w = noise(Q, .05, 7) * .004
    d = np.minimum(np.abs(x + w), np.abs((z + w)[..., None] - PL - .12 * np.abs(x)[..., None] * np.sign(PL)).min(-1)); d = np.minimum(d, np.abs(q - .60) * .36)
    cream, warm = rgb('#e6dcae'), rgb('#cdb77a'); n = fbm(Q, .12, 5); f = fbm(Q, .016, 6, 3); col = mix(cream, warm, np.clip(.38 + n * .6, 0, 1)) * (1 + .05 * f)[..., None]
    flat = step(.80, .70, q); col = mix(col, rgb('#9c8a55'), np.exp(-(d / .0035) ** 2) * .55 * flat)
    soft = step(.72, .80, q) * step(.97, .92, q); col = mix(col, mix(rgb('#b5a77c'), rgb('#6d6447'), np.clip(.5 + fbm(Q, .03, 8) * .7, 0, 1)), soft * .85); col = mix(col, rgb('#b59a58'), step(.93, .97, q) * .8)
    tick = np.abs(np.minimum(a, TAU - a)[..., None] - TICKS).min(-1) * RIM(a); col = mix(col, rgb('#6b5a33'), np.exp(-(tick / .004) ** 2) * step(.93, .97, q) * .6)
    return col, .0016 * step(0, .007, d) * flat + .0008 * f + .0016 * fbm(Q, .022, 9) * soft

# ---------------------------------------------------------------- skin: dark scales with pale borders, pale below ----
PALE, SCALE, SCALE2, EDGE = rgb('#d9cb98'), rgb('#46311a'), rgb('#75502a'), rgb('#e6d193')
def scaly(P, seeds, top, seed, border=.0016, pale=PALE):
    """colour and relief of scaled skin; top 0..1: how dark it is"""
    i, d1, e = cells(P + np.stack([noise(P, .012, seed + k) for k in range(3)], -1) * .0011, seeds); t = _pick(i, seed); n = fbm(P, .05, seed + 5); f = fbm(P, .006, seed + 6, 3)
    dark = mix(SCALE, SCALE2, np.clip(.45 + .5 * t + .35 * n, 0, 1)) * (1 + .14 * f)[..., None]; low = pale * (1 + .05 * f + .06 * n)[..., None]; k = np.clip(top + .22 * t * (top > .03) * (top < .97), 0, 1)
    col = mix(low, dark, k); w = border * (1 + .35 * n); line = step(w * 1.7, w * .45, e); col = mix(col, mix(rgb('#b3a06b'), EDGE, k), line * (.35 + .55 * k))
    return col, .0011 * step(0, border * 3.0, e) + .00025 * f

# the head and neck: sections along z — middle height, half width, height above, height below
Z = [.250, .330, .400, .455, .500, .535, .565, .592, .615, .635, .650, .6585, .6605]
HY = curve(Z, [-.030, -.022, -.008, .004, .012, .016, .017, .014, .008, .000, -.008, -.0135, -.015])
HW = curve(Z, [.108, .090, .072, .062, .0615, .0700, .0735, .0690, .0590, .0450, .0300, .0125, 0])
HT = curve(Z, [.080, .072, .060, .053, .0515, .0550, .0560, .0530, .0470, .0380, .0265, .0120, 0])
HB = curve(Z, [.080, .074, .066, .059, .0530, .0480, .0420, .0330, .0270, .0235, .0200, .0100, 0])   # without the lower jaw
EYE = np.array([.0560, .0285, .6000]); EYE_R = .0150
def head_at(u, v):
    z = Z[0] + (Z[-1] - Z[0]) * np.clip(v, 0, 1); a = u * TAU; s, c = np.sin(a), np.cos(a); w, t, b = HW(z), HT(z), HB(z); p = 2 / 2.35
    k = step(.55, .575, z); p = np.where(c > 0, p, p + (2 / 4.5 - p) * k); x = w * np.sign(s) * np.abs(s) ** p; y = np.where(c > 0, t, b) * np.sign(c) * np.abs(c) ** p; P = np.stack([x, HY(z) + y, z], -1)
    fold = step(.44, .36, z) * .0035 * np.sin(z * 210 + 3 * np.cos(a * 2)) * (1 - .4 * np.abs(c))                                                  # loose skin of the neck
    r = np.stack([x, y, 0 * x], -1); P = P + unit(r) * fold[..., None]
    for sx in (1, -1):                                   # brow and lid round the eye, cheek behind it
        d = np.linalg.norm(P - EYE * [sx, 1, 1], axis=-1); P = P + unit(r) * (.0042 * np.exp(-((d - .0180) / .0055) ** 2) - .0030 * np.exp(-(d / .0100) ** 2))[..., None]
    return P
def head_seeds():
    """the plates of the head by hand on top, grown elsewhere; the single pair between nose and eyes is what tells a green turtle"""
    S = [(.014, .633), (.000, .603), (.022, .592), (.000, .571), (.025, .565), (.016, .536), (.040, .541), (.052, .573), (.000, .506), (.034, .512)]
    T = []
    for x, z in S:
        for s in ((1, -1) if x else (1,)): T.append((s * x, float(HY(z) + HT(z) * (1 - (abs(x) / HW(z)) ** 2.35) ** (1 / 2.35)), z))
    U, V = np.meshgrid(np.linspace(0, 1, 240), np.linspace(0, 1, 300)); P = head_at(U, V).reshape(-1, 3); T = np.array(T); free = (np.linalg.norm(P[:, None] - T, axis=-1).min(1) > .0175) & (P[:, 2] < .655)
    for sx in (1, -1): free &= np.linalg.norm(P - EYE * [sx, 1, 1], axis=-1) > .012
    P = P[free]; gap = np.where(P[:, 2] > .52, .0190, np.where(P[:, 2] > .46, .0135, .0105)); return np.concatenate([T, scatter(P, gap, rng, 2500)])
HEAD_SEEDS = head_seeds()
def paint_head(P, N, u, v):
    y = P[..., 1] - HY(P[..., 2]); z = P[..., 2]; top = step(-.030, .006, y) * .96; neck = step(.50, .42, z); top = top * (1 - .45 * neck)
    col, H = scaly(P, HEAD_SEEDS, top, 61, .0017); soft = step(.47, .40, z); n = fbm(P, .035, 62); w = np.sin(z * 420 + 6 * n) * .5 + .5
    col = mix(col, mix(rgb('#a89a6c'), rgb('#6a6041'), np.clip(.35 + .5 * step(-.02, .05, y) + .4 * n, 0, 1)) * (1 - .18 * w)[..., None], soft * .8); H = H * (1 - .7 * soft) + soft * .0016 * w
    beak = step(.632, .648, z + .25 * y) ; f = fbm(P, [.004, .03, .004], 63, 3); col = mix(col, mix(rgb('#b59a5c'), rgb('#6a5128'), np.clip(.5 + .8 * f + 12 * y, 0, 1)), beak * .9); H = H * (1 - beak) + beak * .0004 * f
    for sx in (1, -1):
        d = np.linalg.norm(P - EYE * [sx, 1, 1], axis=-1); col = mix(col, rgb('#1d160c'), step(.0148, .0118, d)); col = mix(col, rgb('#9a8350'), np.exp(-((d - .0195) / .0026) ** 2) * .55)
        nose = np.linalg.norm(P - np.array([sx * .0085, .0045, .6525]), axis=-1); col = mix(col, rgb('#120d06'), step(.0036, .0018, nose)); H = H - .0025 * step(.0042, .0018, nose)
    mouth = P[..., 1] - JAW_LINE(z); inside = step(.0015, -.0025, mouth) * step(.572, .580, z); col = mix(col, rgb('#4f2f24'), inside * .95)
    return col, H
JAW_LINE = curve([.25, .55, .575, .60, .63, .650, .66], [-.030, -.020, -.0185, -.0190, -.0215, -.0235, -.024])
# the lower jaw, its own piece: the beak really opens
JZ = [.548, .565, .585, .605, .625, .640, .6485, .6505]
JW = curve(JZ, [.030, .0610, .0630, .0550, .0410, .0265, .0110, 0]); JB = curve(JZ, [.006, .0200, .0235, .0225, .0190, .0140, .0070, 0])
def jaw_at(u, v):
    z = JZ[0] + (JZ[-1] - JZ[0]) * np.clip(v, 0, 1); a = u * TAU; s, c = np.sin(a), np.cos(a); p = 2 / 2.5; y = np.where(c > 0, .25, 1) * JB(z) * np.sign(c) * np.abs(c) ** p
    return np.stack([JW(z) * np.sign(s) * np.abs(s) ** p, JAW_LINE(z) + y, z], -1)
JAW_SEEDS = None
def paint_jaw(P, N, u, v):
    global JAW_SEEDS
    if JAW_SEEDS is None: JAW_SEEDS = scatter(P, .0150, np.random.default_rng(3))
    col, H = scaly(P, JAW_SEEDS, 0 * P[..., 0] + .10, 71, .0015); beak = step(.612, .632, P[..., 2]); f = fbm(P, .006, 72, 3); col = mix(col, rgb('#a98c50') * (1 + .2 * f)[..., None], beak * .9)
    up = step(.35, .15, np.abs(np.mod(u + .5, 1) - .5) * 2); col = mix(col, rgb('#7c4b3c'), up * step(.642, .625, P[..., 2])); return col, H
def eye_at(u, v):
    a, b = u * TAU, np.clip(v, 0, 1) * np.pi * .62; d = unit(np.array([.90, .12, .36])); t = unit(np.cross([0, 1, 0], d)); k = np.cross(d, t); R = EYE_R * .93
    return EYE - d * .0052 + R * (np.cos(b)[..., None] * d + np.sin(b)[..., None] * (np.cos(a)[..., None] * t + np.sin(a)[..., None] * k))
def paint_eye(P, N, u, v):
    f = noise(np.stack([np.cos(u * TAU), np.sin(u * TAU), 0 * u], -1), .12, 3); col = mix(rgb('#0d0a07'), rgb('#3f2d16') * (1 + .3 * f)[..., None], step(.20, .30, v)); col = mix(col, rgb('#15100a'), step(.46, .56, v))
    shine = np.hypot(v * np.cos(u * TAU) + .05, v * np.sin(u * TAU) - .17); return mix(col, rgb('#cfd6d2'), step(.055, .025, shine) * .9), 0 * u

# ---------------------------------------------------------------- flippers ----
class Limb:
    """A flat limb: front edge and back edge as points (x, z), how thick, how high, and the scales on it. u runs round it (front edge, top, back edge, below), v from the root to the tip"""
    def __init__(self, lead, trail, thick, rise, seed, gap):
        t = np.linspace(0, 1, len(lead)); L, T = np.array(lead), np.array(trail); self.L, self.T = CubicSpline(t, L), CubicSpline(t, T); k = np.linspace(0, 1, len(thick)); self.thick, self.rise = curve(k, thick), curve(np.linspace(0, 1, len(rise)), rise); self.seed = seed
        U, V = np.meshgrid(np.linspace(0, 1, 200), np.linspace(0, 1, 240)); P = self.at(U, V); c = self.across(U); g = gap * (1 + .9 * np.exp(-(c / .16) ** 2) - .25 * step(.5, 1, c)); self.seeds = scatter(P, g, np.random.default_rng(seed), 1500)
    @staticmethod
    def across(u): return (1 - np.cos(u * TAU)) / 2      # 0 at the front edge, 1 at the back edge
    def at(self, u, v):
        v = np.clip(v, 0, 1); s = np.sin(np.clip(v, 0, 1) * np.pi / 2) ** 1.0; end = np.sqrt(np.clip(1 - np.clip((s - .90) / .10, 0, 1) ** 2, 0, 1)); L, T = self.L(s), self.T(s); mid = L * .45 + T * .55; L, T = mid + (L - mid) * end[..., None], mid + (T - mid) * end[..., None]
        c = self.across(u); M = L + (T - L) * c[..., None]; prof = 1.9 * np.sqrt(np.clip(c, 0, 1)) * (1 - c) ** .85 + .10 * np.sqrt(np.clip(c * (1 - c), 0, 1)) * 2; y = self.thick(s) * prof * np.sign(np.sin(u * TAU)) * (.35 + .65 * end)
        return np.stack([M[..., 0], self.rise(s) + y - .010 * c ** 2 * s, M[..., 1]], -1)
    def paint(self, P, N, u, v):
        up = step(-.25, .35, np.sin(u * TAU)); c = self.across(u); n = fbm(P, .05, self.seed + 1); tip = step(.62, .95, v); top = np.clip(up * .97 + (1 - up) * np.clip(tip * .8 + .35 * step(.25, .0, c), 0, 1) * step(-.2, .3, n + tip * .5), 0, 1); root = step(.20, .02, v)
        col, H = scaly(P, self.seeds, top * (1 - .5 * root), self.seed, .0019); w = fbm(P, .014, self.seed + 3, 3); col = mix(col, mix(rgb('#a5976a'), rgb('#6e6344'), np.clip(.5 + w * .8, 0, 1)), root * .7)
        return mix(col, rgb('#c9b77f'), step(.965, 1, c) * .6), H
# the left ones; +x is the animal's left
FRONT = Limb([(.190, .345), (.300, .372), (.410, .362), (.510, .310), (.590, .225), (.645, .120), (.680, .005)], [(.190, .150), (.300, .190), (.395, .205), (.470, .178), (.540, .118), (.610, .050), (.672, -.012)], [.036, .034, .028, .021, .015, .010, .006], [-.055, -.066, -.088, -.118, -.150, -.172], 81, .0200)
REAR = Limb([(.110, -.345), (.190, -.400), (.258, -.462), (.300, -.535), (.306, -.605), (.282, -.655)], [(.030, -.440), (.085, -.480), (.130, -.530), (.170, -.590), (.212, -.640), (.262, -.668)], [.030, .028, .021, .014, .009, .006], [-.070, -.078, -.092, -.108, -.120], 91, .0175)
TZ = [-.430, -.500, -.560, -.600, -.6085]; TW = curve(TZ[::-1], [.052, .040, .022, .008, 0][::-1])
def tail_at(u, v):
    z = TZ[0] + (TZ[-1] - TZ[0]) * np.clip(v, 0, 1); a = u * TAU; return np.stack([TW(z) * np.sin(a), -.082 - .10 * (v ** 2) * .25 + TW(z) * .8 * np.cos(a), z], -1)
def paint_tail(P, N, u, v):
    s = scatter(P[::3, ::3], .0125, np.random.default_rng(5)); return scaly(P, s, step(-.3, .5, np.cos(u * TAU)) * .8, 95, .0014)

S = 1024
box = lambda x, y, w, h: (x / S, y / S, w / S, h / S)
FL = (-.40, .40, -.556, .474)
SHELL = Sheet('shell', shell_at, box(4, 4, 512, 660), paint_shell, FL, over, -1)
BELLY = Sheet('belly', belly_at, box(4, 674, 268, 345), paint_belly, FL, under, 1)
HEAD = Sheet('head', head_at, box(528, 8, 488, 356), paint_head, out=-1)
JAW = Sheet('jaw', jaw_at, box(284, 900, 210, 112), paint_jaw, out=-1)
EYES = Sheet('eye', eye_at, box(510, 916, 96, 96), paint_eye, out=-1)
ARM = Sheet('front', FRONT.at, box(528, 378, 488, 380), FRONT.paint, out=-1)
LEG = Sheet('rear', REAR.at, box(284, 674, 236, 214), REAR.paint, out=-1)
TAIL = Sheet('tail', tail_at, box(624, 776, 180, 110), paint_tail, out=1)

def steps(n, a=0, b=1): return np.linspace(a, b, n + 1)
def pieces(far):
    k = (lambda n, f: f) if far else (lambda n, f: n); q = (lambda a: np.sort(np.unique(np.r_[a])))
    hv = (np.array([.25, .36, .44, .50, .56, .60, .635, .655, .6605]) if far else np.array([.25, .29, .33, .37, .41, .45, .48, .51, .537, .560, .578, .590, .600, .610, .624, .640, .652, .6605])); hv = (hv - Z[0]) / (Z[-1] - Z[0])
    # columns crowd where the eyes sit
    hu = steps(10) if far else q(np.r_[steps(16), .155, .215, .845, .785])
    out = [SHELL.grid(steps(k(40, 24)), np.array([0, .3, .6, .82, .94, 1]) if far else np.array([0, .18, .36, .53, .68, .80, .88, .94, .98, 1])), BELLY.grid(steps(k(40, 24)), np.array([0, .5, .78, .93, 1]) if far else np.array([0, .45, .68, .80, .91, 1])),
           HEAD.grid(hu, hv), JAW.grid(steps(k(12, 6)), steps(k(6, 3))), TAIL.grid(steps(k(8, 5)), steps(k(5, 2)))]
    e = EYES.grid(steps(k(10, 6)), steps(k(3, 2))); out += [e, mirrored(e)]
    # round a flipper: close together at the thick front edge
    fu = np.array([0, .08, .2, .34, .5, .66, .8, .92, 1]) if far else np.array([0, .045, .11, .19, .30, .41, .5, .59, .70, .81, .89, .955, 1])
    for L, n in ((ARM, k(14, 7)), (LEG, k(8, 4))): g = L.grid(fu, steps(n)); out += [g, mirrored(g)]
    return out

# ---------------------------------------------------------------- bones ----
# name, parent, where (rest pose has no turns)
BONES = [('root', None, (0, 0, 0)), ('neck', 'root', (0, -.02, .34)), ('head', 'neck', (0, .005, .49)), ('jaw', 'head', (0, -.018, .553)), ('tail', 'root', (0, -.08, -.45)),
         ('arm_l', 'root', (.225, -.058, .262)), ('hand_l', 'arm_l', (.430, -.092, .275)), ('tip_l', 'hand_l', (.575, -.135, .170)), ('arm_r', 'root', (-.225, -.058, .262)), ('hand_r', 'arm_r', (-.430, -.092, .275)), ('tip_r', 'hand_r', (-.575, -.135, .170)),
         ('leg_l', 'root', (.100, -.074, -.410)), ('foot_l', 'leg_l', (.195, -.092, -.505)), ('leg_r', 'root', (-.100, -.074, -.410)), ('foot_r', 'leg_r', (-.195, -.092, -.505))]
ID = {b[0]: i for i, b in enumerate(BONES)}
def weights(g):
    P, n = g['P'], len(g['P']); W = np.zeros((n, len(BONES))); side = '_r' if g.get('side') == -1 else '_l'; s = g['sheet']
    def chain(t, names, at, soft):                       # along t: names[0] before at[0], then names[1] ...
        w = np.ones(n)
        for k, a in enumerate(at): f = step(a - soft, a + soft, t); W[:, ID[names[k]]] += w * (1 - f); w = w * f
        W[:, ID[names[-1]]] += w
    if s in ('shell', 'belly'): W[:, 0] = 1
    elif s == 'head': chain(P[:, 2], ['root', 'neck', 'head'], [.335, .485], .045)
    elif s == 'eye': W[:, ID['head']] = 1
    elif s == 'jaw': chain(P[:, 2], ['head', 'jaw'], [.556], .008)
    elif s == 'tail': chain(-P[:, 2], ['root', 'tail'], [.47], .03)
    elif s == 'front': x = np.abs(P[:, 0]) + .35 * (.27 - P[:, 2]) * step(.35, .5, np.abs(P[:, 0])); chain(x, ['root', 'arm' + side, 'hand' + side, 'tip' + side], [.222, .435, .60], .05)
    else: d = np.hypot(np.abs(P[:, 0]) - .05, P[:, 2] + .36); chain(d, ['root', 'leg' + side, 'foot' + side], [.07, .20], .04)
    return W

def quat(x=0, y=0, z=0):
    """turns in degrees about x, then y, then z of the parent: x > 0 nose down, y > 0 nose to the left, z > 0 left side up"""
    a = np.radians([x, y, z]) / 2; (sx, sy, sz), (cx, cy, cz) = np.sin(a), np.cos(a); return np.array([sx * cy * cz - cx * sy * sz, cx * sy * cz + sx * cy * sz, cx * cy * sz - sx * sy * cz, cx * cy * cz + sx * sy * sz])
def both(pose, name, x=0, y=0, z=0):
    pose[name + '_l'] = quat(x, y, z); pose[name + '_r'] = quat(x, -y, -z)
def beat(pose, p, big, lift=0, sweep=0):
    """one stroke of the front flippers, p in turns: down and back with the front edge low, up again with it high; the outer parts come later"""
    a = TAU * p; w = lambda d: math.cos(a - d); r = lambda d: math.sin(a - d)          # w 1 = up; going down while r > 0
    both(pose, 'arm', x=14 * big * r(0), y=sweep + 13 * big * r(.5), z=lift + 30 * big * w(0)); both(pose, 'hand', x=12 * big * r(.45), y=7 * big * r(.9), z=17 * big * w(.65)); both(pose, 'tip', x=6 * big * r(.9), z=16 * big * w(1.15))
def paddle(pose, p, big):
    a = TAU * p; both(pose, 'leg', y=7 * big * math.sin(a), z=9 * big * math.cos(a)); both(pose, 'foot', z=11 * big * math.cos(a - .8)); pose['tail'] = quat(0, 4 * big * math.sin(a), 0)
def ease(t, *marks):
    """value over time through (time, value) pairs, soft at each"""
    T, Y = zip(*marks); return float(PchipInterpolator(T, Y)(np.clip(t, T[0], T[-1])))
def swim(t):                                              # 4 s round: one stroke, a long glide in it
    p = t / 4; q = p + .06 * math.sin(TAU * p); o = {}; beat(o, q, 1); paddle(o, p + .3, .8); s = math.sin(TAU * p)
    o['root'] = quat(2.2 * math.sin(TAU * p + .6)); o['move'] = (0, .022 * -math.cos(TAU * p - .5), .018 * s); o['neck'] = quat(-2.2 * math.sin(TAU * p + .4)); o['head'] = quat(-1.6 * math.sin(TAU * p + .1), 3 * math.sin(TAU * p)); return o
def graze(t):                                             # 6 s round: nose down, three bites, each with a tug
    o = {}; bite = sum(math.exp(-((t - b) / .17) ** 2) for b in (1.4, 2.9, 4.4)); shut = sum(math.exp(-((t - b - .42) / .22) ** 2) for b in (1.4, 2.9, 4.4)); look = ease(t, (0, 0), (1.4, 5), (2.9, -6), (4.4, 4), (6, 0)); s = math.sin(TAU * t / 6)
    o['root'] = quat(17 + 1.2 * s, .6 * look); o['move'] = (0, .010 * s - .012 * shut, .012 * bite - .016 * shut); o['neck'] = quat(20 + 9 * bite - 10 * shut, .7 * look); o['head'] = quat(14 + 6 * bite - 12 * shut, look, 1.2 * look); o['jaw'] = quat(21 * bite)
    beat(o, t / 6, .22, 4, -16); paddle(o, t / 3, .55); return o
def breathe(t):                                           # 6 s round: rises, head out, one breath, down again
    up = ease(t, (0, 0), (1.9, 1), (3.5, 1), (5.4, 0), (6, 0)); gasp = ease(t, (0, 0), (2.1, 0), (2.5, 1), (2.95, .9), (3.3, 0), (6, 0)); o = {}
    o['root'] = quat(-19 * up + 1.5 * math.sin(TAU * t / 3)); o['move'] = (0, .05 * up + .008 * math.sin(TAU * t / 3), 0); o['neck'] = quat(-17 * up); o['head'] = quat(2 * up - 9 * gasp); o['jaw'] = quat(17 * gasp)
    beat(o, t / 3, .55 - .25 * up, 3 * up, 5 * up); paddle(o, t / 3 + .2, 1); return o
CLIPS = [('swim', swim, 4, 24), ('graze', graze, 6, 42), ('breathe', breathe, 6, 30)]

def save(path, ps, colour, normal):
    f = write(None, 'green_turtle', 'turtle_skin', ps, colour, normal, rough=.55, tone=lambda g, ao: np.repeat((.45 + .55 * ao)[:, None], 3, 1)); j = f.j
    W = np.concatenate([weights(g) for g in ps]); top = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, top, 1); w /= w.sum(1, keepdims=True); b = np.floor(w * 255).astype(int); b[:, 0] += 255 - b.sum(1); top = np.where(b > 0, top, 0)
    at = j['meshes'][0]['primitives'][0]['attributes']; at['JOINTS_0'] = f.put(top.astype('u1')); at['WEIGHTS_0'] = f.put(b.astype('u1'), norm=True)
    where = np.array([b[2] for b in BONES], float); inv = np.tile(np.eye(4), (len(BONES), 1, 1)); inv[:, :3, 3] = -where; n0 = 1
    j['nodes'] = [{'mesh': 0, 'name': 'green_turtle', 'skin': 0}]
    for i, (n, p, _) in enumerate(BONES): j['nodes'].append({'name': n, 'translation': [round(float(x), 5) for x in (where[i] - (where[ID[p]] if p else 0))], **({'children': c} if (c := [n0 + ID[b[0]] for b in BONES if b[1] == n]) else {})})
    j['scenes'] = [{'nodes': [0, n0]}]; j['skins'] = [{'name': 'turtle', 'skeleton': n0, 'joints': [n0 + i for i in range(len(BONES))], 'inverseBindMatrices': f.put(inv.transpose(0, 2, 1).reshape(-1, 16).astype('<f4'), None)}]; j['animations'] = []
    for name, pose, length, keys in CLIPS:
        T = np.linspace(0, length, keys + 1); O = [pose(t) for t in T]; O[-1] = O[0]; time = f.put(T.astype('<f4'), None, bounds=True); ch, sa = [], []
        for b in ID:
            if b not in O[0]: continue
            q = np.array([o[b] for o in O]); q[1:] *= np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1))[:, None]; sa.append({'input': time, 'output': f.put((q * 32767).round().astype('<i2'), None, norm=True), 'interpolation': 'LINEAR'}); ch.append({'sampler': len(sa) - 1, 'target': {'node': n0 + ID[b], 'path': 'rotation'}})
        sa.append({'input': time, 'output': f.put(np.array([o['move'] for o in O], '<f4'), None), 'interpolation': 'LINEAR'}); ch.append({'sampler': len(sa) - 1, 'target': {'node': n0, 'path': 'translation'}}); j['animations'].append({'name': name, 'channels': ch, 'samplers': sa})
    f.save(path); P = np.concatenate([g['P'] for g in ps]); print(f"{os.path.basename(path)}: {sum(len(g['F']) for g in ps)} triangles, {len(P)} corners, {os.path.getsize(path)} bytes, size {np.ptp(P, axis=0).round(3)}, middle {((P.max(0) + P.min(0)) / 2).round(3)}")

def main():
    from PIL import Image
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'styles/modern/realistic/nature/sea'); os.makedirs(out, exist_ok=True)
    colour = np.tile(rgb('#8a7a4a'), (S, S, 1)); normal = np.tile([0, 0, 1.], (S, S, 1))
    for s in (BELLY, SHELL, HEAD, JAW, EYES, ARM, LEG, TAIL): s.draw(colour, normal)
    colour = np.clip(colour * (1 + 1.1 * (normal[..., 1:2] * .7 + normal[..., 0:1] * .3)), 0, 1)     # there is no normal map (size gate): the relief is lit from above in the picture
    small = lambda a, n: np.stack([np.asarray(Image.fromarray(a[..., k].astype(np.float32)).resize((n, n), Image.BOX)) for k in range(3)], -1)
    near, far = pieces(False), pieces(True); shade(near, 48, .22); shade(far, 48, .22)
    save(os.path.join(out, 'green_turtle.glb'), near, webp(small(colour, 512), 86), None); save(os.path.join(out, 'green_turtle_far.glb'), far, webp(small(colour, 384), 76), None)
    if os.environ.get('SHOW'): Image.fromarray((colour * 255).astype(np.uint8)).save(os.environ['SHOW'])
if __name__ == '__main__': main()
