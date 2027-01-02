"""Railway surfaces seen from a driver's seat or a platform: concrete slab track on a viaduct, ballasted track, loose ballast, viaduct parapet.
  python3 tools/surfaces/railway.py [slab ballast sleepers parapet]      needs pillow, numpy and scipy; about half a minute
Writes base/textures/railway/<name>_1024_{c,n,orm}.webp. Fixed seed, so a rerun gives the same pictures.

Everything is modelled first as a height field in metres and the three maps are worked out from that, so the normal maps have the true steepness.
Drawn from scratch: shapes and stains by code; grain from surface/concrete_* (ambientCG Concrete048, CC0) and ground/cliff_rock_* (ambientCG Rock023, CC0).

Slab, sleepers, ballast: one tile = 3.6 x 3.6 m, track runs up the picture, track centre in the middle, wraps on all four sides.
  Gauge 1.435 m, rail centres 0.7525 m from the middle, a fastening every 0.6 m (first one 0.3 m from the edge). The rails are not in the picture: put a rail mesh on top.
  `track_sleepers` has the same stones along its left and right edge as `ballast`, so the two can lie side by side (same height up the picture).
Parapet: one tile = 4 x 1.75 m, top of the picture = top of the wall, wraps left to right only (clamp it vertically)."""
import os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

T = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'base/textures')
SS = 2                                  # drawn at twice the size, then halved
W = 1024 * SS
SIZE, GAUGE_C, STEP = 3.6, .7525, .6    # metres: tile, track centre to rail centre, between fastenings
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, k: a + (np.asarray(b, np.float32) - a) * (k[..., None] if np.ndim(k) else k)
mix2 = lambda a, b, k: a + (b - a) * k


