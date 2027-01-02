"""The two abandoned convenience stores: styles/taiwan/lowpoly/street/ (store_front_plum, store_front_brick).
  python3 tools/shops/convenience.py        needs numpy
Colours and sign patterns are our own (tin-apocalypse #578). Keep them so: no orange-green-red, no blue-green-white, no stripes that run along the sign,
no lettering, no real marks. Plum: deep purple with cream half moons. Brick: light grey with brick-red blocks like a skyline.
Metres, the front glass is at z = 0 and faces +z. A whole small building (back to z = -4) with its porch and parking; the ground reaches y = -1 for slopes."""
import json, math, os
from food_drink import Mesh, OUT, oval, poly, rect

WALL, TRIM, FRAME, GLASS, DEEP, DARK, GROUND, PAINT, ROOF, METAL, RUST, PLY, GRIME, HOLE = (
    '#cfccc1', '#b3b0a6', '#9a9d9c', '#3a4c52', '#1f2b30', '#2b2f33', '#98968f', '#c4c1b6', '#83817b', '#a3a6a4', '#7d5a45', '#a58c68', '#b5b1a5', '#34322f')
LIT, DEAD = '#efe9cf', '#77766f'

PLUM = dict(name='store_front_plum', zh='便利商店（深紫）', main='#54405f', dark='#3c2e45', pale='#d8cbaa', faded='#75647c', shutter='#8b8391', scooter='#6a5474')
BRICK = dict(name='store_front_brick', zh='便利商店（磚紅）', main='#94513f', dark='#6f3d31', pale='#c9c8c3', faded='#ab7768', shutter='#a29d99', scooter='#8c8a85')

def blk(m, x0, x1, y0, y1, z0, z1, col): m.box(x0, y0, z0, x1, y1, z1, col)

def moon(m, x, y, r, z, col, up=True):
    """half a disc, flat side down or up"""
    a = 0 if up else math.pi
    poly(m, [(x + r * math.cos(a + math.pi * i / 10), y + r * math.sin(a + math.pi * i / 10)) for i in range(11)], z, col)

def mark(m, look, x, y, r, z):
    """made-up marks: a moon over a bowl, or a roof over two windows"""
    if look is PLUM:
        moon(m, x, y - .1 * r, .95 * r, z, look['main'], up=False); oval(m, x - .3 * r, y + .5 * r, .34 * r, .34 * r, z, look['faded'], 14); rect(m, x - .4 * r, y - 1.12 * r, x + .4 * r, y - .98 * r, z, look['main'])
    else:
        poly(m, [(x - r, y + .1 * r), (x + r, y + .1 * r), (x, y + .95 * r)], z, look['main'])
        for s in (-1, 1): rect(m, x + s * .42 * r - .3 * r, y - .8 * r, x + s * .42 * r + .3 * r, y - .06 * r, z, look['dark'])

def pattern(m, look, x0, x1, y0, y1, z):
    """the sign face from x0 to x1"""
    if look is PLUM:
        r = .3; n = round((x1 - x0) / .72)
        for i in range(n):
            x = x0 + (i + .5) * (x1 - x0) / n
            moon(m, x, (y0 + y1) / 2 + (.04 if i % 2 else -.04), r, z, look['pale'] if i % 3 else look['faded'], up=bool(i % 2))
    else:
        x, i = x0, 0
        while x < x1 - .1:
            w = min((.34, .2, .5, .26, .42)[i % 5], x1 - x); h = (.44, .74, .3, .6, .5)[i % 5] * (y1 - y0) / .88
            rect(m, x, y0, x + w - .05, y0 + h, z, (look['main'], look['faded'], look['dark'])[i % 3]); x += w; i += 1

def wheel(m, x, y, z, r, half, col, k=12): m.rod((x - half, y, z), (x + half, y, z), r, col, k=k)

