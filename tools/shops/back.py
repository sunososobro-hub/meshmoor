"""Back and side walls of the tiled-front shops (#375): back door, barred windows, pipes, meter, AC, damp foot.
Flat faces and five-sided boxes only, to stay inside the size gate. (u, v, d) = right, up, out of the wall, seen from outside."""
from food_drink import *

GLASS, BARS, PIPE, DADO, STREAK = '#3d4b52', '#c3c7c5', '#a9adae', '#77736a', '#8b877d'

class Face:
    def __init__(f, m, side):
        f.m = m
        f.P = {'back': lambda u, v, d: (-u, v, -2.65 - d), 'right': lambda u, v, d: (3.45 + d, v, -u), 'left': lambda u, v, d: (-3.45 - d, v, u)}[side]
    def q(f, col, *p): f.m.quad(*(f.P(*v) for v in p), col)
    def rect(f, u0, v0, u1, v1, d, col): f.q(col, (u0, v0, d), (u1, v0, d), (u1, v1, d), (u0, v1, d))
    def box(f, u0, v0, u1, v1, d, col, d0=0.):
        f.rect(u0, v0, u1, v1, d, col)
        f.q(col, (u0, v1, d), (u1, v1, d), (u1, v1, d0), (u0, v1, d0)); f.q(col, (u0, v0, d0), (u1, v0, d0), (u1, v0, d), (u0, v0, d))
        f.q(col, (u1, v0, d), (u1, v0, d0), (u1, v1, d0), (u1, v1, d)); f.q(col, (u0, v0, d0), (u0, v0, d), (u0, v1, d), (u0, v1, d0))
    def disc(f, u, v, r, d, col, k=8):
        p = [f.P(u + r * math.cos(2 * math.pi * i / k), v + r * math.sin(2 * math.pi * i / k), d) for i in range(k)]
        for a, b in zip(p[1:], p[2:]): f.m.tri(p[0], a, b, col)

    def foot(f, half):                                   # splash and damp along the ground, drips under the coping
        f.rect(-half, .1, half, .72, .006, DADO)
        for i, (t, h) in enumerate(((-.82, .9), (-.31, .45), (.12, 1.25), (.67, .6))):
            u = t * half; f.m.tri(f.P(u, 4.6 - h, .004), f.P(u + .09, 4.6, .004), f.P(u - .09, 4.6, .004), STREAK)

    def door(f, u, col, hood):
        f.rect(u - .56, .1, u + .56, 2.3, .012, '#6e6a62'); f.rect(u - .48, .14, u + .48, 2.22, .018, col)
        for v0, v1 in ((.3, 1.05), (1.25, 2.05)): f.rect(u - .36, v0, u + .36, v1, .024, '#5d6163'); f.rect(u - .33, v0 + .03, u + .33, v1 - .03, .03, col)
        f.box(u + .28, 1.1, u + .4, 1.18, .07, '#d0d4d6'); f.box(u - .65, .1, u + .65, .2, .14, '#a49c8f')
        a, b = (u - .75, 2.62, .01), (u + .75, 2.62, .01); c, e = (u + .75, 2.42, .15), (u - .75, 2.42, .15)
        f.q(hood, e, c, b, a); f.q(hood, a, b, c, e); f.rect(u - .75, 2.37, u + .75, 2.42, .15, hood)

    def window(f, u, v, w, h, bars=5):
        f.box(u - w / 2 - .07, v - .07, u + w / 2 + .07, v + h + .07, .035, '#d9d6cc'); f.rect(u - w / 2, v, u + w / 2, v + h, .04, GLASS)
        f.rect(u - .025, v, u + .025, v + h, .045, '#d9d6cc')
        if not bars: return
        for i in range(bars):
            x = u - w / 2 + i * w / (bars - 1); f.rect(x - .016, v - .1, x + .016, v + h + .1, .12, BARS)
        for y in (v - .1, v + h / 2, v + h + .065): f.rect(u - w / 2 - .02, y, u + w / 2 + .02, y + .035, .125, BARS)
        for y in (v - .1, v + h + .1):
            p = [(u - w / 2, y, .03), (u + w / 2, y, .03), (u + w / 2, y, .12), (u - w / 2, y, .12)]; f.q(BARS, *p); f.q(BARS, *p[::-1])

    def pipe(f, u, v0, v1, col=PIPE, r=.055):
        f.m.rod(f.P(u, v0, .08), f.P(u, v1, .08), r, col, k=5, caps=False)
        f.box(u - .12, v1 - .06, u + .12, v1 + .12, .14, col)
        for v in (v0 + .5, (v0 + v1) / 2, v1 - .5): f.rect(u - .09, v, u + .09, v + .05, .03, '#5f656a')

    def meter(f, u, v):
        f.box(u - .18, v, u + .18, v + .46, .12, '#8b9093'); f.disc(u, v + .28, .11, .124, '#d5e0e3'); f.rect(u - .08, v + .06, u + .08, v + .11, .124, '#33373a')
        f.rect(u - .018, v + .46, u + .018, v + 1.3, .02, '#4a4d4c')

    def ac(f, u, v):
        f.box(u - .46, v, u + .46, v + .6, .13, '#d8d8d2'); f.disc(u - .12, v + .3, .23, .134, '#80878b'); f.disc(u - .12, v + .3, .07, .138, '#d8d8d2', 6)
        for k in range(3): f.rect(u + .18, v + .14 + k * .13, u + .38, v + .17 + k * .13, .134, '#5f656a')
        for x in (u - .36, u + .32): f.rect(x, v - .12, x + .06, v, .1, '#4a4d4c')

    def vent(f, u, v, r=.27):
        f.box(u - r - .06, v - r - .06, u + r + .06, v + r + .06, .07, '#8f9396'); f.disc(u, v, r, .074, '#33373a')
        for dy in (-.13, 0, .13): f.rect(u - r * .8, v + dy - .018, u + r * .8, v + dy + .018, .082, '#8f9396')

def backs(m, door, hood, mirror=1, extra=None, sides=('left', 'right'), open_z=.7):
    b = Face(m, 'back'); s = mirror; b.foot(3.45)
    b.door(s * -2.0, door, hood); b.window(s * .25, 1.45, 1.15, .8); b.window(s * 2.3, 1.9, .7, .5, 3)
    b.meter(s * -.92, 1.15); b.pipe(s * 3.12, .12, 4.45); b.window(s * -.9, 3.2, .8, .55, 0); b.window(s * 1.5, 3.2, .8, .55, 0)
    if extra: extra(b, s)
    for side in sides:
        f = Face(m, side); zc = .85 if side == 'right' else -.85        # the middle of the closed rear part
        u0, u1 = zc - 1.55, zc + 1.55                                   # open_z: the wall is open in front of this z, stop there
        if side == 'left': u1 = min(u1, open_z)
        else: u0 = max(u0, -open_z)
        f.rect(u0, .1, u1, .72, .006, DADO)
        f.window(zc + (.35 if side == 'left' else -.35), 3.2, .85, .55, 0)
        if side == 'left': f.pipe(zc - 1.2, .12, 4.45)