class Field:
    """A picture w x h pixels for sx x sy metres. x grows to the right, y down the picture."""
    def __init__(self, w, h, sx, sy, seed, wrap_y=True):
        self.w, self.h, self.px, self.py = w, h, sx / w, sy / h
        self.sx, self.sy, self.mode = sx, sy, ('wrap' if wrap_y else 'nearest', 'wrap')
        self.rng = np.random.default_rng(seed)
        self.x = ((np.arange(w, dtype=np.float32) + .5) * self.px)[None]
        self.y = ((np.arange(h, dtype=np.float32) + .5) * self.py)[:, None]

    def noise(self, cx, cy):
        """smooth noise with cx by cy cells, 0..1, wraps"""
        g = self.rng.random((cy, cx)).astype(np.float32)
        yy = (np.arange(self.h) + .5) * cy / self.h - .5
        xx = (np.arange(self.w) + .5) * cx / self.w - .5
        for axis, t in ((0, yy), (1, xx)):
            n = g.shape[axis]; i = np.floor(t).astype(int); f = (t - i).astype(np.float32); f = f * f * (3 - 2 * f)
            f = f[:, None] if axis == 0 else f[None]
            g = np.take(g, i % n, axis) * (1 - f) + np.take(g, (i + 1) % n, axis) * f
        return g

    def fbm(self, cx, cy, octaves=5):
        s = sum(self.noise(cx << i, cy << i) / 2 ** i for i in range(octaves)) / (2 - 2 ** (1 - octaves))
        return np.clip((s - .5) * 1.5 + .5, 0, 1)

    def even(self, per_metre, octaves=5):
        """fbm with round, not stretched, blobs"""
        return self.fbm(round(per_metre * self.sx), max(1, round(per_metre * self.sy)), octaves)

    def dots(self, per_m2, r0, r1):
        """small round holes scattered about, 0..1"""
        m = np.zeros((self.h, self.w), np.float32); where = self.even(5, 3)
        for cx, cy, r in zip(*self.rng.uniform(0, 1, (2, int(per_m2 * self.sx * self.sy))), r0 * (r1 / r0) ** (self.rng.power(.45, int(per_m2 * self.sx * self.sy)))):
            if where[int(cy * self.h), int(cx * self.w)] < self.rng.uniform(.25, .75): continue
            at, x, y = near(self, cx * self.sx, cy * self.sy, r + 2 * self.px)
            m[at] = np.maximum(m[at], np.clip((r - np.hypot(x, y)) / self.px + .5, 0, 1))
        return m

    def blur(self, a, metres):
        return gaussian_filter(a, (metres / self.py, metres / self.px), mode=self.mode)

    def scan(self, name, metres, ox=0., oy=0., turn=False):
        """a grey library scan laid at `metres` per tile (must divide the picture to wrap), mean 0, about -1..1"""
        for e in ('webp', 'jpg'):
            p = f'{T}/{name}.{e}'
            if os.path.exists(p): break
        a = np.asarray(Image.open(p).convert('L'), np.float32)
        if turn: a = a.T
        a = (a - gaussian_filter(a, a.shape[0] / 8, mode='wrap')) / (a.std() * 2)
        n = a.shape[0]
        y, x = np.broadcast_arrays((self.y + oy) / metres * n, (self.x + ox) / metres * n)
        return map_coordinates(a, (y, x), order=1, mode='grid-wrap').astype(np.float32)

    def normal(self, h, limit=2.2):
        ax = 1 if self.mode[0] == 'wrap' else None
        dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * self.px)
        dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * self.py) if ax else np.gradient(h, self.py, axis=0)
        s = np.hypot(dx, dy); k = limit / np.maximum(s, limit)          # a picture cannot show a wall, only a steep slope
        v = np.stack([-dx * k, dy * k, np.ones_like(h)], 2)             # OpenGL, +Y up
        return v / np.linalg.norm(v, axis=2, keepdims=True)

    def ao(self, h, sizes, strength):
        """how much sky a point sees: lower than its surroundings = darker"""
        o = np.ones_like(h)
        for r in sizes: o *= 1 - np.clip((self.blur(h, r) - h) / r * strength, 0, .8)
        return o

    def save(self, name, c, h, rough, metal, ao, limit=2.2):
        n = self.normal(h, limit)
        half = lambda a: a.reshape(self.h // SS, SS, self.w // SS, SS, 3).mean((1, 3))
        n = half(n); n = n / np.linalg.norm(n, axis=2, keepdims=True) * 127.5 + 127.5
        orm = half(np.stack([ao * 255, rough * 255, metal * 255], 2))
        os.makedirs(f'{T}/railway', exist_ok=True)
        for a, end, q in ((half(c), 'c', 92), (n, 'n', 88), (orm, 'orm', 82)):
            f = f'{T}/railway/{name}_1024_{end}.webp'
            Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8)).save(f, quality=q, method=6)
            print(f'{os.path.getsize(f) // 1024:5} KB', os.path.relpath(f, T), a.mean((0, 1)).round(0))


# ---------------------------------------------------------------- loose stones
def stones(F, keep=lambda x, y: True):
    """crushed rock: every stone is a handful of cutting planes, the highest stone wins. Returns height and the number of the stone on top"""
    h = np.full((F.h, F.w), -.05, np.float32); who = np.zeros((F.h, F.w), np.int32)
    rng = np.random.default_rng(5061); count = 1
    for spacing, r0, r1, z0, z1 in ((.040, .020, .030, -.030, -.012), (.040, .017, .033, -.014, .004), (.046, .014, .038, .000, .013)):
        n = round(F.sx / spacing)
        for j in range(n):
            for i in range(n):
                cx, cy = (np.array((i, j)) + .5 + rng.uniform(-.46, .46, 2)) * F.sx / n
                r, cz = r0 + (r1 - r0) * rng.random() ** 1.3, rng.uniform(z0, z1)
                k = 6; ang = (np.arange(k) + rng.uniform(-.35, .35, k)) * 2 * np.pi / k + rng.uniform(0, 7)
                nz = np.concatenate([rng.uniform(.12, .75, k), rng.uniform(.9, 1, 2)]).astype(np.float32)
                ang = np.append(ang, rng.uniform(0, 7, 2)); flat = np.sqrt(1 - nz * nz)
                stretch, turn = rng.uniform(.58, 1), rng.uniform(0, 7)
                d = r * np.append(rng.uniform(.72, 1.02, k), rng.uniform(.5, .78, 2)); count += 1
                if not keep(cx, cy): continue
                m = int(r * 2.1 / F.px) + 1; ix, iy = int(cx / F.px), int(cy / F.py)
                xs, ys = np.arange(ix - m, ix + m + 1), np.arange(iy - m, iy + m + 1)
                px = ((xs + .5) * F.px - cx).astype(np.float32)[None]; py = ((ys + .5) * F.py - cy).astype(np.float32)[:, None]
                u = px * np.cos(turn) + py * np.sin(turn); v = (py * np.cos(turn) - px * np.sin(turn)) / stretch
                z = np.full(u.shape, 9, np.float32)
                for a, b, c, e in zip(np.cos(ang) * flat, np.sin(ang) * flat, nz, d): np.minimum(z, (e - a * u - b * v) / c, out=z)
                z = np.where(z > -r * .5, z + cz, -9)
                at = np.ix_(ys % F.h, xs % F.w); old = h[at]; up = z > old
                old[up] = z[up]; h[at] = old; w = who[at]; w[up] = count; who[at] = w
    return h, who, count


