"""The 125 cc commuter scooter and its two wrecks, no brand, no text. Run through traffic.py:
  python3 tools/vehicles/cars/traffic.py scooter_commuter scooter_fallen scooter_burnt
Same design and frame as tools/props/street/apocalypse.py scooter_upright() (nose +z, wheels at z .63 / -.6), drawn
with more detail; its own 512 px PBR sheet (paint, grain, brushed metal, rust) with no sun direction in it.
The sizes of the fallen and burnt ones, their node and material names stay as before."""
import math
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'cars'), str(Path(__file__).resolve().parents[2] / 'props' / 'street')]
import traffic as T
from apocalypse import shard          # noqa: E402
from kitbash import Kit, lin, rot     # noqa: E402

V = lambda *a: np.array(a, float)
PAINT, GRAIN, METAL, RUST = 'concrete', 'rust', 'paint', 'wood'      # the first four tile slots of Kit
SPAN = 1.2
# detail per level: ring sides, tube sides, wheel steps, length steps per loft section
DETAIL = {'scooter_commuter': ((21, 8, 24, 3), (14, 5, 18, 1), (8, 3, 10, 1)),
          'scooter_fallen':   ((12, 5, 14, 1), (10, 4, 12, 1), (8, 3, 9, 1)),
          'scooter_burnt':    ((14, 5, 16, 1), (10, 4, 12, 1), (8, 3, 9, 1))}