def scooter(m, x, z, col, fallen=False):
    """parked nose to the door (-z); a fallen one lies on its side"""
    M = Mesh()
    for dz in (-.55, .55): wheel(M, 0, .24, dz, .24, .07, DARK); wheel(M, 0, .24, dz, .09, .08, METAL, 8)
    for x0, x1, y0, y1, z0, z1, c in ((-.17, .17, .2, .3, -.34, .2, DARK), (-.2, .2, .3, .68, .12, .72, col), (-.15, .15, .68, .78, .08, .62, DARK), (-.06, .06, .66, .74, .72, .78, '#7a3a33'),
                                      (-.17, .17, .26, .92, -.44, -.32, col), (-.09, .09, .42, .54, -.68, -.44, col), (-.13, .13, .89, 1.07, -.48, -.3, col), (-.08, .08, .93, 1.02, -.5, -.48, '#b9b59f'), (-.34, .34, 1.02, 1.07, -.38, -.32, DARK)):
        blk(M, x0, x1, y0, y1, z0, z1, c)
    for p, n, c in zip(M.p, M.n, M.c):
        turn = (lambda v: (v[1], -v[0], v[2])) if fallen else (lambda v: tuple(v))
        q = turn(p); m.p.append((q[0] + x, q[1] + (.26 if fallen else .06), q[2] + z)); m.n.append(turn(n)); m.c.append(c)

def dead_plant(m, x, z, h):
    blk(m, x - .16, x + .16, .06, .4, z - .14, z + .14, '#8a5a44')
    for i in range(5): a = i * 1.257 + x; m.beam((x, .38, z), (x + .2 * math.cos(a), .4 + h * (.7 + .15 * (i % 3)), z + .16 * math.sin(a)), .025, ('#7c6a45', '#8f7d52')[i % 2])

def air(m, x, y, z, side=False):
    """an outdoor unit; its fan looks to +z, or to +x on the side wall"""
    if side: blk(m, x, x + .34, y, y + .6, z - .42, z + .42, TRIM); wheel(m, x + .34, y + .3, z - .1, .23, .012, FRAME); wheel(m, x + .355, y + .3, z - .1, .07, .012, DARK)
    else: blk(m, x - .42, x + .42, y, y + .6, z - .34, z, TRIM); oval(m, x - .1, y + .3, .23, .23, z + .006, FRAME); oval(m, x - .1, y + .3, .07, .07, z + .012, DARK, 8)

def window(m, x0, x1, look, state):
    """state: 'shelves' (half empty), 'boards' (planks over the glass), 'broken' (a hole with teeth of glass)"""
    blk(m, x0, x1, .3, 2.6, 0, .02, GLASS)
    for row, y in enumerate((.6, 1.08, 1.56)):
        blk(m, x0 + .15, x1 - .15, y - .04, y, .02, .03, '#5f7076')
        for k in range(8):
            if (k * 7 + row * 5) % 8 < 5: continue                                             # looted
            x = x0 + .2 + k * .23; blk(m, x, x + .16, y, y + .18 + .07 * ((k + row) % 3), .02, .028, ('#7d5b57', '#8d7c5c', '#5a6f75', '#6a7360', '#8d887a')[(k * 3 + row) % 5])
    for x in (x0, (x0 + x1) / 2, x1): blk(m, x - .035, x + .035, .3, 2.6, 0, .08, FRAME)
    for y in (.3, 2.6): blk(m, x0 - .035, x1 + .035, y - .035, y + .035, 0, .08, FRAME)
    c = (x0 + x1) / 2
    if state == 'boards':
        for y0, y1, lean in ((.55, .85, .06), (1.0, 1.3, -.05), (1.5, 1.82, .1), (2.05, 2.34, -.03)): m.quad((x0 - .06, y0, .1), (x1 + .06, y0 + lean, .1), (x1 + .06, y1 + lean, .1), (x0 - .06, y1, .1), PLY)
        for x in (x0 + .12, x1 - .12): blk(m, x - .05, x + .05, .45, 2.5, .08, .098, '#8a7352')
    if state == 'broken':
        p, q = (c + .55, 1.45), [(.42, .05), (.3, .5), (.08, .28), (-.12, .72), (-.24, .22), (-.4, .1), (-.26, -.2), (-.3, -.62), (-.02, -.34), (.2, -.7), (.24, -.22)]
        for a, b in zip(q, q[1:] + q[:1]): m.tri((*p, .034), (p[0] + a[0], p[1] + a[1], .034), (p[0] + b[0], p[1] + b[1], .034), '#11181b')
        for dx, dz, s in ((-.3, .35, .12), (.05, .5, .16), (.3, .3, .1), (.42, .62, .08), (-.1, .72, .07)): m.tri((p[0] + dx, .075, dz), (p[0] + dx + s * .3, .075, dz + s), (p[0] + dx + s, .075, dz - .02), '#9fb2b3')

