"""How many pixels of a picture land on a metre of surface, and is the picture pulled out of shape there? Arrays in, numbers out: no files, no model names (docs/pbr-gate.md).
For every triangle the step from metres on the surface to pixels in the picture is a 2 x 2 matrix. Its two singular values are the pixels per metre along the blurriest and along the
crispest direction, whatever way the triangle, the picture or the seam between them is turned; the second divided by the first is how far the picture is pulled.
A box edge, a width or a height never enters into it, so a strip that is sharp along a trunk and blurred around it is seen for what it is."""
import numpy as np

PX, PULL = 256., 2.                 # where a surface starts to count as blurred (pixels per metre along its worst direction) and as pulled. Both are parameters everywhere
DOT, LINE = 4., 100.                # fewer pixels per metre than DOT along the BEST direction, or a pull over LINE: the UVs are a point or a line, not a picture that is a bit soft
SPECK = 1.                          # pixels: an island of UVs that is not even this big one way is a point or a line too, however small its triangles are
SAME = .5                           # islands are one region when the smaller one lies this far inside the other
TAIL = 10                           # percent: the "worst tenth"

def triangles(P, UV, F, size):
    """(area m2, low, high) per triangle; low and high in pixels per metre. P: metres, (n, 3); UV: (n, 2), 1 = the whole picture; F: (m, 3); size: (width, height) in pixels, or one pair per triangle.
    A triangle without area on the model has nan for both."""
    P, UV, F = np.asarray(P, np.float64), np.asarray(UV, np.float64), np.asarray(F); size = np.broadcast_to(np.asarray(size, np.float64), (len(F), 2))
    a, b = P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]; s, t = (UV[F[:, 1]] - UV[F[:, 0]]) * size, (UV[F[:, 2]] - UV[F[:, 0]]) * size
    l = np.linalg.norm(a, axis=1); double = np.linalg.norm(np.cross(a, b), axis=1)
    with np.errstate(divide='ignore', invalid='ignore'):
        x = (a * b).sum(1) / l; y = double / l                       # the triangle laid flat: (0, 0), (l, 0), (x, y)
        J = np.stack([s / l[:, None], (t - s * (x / l)[:, None]) / y[:, None]], 2)
        q = (J ** 2).sum((1, 2)); det = np.abs(J[:, 0, 0] * J[:, 1, 1] - J[:, 0, 1] * J[:, 1, 0])
        high = np.sqrt((q + np.sqrt(np.maximum(q * q - 4 * det * det, 0))) / 2); low = np.where(high > 0, det / high, 0.)
    none = ~(double > 1e-12) | ~np.isfinite(high); low[none] = high[none] = np.nan
    return double / 2, low, high

def normals(P, F):
    """the way every triangle faces, length 1 (0 when it has no area)"""
    P, F = np.asarray(P, np.float64), np.asarray(F); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)

def within(Y, F, top):
    """the share of every triangle that lies below the height `top`; Y: height per corner"""
    y = np.sort(np.asarray(Y, np.float64)[F], 1); a, b, c = y.T
    with np.errstate(divide='ignore', invalid='ignore'):
        part = np.where(top <= b, (top - a) ** 2 / ((b - a) * (c - a)), 1 - (c - top) ** 2 / ((c - a) * (c - b)))
    return np.where(top >= c, 1., np.where(top <= a, 0., np.nan_to_num(part)))

def join(n, a, b):
    """labels 0.. for n things when a[i] and b[i] belong together"""
    at = np.arange(n); a, b = np.asarray(a, np.int64), np.asarray(b, np.int64)
    while True:
        u, v = at[a], at[b]; go = u != v
        if not go.any(): return np.unique(at, return_inverse=True)[1]
        u, v = np.minimum(u, v)[go], np.maximum(u, v)[go]; np.minimum.at(at, v, u)
        while True:
            up = at[at]
            if (up == at).all(): break
            at = up

