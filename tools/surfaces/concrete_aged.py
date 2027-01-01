"""Old outdoor concrete ground (quays, yards, breakwater tops): cold grey, worn down to its sand and stones, with pits, pop-outs and hairline cracks.

Writes base/textures/terrain/concrete_aged_{c,n,mask}.webp at 512 px and concrete_aged_1024_{c,n,mask}.webp, seamless. One tile = 3 x 3 m.
c = colour (sRGB), n = normal (OpenGL, +Y up), mask: R = roughness, G = metalness (0), B = tint amount (0), as terrain/concrete_*.
No big stains, cracks or puddles: they would show the repeat. Such weathering is for the shader of the game.
The sand comes from surface/concrete_pebble_1024 (ambientCG Concrete049, CC0), turned and laid over itself so that it does not repeat inside the tile;
stones, cement, wear, pits and cracks are by code.
  python3 tools/surfaces/concrete_aged.py [folder]      needs pillow, numpy and scipy
Fixed seed, so a rerun gives the same pictures."""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import pixels

METERS = 3.
W = 2048                                                # worked out at this size, px
MM = W / (METERS * 1000)                                # px in a millimeter
MEAN = np.array([141., 143.5, 144.])                     # cold grey, as light as terrain/concrete
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'base/textures/surface/concrete_pebble_1024_')
rng = np.random.default_rng(5390)
FREQ = np.hypot(np.fft.fftfreq(W)[:, None], np.fft.rfftfreq(W)[None]) * W       # waves per tile


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(small, large, slope=1.):
    """Wrapping noise with features from `small` to `large` millimeters, mean 0, deviation 1"""
    lo, hi = METERS * 1000 / large, METERS * 1000 / small
    f = np.maximum(FREQ, 1e-6)
    gain = f ** -slope * np.exp(-(f / hi) ** 2) * (1 - np.exp(-(f / lo) ** 2))
    a = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((W, W))) * gain, s=(W, W))
    return ((a - a.mean()) / a.std()).astype(np.float32)


def blur(a, mm):
    return nd.gaussian_filter(a, mm * MM, mode='wrap')


def load(end):
    return np.asarray(Image.open(SRC + end + '.webp').convert('RGB')).astype(np.float32)


def height_of(normal):
    """The heights a normal map was made of (Frankot and Chellappa), mean 0, deviation 1"""
    v = normal / 127.5 - 1
    gx, gy = -v[..., 0] / v[..., 2].clip(.2), v[..., 1] / v[..., 2].clip(.2)      # rows go down, green goes up
    n = len(v)
    u, w = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n))
    d = u * u + w * w
    d[0, 0] = 1
    h = np.fft.ifft2((-1j * u * np.fft.fft2(gx) - 1j * w * np.fft.fft2(gy)) / (2 * np.pi * d)).real
    h -= nd.gaussian_filter(h, 24, mode='wrap')
    return (h / h.std()).astype(np.float32)


def sands():
    """Colour and height of a floor that is all sand and grit. The picture covers 1.5 m; four copies, each turned another way, take turns"""
    c = load('c')
    a = np.concatenate([c, height_of(load('n'))[..., None]], 2)
    best, out = None, None
    for turn in range(4):
        one = np.rot90(a, turn)
        if turn % 2:
            one = one[:, ::-1]
        one = np.roll(np.tile(one, (2, 2, 1)), rng.integers(0, W, 2), (0, 1))
        wins = noise(25, 400, 1.2)                      # who lies on top: ragged patches, edges fall between the grains
        wins = wins + .5 * one[..., 3]
        if best is None:
            best, out = wins, one.copy()
        else:
            out = np.where((wins > best)[..., None], one, out)
            best = np.maximum(wins, best)
    return out[..., :3], out[..., 3]


def spots(count, small, large, power):
    """(depth 0..1 from rim to middle, one random number per spot) of round, slightly ragged holes, sizes in millimeters, many small and few large"""
    u = rng.random(count)
    r = (small ** -power + u * (large ** -power - small ** -power)) ** (-1 / power) / 2 * MM
    at = rng.random((count, 2)) * W
    bend = noise(3, 25, .8)
    out, tag = np.zeros((W, W), np.float32), np.zeros((W, W), np.float32)
    for (cy, cx), r0, t in zip(at, r, rng.random(count)):
        k = int(r0 * 1.8 + 3)
        ys, xs = np.arange(int(cy) - k, int(cy) + k + 1), np.arange(int(cx) - k, int(cx) + k + 1)
        dy, dx = ys[:, None] - cy, xs[None] - cx
        ang, sq = t * np.pi, .75 + .25 * t              # not quite round
        d = np.hypot(dx * np.cos(ang) + dy * np.sin(ang), (dy * np.cos(ang) - dx * np.sin(ang)) / sq) / r0
        cell = np.ix_(ys % W, xs % W)
        v = np.clip(1 - d + bend[cell] * .16, 0, 1)
        new = v > out[cell]
        out[cell] = np.where(new, v, out[cell])
        tag[cell] = np.where(new, t, tag[cell])
    return out, tag


