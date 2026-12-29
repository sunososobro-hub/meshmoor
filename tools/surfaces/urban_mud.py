"""Rebake the two flat soil materials from the library's existing surface maps.

Run: python3 tools/surfaces/urban_mud.py (Pillow, NumPy).
Same 512px slots and UV scale; no geometry or additional runtime texture.
Albedo uses restrained damp/dry patches and embedded stone clusters. Normals
are blended from the matching soil/stone maps, not derived from albedo.
The mask follows the library's R=roughness, G=metalness, B=tint convention.
"""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2] / 'base/textures'
SIZE = 512
TARGETS = {
    'soil': ('dirt_hi_1024', (112, 86, 64), 63024, 90696, 16430),
    'weedy_soil': ('dirt_weedy_1024', (98, 84, 66), 59016, 93098, None),
}


def read(name, kind, size=SIZE):
    return np.asarray(Image.open(ROOT / 'ground' / f'{name}_{kind}.webp')
                      .convert('RGB').resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32)


def noise(rng, cells):
    # Wrap the control grid before interpolation so the baked material tiles.
    grid = np.pad(rng.random((cells, cells)).astype(np.float32), 2, mode='wrap')
    pad = 2 * SIZE // cells
    image = Image.fromarray(grid).resize((SIZE + 2 * pad,) * 2, Image.Resampling.BICUBIC)
    return np.clip(np.asarray(image)[pad:pad + SIZE, pad:pad + SIZE], 0, 1)


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def tone(a, mean):
    gray = a.mean(2, keepdims=True)
    a = gray + (a - gray) * .55
    return a / a.mean((0, 1)) * np.asarray(mean, dtype=np.float32)


def save(a, stem, limit, quality):
    image = Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8))
    path = ROOT / 'terrain' / (stem + '.webp')
    # Maintain or reduce the original transfer budget, without changing resolution.
    for q in range(quality, 49, -2):
        image.save(path, method=6, exact=True, quality=q)
        if path.stat().st_size <= limit:
            break
    else:
        raise RuntimeError(f'{path} exceeds {limit} bytes')


def bake(name, source, mean, c_limit, n_limit, mask_limit, seed):
    rng = np.random.default_rng(seed)
    basin = noise(rng, 4) * .55 + noise(rng, 16) * .30 + noise(rng, 64) * .15
    damp = smooth(basin, .32, .70)
    # Patchy stones are embedded in the earth, rather than a blanket of gravel.
    stone_noise = noise(rng, 16) * .60 + noise(rng, 64) * .40
    stone = smooth(stone_noise, .48, .78) * (.48 if name == 'soil' else .37) * (1 - damp * .5)
    stone = stone[..., None]

    base = tone(read(source, 'c'), mean)
    gravel = tone(np.tile(read('gravel_1024', 'c', SIZE // 2), (2, 2, 1)), (121, 110, 95))
    # Dry dust lightens the surface; damp earth is darker and a little less yellow.
    base *= (1.14 - .40 * damp[..., None]) * (1 + noise(rng, 128)[..., None] * .10)
    base *= 1 - damp[..., None] * np.array([.015, .035, .075], dtype=np.float32)
    color = base * (1 - stone) + gravel * stone
    # The game uses the baked luminance as detail on a world-scale tint.
    # Keep its average unchanged so this is not an exposure change.
    color *= np.asarray(mean, dtype=np.float32) / color.mean((0, 1))
    save(color, name + '_c', c_limit, 84)

    soil_n = read(source, 'n') / 127.5 - 1
    soil_n[..., :2] *= (1 - damp[..., None] * .28)
    stone_n = np.tile(read('gravel_1024', 'n', SIZE // 2), (2, 2, 1)) / 127.5 - 1
    normal = soil_n * (1 - stone) + stone_n * stone
    normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), .001)
    save((normal + 1) * 127.5, name + '_n', n_limit, 90)

    if mask_limit is not None:
        rough = read(source, 'orm')[..., 1]
        rough = np.clip(rough + 24 - damp * 48 + stone[..., 0] * 18, 110, 224)
        save(np.stack([rough, np.zeros_like(rough), np.zeros_like(rough)], 2),
             name + '_mask', mask_limit, 84)


def bake_all():
    for seed, (name, args) in enumerate(TARGETS.items(), 658):
        bake(name, *args, seed)


if __name__ == '__main__':
    bake_all()
