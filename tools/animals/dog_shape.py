"""Body shape of the stray dog as a distance-like field, in reference pixels.
Axes: X = side-view pixel (nose is small), Y = pixel from the top (ground = GROUND), W = pixels sideways from the middle, + is the dog's own left.
The numbers are read off a four-view drawing (front / left / back / front three-quarter); edit them here to change the dog."""
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

GROUND, WITHERS, MID = 607., 305., 560.
SCALE = .5 / (GROUND - WITHERS)              # metres per pixel: 0.50 m at the withers
LO, HI = np.array([252., 176., -4.]), np.array([732., 614., 82.])

# along X: top, bottom, half width, squareness of the cross-section
TORSO = [(371, 396, 406, 8, 2), (376, 372, 418, 26, 2), (386, 345, 428, 38, 2.1), (400, 325, 441, 44, 2.2), (430, 309, 456, 48, 2.2), (455, 304, 460, 49, 2.2), (480, 308, 460, 49, 2.2), (510, 316, 452, 48, 2.2),
         (540, 317, 439, 45, 2.2), (570, 315, 424, 41, 2.2), (600, 315, 412, 39, 2.2), (630, 317, 406, 41, 2.2), (655, 323, 402, 41, 2.2), (675, 333, 398, 34, 2.1), (687, 349, 388, 22, 2), (692, 362, 376, 8, 2)]
HEAD = [(263.5, 288, 293, 4, 2), (267, 284.5, 298, 8, 2.1), (275, 280.5, 306.5, 13, 2.4), (285, 275.5, 313.5, 16, 2.5), (295, 270, 317, 18.5, 2.5), (303, 264, 317, 20.5, 2.5), (307, 254, 316.5, 22.5, 2.4), (313, 241, 316, 24, 2.4),
        (322, 232.5, 315.5, 27.5, 2.4), (335, 225, 314, 34, 2.4), (350, 221, 317, 41, 2.5), (365, 220.5, 322, 42.5, 2.5), (380, 224, 320, 41, 2.3), (392, 236, 306, 36, 2), (400, 250, 290, 24, 2)]
# neck: (point on the nape), (point on the throat), half width
NECK = [((374, 226), (340, 308), 35), ((391, 238), (351, 329), 41), ((407, 260), (361, 351), 46), ((425, 284), (369, 374), 49), ((444, 304), (380, 400), 49), ((462, 318), (402, 424), 46)]
# limbs: X, Y, W, half width, half depth
FORE = [(436, 345, 34, 12, 22), (430, 372, 36, 17, 27), (429, 402, 38, 18.5, 30), (434, 435, 39, 16.5, 27), (440, 462, 38.5, 14.5, 20.5), (441, 490, 38, 12.3, 16.5), (440.5, 520, 37.5, 10.6, 14), (438.5, 550, 37, 10.4, 12.7), (436, 568, 37.5, 11.3, 12.7), (431, 584, 39, 13, 14), (425, 597, 40.5, 13, 13)]
HIND = [(652, 350, 26, 14, 26), (655, 372, 32, 22, 36), (656, 400, 37, 25, 41), (657, 430, 40.5, 23.5, 36), (664, 460, 45.5, 19, 28), (676, 485, 49, 15, 20.5), (691, 507, 48.5, 10.8, 14.5), (703.5, 525, 48, 9.8, 13.2), (706, 545, 48.5, 10.1, 11.7), (704.5, 570, 48.7, 10.5, 9.6), (702, 588, 50, 12, 11), (697, 598, 51, 12, 11)]
TAIL = [(660, 350, 0, 11, 11), (676, 338, 0, 13, 13), (691, 324, 0, 14, 14), (702, 304, 0, 14.5, 15), (705.5, 282, 0, 14.5, 15.3), (701, 262, 0, 14.3, 15.5), (690, 249, 0, 14, 15.5), (671, 243, 0, 13.3, 14.8), (652, 247, 0, 12, 13), (637, 257, 0, 9.5, 10.3), (627, 267, 0, 6, 6.6), (620, 276, 0, 1.6, 1.8)]
# balls: centre X, Y, W, radii X, Y, W, blend
BALLS = [(272, 290, 0, 8.5, 8.8, 12.5, 2), (343, 282, 24, 24, 20, 17, 8), (317, 247, 12.5, 9, 6, 8.5, 5), (300, 303, 11, 20, 9, 13, 5),
         (598, 421, 0, 24, 11, 8, 9), (420, 345, 24, 24, 30, 24, 14)]
