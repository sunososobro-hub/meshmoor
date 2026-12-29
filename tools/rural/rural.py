"""Countryside working buildings: styles/taiwan/lowpoly/rural/ (factory, warehouse, farmhouse, betel nut booth, tin shed).
  python3 tools/rural/rural.py [name ...]        needs numpy
One mesh, vertex colours, no texture, no lettering, no real marks. Metres, origin at the middle of the plot, ground at y = 0, front +z, plinth down to y = -1."""
import json, math, os, sys
for d in ('street', 'shops'): sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d))
import numpy as np
from build import Mesh, OUT

CEMENT, FLOOR, CURB, CONC, CONC2, STEEL, DARK, FRAME, GLASS, WOOD, DWOOD, RUST, WHITE, YELLOW, BLACK = (
    '#9d9c97', '#b3aea3', '#8a877f', '#a9a79f', '#94928b', '#9aa3a8', '#33373a', '#565a5a', '#40565c', '#a9784b', '#6e4a31', '#8a5438', '#dcd9d0', '#d9ae35', '#2b2d2e')
TEAL, TEAL2, ZINC, ZINC2, MOSS, BLUEW = '#6f9c8d', '#5c877a', '#a7aeb0', '#8d9598', '#5f7d5f', '#4f6e7c'

def face(m, pts, col, out):
    """convex polygon seen from the side `out` points to, whatever order the corners came in"""
    p = [np.array(v, float) for v in pts]
    if np.cross(p[1] - p[0], p[2] - p[0]) @ np.array(out, float) < 0: p = p[::-1]
    for i in range(1, len(p) - 1): m.tri(p[0], p[i], p[i + 1], col)

def shade(c, k): return '#' + ''.join(f'{max(0, min(255, round(int(c[i:i + 2], 16) * k))):02x}' for i in (1, 3, 5))

def roof(m, e0, e1, r1, r0, cols, strip=.55, ribs=True, patches=(), under='#6b6f70'):
    """corrugated sheet: eave e0-e1, ridge r0-r1. cols alternate by strip; patches = {strip: colour}"""
    e0, e1, r1, r0 = (np.array(v, float) for v in (e0, e1, r1, r0)); n = max(1, round(np.linalg.norm(e1 - e0) / strip))
    up = np.cross(e1 - e0, r0 - e0); up /= np.linalg.norm(up); up = up if up[1] >= 0 else -up
    drop = np.array((0, -.05, 0)); patches = dict(patches)
    for i in range(n):
        a, b = i / n, (i + 1) / n; q = [e0 + (e1 - e0) * a, e0 + (e1 - e0) * b, r0 + (r1 - r0) * b, r0 + (r1 - r0) * a]
        col = patches.get(i, cols[i % len(cols)]); face(m, q, col, up)
        if ribs: m.beam(q[0] + up * .025, q[3] + up * .025, .07, shade(col, 1.12), .05, up=tuple(up))
    face(m, [e0 + drop, e1 + drop, r1 + drop, r0 + drop], under, -up)
    for a, b in ((e0, e1), (e0, r0), (e1, r1)): m.beam(a, b, .09, ZINC2, .12, up=tuple(up))

def ridge(m, a, b, col=ZINC2): m.beam(a, b, .26, col, .12)

def slab(m, w, d, front=None):
    """plinth w x d with a kerb; paving joints in front of z = front"""
    m.box(-w / 2, -1, -d / 2, w / 2, .1, d / 2, CEMENT); m.box(-w / 2, .05, d / 2 - .14, w / 2, .14, d / 2, CURB)
    if front is None: return
    nx = max(1, int(w / 1.2)); nz = max(1, int((d / 2 - .16 - front) / .8)); sx = (w - .2) / nx; sz = (d / 2 - .16 - front) / nz
    for i in range(nx):
        for j in range(nz):
            x, z = -w / 2 + .1 + i * sx, front + j * sz; face(m, [(x, .112, z), (x + sx - .05, .112, z), (x + sx - .05, .112, z + sz - .05), (x, .112, z + sz - .05)], shade(FLOOR, (1, .95, 1.03)[(i + j) % 3]), (0, 1, 0))

def put(m, sub, deg, x=0., y=0., z=0.):
    """add sub (built facing +z) turned about y and moved"""
    a = math.radians(deg); R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    m.p += [R @ p + (x, y, z) for p in sub.p]; m.n += [R @ n for n in sub.n]; m.c += sub.c

def rect(m, x0, y0, x1, y1, z, col): face(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], col, (0, 0, 1))

def window(m, deg, x, y, z, w, h, nx=3, bars=True, frame=FRAME, glass=GLASS, sill=CONC2):
    s = Mesh(); rect(s, -w / 2, 0, w / 2, h, .03, glass)
    for i in range(nx + 1): a = -w / 2 + i * w / nx; s.box(a - .03, 0, .02, a + .03, h, .09, frame)
    for b in (0, h): s.box(-w / 2 - .05, b - .04, .02, w / 2 + .05, b + .04, .1, frame)
    s.box(-w / 2 - .09, -.12, 0, w / 2 + .09, -.04, .16, sill)
    if bars:
        for i in range(1, nx * 2): a = -w / 2 + i * w / (nx * 2); s.beam((a, .02, .13), (a, h - .02, .13), .025, RUST)
        s.beam((-w / 2, h * .5, .13), (w / 2, h * .5, .13), .025, RUST)
    put(m, s, deg, x, y, z)

def fan(m, deg, x, y, z, r=.45):
    s = Mesh(); s.box(-r - .08, -r - .08, 0, r + .08, r + .08, .18, ZINC2); s.rod((0, 0, .18), (0, 0, .2), r, DARK, k=12, caps=True)
    for i in range(5): a = i * 1.2566; s.beam((0, 0, .215), (r * .85 * math.cos(a), r * .85 * math.sin(a), .215), .16, STEEL, .02, up=(0, 0, 1))
    s.rod((0, 0, .2), (0, 0, .24), .09, FRAME, k=8)
    for a, b in (((-r, 0), (r, 0)), ((0, -r), (0, r))): s.beam((a[0], a[1], .25), (b[0], b[1], .25), .025, ZINC)
    put(m, s, deg, x, y, z)

