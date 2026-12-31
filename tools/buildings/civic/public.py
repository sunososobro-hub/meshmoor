"""Public buildings, second set: styles/taiwan/lowpoly/civic/ (school, hospital, community centre, church, public toilet).
  python3 tools/buildings/civic/public.py        needs numpy
Same rules as civic.py: one mesh, vertex colours, no texture, no lettering. The hospital cross is green (the red one is a protected emblem).
Metres, origin at the middle of the plot, ground at y = 0, front +z, plinth down to y = -1."""
import json, math, os
from civic import *
from civic import Mesh, OUT

WALLC, TILEC, PINK, DOOR, ROOFT, TIN, GREEN, WIN, HOLE = '#aaa79b', '#cfc4a6', '#c9a68a', '#6e8a80', '#a8533a', '#6f8f7e', '#2e8b57', '#44545a', '#2a2f31'

def flat_roof(m, x0, x1, z0, z1, y, wall, h=.45):
    m.box(x0, y, z0, x1, y + .05, z1, CEMENT)
    for a, b, c, d in ((x0, x1, z0, z0 + .18), (x0, x1, z1 - .18, z1), (x0, x0 + .18, z0 + .18, z1 - .18), (x1 - .18, x1, z0 + .18, z1 - .18)):
        m.box(a, y, c, b, y + h, d, wall); m.box(a - .04, y + h, c - .04, b + .04, y + h + .08, d + .04, mix(wall, .85))

def fence(m, x0, x1, z0, z1, y, h=.6):
    c = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    for i in range(4): rail(m, c[i], c[(i + 1) % 4], h, STEEL, .65)

def tank(m, x, y, z, r=.55, h=1.3):
    for u in (-.6, .6):
        for v in (-.6, .6): m.rod((x + u * r, y, z + v * r), (x + u * r, y + .45, z + v * r), .04, FRAME, k=4)
    m.rod((x, y + .45, z), (x, y + .45 + h, z), r, SILVER, k=12); m.rod((x, y + .45 + h, z), (x, y + .6 + h, z), r, STEEL, .1, 12)
    for k in (.35, .7): m.rod((x, y + .45 + h * k, z), (x, y + .49 + h * k, z), r + .015, STEEL, k=12, caps=False)

def door(m, x0, x1, y0, y1, z, col=DOOR):
    rect(m, x0, y0, x1, y1, z + .02, col)
    for x in (x0, (x0 + x1) / 2, x1): m.box(x - .035, y0, z, x + .035, y1, z + .06, mix(col, .6))
    m.box(x0, y1 - .04, z, x1, y1 + .04, z + .07, mix(col, .6))
    for a, b in ((x0, (x0 + x1) / 2), ((x0 + x1) / 2, x1)): rect(m, a + .12, y0 + (y1 - y0) * .55, b - .12, y1 - .18, z + .03, WIN)

def ramp(m, x0, x1, z0, z1, h, axis='x'):
    """sloped slab rising from x0 to x1 between z0 and z1, with a rail on the outer side"""
    a, b, c, d = (x0, .11, z1), (x1, h, z1), (x1, h, z0), (x0, .11, z0); m.quad(a, b, c, d, '#a9a59a')
    m.tri((x0, .11, z1), (x1, .11, z1), (x1, h, z1), '#8f8b82'); m.tri((x1, .11, z0), (x0, .11, z0), (x1, h, z0), '#8f8b82')
    rail(m, (x0, .11, z1 - .06), (x1, h, z1 - .06), .8, STEEL, .7)

def planter(m, x0, x1, z0, z1, seed=2):
    m.box(x0, .1, z0, x1, .45, z1, '#9b968a'); n = max(2, int((x1 - x0) / .35))
    for i in range(n): m.ball((x0 + (i + .5) * (x1 - x0) / n, .55, (z0 + z1) / 2), .2, (LEAF, '#4d7a3a', '#668f4a')[i % 3], 6, 3, .8, .3, seed + i)

