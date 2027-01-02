"""Painting pictures by numbers: soft noise, masks, colour spaces, relief. Arrays in, arrays out; the caller brings the random generator, so its order of draws stays its own.
Only here because several scripts used exactly this formula. A noise with another formula is another noise: keep it where it is."""
import numpy as np
from scipy.ndimage import gaussian_filter

def noise(rng, h, w, s):
    """blurred white noise that repeats at every edge, spread 1; s: blur in pixels, one number or (down, across)"""
    n = gaussian_filter(rng.standard_normal((h, w)), s, mode='wrap'); return n / (n.std() + 1e-9)
def fbm(rng, h, w, s, octaves=4):
    """`noise` at s, s / 2, s / 4 ... on top of each other, each half as strong"""
    return sum(noise(rng, h, w, np.asarray(s) / 2 ** i) * .5 ** i for i in range(octaves)) / 1.6
def step(a, b, x):
    """0 below a, 1 above b, soft in between; a > b turns it round"""
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def normals(H, px):
    """height -> normals, green up; px: size of a pixel in the unit of H"""
    gx = np.gradient(H, axis=1) / px; gy = np.gradient(H, axis=0) / px; N = np.stack([-gx, gy, np.ones_like(H)], -1); return N / np.linalg.norm(N, axis=-1, keepdims=True)

def to_linear(c):
    """sRGB 0..1 -> linear"""
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def to_srgb(c):
    """linear -> sRGB, not clipped at 1"""
    return np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