def islands(UV, F):
    """label per triangle: triangles that hang together in the picture. Cards that use the same piece of it are one island"""
    F = np.asarray(F); k = np.round(np.asarray(UV, np.float64) * 2 ** 17).astype(np.int64); w = np.unique(k, axis=0, return_inverse=True)[1].reshape(-1)[F]
    label = join(int(w.max()) + 1, np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]]) if len(F) else np.zeros(0, int)
    return np.unique(label[w[:, 0]], return_inverse=True)[1] if len(F) else label

def boxes(UV, F, label):
    """(n, 4): u0, v0, u1, v1 of every label, unwrapped as they are"""
    n = int(label.max()) + 1; c = np.asarray(UV, np.float64)[np.asarray(F)]; lo, hi = np.full((n, 2), np.inf), np.full((n, 2), -np.inf)
    np.minimum.at(lo, label, c.min(1)); np.maximum.at(hi, label, c.max(1)); return np.concatenate([lo, hi], 1)

def home(B, slack=.01):
    """the same boxes inside one copy of the picture; a side that runs over its edge covers all of it"""
    lo, hi = B[:, :2], B[:, 2:]; k = np.floor(lo + slack); a, b = lo - k, hi - k; over = b > 1 + slack
    return np.concatenate([np.where(over, 0, np.clip(a, 0, 1)), np.where(over, 1, np.clip(b, 0, 1))], 1)

def regions(UV, F, label=None):
    """label per triangle: the pieces of the picture that are used for different things (bark here, leaves there), put together from the islands that lie on top of each other"""
    label = islands(UV, F) if label is None else label
    if not len(label): return label
    H = home(boxes(UV, F, label)); short, back = np.unique(np.round(H * 512) / 512, axis=0, return_inverse=True); back = back.reshape(-1); lo, hi = short[:, :2], np.maximum(short[:, 2:], short[:, :2] + 1 / 512)
    area = (hi - lo).prod(1); A, B = [], []
    for i in range(len(short)):
        both = np.clip(np.minimum(hi[i], hi) - np.maximum(lo[i], lo), 0, None).prod(1); j = np.flatnonzero(both >= SAME * np.minimum(area[i], area)); A.append(np.full(len(j), i)); B.append(j)
    return np.unique(join(len(short), np.concatenate(A), np.concatenate(B))[back][label], return_inverse=True)[1]

def broken(low, high, label, B, size):
    """True where the UVs are a point or a line. label, B: islands() and boxes(); size: (width, height)"""
    with np.errstate(divide='ignore', invalid='ignore'): thin = (high < DOT) | ~(high / low <= LINE)
    speck = ((B[:, 2:] - B[:, :2]) * np.asarray(size, np.float64)).min(1) < SPECK
    return (thin | speck[label]) & np.isfinite(high)

def share(v, w, percent):
    """the value below which `percent` of the weight lies"""
    v, w = np.asarray(v, np.float64), np.asarray(w, np.float64); o = np.argsort(v); c = np.cumsum(w[o])
    return float(v[o][min(np.searchsorted(c, c[-1] * percent / 100), len(v) - 1)]) if len(v) and c[-1] > 0 else None

def octaves(low, pull, px=PX, limit=PULL):
    """how bad: how many times the picture would have to double to be good enough, 0 = it is"""
    return np.maximum(np.maximum(np.log2(px / np.maximum(low, 1e-6)), np.log2(np.maximum(pull, 1) / limit)), 0)

def tell(low, pull, weight, px=PX, limit=PULL):
    """What a surface is like, by area and never by the mean alone: a small bad part must not drown in a large good one. None when it has no area.
    low: half of it has fewer pixels per metre than this, worst: a tenth; pull, pull_worst: the same the other way up; bad: share under px or over limit; octaves: how bad on average"""
    w = np.asarray(weight, np.float64)
    if not len(w) or w.sum() <= 0: return None
    bad = (low < px) | (pull > limit)
    return {'low': share(low, w, 50), 'worst': share(low, w, TAIL), 'pull': share(pull, w, 50), 'pull_worst': share(pull, w, 100 - TAIL),
            'bad': float(w[bad].sum() / w.sum()), 'octaves': float((w * octaves(low, pull, px, limit)).sum() / w.sum())}