# dents: like BALLS, cut out (eye sockets, nostrils, throat latch)
DENTS = [(308, 258.5, 27.5, 11, 9.5, 10.5, 6), (319.5, 258.5, 27, 8.5, 6.2, 7, 3), (264, 294.5, 6.5, 3.2, 2.6, 2.6, 1.5), (330, 249, 40, 9, 5, 6, 6)]
LIP = [(268, 304.5, 0), (272, 307, 7), (280, 310.5, 13), (292, 312, 18.5), (305, 310, 22.5), (317, 306.5, 28), (326, 304.5, 32.5)]    # the line of the mouth
EYE = (326.3, 258.3, 16.8, 8.)                                              # eyeball: centre X, Y, W, radius
PAWS = [(422, 597, 41, 19, 12, 15.5), (695, 597.5, 51.5, 18, 11.5, 14)]
TOES = [[(412, 600, 29), (406.5, 600.5, 37), (407, 600.5, 46), (413, 600, 54)], [(687, 600.5, 40.5), (682.5, 601, 47.5), (683, 601, 55.5), (688, 600.5, 62.5)]]


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def _ball(P, c, r):
    q = (P - np.array(c, 'f4')) / np.array(r, 'f4'); n = np.sqrt((q ** 2).sum(-1)); g = np.sqrt(((q / np.array(r, 'f4')) ** 2).sum(-1)) + 1e-6
    return n * (n - 1) / g


def _slices(P, rows):
    t = np.array(rows, float); x = np.clip(P[..., 0], t[0, 0], t[-1, 0])
    top, bot, w, e = (PchipInterpolator(t[:, 0], t[:, i])(x).astype('f4') for i in (1, 2, 3, 4)); c, h = (top + bot) / 2, (bot - top) / 2
    n = ((np.abs(P[..., 1] - c) / h) ** e + (np.abs(P[..., 2]) / w) ** e) ** (1 / e); d = (n - 1) * np.minimum(h, w)
    return np.where(P[..., 0] == x, d, np.hypot(np.maximum(d, 0), P[..., 0] - x))


def _tube(P, rows):
    """limb with an elliptic section: half width sideways, half depth in the X-Y plane"""
    r = np.array(rows, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r[:, :3], axis=0), axis=1))]; u = np.linspace(0, s[-1], 500)
    c = CubicSpline(s, r[:, :3])(u); hw, hd = PchipInterpolator(s, r[:, 3])(u), PchipInterpolator(s, r[:, 4])(u); T = np.gradient(c, u, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    S = np.array([0, 0, 1.]) - T * T[:, 2:]; S /= np.linalg.norm(S, axis=1)[:, None]; D = np.cross(T, S); pad = max(hw.max(), hd.max()) + 14
    out = np.full(P.shape[:-1], 1e3, 'f4'); m = np.all((P > c.min(0) - pad) & (P < c.max(0) + pad), -1); Q = P[m]
    _, i = cKDTree(c).query(Q, workers=-1); v = Q - c[i]; a, b, t = (v * S[i]).sum(1) / hw[i], (v * D[i]).sum(1) / hd[i], (v * T[i]).sum(1)
    n = np.hypot(a, b); e = (i == 0) | (i == len(c) - 1)
    out[m] = np.where(e, np.hypot(np.maximum((n - 1) * np.minimum(hw, hd)[i], -4), np.abs(t)) - 0., (n - 1) * np.minimum(hw, hd)[i]); return out


class Field:
    """value < 0 inside; sampled every pixel for W >= 0 and mirrored"""
    def __init__(self, step=1.):
        self.step = step; ax = [np.arange(LO[i], HI[i] + step, step, dtype='f4') for i in range(3)]; P = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
        f = _slices(P, TORSO); n = []
        for a, b, w in NECK:
            a, b = np.array(a, float), np.array(b, float); c = (a + b) / 2; n.append((c[0], c[1], 0, w, np.linalg.norm(a - b) / 2))
        # the neck runs down and back into the ribs, the head sits on its upper end
        f = smin(f, _tube(P, n), 12); f = smin(f, _slices(P, HEAD), 10)
        for *c, rx, ry, rw, k in BALLS: f = smin(f, _ball(P, c, (rx, ry, rw)), k)
        for *c, rx, ry, rw, k in DENTS: f = -smin(-f, _ball(P, c, (rx, ry, rw)), k)
        l = CubicSpline(np.linspace(0, 1, len(LIP)), np.array(LIP, float))(np.linspace(0, 1, 200)); m = np.all((P > l.min(0) - 8) & (P < l.max(0) + 8), -1)
        d, _ = cKDTree(l).query(P[m], workers=-1); f[m] = -smin(-f[m], (d - 2.1).astype('f4'), 1.5)
        for leg, paw, toes, k in zip((FORE, HIND), PAWS, TOES, (9, 11)):
            g = smin(_tube(P, leg), _ball(P, paw[:3], paw[3:]), 6)
            for t in toes: g = smin(g, _ball(P, t, (11, 8, 5)), 1.6)
            f = smin(f, g, k)
        f = smin(f, _tube(P, TAIL), 7)
        f = np.maximum(f, P[..., 1] - GROUND)                               # flat soles
        self.f = gaussian_filter(f, .8 / step, mode='nearest').astype('f4')

    def __call__(self, p):
        q = np.array(p, float); q[:, 2] = np.abs(q[:, 2]); return map_coordinates(self.f, ((q - LO) / self.step).T, order=1, mode='nearest')

    def grad(self, p, h=1.):
        g = np.stack([(self(p + d) - self(p - d)) / (2 * h) for d in np.eye(3) * h], 1); return g

    def snap(self, p, n=12, most=1.5):
        p = np.array(p, float)
        for _ in range(n):
            g = self.grad(p); s = (self(p) / np.maximum((g ** 2).sum(1), .05))[:, None] * g; l = np.linalg.norm(s, axis=1)[:, None]; p -= s * np.minimum(1, most / np.maximum(l, 1e-9))
        return p

    def normal(self, p):
        g = self.grad(p, 1.5); return g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]


