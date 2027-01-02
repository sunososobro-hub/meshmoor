"""Taiwan sidewalk paving tiles (101-style): small light square tiles, not concrete slabs.

Writes base/textures/road/pavement_{c,n,mask}.webp at 512 px, seamless.
The pavement layer is the sidewalk/footway layer in tin-apocalypse; the
terrain/concrete layer stays for plazas and construction ground.
Mask: R = roughness, G = metalness (0), B = tint amount (0).
  python3 tools/surfaces/sidewalk_tiles.py      needs pillow and numpy
Fixed seed, so a rerun gives the same pictures.
"""
import os
import sys
import numpy as np
from PIL import Image
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import pixels

N = 512          # texture size, px (the projected texture array is 512)
TILES = 10       # tiles across one repeat: at a ~4 m repeat a tile is ~40 cm
GROUT = 2        # grout joint width, px
rng = np.random.default_rng(10127)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), 'base', 'textures', 'road')


def periodic_noise(cells):
    """Tileable value noise 0..1 at the given cell count (wraps by construction)."""
    g = rng.random((cells, cells))
    g = np.pad(g, 2, mode='wrap')
    im = Image.fromarray(g.astype(np.float32), 'F').resize(
        ((cells + 4) * N // cells,) * 2, Image.BICUBIC)
    o = 2 * N // cells
    return np.clip(np.asarray(im)[o:o + N, o:o + N], 0, 1)


def fbm(base=4):
    return sum(periodic_noise(base << i) / 2 ** i for i in range(5)) / 1.94


def normal_from_height(h, k=2.0):
    """OpenGL normal map (+Y up); roll() keeps it seamless."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    v = np.stack([-dx, dy, np.ones_like(h)], 2)
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    return v * 127.5 + 127.5


def save(a, name, quality, role):
    pixels.require(a, role, wrap='xy', name=name)       # stops here, before a flat picture or one with a seam is on disk
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(
        os.path.join(OUT, name), method=6, exact=True, quality=quality)
    print('wrote', os.path.join('base/textures/road', name))


# --- tile grid geometry: 1 on a tile face, 0 in the grout, soft bevel between
y, x = np.mgrid[0:N, 0:N].astype(np.float32)
cell = N / TILES
fx, fy = (x % cell) / cell, (y % cell) / cell
edge = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) * cell  # px to joint
face = np.clip((edge - GROUT / 2) / 2.5, 0, 1)          # bevel ramp
face = face * face * (3 - 2 * face)                     # smoothstep
col = np.floor(x / cell).astype(int) % TILES
row = np.floor(y / cell).astype(int) % TILES
shade = rng.random((TILES, TILES))[row, col]            # one shade per tile
warm = rng.random((TILES, TILES))[row, col]             # slight warm/cool per tile

# --- colour: light warm-grey tile, darker grout, dirt that does not repeat visibly
cloud = fbm(4)                                          # broad staining
fine = fbm(32)                                          # surface grain
speck = periodic_noise(128)
base = np.array([206., 203., 195.])                     # 101 pavement, sunlit
tile = base + ((shade - .5) * 11)[..., None]
tile[..., 0] += (warm - .5) * 5
tile[..., 2] -= (warm - .5) * 6
tile += ((cloud - .5) * 18 + (fine - .5) * 14 + (speck - .5) * 10)[..., None]
dirt = np.clip((fbm(8) - .62) * 2.2, 0, 1)              # worn dark patches
tile -= (dirt * 24)[..., None]
grout = np.array([152., 149., 142.]) + ((fine - .5) * 16)[..., None]
grout -= (dirt * 22)[..., None]
colour = grout + (tile - grout) * face[..., None]
colour -= ((1 - face) * 8)[..., None]                  # contact shadow in joint
save(colour, 'pavement_c.webp', 88, 'baseColor')

# --- normal: bevelled tile faces over recessed grout, plus grain
height = face * 2.2 + fine * .35 + speck * .12 - dirt * .2
save(normal_from_height(height, 1.6), 'pavement_n.webp', 92, 'normal')

# --- mask: matte tile, rougher grout and dirt
rough = 196 + (1 - face) * 34 + dirt * 26 + (fine - .5) * 18
save(np.stack([rough, np.zeros_like(rough), np.zeros_like(rough)], 2),
     'pavement_mask.webp', 90, 'data')
print(f'{TILES}x{TILES} tiles, mean colour {colour.mean((0, 1)).round(1)}')
