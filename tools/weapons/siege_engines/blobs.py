"""Soft blotches for the siege textures: random values on a coarse grid, smoothed up to the picture's size. The caller brings the random generator, so its order of draws stays its own."""
import numpy as np
from scipy.ndimage import map_coordinates


def field(rng, h, w, fy, fx):
    """smooth noise 0..1 with about fy x fx blobs"""
    g = rng.random((int(fy) + 4, int(fx) + 4)); y, x = np.mgrid[0:h, 0:w]
    return np.clip(map_coordinates(g, [y / h * fy + 1, x / w * fx + 1], order=3, mode='nearest'), 0, 1)


def fbm(rng, h, w, fy, fx, n=4):
    """n fields, each twice as fine and half as strong as the one before"""
    return sum(field(rng, h, w, fy * 2 ** i, fx * 2 ** i) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