def stains(m, xs, y, z, base):
    """dirt that ran down a wall"""
    for i, x in enumerate(xs): h = .35 + .3 * ((i * 7) % 4) / 3; m.tri((x - .025, y, z), (x, y - h, z), (x + .035, y, z), base)

def kept_window(m, x0, x1, stock):
    """the same window of a shop that is looked after: whole glass, lit, `stock` of its shelves filled (0..1)"""
    blk(m, x0, x1, .3, 2.6, 0, .02, '#6f8489')
    for row, y in enumerate((.6, 1.08, 1.56, 2.04)):
        blk(m, x0 + .15, x1 - .15, y - .04, y, .02, .03, '#d3d6d2')
        for k in range(8):
            if ((k * 5 + row * 3 + int(x0 > 0)) % 8 + .5) / 8 > stock: continue
            x = x0 + .2 + k * .23; blk(m, x, x + .18, y, y + .2 + .06 * ((k + row) % 3), .02, .028, ('#b9574c', '#d9a441', '#4f7f8f', '#7f9a4c', '#e6dfcc')[(k * 3 + row) % 5])
    for x in (x0, (x0 + x1) / 2, x1): blk(m, x - .035, x + .035, .3, 2.6, 0, .08, FRAME)
    for y in (.3, 2.6): blk(m, x0 - .035, x1 + .035, y - .035, y + .035, 0, .08, FRAME)