def ac(m, deg, x, y, z):
    s = Mesh(); s.box(-.45, 0, 0, .45, .6, .34, WHITE); s.rod((-.1, .3, .34), (-.1, .3, .355), .22, FRAME, k=10); s.rod((-.1, .3, .35), (-.1, .3, .365), .07, DARK, k=8)
    for i in range(3): s.box(.2, .15 + i * .13, .34, .4, .19 + i * .13, .35, FRAME)
    put(m, s, deg, x, y, z)

def vent(m, x, y, z):                    # spinning roof ventilator
    m.rod((x, y - .25, z), (x, y + .12, z), .2, ZINC2, k=10); m.ball((x, y + .3, z), .34, ZINC, 10, 5, .7)
    for i in range(8): a = i * .785; m.beam((x + .33 * math.cos(a), y + .13, z + .33 * math.sin(a)), (x + .27 * math.cos(a + .5), y + .46, z + .27 * math.sin(a + .5)), .035, FRAME)
    m.rod((x, y + .5, z), (x, y + .6, z), .08, ZINC2, k=8)

def water_tank(m, x, y, z, r=.6, h=1.3, legs=.7):
    for sx in (-1, 1):
        for sz in (-1, 1): m.beam((x + sx * r * .7, y, z + sz * r * .7), (x + sx * r * .6, y + legs, z + sz * r * .6), .09, FRAME)
    b = y + legs; m.box(x - r * .8, b - .08, z - r * .8, x + r * .8, b, z + r * .8, FRAME); m.rod((x, b, z), (x, b + h, z), r, '#bfc5c6', k=14); m.rod((x, b + h, z), (x, b + h + .22, z), r, ZINC, .12, k=14)
    for k in (.25, .55, .85): m.rod((x, b + h * k, z), (x, b + h * k + .05, z), r + .02, ZINC2, k=14, caps=False)

def pipe(m, pts, r=.06, col=ZINC2):
    for a, b in zip(pts, pts[1:]): m.rod(a, b, r, col, k=6)

def drum(m, x, y, z, col='#4f6b78', r=.29, h=.88):
    m.rod((x, y, z), (x, y + h, z), r, col, k=12)
    for k in (.02, .33, .66, .96): m.rod((x, y + h * k, z), (x, y + h * k + .035, z), r + .018, shade(col, .72), k=12, caps=False)

def pallet(m, x, y, z, w=1.2, d=.9):
    for k in (0, 1, 2): a = x - w / 2 + k * (w - .12) / 2; m.box(a, y, z - d / 2, a + .12, y + .09, z + d / 2, DWOOD)
    for k in range(5): a = z - d / 2 + k * (d - .14) / 4; m.box(x - w / 2, y + .09, a, x + w / 2, y + .125, a + .14, WOOD)

def crate(m, x, y, z, col, w=.55, h=.32, d=.4):
    """open plastic crate: rim, corner posts, dark inside"""
    m.box(x - w / 2 + .03, y + .02, z - d / 2 + .03, x + w / 2 - .03, y + h - .09, z + d / 2 - .03, shade(col, .55))
    for y0, y1 in ((y, y + .07), (y + h - .08, y + h)):
        m.box(x - w / 2, y0, z + d / 2 - .04, x + w / 2, y1, z + d / 2, col); m.box(x - w / 2, y0, z - d / 2, x + w / 2, y1, z - d / 2 + .04, col)
        for s in (-1, 1): m.box(x + s * w / 2 - (.04 if s > 0 else 0), y0, z - d / 2 + .04, x + s * w / 2 + (.04 if s < 0 else 0), y1, z + d / 2 - .04, col)
    for i in range(4): a = x - w / 2 + i * (w - .05) / 3; m.box(a, y + .07, z + d / 2 - .035, a + .05, y + h - .08, z + d / 2 - .005, col)

def gas(m, x, y, z, col='#b9bdb8'):
    m.rod((x, y, z), (x, y + .09, z), .16, DARK, k=10, caps=False); m.rod((x, y + .07, z), (x, y + .62, z), .17, col, k=10); m.ball((x, y + .62, z), .17, col, 10, 4, .55); m.rod((x, y + .7, z), (x, y + .8, z), .07, FRAME, k=8)

def planks(m, x, y, z, n=7, h=2.0, lean=.4, col=WOOD):
    for i in range(n): a = x + i * .1; m.beam((a, y, z + lean), (a + .03 * (i % 3 - 1), y + h * (.75 + .08 * (i % 4)), z), .07, shade(col, (1, .85, 1.1)[i % 3]), .04)

def tyre(m, x, y, z, r=.36): m.rod((x, y, z), (x, y + .2, z), r, BLACK, k=12); m.rod((x, y + .2, z), (x, y + .205, z), r * .52, '#55585a', k=12)

def plant(m, x, y, z, r=.2, seed=0):
    m.rod((x, y, z), (x, y + .3, z), r * .72, '#9c6247', r, k=8); m.ball((x, y + .46, z), r * 1.15, '#4f7f3c', 7, 4, .9, .55, seed); m.ball((x + r * .4, y + .62, z), r * .7, '#659647', 6, 3, 1., .5, seed + 1)

def stripes(m, x0, x1, y0, y1, z0, z1, n):
    """yellow and black kerb along x"""
    for i in range(n): a = x0 + i * (x1 - x0) / n; m.box(a, y0, z0, a + (x1 - x0) / n, y1, z1, YELLOW if i % 2 == 0 else BLACK)

def streaks(m, deg, x, y, z, w, n, col, seed=0):
    """water marks running down a wall"""
    r = np.random.default_rng(seed); s = Mesh()
    for i in range(n):
        a = -w / 2 + w * (i + r.random()) / n; h = .3 + .9 * r.random(); b = .03 + .05 * r.random()
        face(s, [(a - b, 0, 0), (a + b, 0, 0), (a, -h, 0)], col, (0, 0, 1))
    put(m, s, deg, x, y, z)