def tile_roof(m, hx, eave, ridge, hz, col=ROOFT, tw=.34, courses=10, seed=4):
    """gable roof, ridge along x: half length hx, half depth hz (to the eave)"""
    r = np.random.default_rng(seed); n = max(1, round(2 * hx / tw)); w = 2 * hx / n
    for s in (1, -1):
        P = lambda x, t, lift=0.: (x, eave + (ridge - eave) * t + lift, s * hz * (1 - t))
        def face(q, c): m.quad(*(q if s > 0 else q[::-1]), c)
        for j in range(courses):
            t0, t1 = j / courses, (j + 1) / courses
            for i in range(n):
                a, b = -hx + i * w, -hx + (i + 1) * w - .03
                face([P(a, t0, .07), P(b, t0, .07), P(b, t1, .02), P(a, t1, .02)], mix(col, .86 + .24 * r.random()))
        face([P(-hx, 0), P(hx, 0), P(hx, 1), P(-hx, 1)], mix(col, .65))                              # gaps between tiles
        face([P(hx, 0, -.08), P(-hx, 0, -.08), P(-hx, 1, -.08), P(hx, 1, -.08)], '#8d877a')          # underside
        m.beam((-hx, eave, s * hz), (hx, eave, s * hz), .12, mix(col, .6), .1)
        for x in (-hx, hx): m.beam((x, eave + .03, s * hz), (x, ridge + .03, 0), .16, mix(col, .75), .12, up=(1, 0, 0))
    m.beam((-hx - .06, ridge + .08, 0), (hx + .06, ridge + .08, 0), .22, mix(col, .7), .18)

# ---------------------------------------------------------------- school: three floors of open corridor classrooms
def school():
    m = Mesh(); W, b, f, fh = 6.2, -3.4, 2.4, 3.2; rec = .7; top = .25 + 3 * fh; pad(m, 14.0, 9.0, 2.9)
    m.box(-W - .2, -1, b - .1, W + .2, .25, f + .2, '#98948a')
    block(m, -W, 3.55, .25, top, b, rec, WALLC, .62, .4, seed=5)                     # classrooms behind the corridor
    block(m, 3.55, W, .25, top, b, -1.6, WALLC, .62, .4, faces='blr', seed=6)        # stairwell at the right end
    rect(m, 3.55, .25, W, top, -1.58, '#6d6a62')
    side_windows(m, W, (-2.4,), 1.3, 2.4, .8)
    for k in range(3): tiles(m, -W, 3.55, .25 + k * fh, 1.15 + k * fh, rec + .012, '#a9785c', .24, .12, seed=11 + k)
    for k in range(3):
        y = .25 + k * fh
        for x0 in (-5.9, -3.45, -1.0, 1.45):
            door(m, x0, x0 + .7, y, y + 2.3, rec)
            glazing(m, x0 + .85, x0 + 1.9, y + 1.0, y + 2.25, rec + .03, 3); m.box(x0 + .78, y + .9, rec, x0 + 1.97, y + .97, rec + .15, TRIM)
            back_windows(m, b, (x0 + 1.0,), y + 1.1, y + 2.4, 1.6)
        put(m, window(-.5, y + 1.1, .5, y + 2.4, 2), -90, -W - .03, 0, -.6)
        # stair flight seen through the open end
        n = 9
        for i in range(n):
            x = 3.75 + i * 2.2 / n if k % 2 == 0 else 5.95 - (i + 1) * 2.2 / n
            m.box(x, y + i * (fh / n), -.9, x + 2.2 / n + .04, y + (i + 1) * (fh / n), .7, STONE)
        a, c = (3.75, y + .9, .72), (5.95, y + fh + .9, .72)
        if k % 2: a, c = (5.95, y + .9, .72), (3.75, y + fh + .9, .72)
        m.beam(a, c, .08, FRAME, .08)
        if k:
            m.box(-W, y - .25, rec, W, y, f, '#9d998e')                              # floor slab
            block(m, -W, 3.55, y, y + .95, f - .14, f, TILEC, .3, .2, faces='f', seed=7 + k)
            m.box(-W, y + .95, f - .2, 3.55, y + 1.05, f + .06, '#8f8b80'); m.box(-W, y, f, 3.55, y + .12, f + .03, '#9c6b52')
            rail(m, (3.6, y, f - .08), (W, y, f - .08), 1.0, STEEL, .45)
    for x in (-W + .15, -3.75, -1.3, 1.15, 3.55, W - .15):                           # columns
        block(m, x - .18, x + .18, .25, top, f - .05, f + .3, WALLC, .36, .5, False, 'flr', seed=9)
    m.box(-W - .25, top - .25, b - .15, W + .25, top + .1, f + .45, '#a19d92')       # roof slab
    flat_roof(m, -W - .1, W + .1, b, f + .3, top + .1, WALLC, .35)
    fence(m, -W + .1, W - .1, b + .15, f + .1, top + .5, .65)
    block(m, -5.7, -3.3, top + .1, top + 2.4, -2.8, -.6, TILEC, .4, .25, seed=12); m.box(-5.85, top + 2.4, -2.95, -3.15, top + 2.6, -.45, '#a19d92')
    door(m, -4.9, -4.1, top + .1, top + 2.0, -.6, '#8a9296')
    tank(m, 3.5, top + .15, -1.6); tank(m, 4.9, top + .15, -1.6); roof_kit(m, top + .15, [(-1.6, -1.8), (.6, -2.2)])
    for x in (-4.6, 1.9): m.rod((x, top + .1, -2.9), (x, top + 3.4, -2.9), .025, DARK, k=5)
    steps(m, -W + .2, -1.6, f + .2, 2, .075, .3); steps(m, 3.6, W - .1, f + .2, 2, .075, .3); planter(m, -.9, 2.6, 2.75, 3.35)
    pipe(m, -W - .12, b + .4, .25, top - .1); pipe(m, W + .12, -1.8, .25, top - .1)
    return m

