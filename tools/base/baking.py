"""From a shape to its pictures: rays for shade, and what Blender baked as plain arrays. bpy itself is never imported here."""
import numpy as np

def hemisphere(n):
    """n directions spread evenly over the half ball round +z"""
    k = np.arange(n) + .5; z = 1 - k / n; a = np.pi * (1 + 5 ** .5) * k; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], 1)
def pixels(image):
    """a Blender image as (height, width, 4), top row first"""
    w, h = image.size; A = np.empty(w * h * 4, np.float32); image.pixels.foreach_get(A); return A.reshape(h, w, 4)[::-1].copy()
def bgr8(a):
    """rgb 0..1 -> the 8-bit bgr that OpenCV writes"""
    return np.clip(a[..., ::-1] * 255 + .5, 0, 255).astype(np.uint8)