# ---------------------------------------------------------------- factory: twin gable roofs, tall sliding door
def factory():
    m = Mesh(); W, F, B, H, TOP = 5.0, 3.0, -4.6, 5.9, 7.5; slab(m, 12.4, 10.8, F)
    wall = '#aaa79d'; m.box(-W, .1, B, W, H, F, wall); m.box(-W - .04, .1, B - .04, W + .04, .75, F + .04, CONC2)
    for x in (-W + .1, -2.55, 0, 2.55, W - .1): m.box(x - .13, .1, F - .02, x + .13, H, F + .12, shade(wall, 1.08)); m.box(x - .13, .1, B - .12, x + .13, H, B + .02, shade(wall, 1.08))
    for y in (3.95, H - .12):
        m.box(-W - .08, y, F, W + .08, y + .16, F + .14, CONC); m.box(-W - .08, y, B - .14, W + .08, y + .16, B, CONC)
        for s in (-1, 1): m.box(min(s * W, s * (W + .1)), y, B, max(s * W, s * (W + .1)), y + .16, F, CONC)
    # two gables side by side, ridge running front to back
    for c, seed in ((-2.5, 1), (2.5, 2)):
        for z, out in ((F, 1), (B, -1)):
            face(m, [(c - 2.5, H, z), (c + 2.5, H, z), (c, TOP, z)], TEAL2, (0, 0, out))
            for i in range(1, 16):
                x = c - 2.5 + i * 5 / 16; t = H + (TOP - H) * (1 - abs(x - c) / 2.5)
                if t > H + .2: m.box(x - .03, H, z + (0 if out > 0 else -.035), x + .03, t - .07, z + (.035 if out > 0 else 0), shade(TEAL, 1.1))
        for s in (-1, 1):
            roof(m, (c + s * 2.55, H - .02, F + .28), (c + s * 2.55, H - .02, B - .28), (c, TOP + .06, B - .28), (c, TOP + .06, F + .28), (TEAL, TEAL, shade(TEAL, .94)), patches={3 + seed: ZINC, 9: shade(TEAL, .82), 12 if s > 0 else 6: '#7d8f84'})
        ridge(m, (c, TOP + .1, F + .3), (c, TOP + .1, B - .3), TEAL2)
        for z in (1.2, -1.8): vent(m, c, TOP + .2, z)
    m.box(-.14, H - .06, B - .2, .14, H + .04, F + .2, ZINC2)          # valley gutter
    for x in (-3.75, -1.3, 1.3, 3.75): window(m, 0, x, 4.45, F + .02, 1.75, .95, 4)
    # sliding door in two leaves on a rail, a small door at its left
    m.box(-1.75, 3.52, F + .1, 3.05, 3.68, F + .26, RUST)
    for x0, x1 in ((-.55, 1.2), (1.22, 2.98)):
        m.box(x0, .12, F + .06, x1, 3.5, F + .16, '#5d6260')
        for i in range(10): a = x0 + .04 + i * (x1 - x0 - .08) / 10; m.box(a, .16, F + .16, a + .08, 3.46, F + .19, ('#737976', '#6b706d', '#7a7066')[i % 3])
        for y in (.3, 1.8, 3.3): m.box(x0, y, F + .19, x1, y + .09, F + .215, DARK)
    m.box(-1.62, .12, F + .03, -.68, 2.45, F + .12, '#77807c'); m.box(-1.54, .2, F + .12, -.76, 2.37, F + .14, '#66706c'); m.box(-.92, 1.2, F + .14, -.84, 1.32, F + .18, DARK)
    m.box(-1.75, 2.55, F, -.55, 2.66, F + .55, ZINC2)
    for x in (-3.9, -2.6): fan(m, 0, x, 2.9 if x < -3 else 2.75, F, .46 if x < -3 else .34)
    for x, y in ((-3.9, 1.35), (-3.3, 1.5), (-3.9, .95)): m.box(x - .22, y - .15, F, x + .22, y + .25, F + .16, ZINC)
    pipe(m, [(-3.9, 2.35, F + .1), (-3.9, 1.6, F + .1)]); pipe(m, [(-3.3, 3.9, F + .12), (-3.3, 1.75, F + .12)], .04); pipe(m, [(-W - .08, H, F - .2), (-W - .08, .15, F - .2)], .08); pipe(m, [(W + .08, H, F - .2), (W + .08, .15, F - .2)], .08)
    ac(m, 0, 4.2, 2.6, F + .02); m.box(3.6, 3.1, F, 4.05, 3.45, F + .3, CONC); streaks(m, 0, 0, 3.95, F + .145, 9.6, 22, shade(wall, .82), 3); streaks(m, 0, 0, H - .1, F + .145, 9.6, 14, shade(wall, .85), 4)
    for s, deg in ((1, 90), (-1, -90)):
        x = s * (W + .02)
        for z in (1.6, -.6, -2.8):
            window(m, deg, x, 4.45, z, 1.6, .95, 4); window(m, deg, x, 1.45, z, 1.5, 1.2, 3)
        for z in (.5, -1.7): fan(m, deg, x, 3.2, z, .36)
        for z in (2.75, .5, -1.7, -3.9): m.box(min(s * W, s * (W + .1)), .1, z - .13, max(s * W, s * (W + .1)), H, z + .13, shade(wall, 1.08))
        ac(m, deg, x, 2.85, -3.7)
    for x in (-3, 0, 3): window(m, 180, x, 4.45, B - .02, 1.6, .95, 4)
    water_tank(m, 4.3, H + .1, -4.0, .55, 1.15, 1.4)
    # loading ramp, kerb, a pallet and a drum
    face(m, [(-1.0, .24, F + .1), (3.1, .24, F + .1), (3.1, .12, F + 1.1), (-1.0, .12, F + 1.1)], CONC, (0, 1, .1))
    stripes(m, 2.9, 5.4, .11, .2, 4.95, 5.2, 8); stripes(m, -2.0, -1.2, .11, .2, F + .9, F + 1.05, 4)
    pallet(m, -4.2, .11, 4.2); pallet(m, -4.2, .24, 4.2); drum(m, -3.2, .11, 3.6); drum(m, 5.4, .11, 1.0, '#7a6a4a')
    return m