def gravel(count, small, large, power):
    """Stones cast into the floor, cut by wear, sizes in millimeters: (how far inside a stone 0..1, its lightness, its hue), stones do not overlap"""
    u = rng.random(count)
    r = np.sort((small ** -power + u * (large ** -power - small ** -power)) ** (-1 / power) / 2 * MM)[::-1]
    at, taken = rng.random((count, 2)) * W, np.zeros((W, W), bool)
    bend = noise(4, 22, .9)
    inside, tone, hue = (np.zeros((W, W), np.float32) for _ in range(3))
    for (cy, cx), r0 in zip(at, r):
        if taken[int(cy), int(cx)]:
            continue
        k = int(r0 * 1.7 + 3)
        ys, xs = np.arange(int(cy) - k, int(cy) + k + 1), np.arange(int(cx) - k, int(cx) + k + 1)
        dy, dx = ys[:, None] - cy, xs[None] - cx
        d = np.zeros((2 * k + 1, 2 * k + 1))            # a polygon of four to seven sides, longer one way
        n, turn, long = rng.integers(4, 8), rng.random() * np.pi, rng.uniform(1, 1.8)
        px, py = (dx * np.cos(turn) + dy * np.sin(turn)) / long, dy * np.cos(turn) - dx * np.sin(turn)
        for i in range(n):
            a = (i + rng.uniform(-.28, .28)) * 2 * np.pi / n
            d = np.maximum(d, (px * np.cos(a) + py * np.sin(a)) / (r0 * rng.uniform(.72, 1.)))
        d = .85 * d + .15 * np.hypot(px, py) / r0        # corners are worn round
        cell = np.ix_(ys % W, xs % W)
        v = np.clip((1 - d + bend[cell] * .09) * r0 / (2.2 * MM), 0, 1)      # full 2.2 mm from the rim
        if (taken[cell] & (v > 0)).any():
            continue
        on = v > 0
        taken[cell] |= on
        for target, x in ((inside, v), (tone, rng.standard_normal()), (hue, rng.standard_normal())):
            target[cell] = np.where(on, x, target[cell])
    return inside, tone, hue


def hairlines(cell, width):
    """Lines between cells of about `cell` millimeters, bent, `width` millimeters wide: 1 on the line"""
    n = int((METERS * 1000 / cell) ** 2)
    p = np.zeros((0, 2))
    for one in rng.random((n, 2)) * W:                  # two cells side by side would make one thick line
        away = np.abs(p - one)
        if not len(p) or np.hypot(*np.minimum(away, W - away).T).min() > .5 * cell * MM:
            p = np.append(p, one[None], 0)
    y, x = np.mgrid[0:W, 0:W].astype(np.float32)
    way = [noise(cell / 2, cell * 2, 1.5) * cell * MM * .07 + noise(3, 24, 1.1) * MM * 1.1 for _ in range(2)]     # bent, and ragged along the grains
    q = np.stack([(y + way[0]) % W, (x + way[1]) % W], -1)
    d, _ = cKDTree(p, boxsize=W).query(q.reshape(-1, 2), 2, workers=-1)
    gap = (d[:, 1] - d[:, 0]).reshape(W, W)
    steep = np.hypot(np.roll(gap, -1, 0) - np.roll(gap, 1, 0), np.roll(gap, -1, 1) - np.roll(gap, 1, 1)) / 2
    gap = gap / nd.maximum_filter(steep, 5, mode='wrap').clip(.3)                      # real distance: the same width everywhere
    return (1 - smooth(width * MM * .25, width * MM * .8, gap)).astype(np.float32)


# --- what the floor is made of
rock, rock_h = sands()
grey = rock.mean(2)
rock_l = (grey - grey.mean()) / grey.std()
rock_l = np.tanh(rock_l * .62) / .62                    # the photograph has white and black stones, this floor does not
hue = rock - grey[..., None]
hue = (hue - hue.mean((0, 1))) * .12                    # a trace of their colour is left

stone, tone, warm = gravel(26000, 6, 38, 1.45)

# --- how far the cement is worn off. A stone shows when the wear at its place is deeper than the cement over it
wear = .85 * noise(60, 420, .8) + .5 * noise(12, 90, .7)
cover = np.clip(tone * .35 + warm * .45, -1.2, 1.2)     # some stones lie deeper than others
show = stone * smooth(-.35, .75, wear - cover + .3 * noise(3, 14, .4) + .05)
bare = smooth(-.5, 1.1, wear + .7 * rock_h)             # sand out of the cement
polish = smooth(-1.6, 2.2, noise(25, 420, .9) + .3 * wear + .5 * noise(3, 20, .4))           # trodden smooth, a little lighter
chalk = smooth(-.4, 2.2, noise(15, 260, .9) + .6 * noise(4, 30, .5)) * (1 - polish) * (1 - show)        # the skin crumbles to powder