# ear: points up its front (inner) rim, back ridge and outer rim, root to tip, for the left ear
EAR_IN = [(354, 246, 17), (353, 222, 22), (353.5, 211, 29), (356.5, 198, 40), (360, 189, 49), (364.6, 183, 56.3)]
EAR_MID = [(394, 262, 20), (392, 240, 34), (384.5, 219, 43), (377.5, 203, 50.5), (371.5, 192, 55), (365.8, 183.2, 57)]
EAR_OUT = [(375, 266, 34), (377, 246, 52), (379, 226, 60), (376, 208, 61.5), (371, 194, 60.5), (365.2, 183.6, 57.4)]


def ear(notch=True, nu=8):
    """a leaf of two sheets that meet at the rim: (vertices, quads, 1 for the bare inside of the ear)"""
    t0 = np.linspace(0, 1, 6); T = np.array([0, .16, .3, .43, .53, .6, .67, .78, .9, 1]); L, B, R = (PchipInterpolator(t0, np.array(k, float))(T) for k in (EAR_IN, EAR_MID, EAR_OUT))
    if notch: L, B, R = L, B, R.copy(); R[5] += (L[5] + B[5] - 2 * R[5]) / 2 * .42      # the bite in the rim
    u = np.linspace(0, 1, nu + 1); back, front = [], []
    for l, b, r, t in zip(L, B, R, T):
        c = 2 * b - (l + r) / 2; P = np.outer((1 - u) ** 2, l) + np.outer(2 * u * (1 - u), c) + np.outer(u ** 2, r); back.append(P)
    back = np.array(back); n = np.cross(np.gradient(back, axis=1), np.gradient(back, axis=0)); n[-1] = n[-2]; n /= np.linalg.norm(n, axis=2)[..., None]
    n *= np.sign((n[4, nu // 2] * ((L + R) / 2 - B)[4]).sum()); front = back + n * (np.sin(np.pi * u) ** .5)[None, :, None] * (3.2 - 1.6 * T)[:, None, None]
    V, idx = [], {}
    def vid(k, i, j):
        if (k, i, j) not in idx: idx[k, i, j] = len(V); V.append((back, front)[k][i][j])
        return idx[k, i, j]
    F, inner = [], []
    for k in (0, 1):
        for i in range(len(T) - 1):
            for j in range(nu):
                q = [vid(k, i, j), vid(k, i, j + 1), vid(k, i + 1, j + 1), vid(k, i + 1, j)]; F.append(q if k == 1 else q[::-1]); inner.append(k)
    return np.array(V), F, np.array(inner)


def claws():
    """one small four-sided claw per toe, left side: (vertices, triangles)"""
    V, F = [], []
    for x, y, w in TOES[0] + TOES[1]:
        n = len(V); a = np.array([x - 8.5, y - .5, w]); V += [a + d for d in ([0, -2.6, 0], [0, 0, 1.7], [0, 2, 0], [0, 0, -1.7], [-4.2, 4.6, 0])]; F += [[n + i, n + (i + 1) % 4, n + 4] for i in range(4)]
    return np.array(V), F


def eyeball(n=10, m=4):
    """front cap of the left eyeball: (vertices, faces)"""
    ax = np.array([-.7, -.02, .7]); ax /= np.linalg.norm(ax); up = np.array([0, -1., 0]); up -= ax * (up @ ax); up /= np.linalg.norm(up); sd = np.cross(up, ax); c = np.array(EYE[:3]); V, F = [c + ax * EYE[3]], []
    for i in range(1, m + 1):
        t = i / m * 1.35
        for j in range(n): a = 2 * np.pi * j / n; V.append(c + EYE[3] * (ax * np.cos(t) + np.sin(t) * (up * np.cos(a) + sd * np.sin(a))))
    k = lambda i, j: 1 + (i - 1) * n + j % n
    F += [[0, k(1, j), k(1, j + 1)] for j in range(n)] + [[k(i, j), k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)] for i in range(1, m) for j in range(n)]
    return np.array(V), F, (ax, up, sd)


def outward(V, F, centre=None):
    """turn the faces of a small convex-ish piece so they look away from its middle (in metres-space winding)"""
    M = to_metres(V); c = M.mean(0) if centre is None else to_metres(np.array([centre]))[0]; out = []
    for f in F:
        a, b, d = M[f[0]], M[f[1]], M[f[2]]; out.append(list(f) if np.cross(b - a, d - a) @ (M[f].mean(0) - c) > 0 else list(f)[::-1])
    return out


def to_metres(p):
    """pixels -> glTF metres: +x is the dog's left, y up, +z forward"""
    p = np.asarray(p, float); return np.stack([p[:, 2], GROUND - p[:, 1], MID - p[:, 0]], 1) * SCALE