def sheet():
    """colour (near white, the hue lives in vertex colours), height -> normal, roughness, metal"""
    n = 256
    rng = np.random.default_rng(344)

    def noise(s):
        a = gaussian_filter(rng.standard_normal((n, n)), s, mode='wrap')
        return a / a.std()
    color, height, rough, metal = [np.zeros((2*n, 2*n, k), 'f') for k in (3, 1, 1, 1)]
    for i in range(4):
        fine, mid, big = noise(.8), noise(4), noise(20)
        if i == 0:      # paint: orange peel, dust blotches, a few stone chips
            chip = np.clip((noise(1.5) - 2.6) * 2, 0, 1)
            c = (.95 + .012*big + .006*fine - .04*np.clip(noise(12)-1, 0, 2))[..., None] * np.ones(3)
            c = c - chip[..., None]*[.3, .34, .38]
            h, r, m = .03*noise(1.6) - .3*chip, .34 + .04*big + .25*chip, .15 + .3*chip
        elif i == 1:    # grain of black plastic and rubber
            c = (.9 + .035*mid + .02*fine)[..., None] * np.ones(3)
            h, r, m = .22*noise(1.1), .72 + .05*big + .03*fine, 0*fine
        elif i == 2:    # brushed metal with grime
            brush = noise((.5, 9))
            c = (.9 + .045*brush - .06*np.clip(big, 0, 2))[..., None] * np.ones(3)
            h, r, m = .06*brush, .42 + .07*big + .04*brush, .82 - .2*np.clip(big, 0, 1)
        else:           # rust scale and soot
            scale = np.clip(mid*.6 + big*.5 + fine*.25, -2, 2)
            c = np.stack([.86+.13*scale, .84+.07*scale, .82+.04*scale], -1) + .06*fine[..., None]
            h, r, m = .2*noise(1.2) + .2*mid, .84 + .06*scale, .12 - .05*scale
        y, x = (i//2)*n, (i % 2)*n
        color[y:y+n, x:x+n] = c
        for dst, src in ((height, h), (rough, r), (metal, m)):
            dst[y:y+n, x:x+n, 0] = src
    h = height[..., 0]
    ao = 1 - np.clip(-h, 0, 1)*.25
    return T.maps(color, h, rough[..., 0], metal[..., 0], ao)


class Build:
    def __init__(self, name, level):
        self.k = Kit(3)
        self.burnt = name == 'scooter_burnt'
        self.level = level
        self.sides, self.round, self.steps, self.along = DETAIL[name][level]

    # ---------- shapes ----------
    def loft(self, secs, col, tile=PAINT, e=3.0, x=0., gloss=False, along=None):
        """secs: (z, half width, bottom, top); smoothed along z with a Catmull-Rom curve"""
        s = np.array(secs, float)
        along = along or self.along
        out = []
        for i in range(len(s)-1):
            p0, p1, p2, p3 = s[max(i-1, 0)], s[i], s[i+1], s[min(i+2, len(s)-1)]
            for t in np.arange(along)/along:
                out.append(.5*(2*p1 + (p2-p0)*t + (2*p0-5*p1+4*p2-p3)*t*t + (3*p1-p0-3*p2+p3)*t**3))
        out.append(s[-1])
        if self.level == 2 and len(out) > 3:
            out = [out[0]] + out[1:-1:2] + [out[-1]]
        self.last = np.array(out), e          # the skin just drawn, for lines laid on it
        rings = []
        for z, w, a, b in out:
            ring = []
            for q in range(self.sides):
                t = 2*math.pi*q/self.sides
                c, sn = math.cos(t), math.sin(t)
                r = (abs(c)**e + abs(sn)**e)**(-1/e)
                ring.append((x + max(w, .004)*r*c, (a+b)/2 + max(b-a, .004)/2*r*sn, z))
            rings.append(ring)
        self.k.rings(rings, col, tile, gloss=gloss)

    def skin(self, s, z, y, lift=.003):
        """a point lying on the side (s = -1 or 1) of the last loft"""
        out, e = self.last
        w, a, b = (np.interp(z, out[:, 0], out[:, i]) for i in (1, 2, 3))
        u = min(abs(y - (a+b)/2) / ((b-a)/2), .98)
        return (s*(w*(1-u**e)**(1/e) + lift), y, z)

    def line(self, s, pts, r, col, tile):
        """a bead along (z, y) points, following the skin between them"""
        path = []
        for (z0, y0), (z1, y1) in zip(pts, pts[1:]):
            n = (3, 2, 1)[self.level]
            path += [self.skin(s, z0+(z1-z0)*t, y0+(y1-y0)*t) for t in np.arange(n)/n]
        path.append(self.skin(s, *pts[-1]))
        self.tube(path, r, col, tile, 3)

    def tube(self, path, r, col, tile=METAL, sides=None, cap=True, gloss=False):
        self.k.tube(path, r, col, tile, sides or self.round, cap, gloss)

    def disc(self, c, r, width, col, tile=METAL, sides=None, gloss=False):
        """a short round thing lying across the scooter (axis x)"""
        c = V(*c)
        d = V(width/2, 0, 0)
        self.tube([c-d, c+d], r, col, tile, sides or max(8, self.steps//2), gloss=gloss)

    def ring(self, z, profile, col, tile, y=.235):
        """revolve a closed (radius, x) profile round the axle"""
        P = []
        for i in range(self.steps+1):
            a = 2*math.pi*i/self.steps
            P.append([V(x, y + r*math.cos(a), z + r*math.sin(a)) for r, x in profile])
        self.k.rings(P, col, tile, (False, False))

    # ---------- parts ----------
    def wheel(self, z, front):
        rim = '#9a9c9d' if not self.burnt else '#6e5648'
        metal = METAL if not self.burnt else RUST
        if not self.burnt:
            prof = [(.168, -.044), (.195, -.060), (.222, -.052), (.236, -.028), (.236, .028), (.222, .052), (.195, .060), (.168, .044)]
            if self.level == 0:      # two grooves round the tread
                prof[4:4] = [(.236, -.018), (.229, -.012), (.236, -.006), (.236, .006), (.229, .012), (.236, .018)]
            if self.level == 2:
                prof = [(.168, -.044), (.226, -.052), (.236, 0), (.226, .052), (.168, .044)]
            self.ring(z, prof, '#232324', GRAIN)
        lip = [(.168, -.046), (.155, -.040), (.140, -.022), (.140, .022), (.155, .040), (.168, .046), (.150, .020), (.150, -.020), (.168, -.046)]
        self.ring(z, lip if self.level < 2 else [(.17, -.045), (.14, 0), (.17, .045)], rim, metal)
        spokes = 5 if self.level < 2 else 3
        for a in range(spokes):
            t = 2*math.pi*a/spokes + (.3 if front else .9)
            for off in ((-.13, .13) if self.level == 0 else (0,)):
                self.tube([(0, .235 + .03*math.cos(t), z + .03*math.sin(t)),
                           (0, .235 + .148*math.cos(t+off), z + .148*math.sin(t+off))],
                          [.017, .011] if self.level == 0 else .016, rim, metal, max(3, self.round-3), False)
        self.disc((0, .235, z), .045, .13, '#55585a' if not self.burnt else '#4d3b30', metal)
        if front and self.level < 2:
            self.ring(z, [(.112, .050), (.112, .060), (.072, .060), (.072, .050), (.112, .050)], '#b4b6b8' if not self.burnt else '#76584a', metal)
            self.k.box((.075, .30, z-.085), (.04, .07, .05), '#2a2b2d' if not self.burnt else '#3d2c24', metal)
        elif not front and self.level < 2:
            self.disc((-.04, .235, z), .095, .03, '#46484a' if not self.burnt else '#4a372c', metal)

    def fender(self, z, radius, half, a0, a1, col, tile):
        n = (10, 7, 4)[self.level]
        across = (-1, -.75, -.35, 0, .35, .75, 1) if self.level == 0 else (-1, -.6, 0, .6, 1)
        P = [[(half*u, .235 + (radius - .035*u*u)*math.cos(a), z + (radius - .035*u*u)*math.sin(a))
              for a in np.linspace(a0, a1, n)] for u in across]
        self.k.rings([list(r) for r in zip(*P)], col, tile, (False, False), closed=False)

    def body(self):
        burnt, lv = self.burnt, self.level
        body = '#eeede8' if not burnt else '#8a5a40'
        tile = PAINT if not burnt else RUST
        dark = '#2b2c2e' if not burnt else '#2a2320'
        dtile = GRAIN if not burnt else RUST
        steel = '#8a8d90' if not burnt else '#59463a'
        mtile = METAL if not burnt else RUST
        self.wheel(.63, True)
        self.wheel(-.6, False)

        # tail and side covers; the burnt one lost most of them and shows its frame
        if not burnt:
            self.loft([(-.93, .045, .60, .70), (-.82, .12, .50, .775), (-.6, .19, .42, .76), (-.3, .2, .27, .71), (-.06, .17, .24, .66), (.02, .10, .26, .50)], body, tile, 3.2)
            for s in (-1, 1):
                self.line(s, [(-.74, .56), (-.45, .535), (-.2, .45), (-.06, .37)], .006, '#33353a', GRAIN)     # panel seam
                self.line(s, [(-.74, .665), (-.48, .645), (-.28, .60)], .008, '#b9bcc0', METAL)                # trim strip
            self.loft([(-.80, .075, .755, .805), (-.62, .14, .748, .838), (-.45, .14, .72, .815), (-.3, .13, .70, .80), (-.08, .095, .66, .778), (.0, .045, .65, .72)], '#1d1e20', GRAIN, 2.4)
            if lv == 0:
                for s in (-1, 1):
                    self.line(s, [(-.62, .775), (-.42, .762), (-.2, .722), (-.06, .70)], .004, '#56585c', GRAIN)   # seat piping
            for s in (-1, 1):
                if lv < 2:
                    self.tube([(s*.07, .775, -.83), (s*.16, .79, -.80), (s*.17, .80, -.66), (s*.13, .80, -.56)], .014, '#4a4c4f', METAL)   # grab rail
            self.tube([(-.07, .775, -.83), (0, .775, -.86), (.07, .775, -.83)], .014, '#4a4c4f', METAL)
        else:
            for s in (-1, 1):
                self.tube([(s*.13, .72, -.85), (s*.14, .72, -.6), (s*.12, .70, -.15), (s*.09, .44, .03), (s*.07, .24, .16), (s*.07, .24, .4)], .018, '#4d3b30', RUST)
                self.tube([(s*.135, .72, -.6), (s*.1, .34, -.3), (s*.09, .26, .05)], .014, '#4d3b30', RUST)
            for z in (-.82, -.64, -.46, -.28, -.14):
                self.tube([(-.135, .72, z), (.135, .72, z)], .012, '#5d4536', RUST)
            self.loft([(-.64, .09, .50, .66), (-.45, .13, .47, .69), (-.25, .10, .48, .66)], '#6d4a37', RUST, 2.6)         # the tank that stayed
            self.loft([(-.93, .045, .6, .7), (-.84, .11, .52, .73), (-.74, .13, .52, .70)], body, RUST, 3.2)

        # floor, belly, leg shield, spine
        self.loft([(-.08, .17, .20, .30), (.14, .20, .20, .288), (.4, .19, .21, .30)], body, tile, 5)
        self.k.box((0, .297, .16), (.3, .018, .42), dark, dtile)
        if not burnt and lv < 2:
            for x in np.linspace(-.11, .11, 5 if lv == 0 else 3):
                self.k.box((x, .311, .16), (.022, .012, .38), '#1c1d1f', GRAIN, bev=.004)
        def shield(y, z, w, s):
            return [(s*x, y, zz) for x, zz in ((w-.012, z-.02), (w, z+.02), (w*.72, z+.064), (w*.36, z+.082), (.012, z+.088), (.012, z+.032), (w*.5, z+.02))]
        rows = [(.22, .38, .17), (.34, .425, .205), (.5, .442, .222), (.66, .446, .22), (.78, .44, .208), (.87, .432, .17), (.93, .42, .12)]
        if lv:
            rows = [rows[0], rows[2], rows[4], rows[6]]
        for s in (-1, 1):
            self.k.rings([shield(y, z, w, s) for y, z, w in rows], body, tile, smooth=lv < 2)
        self.loft([(.40, .04, .24, .86), (.445, .046, .26, .90)], dark, dtile, 4, along=1)
        self.loft([(.46, .04, .55, .86), (.505, .066, .58, .85), (.535, .068, .62, .83), (.565, .028, .66, .79)], body, tile)

        # front fender, forks, steering column
        self.fender(.63, .288, .092, -.85, 1.2, body, tile)
        if not burnt:
            self.fender(-.6, .288, .082, -1.25, .25, dark, dtile)
        for s in (-1, 1):
            self.tube([(s*.085, .235, .63), (s*.077, .48, .565)], .030, '#5b5e61' if not burnt else '#4d3b30', mtile)
            self.tube([(s*.077, .48, .565), (s*.06, .66, .515), (s*.03, .88, .45)], .020, steel, mtile)
        self.tube([(0, .80, .46), (0, 1.0, .40)], .042, dark, dtile)

        # handlebar cowl, lamp, bar, grips, levers, mirrors
        if not burnt:
            self.loft([(.29, .085, .95, 1.045), (.36, .14, .93, 1.085), (.44, .15, .925, 1.08), (.51, .11, .93, 1.05), (.545, .06, .96, 1.02)], body, tile, 2.6)
            self.loft([(.53, .070, .952, 1.028), (.565, .048, .968, 1.012)], '#eceade', PAINT, 2.2, gloss=True, along=1)
            self.loft([(.268, .055, 1.035, 1.075), (.30, .06, 1.02, 1.085)], '#15161a', PAINT, 2.2, gloss=True, along=1)   # dial
        self.tube([(-.36, .99, .37), (-.15, 1.012, .39), (.15, 1.012, .39), (.36, .99, .37)], .018, steel, mtile)
        for s in (-1, 1):
            if not burnt:
                self.tube([(s*.255, .996, .378), (s*.37, .99, .368)], .028, '#1c1c1d', GRAIN)
            if lv < 2:
                self.tube([(s*.20, 1.004, .41), (s*.27, .998, .44), (s*.345, .988, .425)], .009, steel, mtile, 4)          # lever
                self.disc((s*.22, 1.004, .385), .032, .05, dark, dtile, 8)                                                # switch box
            self.tube([(s*.17, 1.012, .39), (s*.21, 1.09, .375), (s*.255, 1.14, .36)], .008, '#44474a' if not burnt else '#4d3b30', mtile, max(3, self.round-3))
            if not burnt or s > 0:
                self.loft([(.338, .066, 1.118, 1.192), (.362, .056, 1.125, 1.186)], dark, dtile, 2.2, x=s*.272, along=1)
                if not burnt:
                    self.loft([(.330, .055, 1.127, 1.183), (.338, .056, 1.126, 1.184)], '#a8b6c0', METAL, 2.2, x=s*.272, gloss=True, along=1)

        # lamps, indicators, plate (blank), key, bag hook
        if not burnt:
            self.loft([(-.945, .07, .628, .688), (-.90, .085, .625, .70)], '#a11d17', PAINT, 3, gloss=True, along=1)
            for s in (-1, 1):
                self.loft([(-.915, .024, .575, .612), (-.86, .03, .57, .615)], '#d98a1d', PAINT, 2.4, x=s*.10, gloss=True, along=1)
                self.loft([(.50, .026, .79, .86), (.548, .018, .80, .845)], '#d98a1d', PAINT, 2.4, x=s*.115, gloss=True, along=1)
            self.k.box((0, .49, -.945), (.19, .135, .012), '#dcdcd4', PAINT)
            self.tube([(0, .57, -.90), (0, .50, -.945)], .02, dark, GRAIN)
            if lv == 0:
                self.disc((.055, .80, .395), .016, .03, '#b4b6b8')
                self.tube([(0, .70, .415), (0, .69, .385), (0, .715, .375)], .007, '#55585a')
                self.k.box((0, .56, .41), (.16, .11, .025), '#232426', GRAIN)

        # engine, CVT case, muffler, shock, stands
        self.k.box((0, .27, -.34), (.17, .16, .30), '#54575a' if not burnt else '#4a3a30', mtile, bev=.045)
        self.loft([(-.68, .025, .20, .30), (-.55, .034, .165, .32), (-.3, .036, .17, .31), (-.16, .022, .21, .29)], '#77797c' if not burnt else '#5a4436', mtile, 2.4, x=-.105)
        if lv < 2:
            self.disc((-.145, .24, -.30), .056, .02, '#505356' if not burnt else '#4d3b30', mtile)
            for z, y in ((-.56, .235), (-.42, .29), (-.42, .20)):
                if lv == 0:
                    self.disc((-.142, y, z), .011, .016, steel, mtile, 6)
            self.tube([(-.145, .24, -.3), (-.165, .30, -.40), (-.17, .31, -.46)], .012, steel, mtile)                     # kick starter
        self.tube([(-.08, .28, -.3), (-.09, .25, -.6)], .04, '#3c3e40', mtile)
        self.tube([(.10, .20, -.18), (.17, .19, -.30), (.19, .27, -.45), (.20, .32, -.56)], .022, '#6b5446', RUST)
        self.tube([(.20, .32, -.55), (.208, .34, -.66), (.213, .372, -.90)], [.058, .072, .064], '#4c4e51' if not burnt else '#5e4434', mtile, self.round+4)
        self.tube([(.213, .372, -.895), (.214, .375, -.93)], .03, '#1d1d1e', GRAIN)
        if lv < 2:
            self.tube([(.268, .352, -.60), (.284, .375, -.72), (.278, .40, -.84)], .018, '#8a8d90' if not burnt else '#6e5648', mtile)   # heat shield
        # spring round the rear shock
        a, b = V(-.135, .25, -.62), V(-.13, .58, -.50)
        self.tube([a, b], .014, steel, mtile)
        if lv == 0:
            d = (b-a)/np.linalg.norm(b-a)
            u = np.cross(d, V(0, 0, 1))
            u /= np.linalg.norm(u)
            w = np.cross(d, u)
            turns, n = 7, 56
            self.tube([a + (b-a)*(.15+.7*i/n) + .030*(u*math.cos(2*math.pi*turns*i/n) + w*math.sin(2*math.pi*turns*i/n)) for i in range(n+1)],
                      .006, '#c9cbcd' if not burnt else '#76584a', mtile, 4, False)
        if lv < 2:
            for s in (-1, 1):
                self.tube([(s*.07, .21, -.12), (s*.12, .06 if not burnt else .10, -.17)], .012, dark, mtile)              # centre stand
            self.tube([(-.10, .22, .02), (-.19, .12, -.08)], .011, dark, mtile)                                          # side stand

    def scraps(self):
        m = self.k
        for i in range(14):
            x, z = m.rng.uniform(-1.1, 1.1), m.rng.uniform(-1, 1)
            shard(m, (x, 0, z), m.rng.uniform(.03, .09), '#c9c8c2' if not self.burnt else '#332a26', PAINT if not self.burnt else RUST, .008)


def build(name, level):
    b = Build(name, level)
    b.body()
    k = b.k
    if name != 'scooter_commuter':
        k.move(0, rot('z', -81 if b.burnt else 79))
        k.ground(0)
        k.rng = np.random.default_rng(3)           # where the old file had its pieces, the same at every level
        b.scraps()
    else:
        k.ground(0)

    F = k.F
    P = np.array([f[0] for f in F])
    N = np.array([f[1] for f in F])
    N /= np.linalg.norm(N, axis=2)[..., None] + 1e-12
    C = np.repeat([f[3] for f in F], 3, axis=0).reshape(-1, 3, 3)
    tile = np.array([f[2] for f in F])
    UV = np.zeros((len(F), 3, 2))
    pad = 6/256
    for i, p in enumerate(P):
        ax = int(np.argmax(np.abs(np.cross(p[1]-p[0], p[2]-p[0]))))
        uv = p[:, ([2, 1], [0, 2], [0, 1])[ax]] / SPAN * [1, -1]
        uv -= np.floor(uv.min(0))
        uv -= np.maximum(uv.max(0)-1, 0)
        UV[i] = (np.array([tile[i] % 4, tile[i]//4]) + pad + np.clip(uv, 0, 1)*(1-2*pad)) / 2
    P, N, C, UV = P.reshape(-1, 3), N.reshape(-1, 3), C.reshape(-1, 3), UV.reshape(-1, 2)
    gloss = np.repeat([f[4] for f in F], 3)

    shade = T.occlusion(P.reshape(-1, 3, 3), P, N, .14)[:, 0]
    foot = (np.clip(1 - P[:, 1]/.34, 0, 1) * (.30 if name == 'scooter_commuter' else .40))[:, None]
    C = C * (1-foot) + lin('#776a58')*foot
    C *= (.25 + .75*shade)[:, None]

    if name == 'scooter_commuter':
        # painted panels take the game's tint; everything else keeps its own colour
        paint = np.repeat([f[2] == 0 and f[3].min() > .6 for f in F], 3)
        groups = [('Paint', paint, [.55, .56, .54, 1], None), ('Trim', ~paint, None, None)]
    elif b.burnt:
        groups = [('debris', np.ones(len(P), bool), None, None)]
    else:
        groups = [('debris', ~gloss, None, None), ('debris_gloss', gloss, None, .65)]

    materials = []
    for mn, _, factor, rough in groups:
        kw = {}
        if factor:
            kw['baseColorFactor'] = factor
        if rough:
            kw['roughnessFactor'] = rough
        materials.append(T.material(mn, 0, **kw))
    model = T.Model(name, [dict(name=name, mesh=0)], materials)
    size = ((512, 256, 128) if name == 'scooter_commuter' else (256, 256, 128))[level]
    images = sheet()
    model.images(images, size, 84)
    for i, (_, mask, _, _) in enumerate(groups):
        rows, ix = np.unique(np.round(np.hstack([P[mask], N[mask], UV[mask], C[mask]]), 3), axis=0, return_inverse=True)
        model.add(model.data['nodes'][0], i, rows[:, :3], rows[:, 3:6], rows[:, 6:8], rows[:, 8:], ix.reshape(-1, 3))
    return model