# ---------------------------------------------------------------- warehouse: long tin shed on a loading dock
def warehouse():
    m = Mesh(); W, F, B, H, TOP = 7.5, 2.0, -5.0, 5.4, 6.9; MID = (F + B) / 2; slab(m, 17.0, 12.6, F + 1.6)
    sheet, sheet2 = '#8e9a9d', '#54767a'; m.box(-W, .1, B, W, 1.3, F, CONC); m.box(-W, 1.3, B, W, H, F, sheet)
    # ribbed wall sheets, some bays repainted teal
    n = 44
    for i in range(n):
        x = -W + (i + .5) * 2 * W / n; col = sheet2 if i < 9 or i >= 36 or i in (15, 27) else (sheet, shade(sheet, .93))[i % 2]
        m.box(x - W / n, 1.3, F, x + W / n, H, F + .02, col); m.box(x - .04, 1.3, F + .02, x + .04, H, F + .06, shade(col, 1.14))
        m.box(x - W / n, 1.3, B - .02, x + W / n, H, B, col); m.box(x - .04, 1.3, B - .06, x + .04, H, B - .02, shade(col, 1.14))
    for s, deg in ((1, 90), (-1, -90)):
        x = s * W
        face(m, [(x, H, F), (x, H, B), (x, TOP, MID)], sheet, (s, 0, 0))
        for i in range(20):
            z = B + (i + .5) * (F - B) / 20; t = H + (TOP - H) * (1 - abs(z - MID) / ((F - B) / 2))
            m.box(min(x, x + s * .04), 1.3, z - .04, max(x, x + s * .04), t - .05, z + .04, sheet2 if i % 7 < 3 else shade(sheet, 1.1))
        for z, y in ((.6, 3.3), (-1.3, 3.3), (-3.2, 3.3), (-1.3, 1.6)): window(m, deg, x + s * .05, y, z, 1.0, .9, 2)
        pipe(m, [(x + s * .1, H, F - .15), (x + s * .1, .15, F - .15)], .08)
        ac(m, deg, x + s * .05, 1.7, -3.6)
    roof(m, (-W - .35, H - .12, F + .4), (W + .35, H - .12, F + .4), (W + .35, TOP + .05, MID), (-W - .35, TOP + .05, MID), (ZINC, shade(ZINC, .93), ZINC), patches={4: ZINC2, 13: '#8fa0a0', 21: ZINC2})
    roof(m, (-W - .35, H - .12, B - .4), (W + .35, H - .12, B - .4), (W + .35, TOP + .05, MID), (-W - .35, TOP + .05, MID), (ZINC, shade(ZINC, .93)), patches={7: ZINC2, 18: '#8fa0a0'})
    ridge(m, (-W - .4, TOP + .1, MID), (W + .4, TOP + .1, MID))
    # skylights and ventilators
    slope = (TOP + .05 - (H - .12)) / (F + .4 - MID)
    Y = lambda z: TOP + .05 - abs(z - MID) * slope
    for x in (-5.2, -2.0, 1.2, 4.4):
        face(m, [(x, Y(1.0) + .07, 1.0), (x + .7, Y(1.0) + .07, 1.0), (x + .7, Y(-.3) + .07, -.3), (x, Y(-.3) + .07, -.3)], '#c9d3cf', (0, 1, 0))
    for x in (-4.0, -2.9, 3.0): vent(m, x, TOP + .2, MID)
    water_tank(m, 6.3, Y(-3.2) - .05, -3.2, .55, 1.1, .7)
    # canopy over the dock
    roof(m, (-W - .2, 3.95, F + 1.55), (W + .2, 3.95, F + 1.55), (W + .2, 4.5, F), (-W - .2, 4.5, F), (ZINC, ZINC2))
    for x in (-7.2, -3.6, 0, 3.6, 7.2): pipe(m, [(x, 3.3, F + .03), (x, 3.98, F + 1.25)], .04, FRAME)
    # the dock, two roller shutters, two doors
    m.box(-W, .1, F, W - 1.3, 1.1, F + 1.2, CONC); m.box(-W, 1.1, F, W - 1.3, 1.16, F + 1.22, CONC2); stripes(m, -W, W - 1.3, .95, 1.1, F + 1.2, F + 1.24, 34)
    for k in range(6): m.box(W - 1.3, .1, F + k * .2, W - .1, 1.16 - (k + 1) * .16, F + (k + 1) * .2, CONC2)
    for x in (-3.0, 2.4):
        m.box(x - 1.35, 1.16, F + .06, x + 1.35, 3.75, F + .09, '#a3a8a6')
        for i in range(15): y = 1.18 + i * .17; m.box(x - 1.35, y, F + .09, x + 1.35, y + .13, F + .115, ('#a3a8a6', '#979d9b')[i % 2])
        for s in (-1, 1): m.box(x + s * 1.35 - .07, 1.16, F + .05, x + s * 1.35 + .07, 3.8, F + .15, FRAME)
        m.box(x - 1.45, 3.75, F + .04, x + 1.45, 4.05, F + .24, ZINC2); m.box(x - .2, 1.28, F + .115, x + .2, 1.36, F + .14, DARK)
    for x in (-5.6, -.5): m.box(x - .45, 1.16, F + .05, x + .45, 3.25, F + .09, '#7d8684'); m.box(x + .22, 2.15, F + .09, x + .32, 2.25, F + .13, DARK)
    for x in (-3.0, 2.4): m.box(x - .2, 4.12, F + .06, x + .2, 4.28, F + .3, DARK)
    for x, y in ((-6.6, 2.0), (6.2, 2.3)): m.box(x - .25, y, F + .05, x + .25, y + .55, F + .2, ZINC)
    drum(m, -.2, 1.16, F + .55, '#aab0ae'); drum(m, .45, 1.16, F + .7); pallet(m, 1.6, 1.16, F + .6, 1.0, .8); pallet(m, 1.6, 1.29, F + .6, 1.0, .8)
    for k in range(3): m.box(1.2 + k * .28, 1.42, F + .35, 1.45 + k * .28, 1.72 - .08 * (k % 2), F + .85, ('#b89a6a', '#a8895a')[k % 2])
    stripes(m, -8.2, -6.6, .11, .2, 6.0, 6.2, 6); stripes(m, 6.6, 8.2, .11, .2, 6.0, 6.2, 6)
    for x in (-7.9, 7.9):
        for i in range(5): m.rod((x, .1 + i * .2, F + 1.7), (x, .3 + i * .2, F + 1.7), .09, YELLOW if i % 2 == 0 else BLACK, k=8)
    return m