# ---------------------------------------------------------------- hospital: six floors, white tile, green cross
def hospital():
    m = Mesh(); W, b, f, fh = 7.0, -5.2, 2.6, 3.0; top = .2 + 5 * fh; white = '#d9d8d1'; pad(m, 16.4, 13.4, 3.4)
    m.box(-W - .15, -1, b - .15, W + .15, .2, f + .15, '#98948a')
    block(m, -W, W, .2, top, b, f, white, .8, .5, False, seed=21)
    for k in range(5):
        y = .2 + k * fh
        m.box(-W - .08, y + fh - .14, b - .08, W + .08, y + fh, f + .08, '#c4c3bb')
        for x, hw, lo in [(-5.6, .95, 1.5), (5.6, .95, 1.5)] + [(x, 1.1, 1.05) for x in ((-2.75, 0, 2.75) if k else (-3.0, 3.0))]:
            hw = .7 if not k and abs(x) == 3.0 else hw
            glazing(m, x - hw, x + hw, y + lo, y + 2.25, f + .03, 3, WIN); m.box(x - hw - .1, y + lo - .1, f, x + hw + .1, y + lo - .03, f + .16, TRIM)
        side_windows(m, W, (-3.4, -.9), y + 1.1, y + 2.25, 1.5)
        back_windows(m, b, (-3.6, 0, 3.6), y + 1.1, y + 2.25, 1.8)
        if k:
            for s in (-1, 1):                                                        # small side balconies
                m.box(min(s * W, s * (W + .6)), y - .08, .6, max(s * W, s * (W + .6)), y + .06, 2.0, '#b9b7ae')
                rail(m, (s * (W + .55), y + .06, .65), (s * (W + .55), y + .06, 1.95), .85, STEEL, .45)
                for z in (.65, 1.95): rail(m, (s * W, y + .06, z), (s * (W + .55), y + .06, z), .85, STEEL, .6)
    for x in (-W + .14, -4.15, -1.37, 1.37, 4.15, W - .14): m.box(x - .14, .2, f, x + .14, top, f + .14, '#cbcac2')
    for k, x in ((1, -4.15), (2, 4.15), (3, -4.15), (4, 4.15)): ac(m, x, .2 + k * fh + .3, f + .14)
    # entrance and porch
    glazing(m, -2.3, 2.3, .2, 2.5, f + .04, 6, HOLE)
    for x in (-.04, .04): m.box(x - .015, .2, f + .08, x + .015, 2.4, f + .14, SILVER)
    for x in (-3.0, 3.0): m.box(x - .24, .1, 5.0, x + .24, 3.05, 5.48, white)
    m.box(-3.4, 2.95, f, 3.4, 3.75, 5.65, '#dedcd4'); m.box(-3.5, 3.75, f, 3.5, 3.88, 5.75, '#b9b7ae')
    m.box(-.13, 3.02, 5.65, .13, 3.68, 5.7, GREEN); m.box(-.33, 3.22, 5.65, .33, 3.48, 5.702, GREEN)
    for x0, x1 in ((-8.0, -3.5), (3.5, 8.0)): planter(m, x0 + .2, x1 - .2, f + .3, f + .85, 31)
    for x in (-3.9, 3.9): bollard(m, x, 5.6)
    # roof: parapet, plant room, air units, ducts and tanks
    flat_roof(m, -W - .05, W + .05, b - .05, f + .05, top, white, .65)
    block(m, -2.2, 2.2, top, top + 2.6, -3.8, -.6, white, .8, .5, False, seed=23); m.box(-2.35, top + 2.6, -3.95, 2.35, top + 2.75, -.45, '#c4c3bb')
    fence(m, -2.2, 2.2, -3.8, -.6, top + 2.75, .6); side_windows(m, 2.2, (-2.2,), top + 1.0, top + 1.9, 1.0)
    for x in (-6.0, -4.5):
        for z in (-.2, 1.4): roof_kit(m, top + .05, [(x, z)])
    for x in (3.9, 5.5): tank(m, x, top + .05, -3.6, .55, 1.2)
    for a, c in (((-3.0, top + .9, -1.0), (-3.0, top + .9, 1.7)), ((-3.0, top + .9, 1.7), (4.6, top + .9, 1.7))): m.beam(a, c, .4, SILVER, .4)
    for x in (-3.0, .5, 4.6): m.rod((x, top, 1.7), (x, top + .9, 1.7), .06, FRAME, k=4)
    for x in (-1.4, 1.6): m.rod((x, top + 2.75, -2.2), (x, top + 4.8, -2.2), .025, DARK, k=5)
    pipe(m, -W - .12, b + .5, .2, top - .1); pipe(m, W + .12, b + .5, .2, top - .1)
    return m

