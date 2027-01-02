"""What every concrete here is made of; the recipes are concrete_aged.py (ground) and concrete_formed.py (walls).
Fine sand, clouds, holes, hairlines, all wrapping, and the way from heights and lightness to the three pictures. Sizes in millimeters.
The sand comes from surface/concrete_pebble_1024 (ambientCG Concrete049, CC0); the rest is by code.
Every call draws from one row of random numbers: another order of calls, or one more, gives another picture."""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import pixels

W = 2048                                                # worked out at this size, px
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'base/textures/surface/concrete_pebble_1024_')


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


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


def save(a, folder, name, quality, role):
    a = np.clip(a, 0, 255)
    pixels.require(a, role, wrap='xy', name=name)       # stops before a picture with a seam is on disk
    os.makedirs(folder, exist_ok=True)
    Image.fromarray(np.round(a).astype(np.uint8)).save(os.path.join(folder, name), method=6, exact=True, quality=quality)
    print(f'{name}: mean {a.mean((0, 1)).round(1)} deviation {a.std((0, 1)).round(1)}, {os.path.getsize(os.path.join(folder, name)) / 1000:.0f} KB')


class Concrete:
    """One picture: `meters` wide and high, `seed` for its random numbers"""
    def __init__(self, meters, seed):
        self.meters, self.mm = meters, W / (meters * 1000)          # mm: px in a millimeter
        self.rng = np.random.default_rng(seed)
        self.freq = np.hypot(np.fft.fftfreq(W)[:, None], np.fft.rfftfreq(W)[None]) * W       # waves per tile

    def noise(self, small, large, slope=1., tall=1):
        """Wrapping noise with features from `small` to `large` millimeters, mean 0, deviation 1. `tall`: how many times longer upright than across"""
        lo, hi = self.meters * 1000 / large, self.meters * 1000 / small
        f = np.maximum(self.freq if tall == 1 else np.hypot(self.freq[:, :1] * tall, self.freq[:1]), 1e-6)
        gain = f ** -slope * np.exp(-(f / hi) ** 2) * (1 - np.exp(-(f / lo) ** 2))
        a = np.fft.irfft2(np.fft.rfft2(self.rng.standard_normal((W, W))) * gain, s=(W, W))
        return ((a - a.mean()) / a.std()).astype(np.float32)

    def blur(self, a, mm):
        return nd.gaussian_filter(a, mm * self.mm, mode='wrap')

    def sands(self):
        """Colour and height of a floor that is all sand and grit. The picture covers 1.5 m; four copies, each turned another way, take turns"""
        c = load('c')
        a = np.concatenate([c, height_of(load('n'))[..., None]], 2)
        best, out = None, None
        for turn in range(4):
            one = np.rot90(a, turn)
            if turn % 2:
                one = one[:, ::-1]
            one = np.roll(np.tile(one, (2, 2, 1)), self.rng.integers(0, W, 2), (0, 1))
            wins = self.noise(25, 400, 1.2)                 # who lies on top: ragged patches, edges fall between the grains
            wins = wins + .5 * one[..., 3]
            if best is None:
                best, out = wins, one.copy()
            else:
                out = np.where((wins > best)[..., None], one, out)
                best = np.maximum(wins, best)
        return out[..., :3], out[..., 3]

    def spots(self, count, small, large, power):
        """(depth 0..1 from rim to middle, one random number per spot) of round, slightly ragged holes, sizes in millimeters, many small and few large"""
        u = self.rng.random(count)
        r = (small ** -power + u * (large ** -power - small ** -power)) ** (-1 / power) / 2 * self.mm
        at = self.rng.random((count, 2)) * W
        bend = self.noise(3, 25, .8)
        out, tag = np.zeros((W, W), np.float32), np.zeros((W, W), np.float32)
        for (cy, cx), r0, t in zip(at, r, self.rng.random(count)):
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

    def hairlines(self, cell, width):
        """Lines between cells of about `cell` millimeters, bent, `width` millimeters wide: 1 on the line"""
        n = int((self.meters * 1000 / cell) ** 2)
        p = np.zeros((0, 2))
        for one in self.rng.random((n, 2)) * W:             # two cells side by side would make one thick line
            away = np.abs(p - one)
            if not len(p) or np.hypot(*np.minimum(away, W - away).T).min() > .5 * cell * self.mm:
                p = np.append(p, one[None], 0)
        y, x = np.mgrid[0:W, 0:W].astype(np.float32)
        way = [self.noise(cell / 2, cell * 2, 1.5) * cell * self.mm * .07 + self.noise(3, 24, 1.1) * self.mm * 1.1 for _ in range(2)]     # bent, and ragged along the grains
        q = np.stack([(y + way[0]) % W, (x + way[1]) % W], -1)
        d, _ = cKDTree(p, boxsize=W).query(q.reshape(-1, 2), 2, workers=-1)
        gap = (d[:, 1] - d[:, 0]).reshape(W, W)
        steep = np.hypot(np.roll(gap, -1, 0) - np.roll(gap, 1, 0), np.roll(gap, -1, 1) - np.roll(gap, 1, 1)) / 2
        gap = gap / nd.maximum_filter(steep, 5, mode='wrap').clip(.3)                 # real distance: the same width everywhere
        return (1 - smooth(width * self.mm * .25, width * self.mm * .8, gap)).astype(np.float32)

    def shrink(self, a, n):
        """wraps, unlike a resize by Pillow"""
        k = W // n
        a = nd.gaussian_filter(a, (k * .34, k * .34) + (0,) * (a.ndim - 2), mode='wrap')
        return a.reshape(n, k, n, k, *a.shape[2:]).mean((1, 3))

    def normal_map(self, h, n, strength):
        """from millimeters of height, times `strength`; slopes are averaged, so the small picture is as bumpy as the large one"""
        gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * self.mm * strength
        gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * self.mm * strength
        v = self.shrink(np.stack([-gx, gy, np.ones_like(h)], 2), n)
        return v / np.linalg.norm(v, axis=2, keepdims=True) * 127.5 + 127.5

    def even(self, light, share=.85, limit=2.2):
        """Lightness without what shows the repeat: most of the large patches go, and no spot may stand out so much that the eye finds it again"""
        light = light - share * self.blur(light, 150)
        band = self.blur(light, 26)
        return light - (band - np.clip(band, band.mean() - limit * band.std(), band.mean() + limit * band.std()))

    def write(self, folder, name, colour, height, rough, strength, metal=None, sizes=(512, 1024)):
        """<name>_{c,n,mask}.webp at 512 px and <name>_1024_{c,n,mask}.webp; returns the large colour picture. metal: 0..1, for what is let into the concrete"""
        for size in sizes:
            end, sharpen = ('', .5) if size == 512 else (f'_{size}', .25)
            c = self.shrink(colour, size)
            c += sharpen * (c - nd.gaussian_filter(c, (1, 1, 0), mode='wrap'))        # what shrinking takes away
            save(c, folder, name + end + '_c.webp', 88, 'baseColor')
            save(self.normal_map(height, size, strength), folder, name + end + '_n.webp', 92, 'normal')
            r = self.shrink(rough, size)
            g = r * 0 if metal is None else self.shrink(metal * 255, size)
            save(np.stack([r, g, r * 0], 2), folder, name + end + '_mask.webp', 88, 'data')
        return c