# ---------------------------------------------------------------- farmhouse: red brick, patched tin roof, lean-to
def brickwall(m, x0, x1, y0, y1, z0, z1, seed=0):
    """a brick block: mortar core, bricks on all four faces"""
    MORTAR, B = '#b7a591', ('#a25940', '#97513a', '#ad6648', '#8d4b37'); m.box(x0, y0, z0, x1, y1, z1, MORTAR); r = np.random.default_rng(seed)
    for (a, b), o, deg in (((x0, x1), (0, z1), 0), ((x0, x1), (0, z0), 180), ((z0, z1), (x1, 0), 90), ((z0, z1), (x0, 0), -90)):
        w = b - a; s = Mesh(); row = 0; y = y0
        while y < y1 - .05:
            u = -w / 2 + (.21 if row % 2 else 0); first = -w / 2
            if row % 2: rect(s, first, y, u - .025, min(y + .135, y1), .012, B[row % 4])
            while u < w / 2 - .02:
                rect(s, u, y, min(u + .42, w / 2) - .025, min(y + .135, y1), .012, B[int(r.integers(4))]); u += .42
            y += .16; row += 1
        c = (a + b) / 2; put(m, s, deg, c if deg in (0, 180) else o[0], 0, o[1] if deg in (0, 180) else c)

def farmhouse():
    m = Mesh(); X0, X1, F, B, H, TOP = -4.6, 2.2, 1.4, -3.0, 3.0, 4.6; MID = (F + B) / 2; C = (X0 + X1) / 2; slab(m, 11.4, 8.4)
    brickwall(m, X0, X1, .1, H, B, F, 5); m.box(X0 - .03, .1, B - .03, X1 + .03, .45, F + .03, CONC2)
    for s, x in ((-1, X0), (1, X1)):
        face(m, [(x, H, F), (x, H, B), (x, TOP, MID)], '#9a543d', (s, 0, 0))
        for k in range(1, 9):
            y = H + k * .17
            if y < TOP - .12: h = (F - B) / 2 * (1 - (y - H) / (TOP - H)) - .06; m.box(min(x, x + s * .012), y, MID - h, max(x, x + s * .012), y + .025, MID + h, '#b7a591')
        window(m, 90 * s, x + s * .02, 3.45, MID, .5, .45, 2, False, DWOOD)
    col = (MOSS, MOSS, '#4f6b52'); pale = {2: ZINC, 3: ZINC, 8: ZINC2, 12: ZINC, 13: shade(ZINC, .92)}
    roof(m, (X0 - .4, H - .1, F + .55), (X1 + .4, H - .1, F + .55), (X1 + .4, TOP + .05, MID), (X0 - .4, TOP + .05, MID), col, .5, patches=pale)
    roof(m, (X0 - .4, H - .1, B - .55), (X1 + .4, H - .1, B - .55), (X1 + .4, TOP + .05, MID), (X0 - .4, TOP + .05, MID), col, .5, patches={5: ZINC, 10: RUST, 11: ZINC2})
    ridge(m, (X0 - .45, TOP + .1, MID), (X1 + .45, TOP + .1, MID), '#4c6450')
    pipe(m, [(X0 - .4, H - .18, F + .58), (X1 + .4, H - .18, F + .58)], .06); pipe(m, [(X0 - .3, H - .18, F + .5), (X0 + .08, H - .5, F + .08), (X0 + .08, .2, F + .08)], .05)
    # door and two barred windows
    m.box(C - .65, .25, F + .01, C + .65, 2.45, F + .08, DWOOD)
    for s in (-1, 1):
        for i in range(4): a = C + s * .31 - .27 + i * .14; m.box(a, .3, F + .08, a + .11, 2.36, F + .1, shade(WOOD, (.8, .9, .74, .86)[i]))
    m.box(C - .72, 2.45, F, C + .72, 2.62, F + .12, CONC); m.box(C - .02, .3, F + .1, C + .02, 2.36, F + .12, DARK)
    for x in (-3.55, 1.0): window(m, 0, x, 1.25, F + .02, 1.05, 1.0, 2, True, DWOOD, '#354347', CONC); m.box(x - .68, 2.3, F, x + .68, 2.45, F + .1, CONC)
    for x in (-3, .6): window(m, 180, x, 1.4, B - .02, 1.0, .9, 2, True, DWOOD)
    m.box(.05, 1.6, F, .35, 2.05, F + .16, ZINC); m.box(.08, 1.66, F + .16, .32, 1.85, F + .17, GLASS)
    # step and terrace
    m.box(X0 - .1, .1, F, X1 + .1, .24, F + .9, CONC); m.box(C - .9, .1, F + .9, C + .9, .17, F + 1.3, CONC2)
    # lean-to on timber posts
    roof(m, (5.4, 2.35, F + .2), (5.4, 2.35, B + .3), (X1, 2.95, B + .3), (X1, 2.95, F + .2), (ZINC, '#7f8f7c', ZINC2), .5, patches={2: RUST})
    for z in (F, B + .5):
        m.beam((5.15, .1, z), (5.15, 2.34, z), .14, DWOOD); m.beam((X1, 2.75, z), (5.3, 2.28, z), .11, DWOOD); m.beam((5.15, 1.75, z), (4.6, 2.35, z), .08, DWOOD)
    m.beam((5.15, 2.3, F + .1), (5.15, 2.3, B + .4), .12, DWOOD)
    # things under the lean-to and by the wall
    planks(m, 4.2, .1, B + .55, 7, 2.1, .45); water_tank(m, 3.2, .1, -2.1, .45, .9, .35)
    drum(m, 3.0, .1, -.9, '#3f4a44', .3, .8)
    for i, (x, z) in enumerate(((3.6, .4), (4.25, .5), (3.9, -.2))):
        for k in range(2 - (i == 2)): crate(m, x, .1 + k * .34, z, ('#c9a227', '#3f7a4a', '#4f6e9c')[(i + k) % 3])
    pipe(m, [(2.5, .12, .9), (3.0, 1.5, .3)], .04, RUST); pipe(m, [(2.7, .12, 1.0), (3.15, 1.5, .4)], .04, RUST)
    for k, c in enumerate(('#b23a2c', '#c9a227', '#b23a2c')): crate(m, -4.05, .24 + k * .33, F + .42, c)
    for k, c in enumerate(('#3f7a4a', '#b23a2c', '#3f7a4a')): crate(m, .35, .24 + k * .33, F + .45, c)
    for k, c in enumerate(('#c9a227', '#3f7a4a')): crate(m, 1.0, .24 + k * .33, F + .5, c)
    # bench, a trough with a tap, gas bottle, pots
    m.box(-3.2, .62, F + .2, -1.9, .7, F + .55, WOOD)
    for x in (-3.1, -2.0): m.box(x - .05, .24, F + .23, x + .05, .62, F + .52, DWOOD)
    m.box(1.45, .24, F + .1, 2.55, .75, F + .7, CONC); m.box(1.55, .75, F + .2, 2.45, .752, F + .6, '#465a5c'); pipe(m, [(2.0, .75, F + .05), (2.0, 1.15, F + .05), (2.0, 1.15, F + .25)], .025)
    gas(m, 2.95, .1, F + .7); plant(m, -4.9, .1, F + .7, .18, 2); plant(m, -4.4, .1, F + 1.1, .14, 4)
    m.rod((-3.9, .1, F + 1.2), (-3.9, .4, F + 1.2), .18, ZINC, .22, k=10)
    return m