# ---------------------------------------------------------------- community centre: two floors, tin shed on the roof
def community_center():
    m = Mesh(); W, b, f, fh = 4.6, -3.8, 2.2, 3.1; top = .45 + 2 * fh; pad(m, 10.8, 10.0, 3.0)
    m.box(-W - .15, -1, b - .15, W + .15, .45, f + .15, '#98948a')
    block(m, -W, W, .45, top, b, f, TILEC, .3, .2, seed=41)
    for face in (f + .012,):
        for j in range(8):
            for x0, x1 in ((-W + .4, -2.9), (2.9, W - .4)):
                rect(m, x0, .5 + j * .12, x1, .59 + j * .12, face, PINK)
    for x in (-W + .17, -2.55, 2.55, W - .17):
        m.box(x - .17, .45, f - .1, x + .17, top, f + .16, WALLC); m.box(x - .17, .45, b - .1, x + .17, top, b + .1, WALLC)
    m.box(-W - .08, .45 + fh - .15, b - .08, W + .08, .45 + fh + .15, f + .2, WALLC)
    # upper windows
    for x0, x1 in ((-2.15, -.25), (.25, 2.15)): glazing(m, x0, x1, 4.55, 5.95, f + .03, 3); m.box(x0 - .1, 4.43, f, x1 + .1, 4.52, f + .2, TRIM)
    for s in (-1, 1): glazing(m, s * 3.55 - .5, s * 3.55 + .5, 4.6, 5.8, f + .03, 2)
    # entrance, ground windows with bars, notice board
    door(m, -1.3, 1.3, .45, 2.9, f, '#555f63'); door(m, -.55, .55, .45, 2.4, f + .07, '#66767a')
    glazing(m, 2.9, 4.1, 1.3, 2.5, f + .03, 4)
    for y in (1.65, 2.15): m.box(2.9, y - .02, f + .09, 4.1, y + .02, f + .11, DARK)
    m.box(-4.15, 1.25, f, -2.85, 2.45, f + .08, FRAME); rect(m, -4.08, 1.32, -2.92, 2.38, f + .085, '#7f9186')
    for i, x in enumerate((-3.95, -3.55, -3.15)): rect(m, x, 1.6 + .1 * (i % 2), x + .28, 2.15 + .1 * (i % 2), f + .09, PAPER)
    m.box(-2.0, 3.0, f, 2.0, 3.22, f + 1.2, '#b5b1a6')
    for x in (-1.75, 1.75): m.box(x - .1, .45, f + .85, x + .1, 3.0, f + 1.05, WALLC)
    m.box(-2.3, .1, f, 2.3, .45, f + .9, STONE); steps(m, -1.6, 1.0, f + .9, 3, .117, .28)
    ramp(m, 4.6, 2.3, f + .15, f + .9, .45); ramp(m, 3.9, 1.05, f + 1.05, f + 1.8, .28)
    planter(m, -4.6, -2.5, f + .35, f + 1.0, 43)
    ac(m, 3.55, 3.05, f + .16); side_windows(m, W, (-2.0, .4), 1.3, 2.4, 1.1); side_windows(m, W, (-2.0, .4), 4.4, 5.6, 1.1)
    back_windows(m, b, (-2.6, 0, 2.6), 4.4, 5.6, 1.1); back_windows(m, b, (-2.6, 2.6), 1.4, 2.5, 1.1); door(m, -.6, .6, .45, 2.6, b - .1)
    # roof: parapet, stair room with tanks, corrugated tin shed
    m.box(-W - .2, top - .1, b - .2, W + .2, top + .15, f + .35, '#a19d92')
    flat_roof(m, -W, W, b, f + .15, top + .15, TILEC, .55); fence(m, -W + .1, W - .1, b + .1, f + .05, top + .75, .4)
    block(m, 1.9, 4.3, top + .15, top + 2.1, -3.5, -1.0, WALLC, .6, .4, seed=45); m.box(1.75, top + 2.1, -3.65, 4.45, top + 2.28, -.85, '#a19d92')
    tank(m, 2.55, top + 2.28, -2.2, .42, .95); tank(m, 3.7, top + 2.28, -2.2, .42, .95)
    for x in (-3.9, -1.3, 1.3):
        for z, y in ((-2.6, top + 2.45), (1.2, top + 2.15)): m.rod((x, top + .2, z), (x, y, z), .06, DARK, k=6)
    q = [(-4.3, top + 2.1, 1.7), (1.7, top + 2.1, 1.7), (1.7, top + 3.0, -1.0), (-4.3, top + 3.0, -1.0)]
    r = [(-4.3, top + 3.0, -1.0), (1.7, top + 3.0, -1.0), (1.7, top + 2.55, -3.1), (-4.3, top + 2.55, -3.1)]
    for s in (q, r):
        m.quad(*s, TIN); m.quad(*s[::-1], mix(TIN, .65))
        for i in range(19):
            u = i / 18; a = np.array(s[0]) * (1 - u) + np.array(s[1]) * u; c = np.array(s[3]) * (1 - u) + np.array(s[2]) * u
            m.beam(tuple(a + (0, .03, 0)), tuple(c + (0, .03, 0)), .08, mix(TIN, 1.14), .05)
    m.beam((-4.35, top + 3.04, -1.0), (1.75, top + 3.04, -1.0), .18, mix(TIN, .8), .1)
    m.rod((4.1, top + 2.28, -3.3), (4.1, top + 4.4, -3.3), .025, DARK, k=5); pipe(m, W + .12, f - .5, .45, top - .2)
    return m