# --- holes and lines
pits, _ = spots(6000, 3, 17, 1.7)                     # air bubbles
pops, pop_tag = spots(150, 14, 38, 2.)                 # a stone has come out
pit = smooth(.05, .5, pits)
pop = smooth(.02, .45, pops)
where = smooth(-.3, .5, noise(200, 700, .9))
crack = hairlines(300, 3.4) * where * (.25 + .75 * smooth(-1., .6, noise(15, 200, .9)))
craze = hairlines(60, 2.) * smooth(.3, 1.4, noise(60, 400, .9)) * .5
line = np.maximum(crack, craze)

# --- height, in millimeters
sand = noise(1.5, 6, .1)
rim = show * (1 - show) * 4                             # the cement is washed out around a stone
height = .2 * sand * (1 - .5 * polish) * (1 - .6 * show) + .14 * noise(8, 60, .9)
height += bare * .3 * rock_h * (1 - .5 * polish) * (1 - show) + show * (.45 + .12 * tone) - rim * .4
height -= chalk * (.2 + .12 * noise(2, 9, .3)) + pit * 1.6 + pop * 2.8 + line * 1.

# --- colour: steps of lightness on a cold grey
light = 3.5 * sand + 3. * noise(4, 30, .7) + 3.5 * noise(40, 260, 1.)
light += (bare * 11 + 3) * rock_l * (1 - show) - bare * 4 + polish * 5 + chalk * 7
light += show * (2 + 27 * np.tanh(tone * .9) + 6 * rock_l) - rim * 12
light -= pit * 50 + pop * (24 + 20 * pop_tag) + line * 30
light += 5 * np.clip(height - blur(height, 7), -1.2, 1.2)                # dust and shade in the low places
light -= .85 * blur(light, 150)                         # large patches show the repeat: most of them go
band = blur(light, 26)                                  # and no spot may stand out so much that the eye finds it again
light -= band - np.clip(band, band.mean() - 2.2 * band.std(), band.mean() + 2.2 * band.std())
tint = show * np.clip(warm, -.8, 1.6) * 3.
colour = MEAN + light[..., None] * np.array([1., 1., .98]) + hue * (bare * (1 - show))[..., None]
colour[..., 0] += tint
colour[..., 2] -= tint
colour += MEAN - colour.mean((0, 1))

# --- roughness: trodden floor and stones shine a little, holes and powder do not
rough = 226 - 48 * polish - 30 * show * (.4 + .6 * polish) + 16 * chalk + 6 * sand + 6 * noise(6, 50, .7)
rough += (242 - rough) * np.maximum(np.maximum(pit, pop), np.maximum(line, rim) * .7)
rough -= .6 * (blur(rough, 170) - rough.mean())


def shrink(a, n):
    """wraps, unlike a resize by Pillow"""
    k = W // n
    a = nd.gaussian_filter(a, (k * .34, k * .34) + (0,) * (a.ndim - 2), mode='wrap')
    return a.reshape(n, k, n, k, *a.shape[2:]).mean((1, 3))


def normal_map(h, n, strength):
    """from millimeters of height, times `strength`; slopes are averaged, so the small picture is as bumpy as the large one"""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * MM * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * MM * strength
    v = shrink(np.stack([-gx, gy, np.ones_like(h)], 2), n)
    return v / np.linalg.norm(v, axis=2, keepdims=True) * 127.5 + 127.5


def save(a, name, quality, role):
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'base/textures/terrain')
    a = np.clip(a, 0, 255)
    pixels.require(a, role, wrap='xy', name=name)       # stops before a picture with a seam is on disk
    os.makedirs(out, exist_ok=True)
    Image.fromarray(np.round(a).astype(np.uint8)).save(os.path.join(out, name), method=6, exact=True, quality=quality)
    print(f'{name}: mean {a.mean((0, 1)).round(1)} deviation {a.std((0, 1)).round(1)}, {os.path.getsize(os.path.join(out, name)) / 1000:.0f} KB')


for size, name, sharpen in ((512, 'concrete_aged', .5), (1024, 'concrete_aged_1024', .25)):
    c = shrink(colour, size)
    c += sharpen * (c - nd.gaussian_filter(c, (1, 1, 0), mode='wrap'))        # what shrinking takes away
    save(c, name + '_c.webp', 88, 'baseColor')
    save(normal_map(height, size, 1.25), name + '_n.webp', 92, 'normal')
    r = shrink(rough, size)
    save(np.stack([r, r * 0, r * 0], 2), name + '_mask.webp', 88, 'data')
