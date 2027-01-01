"""Surfaces inside a railway station: plank ceiling, small wall tiles (plain and with a red band), tactile paving, orange roof sheet (both faces), grey panels.
  python3 tools/surfaces/station.py [ceiling tile tile_red tactile roof_top roof_under panel]      needs pillow, numpy and scipy; about a minute
Writes base/textures/railway/<name>_1024_{c,n,orm}.webp. Fixed seeds. Drawn from scratch by code, in metres, as railway.py does; the only scan is surface/concrete_* (ambientCG Concrete048, CC0), for grain.

  station_ceiling_wood     2.4 x 2.4 m   16 planks of 15 cm with an open gap of 10 mm, running up the picture
  station_wall_tile        1.6 x 1.6 m   10 cm glazed tiles
  station_wall_tile_red    1.6 x 1.6 m   the same picture, two rows painted red: 1.0 to 1.2 m above its lower edge. All four edges equal those of station_wall_tile
  tactile_dots             1.2 x 0.6 m   30 cm tiles with 6 x 6 domes, 5 mm high; 1024 x 512 px
  roof_orange_top, _under  2.4 x 2.4 m   ribs every 20 cm running up the picture (downhill = down). The two are one sheet: give both faces the same UV
  station_metal_panel      2.4 x 2.4 m   baked enamel panels 0.6 x 1.2 m with 8 mm joints
All wrap on four sides. Everything here is painted, glazed or wood, so metalness is 0 except where paint is gone."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from railway import Field, W, box, mix, mix2, smooth                      # noqa: E402

rgb = lambda *c: np.array(c, np.float32)
def cell(t, size):
    """number of the cell and distance from its middle"""
    k = np.floor(t / size); return k.astype(int), t - (k + .5) * size
def full(F, a): return np.broadcast_to(a, (F.h, F.w))
def lit(c, o, k=.5): return c * (1 - k + k * o)[..., None]


def ceiling():
    F = Field(W, W, 2.4, 2.4, 401); rng = np.random.default_rng(402); w = .15; n = 16
    k, a = cell(F.x, w); k = full(F, k) % n; a = full(F, a)
    # flat cut through growth rings: distance to the heart of the log wanders along the plank, which draws the long pointed arches
    off = rng.choice((-1, 1), n) * rng.uniform(.01, .11, n); deep = np.stack([F.noise(1, 3)[:, 0] * .7 + F.noise(1, 7)[:, 0] * .3 for _ in range(n)], 1)
    line = np.take_along_axis(deep, k, 1); wob = (F.noise(50, 9) - .5) * .006 + (F.noise(160, 14) - .5) * .0015
    r = np.hypot(a + off[k] + wob, .015 + .11 * line) / .0068 + k * 7.3
    ring = r % 1; late = smooth(.35, .92, ring) * smooth(1, .95, ring)                            # slow darkening, quick return
    fibre = F.noise(1400, 26) * .5 + F.noise(700, 9) * .3 + F.noise(300, 5) * .2
    pore = smooth(.70, .92, F.noise(1500, 60)) * (.4 + .6 * late)
    tone = rng.uniform(.88, 1.08, n)[k]; red = rng.uniform(0, 1, n)[k]
    c = mix(full(F, 0.)[..., None] + rgb(208, 174, 132), rgb(170, 126, 84), late * .42 + (fibre - .5) * .30)
    c = mix(c, c * rgb(1.02, .95, .88), red) * (tone * (1 - pore * .16))[..., None]
    c = c * (1 + (F.even(1.2, 3) - .5) * .10)[..., None]
    joint = rng.permutation(n)[k] * (2.4 / n) + .04; dy = np.abs((F.y - joint + 1.2) % 2.4 - 1.2)
    d = np.maximum(np.abs(a) - (w / 2 - .005), .0015 - dy)                                          # < 0 on wood
    wood = smooth(.0006, -.0006, d); h = -.012 * (1 - smooth(.001, -.0035, d)) + wood * (fibre - .5) * .0005 - wood * late * .0003
    nail = np.hypot(np.abs(a) - .045, dy - .030); hole = smooth(.0042, .0030, nail) * wood; h = h - hole * .0008
    c = mix(c, c * .55, hole * .8); c = mix(c, c * .80, smooth(-.006, 0, d) * wood)
    c = mix(rgb(30, 26, 22) * np.ones_like(c), c, wood)
    o = F.ao(h, (.004, .012), .5)
    F.save('station_ceiling_wood', lit(c, o, .35), h, mix2(.9, .52 + .16 * late + (fibre - .5) * .12, wood), np.zeros_like(h), o, 1.6)


def tiles(red):
    F = Field(W, W, 1.6, 1.6, 411); rng = np.random.default_rng(412); s = .1; n = 16
    i, x = cell(F.x, s); j, y = cell(F.y, s); i, j, x, y = (full(F, t) for t in (i, j, x, y)); i = i % n; j = j % n
    tone = rng.normal(0, 1, (n, n))[j, i]; warm = rng.random((n, n))[j, i]; tx, ty = (rng.normal(0, .010, (n, n))[j, i] for _ in range(2))
    chip = (F.noise(260, 260) - .5) * .0016
    d = box(x, y, .0478, .0478, .004) + np.maximum(chip, 0)
    on = smooth(.0006, -.0006, d); up = smooth(.0004, -.0035, d)
    mottle = F.even(28, 4); speck = smooth(.72, .86, F.noise(800, 800))
    base = mix(rgb(226, 211, 180) * np.ones((F.h, F.w, 1), np.float32), rgb(214, 194, 158), warm * .6)
    if red: band = ((j == 4) | (j == 5)); base = np.where(band[..., None], mix(rgb(158, 30, 30) * np.ones_like(base), rgb(134, 20, 24), warm), base)
    c = base * (1 + tone * .028 + (mottle - .5) * .035 - speck * .03)[..., None]
    c = mix(c, c * rgb(.90, .86, .80), smooth(-.006, 0, d) * .7)                                    # glaze runs thin at the edge
    dirt = F.even(4, 5); grout = rgb(150, 142, 126) * (.78 + .34 * F.noise(700, 700))[..., None] * (1.08 - .42 * smooth(.35, .8, dirt))[..., None]
    c = mix(grout, c, on); c = mix(c, c * rgb(.90, .87, .81), smooth(.55, .95, dirt) * .30)
    craze = F.scan('surface/concrete_c', .8)
    h = up * .0022 + on * (tx * x + ty * y + (F.even(12, 3) - .5) * .0007) + (1 - on) * craze * .0002
    o = F.ao(h, (.002, .006), .55)
    F.save('station_wall_tile' + ('_red' if red else ''), lit(c, o, .45), h, mix2(.92, .22 + .16 * mottle + .14 * smooth(.5, .9, dirt), on), np.zeros_like(h), o, 1.4)


def tactile():
    F = Field(W, W // 2, 1.2, .6, 421); rng = np.random.default_rng(422)
    i, x = cell(F.x, .3); j, y = cell(F.y, .3); i, j, x, y = (full(F, t) for t in (i, j, x, y)); i = i % 4; j = j % 2
    edge = np.maximum(np.abs(x), np.abs(y)) - .1485 + np.maximum((F.noise(300, 150) - .5) * .002, 0); on = smooth(.0006, -.0006, edge)
    p, u = cell(x + .15, .05); q, v = cell(y + .15, .05); r = np.hypot(u, v)
    low = rng.uniform(.72, 1, (2, 4, 7, 7))[j, i, np.clip(q, 0, 6), np.clip(p, 0, 6)]              # some domes are worn down
    dome = smooth(.0175, .0095, r) * low
    grain = F.scan('surface/concrete_c', .6) * .5 + (F.noise(900, 450) - .5)
    tone = rng.uniform(.93, 1.05, (2, 4))[j, i]; dirt = F.even(9, 5)
    c = rgb(238, 184, 38) * (tone * (1 + grain * .05 + (F.even(14, 4) - .5) * .12))[..., None]
    foot = np.exp(-((r - .0185) / .0035) ** 2); c = mix(c, rgb(96, 78, 44), np.clip(foot * (.34 + .18 * dirt) + smooth(.6, 1, dirt) * .08 * (1 - dome), 0, .8))
    c = mix(c, rgb(238, 200, 96), smooth(.75, .98, dome) * .38 * F.noise(60, 30))
    scuff = smooth(.66, .86, F.noise(16, 190) * .6 + F.noise(40, 300) * .4); c = mix(c, rgb(92, 84, 70), scuff * .22)
    c = mix(rgb(74, 68, 58) * np.ones_like(c), c, on)
    h = smooth(.0004, -.003, edge) * .003 + dome * .005 * on + grain * .00015
    o = F.ao(h, (.003, .008), .5)
    F.save('tactile_dots', lit(c, o, .45), h, mix2(.95, .74 + .10 * dirt - .16 * smooth(.8, 1, dome), on), np.zeros_like(h), o, 1.4)


def sheet(F):
    """profile of the roof sheet: height seen from above, distance from the middle of a rib, number of the rib"""
    k, a = cell(F.x, .2); k, a = full(F, k), full(F, a); b = np.abs(a)
    h = .030 * smooth(.045, .020, b) + .0022 * (smooth(.008, .004, np.abs(b - .076)))              # rib, and two small stiffening beads in the pan
    return h, a, k

def screws(F, a, k):
    """distance to the nearest roofing screw: on every second rib, in rows 0.6 m apart"""
    _, y = cell(F.y, .6); return np.hypot(a, y + ((k % 4) / 2 - .5) * .004) + (k % 2) * 9, y

def roof_top():
    F = Field(W, W, 2.4, 2.4, 431); h, a, k = sheet(F); s, sy = screws(F, a, k)
    lap = np.abs(a - .032); lap = np.where(k % 4 == 1, lap, 9)                                      # the next sheet ends on the flank of every fourth rib
    streak = F.noise(420, 5) * .5 + F.noise(150, 3) * .3 + F.noise(900, 12) * .2; fade = F.even(1.6, 5); pan = smooth(.03, .06, np.abs(a))
    c = rgb(206, 98, 34) * (1 + (fade - .5) * .09 + (F.noise(1000, 1000) - .5) * .05)[..., None]
    c = mix(c, rgb(222, 148, 98), smooth(.45, .9, F.even(5, 5)) * .22 * (1 - pan * .5))                      # chalky where the sun gets it
    c = mix(c, rgb(104, 66, 42), np.clip(smooth(.48, .85, streak) * (.22 + .30 * pan), 0, .6))
    cap = smooth(.0085, .0070, s); wash = smooth(.014, .0125, s); under = np.clip(F.y * 0 + sy, 0, .3)
    rust = np.exp(-(a / .008) ** 2) * smooth(.24, .012, under) * (sy > .004) * (k % 2 == 0) * smooth(.35, .8, F.noise(200, 12)) + np.exp(-(s / .016) ** 2) * .5
    c = mix(c, rgb(112, 58, 32), np.clip(rust * .75, 0, .8)); c = mix(c, rgb(44, 42, 40), wash); c = mix(c, rgb(150, 146, 138), cap)
    c = mix(c, c * .45, smooth(.0022, .0008, lap))
    bare = smooth(.80, .88, F.even(26, 5)) * smooth(.60, .8, F.even(2, 3)); c = mix(c, rgb(128, 84, 58), bare * .3)
    z = h + wash * .002 + cap * .004 - smooth(.004, .0, a - .032) * (a > .032) * (k % 4 == 1) * .0012 + (F.even(3, 3) - .5) * .0012
    o = F.ao(z, (.006, .03), .30)
    F.save('roof_orange_top', lit(c, o, .4), z, np.clip(.50 + .22 * (fade - .5) + .18 * smooth(.45, .85, streak) + .25 * bare - cap * .1, 0, 1), cap * .8, o)

def roof_under():
    F = Field(W, W, 2.4, 2.4, 431); h, a, k = sheet(F); s, _ = screws(F, a, k)
    F.rng = np.random.default_rng(441); dust = F.even(3, 5); drip = F.noise(300, 4) * .6 + F.noise(120, 9) * .4
    c = rgb(214, 118, 52) * (1 + (dust - .5) * .14 + (F.noise(1000, 1000) - .5) * .04)[..., None]
    rib = smooth(.045, .02, np.abs(a)); c = mix(c, c * rgb(.80, .74, .70), rib * .45)                # dust and damp sit in the hollow ribs
    c = mix(c, rgb(150, 92, 58), smooth(.62, .9, drip) * .22); web = smooth(.55, .85, dust) * rib; c = mix(c, rgb(150, 132, 112), web * .10)
    tip = smooth(.0042, .0030, s); ring = np.exp(-(s / .012) ** 2) * (k % 2 == 0)
    c = mix(c, rgb(118, 62, 34), ring * .6 * F.noise(40, 40)); c = mix(c, rgb(88, 82, 76), tip)
    z = -h + tip * .005; o = F.ao(z, (.006, .03), .30)
    F.save('roof_orange_under', lit(c, o, .4), z, .46 + .18 * dust + .12 * rib, tip * .7, o)


def panel():
    F = Field(W, W, 2.4, 2.4, 451); rng = np.random.default_rng(452)
    i, x = cell(F.x, .6); j, y = cell(F.y, 1.2); i, j, x, y = (full(F, t) for t in (i, j, x, y)); i = i % 4; j = j % 2
    d = box(x, y, .296, .596, .004); on = smooth(.0008, -.0008, d); up = smooth(.001, -.006, d)
    tone = rng.uniform(.95, 1.04, (2, 4))[j, i]; cool = rng.random((2, 4))[j, i]; smear = F.even(3, 5); wipe = F.noise(9, 60) * .5 + F.noise(20, 160) * .5
    c = rgb(172, 176, 177) * (tone * (1 + (smear - .5) * .07 + (F.noise(1024, 1024) - .5) * .035))[..., None]; c = mix(c, c * rgb(.98, 1, 1.02), cool)
    run = smooth(.62, .9, F.noise(260, 4) * .6 + F.noise(90, 2) * .4); c = mix(c, c * rgb(.84, .82, .78), run * .35)
    c = mix(c, c * rgb(.80, .78, .74), smooth(-.020, 0, d) * (.15 + .5 * smear))
    c = mix(rgb(38, 39, 40) * np.ones_like(c), c, on)
    scratch = smooth(.90, .96, F.noise(70, 1500)) * smooth(.6, .8, F.even(4, 3)); c = mix(c, rgb(198, 200, 200), scratch * .25 * on)
    h = up * .006 + on * ((F.noise(8, 6) - .5) * .0030 + (F.noise(1024, 1024) - .5) * .00005)       # thin sheet is never quite flat
    o = F.ao(h, (.004, .012), .5)
    F.save('station_metal_panel', lit(c, o, .4), h, mix2(.9, .36 + .14 * smear + .08 * wipe, on), np.zeros_like(h), o, 1.4)


if __name__ == '__main__':
    jobs = {'ceiling': ceiling, 'tile': lambda: tiles(False), 'tile_red': lambda: tiles(True), 'tactile': tactile, 'roof_top': roof_top, 'roof_under': roof_under, 'panel': panel}
    for name in sys.argv[1:] or jobs: jobs[name]()