# ---------------------------------------------------------------- church: tiled nave, porch and bell tower
def church():
    m = Mesh(); W, b, f, h = 3.5, -6.0, 3.0, 4.6; ridge = 7.3; stone = '#cabb98'; trim = '#a9a18c'; pad(m, 8.8, 16.4, 4.6)
    zc = (b + f) / 2; d = f - b
    m.box(-W - .15, -1, b - .15, W + .15, .5, f + .15, '#948f82')
    block(m, -W, W, .5, h, b, f, stone, .36, .24, seed=51)
    for z, s in ((f, 1), (b, -1)):                                                   # gable ends
        t = [(-W, h, z), (W, h, z), (0, ridge, z)]; m.tri(*(t if s > 0 else t[::-1]), stone)
        for j in range(11):
            y = h + j * .24; half = W * (ridge - y - .24) / (ridge - h)
            if half > .2:
                g = Mesh(); tiles(g, -half, half, y, y + .24, .006, stone, .36, .24, seed=70 + j); put(m, g, 0 if s > 0 else 180, 0, 0, z)
        for x in (-W, W): m.beam((x, h, z + s * .06), (0, ridge, z + s * .06), .22, trim, .22, up=(0, 0, 1))
    roof = Mesh(); tile_roof(roof, d / 2 + .25, h - .15, ridge + .12, W + .4, tw=.36, courses=11); put(m, roof, 90, 0, 0, zc)
    # side walls: arched windows between buttresses
    for s in (-1, 1):
        for z in (-4.0, -1.5, 1.0):
            win = Mesh(); arch_window(win, 0, 1.5, 3.1, .48, 0, trim, WIN, 7, 1, False); put(m, win, s * 90, s * (W + .02), 0, z)
        for z in (-5.7, -2.75, -.25, 2.7):
            m.box(min(s * W, s * (W + .4)), .1, z - .22, max(s * W, s * (W + .4)), 3.0, z + .22, trim)
            m.box(min(s * W, s * (W + .22)), 3.0, z - .18, max(s * W, s * (W + .22)), 3.7, z + .18, trim)
    for x in (-2.35, 2.35): arch_window(m, x, 1.5, 3.0, .48, f + .02, trim, WIN, 8, 1)
    arch_window(m, 0, 4.85, 5.45, .42, f + .03, trim, WIN, 8, 1)
    # porch with its own small gable and arched door
    block(m, -1.45, -.95, .5, 3.0, f, f + 1.3, stone, .25, .24, faces='flr', seed=53); block(m, .95, 1.45, .5, 3.0, f, f + 1.3, stone, .25, .24, faces='flr', seed=54)
    head = [(.95 * math.cos(math.pi * i / 10), 2.45 + .95 * math.sin(math.pi * i / 10)) for i in range(11)]
    for z, s in ((f + 1.3, 1),):
        for i in range(10):
            (x0, y0), (x1, y1) = head[i], head[i + 1]
            m.quad((x1, y1, z), (x0, y0, z), (x0, 3.45, z), (x1, 3.45, z), stone); m.beam((x0, y0, z + .02), (x1, y1, z + .02), .16, trim, .16, up=(0, 0, 1))
        for x0, x1 in ((-1.45, -.95), (.95, 1.45)): rect(m, x0, 3.0, x1, 3.45, z, stone)
        m.tri((-1.45, 3.45, z), (1.45, 3.45, z), (0, 4.45, z), stone)
    porch = Mesh(); tile_roof(porch, .9, 3.3, 4.55, 1.75, tw=.3, courses=6, seed=8); put(m, porch, 90, 0, 0, f + .65)
    wood = '#75492f'
    poly(m, [(-.9, .5), (.9, .5)] + [(.9 * math.cos(math.pi * i / 10), 2.4 + .9 * math.sin(math.pi * i / 10)) for i in range(11)], f + .03, wood)
    m.box(-.03, .5, f, .03, 3.25, f + .07, mix(wood, .6))
    for x in (-.65, -.35, .35, .65): m.box(x - .012, .5, f, x + .012, 2.9, f + .05, mix(wood, .75))
    for x in (-.14, .14): m.ball((x, 1.55, f + .1), .05, '#c9a44c', 6, 3)
    m.box(-1.55, .1, f, 1.55, .5, f + 1.45, STONE); steps(m, -1.55, 1.55, f + 1.45, 3, .133, .3)
    for x in (-1.2, 1.2): m.box(x - .07, 2.0, f + 1.3, x + .07, 2.35, f + 1.46, DARK); m.ball((x, 2.15, f + 1.46), .06, '#ffe9b0', 6, 3)
    ramp(m, 3.6, 1.55, f + .25, f + 1.1, .5); planter(m, -3.5, -1.7, f + .3, f + .85, 55)
    # bell tower over the front gable
    tz, hw, y0, y1 = f - .75, .75, 6.0, 8.8
    block(m, -hw, hw, y0, 7.5, tz - hw, tz + hw, stone, .3, .24, seed=57); m.box(-hw - .1, 7.45, tz - hw - .1, hw + .1, 7.62, tz + hw + .1, trim)
    for x in (-hw + .17, hw - .17):
        for z in (tz - hw + .17, tz + hw - .17): m.box(x - .17, 7.6, z - .17, x + .17, y1, z + .17, stone)
    m.box(-hw, y1 - .25, tz - hw, hw, y1, tz + hw, stone); m.box(-hw - .12, y1, tz - hw - .12, hw + .12, y1 + .14, tz + hw + .12, trim)
    for deg in (0, 90, 180, -90):
        a = Mesh(); pts = [(.42 * math.cos(math.pi * i / 6), 8.13 + .42 * math.sin(math.pi * i / 6)) for i in range(7)]
        for p, q in zip(pts, pts[1:]): a.beam((p[0], p[1], 0), (q[0], q[1], 0), .12, trim, .12, up=(0, 0, 1))
        put(m, a, deg, hw * math.sin(math.radians(deg)), 0, tz + hw * math.cos(math.radians(deg)))
    m.rod((0, 7.75, tz), (0, 8.2, tz), .28, '#8a6d3b', .12, 10); m.rod((0, 8.2, tz), (0, 8.55, tz), .03, DARK, k=5)
    r = hw + .2; base = [(-r, y1 + .14, tz + r), (r, y1 + .14, tz + r), (r, y1 + .14, tz - r), (-r, y1 + .14, tz - r)]; tip = (0, 10.9, tz)
    for i in range(4):
        p, q = np.array(base[i]), np.array(base[(i + 1) % 4])
        for j in range(8):
            t0, t1 = j / 8, (j + 1) / 8; T = np.array(tip)
            m.quad(tuple(p + (T - p) * t0), tuple(q + (T - q) * t0), tuple(q + (T - q) * t1), tuple(p + (T - p) * t1), mix(ROOFT, .9 + .2 * (j % 2)))
        m.beam(tuple(p), tip, .08, mix(ROOFT, .7))
    m.rod((0, 10.85, tz), (0, 11.15, tz), .08, SILVER, k=8); m.box(-.05, 11.1, tz - .05, .05, 12.15, tz + .05, '#e6e3da'); m.box(-.32, 11.68, tz - .05, .32, 11.8, tz + .05, '#e6e3da')
    # services on the right wall, downpipes, back door
    ac(m, 2.4, .9, b - .25); door(m, -.6, .6, .5, 2.7, b - .1, wood)
    for x in (-W - .1, W + .1): pipe(m, x, f - .15, .5, h - .3); pipe(m, x, b + .15, .5, h - .3)
    m.box(W + .42, .1, -4.9, W + .75, .95, -4.3, '#d8d6cd')
    return m