def stone_look(F, h, who, count):
    """colour and roughness of the stones"""
    rng = np.random.default_rng(5062)
    tone = np.clip(rng.normal(1, .13, count + 1), .66, 1.38); kind = rng.random(count + 1)
    tint = np.array([(122, 117, 109), (126, 114, 100), (109, 111, 111), (150, 145, 134)], np.float32)[np.searchsorted((.55, .8, .95), kind)]
    c = (tint * tone[:, None]).astype(np.float32)[who]
    p = np.asarray(Image.open(f'{T}/ground/cliff_rock_1024_c.webp').convert('L'), np.float32); p = (p - gaussian_filter(p, 60, mode='wrap')) / 40
    off = rng.integers(0, 1024, (count + 1, 2))                         # each stone is cut from another place of the rock
    yy, xx = np.mgrid[0:F.h, 0:F.w]
    grain = p[(yy // 2 + off[who, 0]) % 1024, (xx // 2 + off[who, 1]) % 1024]
    dust = F.fbm(7, 7)
    c *= (1 + np.clip(grain, -1, 1) * .16 + (F.noise(1024, 1024) - .5) * .12)[..., None]
    c = mix(c, (124, 112, 96), .10 + .20 * dust)                        # brake and road dust
    return c, .86 + .08 * dust + np.clip(grain, -1, 1) * .04


def occlude(F, c, h):
    o = F.ao(h, (.006, .016, .04), .62)
    return c * (.27 + .74 * o)[..., None], o


# ---------------------------------------------------------------- rail fastenings
def near(F, cx, cy, r):
    """a small window of the picture around a point in metres: index and local coordinates"""
    xs, ys = np.arange(int((cx - r) / F.px), int((cx + r) / F.px) + 1), np.arange(int((cy - r) / F.py), int((cy + r) / F.py) + 1)
    x, y = np.meshgrid((xs + .5) * F.px - cx, (ys + .5) * F.py - cy)
    return np.ix_(ys % F.h, xs % F.w), x.astype(np.float32), y.astype(np.float32)


def box(x, y, a, b, r=.008):
    """signed distance to a rounded rectangle"""
    qx, qy = np.abs(x) - a + r, np.abs(y) - b + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def fastening(F, h, part, cx, cy, top, plate):
    """One rail seat: pad or steel plate, and on each side of the rail a spring clip held down by a screw. part: 1 plate, 2 clip, 3 screw, 4 plastic"""
    at, x, y = near(F, cx, cy, .25)
    z, p = h[at], part[at]
    def put(d, height, kind, bevel=.004):
        new = top + height * smooth(0, -bevel, d); up = (d < 0) & (new > z); z[up] = new[up]; p[up] = kind
    if plate:                                                          # cast plate with two anchor bolts, on the slab
        put(box(x, y, .195, .092, .016), .022, 1, .006)
        for s in (-1, 1):
            bx, by = x - s * .165, y - s * .052
            put(np.hypot(bx, by) - .021, .027, 3); put(hexagon(bx, by, .0135), .044, 3)
    else: put(box(x, y, .165, .078, .01), .009, 4)
    lift = .022 if plate else .009
    for s in (-1, 1):
        u = x * s
        put(box(u - .118, y, .030, .070, .006), lift + .010, 4)        # guide plate
        path = [(.078, -.020), (.082, -.052), (.112, -.060), (.137, -.046), (.128, -.018), (.104, -.014)]
        for side in (1, -1):                                           # the two arms of the clip
            for (ax, ay), (bx, by) in zip(path, path[1:]):
                ex, ey = bx - ax, (by - ay); t = np.clip(((u - ax) * ex + (y * side - ay) * ey) / (ex * ex + ey * ey), 0, 1)
                d = np.hypot(u - ax - t * ex, y * side - ay - t * ey); r = .0078
                new = top + lift + .017 + np.sqrt(np.maximum(r * r - d * d, 0)); up = (d < r) & (new > z); z[up] = new[up]; p[up] = 2
        put(np.hypot(u - .110, y) - .019, lift + .027, 3, .003); put(hexagon(u - .110, y, .0125), lift + .046, 3, .003)
    h[at] = z; part[at] = p


def hexagon(x, y, r):
    return np.maximum(np.abs(y), np.abs(x) * .866 + np.abs(y) * .5) - r


PARTS = {1: ((84, 66, 53), .78, .55), 2: ((70, 57, 48), .62, .8), 3: ((98, 79, 64), .66, .7), 4: ((55, 53, 50), .7, 0.)}
def paint_parts(F, c, rough, metal, part):
    blotch = F.noise(300, 300) * .6 + F.noise(700, 700) * .4
    for k, (col, r, m) in PARTS.items():
        on = part == k; c[on] = (np.array(col) * (.72 + .56 * blotch[on])[:, None]); rough[on] = r + .2 * (blotch[on] - .5); metal[on] = m
        if k < 4: c[on] = mix(c[on], (122, 72, 42), np.clip(blotch[on] * 1.8 - .85, 0, .6))
    return c


def rust(F, c, part, width, amount):
    """brown dust ground off the rails: darkest beside the rail, drawn out along the track"""
    a = np.abs(F.x - F.sx / 2); d = np.abs(a - GAUGE_C)
    long = F.noise(160, 5) * .5 + F.noise(70, 12) * .3 + F.fbm(24, 24, 3) * .2
    k = np.exp(-(d / width) ** 2) * (.55 + .9 * long) * amount
    k = np.where(part > 0, k * .5, k)
    c = mix(c, c * np.array((.68, .53, .42), np.float32) + np.array((18, 10, 5), np.float32), np.clip(k, 0, .9))
    grease = np.exp(-(a / .30) ** 2) * (.4 + .8 * F.fbm(10, 4)) * .22  # soot and grease between the rails
    return c * (1 - grease - .20 * np.exp(-(d / .085) ** 2))[..., None]


# ---------------------------------------------------------------- concrete
def concrete(F, colour, scale=1.2, blot=(5, 5), turn=False):
    """cast concrete: scan for the grain, large soft patches, pores. Returns colour, height, roughness"""
    g = F.scan('surface/concrete_c', scale, turn=turn) * .6 + F.scan('surface/concrete_c', scale, .47, .31, turn=turn) * .4
    patch, fine = F.fbm(*blot), F.even(18, 5)
    pore = F.dots(150, .0016, .0050)
    c = np.array(colour, np.float32) * (1 + g * .055 + (patch - .5) * .20 + (fine - .5) * .11 - pore * .30)[..., None]
    c = mix(c, c * np.array((1.01, .99, .965), np.float32), F.even(.9, 4))
    return c, g * .0005 + (fine - .5) * .0012 - pore * .0022, .86 + (fine - .5) * .14 - g * .015


def cracks(F, n, length, wobble=.35):
    """a few hairline cracks, 0..1"""
    m = np.zeros((F.h, F.w), np.float32)
    for _ in range(n):
        x, y, a = F.rng.uniform(0, F.sx), F.rng.uniform(0, F.sy), F.rng.uniform(0, 7)
        for s in range(int(length * F.rng.uniform(.5, 1) / F.px)):
            a += F.rng.normal(0, wobble * .12); x += np.cos(a) * F.px; y += np.sin(a) * F.py
            m[int(y / F.py) % F.h, int(x / F.px) % F.w] = 1
    return np.clip(gaussian_filter(m, .8, mode='wrap') * 2.2, 0, 1)


# ---------------------------------------------------------------- the four pictures
def ballast():
    F = Field(W, W, SIZE, SIZE, 11)
    h, who, n = stones(F); c, r = stone_look(F, h, who, n); c, o = occlude(F, c, h)
    F.save('ballast', c, h * .8, r, np.zeros_like(h), o)


def sleepers():
    F = Field(W, W, SIZE, SIZE, 11)                                     # same seed as ballast(): same stones, same dust
    long, half, top = 1.25, .128, .026
    row = lambda y: abs((y % STEP) - STEP / 2)
    bare = lambda x, y: not (abs(x - SIZE / 2) < long + .012 and row(y) < half + .010) or (int(x * 9173 + y * 7919) % 97 == 0 and abs(abs(x - SIZE / 2) - GAUGE_C) > .3)
    h, who, n = stones(F, bare); c, r = stone_look(F, h, who, n)
    G = Field(W, W, SIZE, SIZE, 12); metal = np.zeros_like(h); part = np.zeros(h.shape, np.uint8)
    a = np.abs(G.x - SIZE / 2); k = np.floor(G.y / STEP).astype(int)
    rng = np.random.default_rng(13); tone = rng.uniform(.93, 1.06, 6); warm = rng.uniform(0, 1, 6)
    waist = half - .014 * smooth(.45, .15, a)                           # a little narrower in the middle
    chip = (G.fbm(200, 200, 3) - .5) * .006
    d = box(G.x - SIZE / 2, (G.y % STEP) - STEP / 2, long, 9, .02); d = np.maximum(d, np.abs((G.y % STEP) - STEP / 2) - waist) + np.maximum(chip, 0)
    cc, ch, cr = concrete(G, (138, 136, 129), 1.2, (9, 12), turn=True)
    cc *= tone[k][..., None]; cc = mix(cc, cc * np.array((1.02, .99, .94), np.float32), warm[k] * np.ones_like(d))
    dirt = smooth(.05, 0, -d) * .30 + smooth(.35, .8, G.fbm(20, 30, 4)) * .20
    cc = mix(cc, (96, 84, 70), dirt)
    dish = -.008 * smooth(.45, .30, a)
    sh = np.where(d < 0, top + dish + ch - .022 * smooth(-.016, 0, d), -9)
    on = sh > h; h = np.where(on, sh, h); c[on] = cc[on]; r = np.where(on, cr, r)
    for i in range(6):
        for s in (-1, 1): fastening(G, h, part, SIZE / 2 + s * GAUGE_C, (i + .5) * STEP, top, False)
    c = paint_parts(G, c, r, metal, part)
    c = rust(G, c, part, .17, .78)
    c, o = occlude(F, c, h)
    F.save('track_sleepers', c, h * .8, r, metal, o)


def slab():
    F = Field(W, W, SIZE, SIZE, 21); metal = np.zeros((W, W), np.float32); part = np.zeros((W, W), np.uint8)
    a = np.abs(F.x - SIZE / 2); edge = (F.fbm(90, 90, 3) - .5) * .008
    seam = np.minimum(F.y % SIZE, SIZE - F.y % SIZE) * np.ones_like(a)   # the joint lies on the edge of the tile, midway between two fastenings
    c, grain, r = concrete(F, (134, 132, 125), 1.2, (4, 3))             # deck
    plinth_c, pg, pr = concrete(F, (153, 150, 142), .9, (7, 5))
    d = np.abs(a - GAUGE_C) - .30 + np.maximum(edge, 0)                 # < 0 on a plinth
    d = np.maximum(d, .020 - seam + np.maximum(edge, 0))
    on = smooth(.002, -.002, d); up = smooth(0, -.018, d)
    c = mix(c, plinth_c, on); r = mix2(r, pr, on); h = mix2(grain, pg, on) + .07 * up
    worn = smooth(.03, .004, -d) * on * F.fbm(60, 60, 3)
    c = c * (1 + .16 * worn)[..., None]                                 # lighter along the worn edges
    # drain in the middle
    dd = a - .235 + edge * .6; down = smooth(.006, -.012, dd); inside = smooth(.004, -.01, dd)
    h = h - .075 * down
    wet = F.noise(26, 4) * .45 + F.fbm(12, 6, 4) * .55; flow = np.clip(1 - np.abs(a - .03 * (F.noise(1, 5) - .5)) / .17, 0, 1)
    silt = smooth(.42, .75, wet * .7 + flow * .35)
    bed = c * (.60 - .10 * flow)[..., None]; bed = mix(bed, (88, 79, 64), silt * .75); bed = bed * (1.12 - .22 * smooth(.17, .215, a) + .14 * (F.noise(200, 200) - .5))[..., None]
    c = mix(c, bed, inside); r = r - inside * silt * .16
    lip = np.exp(-((a - .262) / .016) ** 2); c = c * (1 + .10 * lip * F.noise(5, 40))[..., None]
    # joint: sealant in the deck, a gap between the plinths
    j = smooth(.011, .007, seam) * (1 - on); h = h - .012 * smooth(.016, .006, seam) * (1 - on)
    c = mix(c, (48, 46, 44), j * .88)
    c = c * (1 - .20 * smooth(.16, 0, seam) * F.fbm(40, 20, 3))[..., None]
    # water and dirt: along the foot of the plinths, across the deck towards the drain and the edge
    foot = np.where(d > 0, np.exp(-np.maximum(d, 0) / .035), 0)
    c = mix(c, (74, 69, 60), np.clip(foot * (.35 + .6 * F.fbm(30, 30, 3)), 0, .75) * (1 - inside))
    run = F.noise(5, 60) * .5 + F.noise(14, 110) * .5; long = F.noise(150, 4) * .6 + F.noise(320, 7) * .4
    c = c * (1 - .11 * smooth(.45, .9, run) * (1 - on) * (1 - inside) * F.fbm(6, 6, 3) - .13 * smooth(.45, .85, long) * (1 - on))[..., None]
    crack = cracks(F, 7, .5); c = c * (1 - .28 * crack * (1 - inside))[..., None]; h = h - crack * .0012
    top = .07
    for i in range(6):
        for s in (-1, 1): fastening(F, h, part, SIZE / 2 + s * GAUGE_C, (i + .5) * STEP, top, True)
    # rust washed out from under the plates, across the plinth
    y = np.abs((F.y % STEP) - STEP / 2); da = np.abs(a - GAUGE_C)
    wash = smooth(.30, .17, da) * smooth(.13, .05, y + (F.noise(40, 80) - .5) * .07) * smooth(.25, .75, F.noise(10, 130)) * on
    c = mix(c, (124, 88, 62), wash * .42)
    c = paint_parts(F, c, r, metal, part)
    c = rust(F, c, part, .135, .62)
    o = F.ao(h, (.008, .025, .06), .55)
    F.save('track_slab', c * (.42 + .62 * o)[..., None], h, r, metal, o, 1.6)





def parapet():
    w, hh, sx, sy = W, W // 2, 4., 1.75
    F = Field(w, hh, sx, sy, 31, wrap_y=False); x, y = F.x, F.y * np.ones_like(F.x)
    c, h, r = concrete(F, (158, 155, 146), 1., (6, 3))
    cope = .17                                                          # height of the coping
    panel = np.floor(x / 2).astype(int); t = np.array((1.03, .965), np.float32)[panel]; c = c * t[..., None]
    seam = np.minimum(x % 2, 2 - x % 2) * np.ones_like(y)
    # formwork: two faint board joints and the tie holes, filled with mortar
    for yy in (.72, 1.27):
        l = np.exp(-((y - yy - (F.noise(20, 1) - .5) * .004) / .0035) ** 2); h = h + .0012 * l; c = c * (1 - .10 * l * F.noise(40, 2))[..., None]
    lift = smooth(.72 - .002, .72 + .002, y) * .5 + smooth(1.27 - .002, 1.27 + .002, y) * .5; c = c * (1.02 - .045 * lift)[..., None]
    holes = [(px + ox, yy) for px in (0, 2) for ox in (.5, 1.5) for yy in (.50, 1.06, 1.52)]
    for hx, hy in holes:
        d = np.hypot(x - hx, F.y - hy); k = smooth(.019, .016, d); h = h - .005 * k; c = c * (1 - .20 * k)[..., None]
        c = c * (1 - .30 * np.exp(-((d - .0175) / .0025) ** 2))[..., None]
    # V joint between the panels
    v = smooth(.020, 0, seam); h = h - .018 * v; c = c * (1 - .50 * smooth(.010, .002, seam) - .10 * v)[..., None]
    # rain: everything starts under the coping or in a joint and thins out downwards
    low = cope + .012
    def runs(n, width, length, strength, xs=None, y0=low):
        m = np.zeros((hh, w), np.float32)
        for i in range(n):
            x0 = F.rng.uniform(0, sx) if xs is None else xs[i % len(xs)] + F.rng.normal(0, width * 1.2)
            ww, l, s = width * F.rng.uniform(.4, 1.6), length * F.rng.uniform(.25, 1.1) ** 1.4, strength * F.rng.uniform(.3, 1)
            t = (F.y - y0) / l; sway = np.sin(F.y * F.rng.uniform(3, 9) + F.rng.uniform(0, 7)) * .004
            dx = (x - x0 - sway + sx / 2) % sx - sx / 2
            m = np.maximum(m, m * .6 + np.exp(-(dx / (ww * (1 - .45 * np.clip(t, 0, 1)))) ** 2) * np.where((t > 0) & (t < 1), (1 - np.clip(t, 0, 1)) ** 1.3, 0) * s)
        return m
    break_up = .45 + .8 * (F.noise(330, 7) * .55 + F.fbm(50, 9, 3) * .45)
    veil = smooth(.35, .75, F.fbm(9, 2, 4)) * smooth(1.25, .15, y - cope + (F.noise(60, 1) - .5) * .9) * (y > cope)
    dark = runs(46, .020, 1.0, .55) + runs(70, .006, .8, .6) + runs(16, .022, 1.5, .8, (0, 2)) + veil * .38
    dark = np.clip(dark * break_up, 0, .85)
    c = mix(c, c * np.array((.46, .47, .45), np.float32), dark)
    lime = np.clip(runs(9, .008, .7, .8) * break_up, 0, .7); c = mix(c, (190, 188, 180), lime * .55)
    for hx, hy in holes[::5]: c = mix(c, (128, 92, 62), np.clip(runs(3, .006, .30, .6, (hx,), hy + .012) * break_up, 0, .6))
    c = mix(c, (92, 88, 76), smooth(1.35, 1.80, y + (F.even(3, 5) - .5) * .30) * .40)           # dirt rising from the foot
    # coping: stands out 25 mm, weathered on its upper edge, drip groove and shadow under it
    wob = (F.noise(180, 1) - .5) * .004; e = y - cope + wob
    onc = smooth(.003, -.003, e); moss = smooth(.095, .0, y + (F.fbm(90, 14, 5) - .5) * .12) * (.35 + .65 * F.fbm(14, 1, 3))
    cc, cg, cr = concrete(F, (170, 167, 157), 1., (11, 4)); cc = mix(cc, (84, 84, 74), moss * .62)
    gap = smooth(.008, .004, seam); cc = cc * (1 - .55 * gap)[..., None]
    cc = cc * (1 - .25 * smooth(-.030, -.004, e) * F.noise(90, 2))[..., None]
    under = np.where(e > 0, np.exp(-np.maximum(e, 0) / .022), 0)
    c = mix(c * (1 - .50 * under)[..., None], cc, onc)
    h = mix2(h, cg - .012 * gap, onc) + .025 * smooth(.004, -.010, e) - .02 * smooth(.016, 0, y); r = mix2(r, cr, onc) + dark * .06 * (1 - onc)
    o = F.ao(h, (.008, .025), .5) * (1 - .35 * under * (1 - onc))
    F.save('viaduct_parapet', c * (.45 + .58 * o)[..., None], h, np.clip(r, 0, 1), np.zeros_like(h), o, 1.4)


if __name__ == '__main__':
    jobs = {'ballast': ballast, 'sleepers': sleepers, 'slab': slab, 'parapet': parapet}
    for name in sys.argv[1:] or jobs: jobs[name]()