def store(look, stock=None):
    """stock None: abandoned, as it has always been. 0..1: looked after, with so much of its goods (tools/shops/states.py)"""
    m = Mesh(); plum = look is PLUM; kept = stock is not None; main, dark, pale = look['main'], look['dark'], look['pale']
    band = main if plum else pale
    blk(m, -4.3, 4.3, -1, .06, -4.2, 2.95, GROUND)
    # the house behind the glass, a coloured foot on both sides
    blk(m, -3.9, 3.9, .06, 3.9, -4, 0, WALL)
    for s in (-1, 1):
        a, b = sorted((s * 3.9, s * 3.92)); blk(m, a, b, .06, .6, -4, -.12, main); blk(m, a, b, 3.0, 3.6, -4, -.12, band)
        for i, z in enumerate((-3.6, -2.7, -1.6, -.6)):
            h, x = .5 + .25 * (i % 3), s * 3.93; t = [(x, 2.98, z - .04), (x, 2.98 - h, z), (x, 2.98, z + .05)]; m.tri(*(t if s < 0 else t[::-1]), GRIME); m.tri(*(t[::-1] if s < 0 else t), GRIME)
    blk(m, 3.92, 3.95, 1.25, 2.35, -3.3, -2.3, FRAME); blk(m, 3.95, 3.96, 1.33, 2.27, -3.22, -2.38, GLASS)
    air(m, 3.92, 1.55, -1.1, side=True); blk(m, 3.92, 3.97, .06, 1.55, -.62, -.57, METAL)
    # the glass front; the sliding door in the middle, half open on the plum one, its shutter half down on the brick one
    if kept: kept_window(m, -3.3, -1.12, stock); kept_window(m, 1.12, 3.3, stock)
    else: window(m, -3.3, -1.12, look, 'broken' if plum else 'shelves'); window(m, 1.12, 3.3, look, 'boards' if plum else 'broken')
    blk(m, -1.08, 1.08, .06, 2.6, 0, .02, '#5f757b' if kept else DEEP)
    for x in (-1.05, -.55, -.03, .03, .55, 1.05) if not plum or kept else (-1.05, -.95, -.45, .4, .55, 1.05): blk(m, x - .025, x + .025, .06, 2.6, 0, .09, FRAME)
    for y in (.1, 2.2, 2.6): blk(m, -1.08, 1.08, y - .03, y + .03, 0, .09, FRAME)
    if kept: pass
    elif plum: blk(m, -.42, .38, .13, 2.17, .02, .03, '#11181b')
    else:
        for i in range(9): y = 1.35 + i * .14; blk(m, -1.06, 1.06, y, y + .12, .09, .115 + .01 * (i % 2), look['shutter'])
        blk(m, -1.08, 1.08, 1.29, 1.35, .08, .14, DARK)
    blk(m, -.95, .95, .06, .09, .15, .8, '#4e4f49')
    # torn notices on the end walls
    for x in (-3.6, 3.6) if not kept else (): blk(m, x - .17, x + .17, 1.25, 2.0, 0, .02, look['faded']); poly(m, [(x - .12, 1.5), (x + .12, 1.42), (x + .12, 1.92), (x - .12, 1.92)], .025, pale if plum else TRIM)
    # two columns that carry the porch
    for x in (-3.78, 3.78):
        blk(m, x - .2, x + .2, .06, 2.9, .7, 1.1, WALL); blk(m, x - .22, x + .22, .06, .75, .68, 1.12, main)
        stains(m, (x - .08, x + .1), 2.84, 1.106, GRIME)
    # the porch with its sign. One panel of the sign is gone: the frame and the tubes behind it show, half of them dead
    z, y0, y1 = 1.15, 2.96, 3.84; h0, h1 = ((1.45, 2.75) if plum else (-2.9, -1.6))
    blk(m, -4.06, 4.06, 2.9, 3.9, 0, 1.0, band)
    if kept: blk(m, -4.06, 4.06, 2.9, 3.9, 1.0, z, band)
    else:
        for a, b in ((-4.06, h0), (h1, 4.06)): blk(m, a, b, 2.9, 3.9, 1.0, z, band)
        blk(m, h0, h1, 2.9, 3.9, 1.0, 1.01, HOLE)
        for i in range(4): x = h0 + .2 + i * .3; blk(m, x, x + .06, 3.02, 3.78 if i != 2 else 3.4, 1.03, 1.08, LIT if i in (0,) else DEAD)
        for x in (h0 + .02, (h0 + h1) / 2, h1 - .06): blk(m, x, x + .04, 2.9, 3.9, 1.01, 1.06, RUST)
    for y in (2.9, 3.86): blk(m, -4.08, 4.08, y - .03, y + .03, 0, 1.17, dark if plum else TRIM)
    # the lost panel hangs by one corner
    if not kept:
        c, s, w = math.cos(-1.05), math.sin(-1.05), .62; ox, oy = (h1 - .1, 3.0) if not plum else (h0 + .1, 3.0); d = 1 if plum else -1
        P = lambda u, v, dz: (ox + d * (u * c - v * s) * .9, oy + (u * s + v * c) * .9, 1.2 + dz)
        f = [P(0, 0, 0), P(1.1, 0, .02), P(1.1, w, .06), P(0, w, .02)]; f = f if d > 0 else f[::-1]; m.quad(*f, band); m.quad(*f[::-1], DEAD)
        g = [P(.3, .15, .03), P(.8, .15, .05), P(.8, .45, .07), P(.3, .45, .05)]; m.quad(*(g if d > 0 else g[::-1]), pale if plum else main)
    # sign pattern left and right, the made-up mark in between
    fz = z + .006; mx = -.35 if plum else .55
    rect(m, mx - .62, y0, mx + .62, y1, fz, pale if plum else TRIM); mark(m, look, mx, 3.38, .36, fz + .004)
    if kept: pattern(m, look, -4.0, mx - .7, y0 + .02, y1, fz); pattern(m, look, mx + .7, 4.0, y0 + .02, y1, fz)
    else:
        for a, b in ((-4.0, mx - .7 if plum else h0 - .04), (mx + .7, h0 - .05 if plum else 4.0)): pattern(m, look, a, b, y0 + .02, y1, fz)
        pattern(m, look, h1 + .05, 4.0 if plum else mx - .7, y0 + .02, y1, fz)
    stains(m, (-3.5, -2.2, -.9, .2, 1.1, 3.3) if plum else (-3.7, -3.2, -.8, 1.3, 2.4, 3.5), 3.83, fz + .009, look['dark'] if plum else GRIME)
    # lamps under the porch: two of four are dead, one of those dangles
    for i, x in enumerate((-2.6, -.9, .9, 2.6)):
        if not kept and i == (3 if plum else 0): m.quad((x - .25, 2.84, .4), (x - .25, 2.84, .7), (x + .22, 2.5, .7), (x + .22, 2.5, .4), DEAD); m.quad((x + .22, 2.5, .4), (x + .22, 2.5, .7), (x - .25, 2.84, .7), (x - .25, 2.84, .4), DEAD)
        else: blk(m, x - .25, x + .25, 2.84, 2.87, .4, .7, LIT if kept or i % 2 == (1 if plum else 0) else DEAD)
    # the upright sign at the left corner; the brick one has lost its face
    blk(m, -4.5, -4.12, 2.35, 4.12, .86, 1.14, dark if plum else main); blk(m, -4.14, -4.0, 3.0, 3.1, .94, 1.04, METAL)
    if kept: rect(m, -4.45, 2.45, -4.17, 4.02, 1.146, pale); mark(m, look, -4.31, 3.65, .12, 1.15)
    elif plum:
        rect(m, -4.45, 2.45, -4.17, 4.02, 1.146, pale); mark(m, look, -4.31, 3.65, .12, 1.15); rect(m, -4.45, 2.45, -4.17, 2.9, 1.15, look['faded']); poly(m, [(-4.45, 2.9), (-4.17, 2.9), (-4.17, 3.2)], 1.15, HOLE)
    else:
        rect(m, -4.45, 2.45, -4.17, 4.02, 1.146, HOLE); rect(m, -4.4, 2.5, -4.36, 3.95, 1.15, DEAD); rect(m, -4.27, 2.5, -4.23, 3.4, 1.15, DEAD); poly(m, [(-4.45, 2.45), (-4.17, 2.45), (-4.17, 2.7), (-4.45, 2.95)], 1.155, pale)
    # flat roof and the low wall around it
    blk(m, -3.95, 3.95, 3.9, 3.94, -4.0, 1.05, ROOF)
    for x0, x1, z0, z1 in ((-4.0, 4.0, -4.05, -3.87), (-4.0, 4.0, .97, 1.15), (-4.0, -3.82, -3.87, .97), (3.82, 4.0, -3.87, .97)): blk(m, x0, x1, 3.9, 4.24, z0, z1, WALL); blk(m, x0 - .03, x1 + .03, 4.24, 4.3, z0 - .03, z1 + .03, TRIM)
    air(m, 2.5, 3.94, -2.6); air(m, -2.7, 3.94, -3.2); blk(m, -.5, .5, 3.94, 4.14, -2.4, -1.6, METAL)
    # light box on the pavement, a bin, dead plants
    blk(m, -3.75, -3.15, .06, .16, 1.45, 1.85, DARK); blk(m, -3.7, -3.2, .16, 1.45, 1.55, 1.75, dark); rect(m, -3.64, .3, -3.26, 1.36, 1.756, pale if plum else TRIM); mark(m, look, -3.45, 1.0, .14, 1.762)
    if not kept: poly(m, [(-3.64, .3), (-3.26, .3), (-3.26, .5), (-3.5, .66)], 1.762, HOLE)
    blk(m, -2.95, -2.45, .06, .98, .18, .66, METAL); blk(m, -2.97, -2.43, .98, 1.06, .16, .68, FRAME); rect(m, -2.86, .72, -2.54, .86, .665, DARK)
    for x, h in ((-1.72, .4), (-1.3, .28), (1.45, .34)) if not kept else (): dead_plant(m, x, .4, h)
    # worn parking bays on both sides of the way in, one scooter left standing and one on its side
    for s in (-1, 1):
        for x in (1.15, 2.2, 3.25): blk(m, s * x - .03, s * x + .03, .06, .067, 1.35, 2.85 if x != 2.2 else 2.2, PAINT)
        a, b = sorted((s * 1.12, s * 3.28)); blk(m, a, b, .06, .067, 1.32, 1.38, PAINT)
    scooter(m, 1.68, 2.05, look['scooter'], fallen=not plum and not kept); scooter(m, 2.73 if plum else 2.95, 2.05, METAL if plum else look['scooter'], fallen=plum and not kept)
    return m

if __name__ == '__main__':
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); items = ix['categories']['street']['items']
    for look in (PLUM, BRICK): items[look['name']] = {'zh': look['zh'], **store(look).save('street', look['name'])}; print(look['name'], items[look['name']])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
