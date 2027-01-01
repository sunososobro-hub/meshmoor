"""Rebake asphalt/concrete PBR textures in place (same filenames, same R2 paths).

Procedural and seamless by construction: every noise octave uses a periodic
lattice, aggregate speckles wrap around the edges, and the normal map is
derived from a periodic height field, so tiles repeat with no visible seam.

    python3 tools/pbr_rebake.py            # write into base/textures/
    python3 tools/pbr_rebake.py --check    # generate in memory, verify only

Needs pillow and numpy. Outputs (existing paths only, nothing new):
  paving/asphalt_1024_{c,n,r}.webp   1024 source set
  road/asphalt_{c,n}.webp            512, mean 42 (as drawn.py)
  road/asphalt_unmarked_road_c.webp  same as asphalt_c
  road/asphalt_road_c.webp           mean 45 + double yellow centre line
  road/concrete_{unmarked_road,intersection}_c.webp  mean 144
  road/concrete_road_c.webp          + white centre line
  terrain/concrete_{c,n,mask}.webp   mean (141,138,131), mask R=roughness

A/B at the fixed Taipei 101 viewpoint: screenshot before/after at
tiecuo.pages.dev/#25.03306,121.56330,5,65,40 (same time of day).
"""
import os, sys
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'base', 'textures')
rng = np.random.default_rng(20261227)

def periodic_noise(n, cells):
    """Value noise on a wrapping lattice -> perfectly tileable."""
    lat = rng.random((cells, cells)).astype(np.float32)
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32) * cells / n
    y0, x0 = np.floor(ys).astype(int), np.floor(xs).astype(int)
    fy, fx = ys - y0, xs - x0
    sy, sx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = lat[y0 % cells, x0 % cells]; b = lat[y0 % cells, (x0 + 1) % cells]
    c = lat[(y0 + 1) % cells, x0 % cells]; d = lat[(y0 + 1) % cells, (x0 + 1) % cells]
    return (a * (1 - sx) + b * sx) * (1 - sy) + (c * (1 - sx) + d * sx) * sy

def fbm(n, base=4, octaves=6):
    out, amp, tot = np.zeros((n, n), np.float32), 1.0, 0.0
    for i in range(octaves):
        out += periodic_noise(n, base * 2 ** i) * amp; tot += amp; amp *= 0.55
    return out / tot

def speckles(n, count, rmin, rmax):
    """Aggregate stones stamped with wrap-around -> seamless."""
    h = np.zeros((n, n), np.float32)
    ys, xs = rng.integers(0, n, (2, count))
    rs = rng.uniform(rmin, rmax, count); vs = rng.uniform(0.35, 1.0, count)
    for y, x, r, v in zip(ys, xs, rs, vs):
        r = int(np.ceil(r))
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
        m = (xx * xx + yy * yy) <= r * r
        np.maximum.at(h, ((y + yy[m]) % n, (x + xx[m]) % n), v * (1 - np.sqrt(xx[m] ** 2 + yy[m] ** 2) / (r + 1)))
    return h

def normal_from_height(h, strength):
    gy, gx = np.gradient(h)  # periodic field -> wrapped gradient via roll diff
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    nx, ny, nz = -gx * strength, gy * strength, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / ln, ny / ln, nz / ln], 2) * 127.5 + 127.5

def asphalt(n, mean):
    cloud = fbm(n, 3, 5)                      # large patchiness / repairs
    agg = speckles(n, n * n // 90, 1, max(2, n // 256))
    fine = fbm(n, 64, 4)
    h = agg * 0.8 + fine * 0.35 + cloud * 0.25
    lum = (cloud - 0.5) * 26 + (fine - 0.5) * 18 + agg * 34 - 3
    warm = (fbm(n, 6, 4) - 0.5) * 7           # faint brown/grey drift
    d = np.stack([mean + lum + warm, mean + lum, mean + lum - warm * 0.6], 2)
    rough = np.clip(205 - agg * 55 + (cloud - 0.5) * 45 + (fine - 0.5) * 30, 120, 250)
    return d, normal_from_height(h, 2.6), rough

def concrete(n, mean):
    cloud = fbm(n, 3, 6)
    agg = speckles(n, n * n // 260, 1, max(2, n // 340))
    fine = fbm(n, 96, 4)
    pores = (periodic_noise(n, 128) > 0.93).astype(np.float32) * -22
    h = agg * 0.45 + fine * 0.3 + cloud * 0.4 + pores / 60
    lum = (cloud - 0.5) * 34 + (fine - 0.5) * 16 + agg * 20 + pores
    m = np.array(mean, np.float32)
    d = m[None, None, :] + lum[..., None] * np.array([1.0, 0.99, 0.96], np.float32)
    rough = np.clip(225 - agg * 30 + (cloud - 0.5) * 35 + (fine - 0.5) * 22, 150, 252)
    return d, normal_from_height(h, 1.7), rough

def save(a, rel, quality=88):
    out = os.path.join(ROOT, rel)
    if '--check' not in sys.argv:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out, method=6, exact=True, quality=quality)
    return rel, a

def seam(a):
    return float(max(np.abs(a[:, 0] - a[:, -1]).mean(), np.abs(a[0] - a[-1]).mean()))

def main():
    made = []
    d, nrm, rough = asphalt(1024, 46)
    made += [save(d, 'paving/asphalt_1024_c.webp'), save(nrm, 'paving/asphalt_1024_n.webp', 92),
             save(np.repeat(rough[..., None], 3, 2), 'paving/asphalt_1024_r.webp')]
    d, nrm, _ = asphalt(512, 42)
    made += [save(d, 'road/asphalt_c.webp'), save(nrm, 'road/asphalt_n.webp', 92),
             save(d, 'road/asphalt_unmarked_road_c.webp')]
    d, _, _ = asphalt(512, 45)
    d[:, 250:254] = d[:, 260:264] = (205, 165, 40)
    made += [save(d, 'road/asphalt_road_c.webp')]
    d, _, _ = concrete(512, (144, 144, 144))
    made += [save(d, 'road/concrete_unmarked_road_c.webp'), save(d, 'road/concrete_intersection_c.webp')]
    d = d.copy(); d[:, 254:258] = 215; d[0:3] = 100
    made += [save(d, 'road/concrete_road_c.webp')]
    d, nrm, rough = concrete(512, (141, 138, 131))
    mask = np.stack([rough, np.zeros_like(rough), np.zeros_like(rough)], 2)
    made += [save(d, 'terrain/concrete_c.webp'), save(nrm, 'terrain/concrete_n.webp', 92),
             save(mask, 'terrain/concrete_mask.webp')]
    for rel, a in made:
        print(f'{rel:45s} {a.shape[1]}x{a.shape[0]} mean={a.mean():6.1f} seam={seam(a):.2f}')
    # road marking files carry an intentional joint line (as in drawn.py), exempt from seam check
    assert all(seam(a) < 12 for rel, a in made if 'road_c' not in rel), 'seam too visible'
    print('OK', len(made), 'textures', '(check only)' if '--check' in sys.argv else 'written')

if __name__ == '__main__':
    main()