# ---------------------------------------------------------------- public toilet: tiled roof, two doorways, a wash trough between
def public_toilet():
    m = Mesh(); W, b, f, h = 4.0, -2.4, 1.4, 3.55; cream = '#d3c9ab'; pad(m, 10.2, 8.0, 2.2)
    m.box(-W - .5, -1, b - .25, W + .5, .5, f + .85, '#9b978c')
    block(m, -W, W, .5, h, b, f, cream, .2, .2, False, seed=61)
    block(m, -W - .012, W + .012, .5, 1.5, b - .012, f + .012, '#c7a283', .2, .2, False, seed=62)
    for y in (1.55, 1.75):
        for z, s in ((f + .012, 1), (b - .012, -1)): m.box(-W, y, min(z, z - s * .005), W, y + .1, max(z, z - s * .005), '#8fa38a')
        for x in (-W - .01, W + .01): m.box(x - .004, y, b, x + .004, y + .1, f, '#8fa38a')
    for x in (-W + .12, -.95, .95, W - .12): m.box(x - .14, .5, f - .05, x + .14, h, f + .1, WALLC)
    m.box(-W - .08, h - .22, b - .08, W + .08, h, f + .14, WALLC)
    # high louvre vents
    for x0 in (-3.7, -2.35, -.8, .12, 1.15, 2.5):
        w = 1.2 if abs(x0) > 1 else .68
        rect(m, x0, 2.65, x0 + w, 3.2, f + .105, HOLE)
        for k in range(4): m.box(x0, 2.72 + k * .13, f + .1, x0 + w, 2.76 + k * .13, f + .15, '#8a9296')
        for x in (x0, x0 + w): m.box(x - .035, 2.62, f + .08, x + .035, 3.23, f + .17, FRAME)
    for s in (-1, 1):
        x = s * 1.9
        rect(m, x - .6, .5, x + .6, 2.5, f + .03, HOLE); door(m, x - .55, x + .05, .5, 2.4, f + .04, '#8a6a4c')
        for u in (x - .65, x + .65): m.box(u - .06, .5, f, u + .06, 2.55, f + .12, TRIM)
        m.box(x - .72, 2.5, f, x + .72, 2.62, f + .14, TRIM)
        block(m, s * 3.15 - .55, s * 3.15 + .55, .5, 2.4, f + .6, f + .76, cream, .2, .2, False, seed=63); m.box(s * 3.15 - .6, 2.4, f + .57, s * 3.15 + .6, 2.48, f + .79, WALLC)
    # wash trough with taps and a mirror strip
    m.box(-.9, 1.15, f + .1, .9, 1.45, f + .55, '#c3c1b8'); m.box(-.82, 1.42, f + .17, .82, 1.452, f + .48, '#7f8b8e')
    for x in (-.75, .75): m.box(x - .08, .5, f + .15, x + .08, 1.15, f + .35, '#a9a79e')
    for x in (-.55, 0, .55): m.rod((x, 1.62, f + .1), (x, 1.62, f + .3), .025, SILVER, k=6); m.rod((x, 1.62, f + .3), (x, 1.52, f + .3), .025, SILVER, k=6)
    side_windows(m, W, (-.6,), 2.3, 2.9, 1.2); back_windows(m, b, (-2.4, 0, 2.4), 2.4, 2.95, 1.2)
    for x in (-W, W):                                                                # gable ends
        t = [(x, h, f), (x, h, b), (x, 4.55, (f + b) / 2)]; m.tri(*(t if x > 0 else t[::-1]), cream)
    roof = Mesh(); tile_roof(roof, W + .4, h - .05, 4.68, (f - b) / 2 + .55, tw=.34, courses=8, seed=9); put(m, roof, 0, 0, 0, (f + b) / 2)
    steps(m, -2.4, .9, f + .85, 3, .133, .3); ramp(m, 4.5, .9, f + .9, f + 1.85, .5); m.box(.9, .1, f + .84, 1.6, .5, f + .9, '#9b978c')
    for x in (-2.4, -.75, .9): rail(m, (x, .1, f + 1.75), (x, .5, f + .85), .8, STEEL, .5)
    for s in (-1, 1):
        pipe(m, s * (W + .14), f - .1, .5, h - .15); m.box(s * (W + .72) - .2, .1, -1.6, s * (W + .72) + .2, .42, 1.3, '#a9a59a')
    m.box(W, 1.1, -1.7, W + .18, 1.7, -1.3, '#b9bcbd')
    return m

MODELS = [(school, '學校'), (hospital, '醫院'), (community_center, '活動中心'), (church, '教堂'), (public_toilet, '公廁')]

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw)
    items = ix['categories']['civic']['items']
    for fn, zh in MODELS:
        items[fn.__name__] = {'zh': zh, **fn().save('civic', fn.__name__)}; print(fn.__name__, items[fn.__name__]['tris'], items[fn.__name__]['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
