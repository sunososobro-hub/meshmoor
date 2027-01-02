"""How often must a picture repeat on a surface to be sharp there? Real size in, number of repeats out (#585; what "sharp" means is measured by density.py).
A box or a flat wall: `times(metres, pixels)`, any number, not only whole ones. Anything that closes on itself: `times(around, pixels, whole=1)`, or the seam shows.
A round stem made of flat sides, with a strip out of an atlas: `strips(around, pixels, sides)` and `length(...)`, or `tube()` for both.
A strip cannot simply run on past its edge, its neighbour in the atlas begins there. So every strip begins at a corner of the stem with its own row of points, and it is painted to join up with itself
`STEP` of its height further up (`joins`): neighbours round the stem are shifted against each other, nothing is mirrored and no row of equal marks runs round it."""
import math
import numpy as np

PX, PULL = 384., 1.5                # wanted pixels per metre, above what density.py asks for: a flare or a bend takes some away again. How much sharper one way than the other is fine
FIT = 1.28                          # a repeat may be this much longer than asked for, see twig(): PX / FIT is still above what density.py asks for
STEP = .5                           # of the height of the picture, from one strip to the next: the number of strips round a stem must be even

def times(metres, pixels, px=PX, whole=0):
    """repeats of a picture `pixels` wide over `metres`; whole=1: a whole number, whole=2: an even one, at least that many"""
    n = metres * px / pixels; return max(whole, math.ceil(n / whole - 1e-9) * whole) if whole else n

def strips(around, pixels, sides, px=PX):
    """how many strips go round a stem of `sides` flat sides: even, each over the same number of sides, as few as are sharp enough; 0 = it cannot be done (3 or 5 sides)"""
    fit = [n for n in range(2, sides + 1, 2) if sides % n == 0]; return next((n for n in fit if n * pixels / around >= px), fit[-1] if fit else 0)

def length(across, pixels, px=PX, pull=PULL):
    """metres of stem for one height of the picture, when it has `across` pixels per metre round the stem: as sharp as that, but not pulled more than `pull`"""
    return pixels / max(min(px, across * pull), across / pull)

def tube(around, width, height, sides, px=PX):
    """(strips round the stem or 0, metres per repeat along it); 0 = lay it there and back, as on a thin twig"""
    n = strips(around, width, sides, px); return n, length(max(n, 2) * width / around, height, px)

def twig(around, width, height, metres, px=PX, pull=PULL):
    """(how much of the width of the strip, metres per repeat) for a stem with one strip there and back: nothing has to join up sideways, so a thin one takes a part of it and its marks are not squeezed.
    One that is only a little longer than a repeat gets exactly one: a UV that stays under 1 takes half the bytes"""
    across = 2 * width / around; long = length(min(across, px * pull / 1.2), height, px, pull); long = metres if long < metres <= long * FIT else long
    return min(1., height / long * pull / 1.2 / across), long

def columns(sides, n):
    """[(corner, 0..1 across the strip, strip)] for the points of one ring; the corner where two strips meet is there twice"""
    k = sides // n; return [(s * k + i, i / k, s) for s in range(n) for i in range(k + 1)]

def quads(sides, n):
    """(first, second) column of every side, for the faces between two rings"""
    k = sides // n; return [(s * (k + 1) + i, s * (k + 1) + i + 1) for s in range(n) for i in range(k)]

# ---------- pictures that join up like that. They are made two strips wide, where they repeat as usual, and the first half is used

def joins(a):
    """(height, 2 x width, ...) -> the same, made so that the right half is the left one moved by half its height"""
    return (a + np.roll(np.roll(a, a.shape[1] // 2, 1), a.shape[0] // 2, 0)) / 2

def noise(h, w, seed, lo, hi=1e9, stretch=1., fall=1.25):
    """(h, 2 w) 0..1, joins up. lo, hi: waves across the strip; stretch: how much longer than wide the marks are (under 1: wider than long); fall: how much fainter the fine ones are"""
    z = np.fft.fft2(np.random.default_rng(seed).normal(size=(h, 2 * w))); y, x = np.meshgrid(np.fft.fftfreq(h) * h, np.fft.fftfreq(2 * w) * 2 * w, indexing='ij'); k = np.hypot(y * w / h * stretch, x / 2)
    v = np.fft.ifft2(z * np.where((k >= lo) & (k <= hi) & ((np.round(x) + np.round(y)) % 2 == 0), 1 / np.maximum(k, 1) ** fall, 0)).real; return np.clip(v / v.std() * .28 + .5, 0, 1)

def cells(h, w, nx, ny, seed, jitter=.42, sway=.5):
    """(h, 2 w) twice, both join up: how far it is to the nearest border of a cell, and a number 0..1 per cell. nx across a strip, ny along it"""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); i, k = np.meshgrid(np.arange(nx), np.arange(ny)); P = np.c_[(i + .5 * (k % 2) + r.uniform(-jitter, jitter, i.shape)).ravel() / nx, (k + .5 + r.uniform(-jitter, jitter, i.shape)).ravel() / ny]; v = r.random(len(P))
    Q = np.concatenate([P + (a, a * STEP + b) for a in range(-2, 4) for b in range(-3, 3)]); Y, X = np.mgrid[0:h, 0:2 * w]; x = (X + .5) / w + (noise(h, w, seed + 1, 2, 9) - .5) * sway / nx; y = (Y + .5) / h + (noise(h, w, seed + 2, 2, 9) - .5) * sway / ny
    d, n = cKDTree(Q * (nx, ny)).query(np.stack([x * nx, y * ny], 2).reshape(-1, 2), k=2); return (d[:, 1] - d[:, 0]).reshape(h, 2 * w), v[n[:, 0] % len(P)].reshape(h, 2 * w)

def cut(a, edge=4):
    """the strip out of (h, 2 w), with `edge` more pixels of itself on both sides, so that a small copy of the atlas does not draw in the neighbour"""
    w = a.shape[1] // 2; return np.take(a, np.arange(-edge, w + edge), 1, mode='wrap')