# ---------------------------------------------------------------- betel nut booth: tin kiosk, big window, ring lamps
def ring(m, x, y, z, r, col, w=.045, k=16):
    for i in range(k):
        a, b = 6.2832 * i / k, 6.2832 * (i + 1) / k; m.beam((x + r * math.cos(a), y + r * math.sin(a), z), (x + r * math.cos(b), y + r * math.sin(b), z), w, col, .04, up=(0, 0, 1))

def zig(m, x0, x1, y, z, col, amp=.06, n=12):
    for i in range(n): a = x0 + i * (x1 - x0) / n; m.beam((a, y + (amp if i % 2 else -amp), z), (a + (x1 - x0) / n, y - (amp if i % 2 else -amp), z), .035, col, .03, up=(0, 0, 1))

def betel():
    m = Mesh(); W, F, B = 1.6, .7, -1.7; slab(m, 4.4, 4.4)
    BOARD, TIN = '#c9d6d2', '#6f959a'; PINK, LIME, CYAN = '#e2679f', '#8fd15a', '#54c3d6'
    # body around an open counter window
    def sheet(x0, x1, y0, y1, z0, z1, n):
        m.box(x0, y0, z0, x1, y1, z1, TIN)
        for i in range(n): a = x0 + (i + .5) * (x1 - x0) / n; m.box(a - .025, y0, z1, a + .025, y1, z1 + .03, shade(TIN, 1.18))
    sheet(-W, W, .1, 1.15, F - .1, F, 18)
    m.box(-W, .1, B, W, 2.75, B + .08, TIN)
    for s in (-1, 1):
        x0, x1 = sorted((s * W, s * (W - .08))); m.box(x0, .1, B + .08, x1, 2.75, F - .1, TIN)
        for i in range(12): z = B + .2 + i * .18; m.box(min(s * W, s * (W + .03)), .1, z, max(s * W, s * (W + .03)), 2.75, z + .05, shade(TIN, 1.18))
        a, b = sorted((s * W, s * (W - .14))); m.box(a, 1.15, F - .1, b, 2.75, F, TIN)
    m.box(-W, 2.3, F - .1, W, 2.75, F, TIN); m.box(-W + .08, .11, B + .08, W - .08, .14, F - .1, '#6a665f')
    # window: frames, a narrow counter, sliding panes pushed to the sides
    m.box(-W - .02, 1.12, F - .25, W + .02, 1.2, F + .2, ZINC)
    for x in (-1.46, -.95, .95, 1.46): m.box(x - .03, 1.2, F - .02, x + .03, 2.3, F + .03, FRAME)
    for y in (1.2, 1.92, 2.3): m.box(-1.46, y - .025, F - .02, 1.46, y + .025, F + .035, FRAME)
    for s in (-1, 1):
        for k in (0, 1): a = s * (1.08 + k * .17); m.beam((a, 1.3, F - .03), (a + s * .09, 1.85, F - .03), .018, '#a9c4c8', .01)
    # inside: back shelf, fridge, work top, pots
    m.box(-1.5, .14, F - .75, .55, 1.15, F - .25, '#8d8a82'); m.box(-1.45, 1.15, F - .72, .5, 1.19, F - .28, ZINC)
    for x, r, c in ((-1.15, .16, ZINC2), (-.7, .12, '#b23a2c'), (-.3, .14, ZINC), (.1, .1, '#4f7f3c')): m.rod((x, 1.19, F - .5), (x, 1.38, F - .5), r, c, k=10)
    m.box(.75, .14, B + .15, 1.4, 1.95, B + .7, WHITE); m.box(.82, .5, B + .7, 1.33, 1.82, B + .71, GLASS)
    for y in (.85, 1.2, 1.55):
        m.box(.84, y, B + .71, 1.31, y + .02, B + .72, WHITE)
        for i in range(4): m.box(.87 + i * .11, y + .02, B + .71, .94 + i * .11, y + .2, B + .73, ('#b23a2c', '#c9a227', '#3f7a4a', '#4f6e9c')[i])
    for y in (1.55, 2.05):
        m.box(-1.45, y, B + .08, .4, y + .04, B + .42, WOOD)
        for i in range(6): m.box(-1.38 + i * .29, y + .04, B + .12, -1.17 + i * .29, y + .24 + .04 * (i % 2), B + .36, ('#b89a6a', '#c9c5b8', '#8d9a7a')[i % 3])
    # tall signboard with rings of light, a zigzag band under the awning
    m.box(-W - .06, 2.75, F - .22, W + .06, 3.75, F + .06, TIN); rect(m, -W + .06, 2.86, W - .06, 3.66, F + .065, BOARD)
    for i, x in enumerate((-1.02, 0, 1.02)):
        ring(m, x, 3.27, F + .09, .31, PINK); ring(m, x, 3.27, F + .09, .22, (CYAN, LIME, CYAN)[i]); ring(m, x, 3.27, F + .09, .12, PINK, .04, 10); m.rod((x, 3.27, F + .065), (x, 3.27, F + .1), .05, LIME, k=8)
    for y, c in ((2.9, LIME), (3.62, CYAN)): m.beam((-W + .12, y, F + .09), (W - .12, y, F + .09), .03, c)
    for x in (-.51, .51):
        for k in range(3): m.beam((x - .07, 3.05 + k * .18, F + .085), (x + .07, 3.15 + k * .18, F + .085), .03, (PINK, CYAN, LIME)[k])
    rect(m, -1.46, 1.94, 1.46, 2.28, F + .04, BOARD)
    zig(m, -1.4, 1.4, 2.18, F + .06, PINK); zig(m, -1.4, 1.4, 2.03, F + .06, LIME, .045)
    for x in (-W - .03, W + .03): m.beam((x, .15, F + .02), (x, 3.72, F + .02), .06, '#d8d4cc'); m.beam((x, 1.3, F + .07), (x, 3.6, F + .07), .02, PINK)
    # roofs: awning over the counter, flat shed roof behind
    roof(m, (-W - .25, 2.5, F + .85), (W + .25, 2.5, F + .85), (W + .25, 2.8, F), (-W - .25, 2.8, F), (ZINC2, '#7d878a'), .22)
    roof(m, (-W - .2, 3.18, B - .3), (W + .2, 3.18, B - .3), (W + .2, 3.62, F - .22), (-W - .2, 3.62, F - .22), (ZINC2, '#7d878a'), .28)
    for s in (-1, 1):
        x = s * W; face(m, [(x, 2.75, B), (x, 2.75, F - .22), (x, 3.55, F - .22), (x, 3.16, B)], TIN, (s, 0, 0))
    face(m, [(-W, 2.75, B), (W, 2.75, B), (W, 3.16, B), (-W, 3.16, B)], TIN, (0, 0, -1))
    pipe(m, [(-W - .28, 2.45, F + .85), (W + .28, 2.45, F + .85)], .05, ZINC); pipe(m, [(-W - .22, 2.45, F + .8), (-W - .1, 2.15, F + .1), (-W - .1, .2, F + .1)], .045, ZINC)
    # side door, small side sign with a square of light, air conditioner
    m.box(W + .03, .12, -1.1, W + .06, 2.15, -.25, '#8da9ab'); m.box(W + .06, 1.05, -.38, W + .1, 1.2, -.32, DARK)
    m.box(W + .02, 2.45, -.55, W + .06, 3.15, .25, BOARD)
    for y in (2.52, 3.08): m.beam((W + .08, y, -.48), (W + .08, y, .18), .035, PINK)
    for z in (-.48, .18): m.beam((W + .08, 2.52, z), (W + .08, 3.08, z), .035, LIME)
    ac(m, 90, W + .03, 1.75, -1.35)
    # pavement: stool, bin, pots, crates, mat, kerb
    m.rod((-.55, .52, 1.5), (-.55, .58, 1.5), .19, '#c9c5bb', k=10)
    for dx in (-.14, .14):
        for dz in (-.14, .14): m.beam((-.55 + dx * 1.3, .1, 1.5 + dz * 1.3), (-.55 + dx * .8, .52, 1.5 + dz * .8), .045, '#c9c5bb')
    m.rod((-1.75, .1, .95), (-1.75, .62, .95), .18, '#7d868a', .2, k=10); m.rod((-1.75, .62, .95), (-1.75, .68, .95), .22, FRAME, k=10)
    plant(m, 1.35, .1, 1.05, .17, 3); plant(m, 1.75, .1, .9, .14, 6); crate(m, 1.9, .1, -.4, '#c9a227', .45, .3, .55); crate(m, 1.9, .1, -1.1, '#3f62a0', .45, .3, .55)
    m.box(.1, .11, 1.0, .85, .125, 1.45, FRAME); stripes(m, .7, 2.1, .11, .17, 1.95, 2.12, 6)
    return m

# ---------------------------------------------------------------- open tin shed with stores
def shed():
    m = Mesh(); W, F, B, H, TOP = 3.9, 2.4, -2.6, 3.5, 4.8; MID = (F + B) / 2; POST, PLATE = '#55504a', CONC; slab(m, 9.4, 7.2)
    for x in (-W, W):
        for z in (F, B):
            m.box(x - .24, .1, z - .24, x + .24, .5, z + .24, PLATE); m.box(x - .09, .5, z - .09, x + .09, H, z + .09, POST)
    for x in (-1.3, 1.3): m.box(x - .07, .1, B - .07, x + .07, H + .3, B + .07, POST)
    for z in (F, B): m.beam((-W - .1, H, z), (W + .1, H, z), .16, POST, .2)
    for x in (-W, -1.3, 1.3, W):
        m.beam((x, H, F), (x, H, B), .12, POST); m.beam((x, H, F + .2), (x, TOP - .08, MID), .11, POST); m.beam((x, H, B - .2), (x, TOP - .08, MID), .11, POST); m.beam((x, H, MID), (x, TOP - .08, MID), .08, POST)
        for s in (F, B): m.beam((x, H, MID), (x, (H + TOP) / 2, (s + MID) / 2), .07, POST); m.beam((x, H, (s + MID) / 2), (x, (H + TOP) / 2, (s + MID) / 2), .06, POST)
    for x, s in ((-W, 1), (W, -1)):
        for z in (F, B): m.beam((x, H - .65, z), (x + s * .65, H, z), .08, POST)
    for side, z in ((1, F + .55), (-1, B - .55)):
        roof(m, (-W - .5, H - .02, z), (W + .5, H - .02, z), (W + .5, TOP + .05, MID), (-W - .5, TOP + .05, MID), (MOSS if side > 0 else ZINC2, ZINC, ZINC, '#6f8a70'), .42, patches={1: RUST, 2: MOSS, 9: ZINC2, 14: MOSS, 17: RUST}, under='#7c8284')
        for t in (.25, .65): zz = z + (MID - z) * t; yy = H - .02 + (TOP + .07 - H) * t - .1; m.beam((-W - .4, yy, zz), (W + .4, yy, zz), .08, POST)
    ridge(m, (-W - .55, TOP + .1, MID), (W + .55, TOP + .1, MID))
    # back wall of old sheets, short returns at both sides
    n = 26
    for i in range(n):
        x = -W + (i + .5) * 2 * W / n; h = 2.45 + .07 * ((i * 5) % 3); col = ('#7d8588', '#737b7e', '#848b8a', '#7d6a5c')[(i * 7) % 11 % 4]
        m.box(x - W / n, .1, B - .04, x + W / n, h, B, col); m.box(x - .03, .1, B, x + .03, h, B + .035, shade(col, 1.18))
    for y in (.8, 1.9): m.beam((-W, y, B + .07), (W, y, B + .07), .07, RUST)
    for x in (-W, W):
        for i in range(5): z = B + .2 + i * .4; m.box(x - .03, .1, z - .2, x + .03, 2.3, z + .18, ('#737b7e', '#848b8a')[i % 2])
    m.box(-W - .3, .1, B - .3, W + .3, .16, F + .3, FLOOR)
    face(m, [(-2.2, .16, F + .3), (2.2, .16, F + .3), (2.2, .11, F + .9), (-2.2, .11, F + .9)], CONC2, (0, 1, .1))
    Y = .16
    # stores: pallets, crates, drums, tyres, timber, ladder, trolley, scrap
    for k in range(5): pallet(m, -2.75, Y + k * .125, .35, 1.25, 1.0)
    for k in range(3): pallet(m, -3.0, Y + k * .125, -1.0, 1.0, .9)
    for i, (x, z, n_) in enumerate(((-1.65, .75, 2), (-1.05, .7, 2), (-1.55, .2, 3), (-.95, .15, 1), (2.55, -1.3, 2))):
        for k in range(n_): crate(m, x, Y + k * .34, z, ('#b23a2c', '#3f7a4a', '#3f62a0', '#c9a227')[(i + k) % 4])
    for x, z, c in ((-1.6, -1.6, '#8a5438'), (-.9, -1.9, '#5a6b6e'), (3.2, -1.9, '#8a5438'), (2.55, -2.0, '#4f6b78')): drum(m, x, Y, z, c)
    drum(m, -2.3, Y + .65, .3, '#9a3f30', .26, .6)
    for x, z, k in ((-3.25, -1.9, 4), (-2.45, -2.05, 3)):
        for i in range(k): tyre(m, x, Y + i * .22, z)
    planks(m, .7, Y, B + .15, 9, 2.3, .45); planks(m, 1.9, Y, B + .1, 4, 2.0, .35, '#8f8a80')
    for dx in (-.26, .26): pipe(m, [(-.15 + dx, Y, -1.5), (-.15 + dx * .6, Y + 2.0, B + .15)], .035, ZINC)
    for i in range(7): t = (i + .6) / 8; m.beam((-.15 - .26 + .104 * t, Y + 2.0 * t, -1.5 + (B + .15 + 1.5) * t), (-.15 + .26 - .104 * t, Y + 2.0 * t, -1.5 + (B + .15 + 1.5) * t), .045, ZINC)
    for dx in (-.2, .2): pipe(m, [(1.5 + dx, Y + .1, -.9), (1.5 + dx, Y + 1.25, -1.25)], .03, '#3f62a0')
    m.box(1.25, Y + .08, -.95, 1.75, Y + .12, -.55, '#3f62a0')
    for dx in (-.28, .28): m.rod((1.5 + dx - .05, Y + .14, -.9), (1.5 + dx + .05, Y + .14, -.9), .14, BLACK, k=10)
    r = np.random.default_rng(11)
    for i in range(22):
        x, z = -.6 + r.random() * 1.9, -.1 + r.random() * 1.1; a = r.random() * 3.14; L = .25 + r.random() * .4
        pipe(m, [(x, Y + .05 + .1 * r.random(), z), (x + L * math.cos(a), Y + .05 + .1 * r.random(), z + L * math.sin(a))], .035, (RUST, '#6b5a4c', ZINC2)[i % 3])
    for i, (x, z) in enumerate(((2.2, .7), (2.65, .9), (3.15, .5))): m.rod((x, Y, z), (x, Y + .38 + .08 * i, z), .17, ('#d8d4cc', '#8a8f90', '#d8d4cc')[i], .2, k=10)
    for k in range(3): m.box(2.7 + k * .04, Y + k * .22, -.5 + k * .03, 3.45 - k * .05, Y + .21 + k * .22, .1, ('#b89a6a', '#a8895a', '#b89a6a')[k])
    return m

MODELS = [(factory, '工廠'), (warehouse, '倉庫'), (farmhouse, '農舍'), (betel, '檳榔攤'), (shed, '鐵皮棚')]
NAMES = {factory: 'factory', warehouse: 'warehouse', farmhouse: 'farmhouse', betel: 'betel_stall', shed: 'tin_shed'}

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    cat = ix['categories'].setdefault('rural', {'zh': '鄉下工業', 'items': {}})
    for fn, zh in MODELS:
        if len(sys.argv) > 1 and NAMES[fn] not in sys.argv[1:]: continue
        item = {'zh': zh, **fn().save('rural', NAMES[fn])}; cat['items'][NAMES[fn]] = item; print(NAMES[fn], item['tris'], item['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
