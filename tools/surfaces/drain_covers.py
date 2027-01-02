"""Covers of the drain along a street, one sheet of four strips side by side: three of precast concrete plates, one of iron grates.

Writes base/textures/road/drain_covers_{c,n,mask}.webp at 512 px. Across the picture is across the drain, up runs along the street.
One tile = 1.8 m across x 2.0 m along. Each quarter of its width is a whole strip 0.45 m wide, with the rim of the drain on both sides:
  0 plain plates, 1 worn ones (chipped edges, stones showing, a crack), 2 stained ones (damp, moss in the joints), 3 grates
Each quarter of its height is one plate or one grate of 0.5 m, from joint to joint. So a strip of concrete is one quarter of U with V running on; a single grate is the
last quarter of U and 0.5 m of V, from a whole quarter to the next; a row of grates is the same with V running on. The four of a strip differ.
c = colour (sRGB), n = normal (OpenGL, +Y up), mask: R = roughness, G = metalness (bare iron only), B = tint amount (0).
  python3 tools/surfaces/drain_covers.py [folder]      needs pillow, numpy and scipy
Fixed seed, so a rerun gives the same pictures. The sand comes from ambientCG Concrete049 (CC0), the rest is by code, see concrete.py."""
import os
import sys
import numpy as np
from concrete import ROOT, W, Concrete, smooth

STRIP, PLATE, COUNT = 450., 500., 4                      # millimeters: width of a strip, length of a plate; strips and plates in the picture
RIM, GAP = 30., 4.                                      # the edge of the drain beside the plates; half a joint
FRAME, BARS, BAR, RODS = 20., 14, 9., (-88., 0., 88.)   # of a grate: its iron edge, bars across the drain and how thick, rods that hold them
made = Concrete(PLATE * COUNT / 1000, 5870)
rng, noise, blur = made.rng, made.noise, made.blur
y, x = np.mgrid[0:W, 0:W].astype(np.float32) + .5
y, x = y / W * PLATE * COUNT, x / W * STRIP * COUNT
strip, plate = (x // STRIP).astype(int), (y // PLATE).astype(int)
u, v = x % STRIP - STRIP / 2, y % PLATE - PLATE / 2        # from the middle of each


def each(low, high):
    """one random number for every plate"""
    return rng.uniform(low, high, (COUNT, COUNT)).astype(np.float32)[plate, strip]


worn, damp, grate = strip == 1, strip == 2, strip == 3

# --- sand and cement, as in the other concretes
rock, rock_h = made.sands()
grey = rock.mean(2)
rock_l = np.tanh((grey - grey.mean()) / grey.std() * .6) / .6
sand, cloud, big = noise(1.5, 6, .1), noise(12, 300, 1.3), noise(60, 500, 1.2)
ragged, rough_edge = noise(4, 40, .9), noise(8, 70, .8)

# --- outline of the plates: millimeters inside the joint around each, corners a little round, chipped where they are worn
half_u, half_v = STRIP / 2 - RIM - GAP, PLATE / 2 - GAP
round_ = 7.
du, dv = np.abs(u + each(-1.5, 1.5)) - half_u + round_, np.abs(v) - half_v + round_
inside = round_ - np.hypot(du.clip(0), dv.clip(0)) - np.minimum(np.maximum(du, dv), 0)
chip = smooth(.9, 2.3, noise(14, 110, 1.)) * np.where(worn, 26, np.where(damp, 9, 5)) * ~grate
edge = inside + .5 * ragged - chip * smooth(40, 4, inside)
top = smooth(-1., 3.5, edge)                            # 1 on a plate, 0 in the joint
bevel = 1 - smooth(1., 7., edge)
rim = smooth(0, 3., np.abs(u) - (STRIP / 2 - RIM) + .4 * ragged)
joint = (1 - top) * (1 - rim)
beside = np.abs(inside)                                 # millimeters from the joint, on the plate and on the rim

# --- two holes to lift each plate
hole_d = np.hypot((np.abs(u) - 30).clip(0), np.abs(v) - 168) - 13 + .5 * rough_edge
hole = (1 - smooth(-2., 1.5, hole_d)) * top * ~grate
filled = each(-.25, .75).clip(0)                        # sand that the street left in some of them
lip = np.exp(-((hole_d - 4) / 5) ** 2) * top * ~grate

# --- one crack across two of the worn plates, and one that lost a corner long ago
crack = np.zeros((W, W), np.float32)
for at, k, lean in ((1, -60, .25), (3, 75, -.4)):
    line = v - k - lean * u - 9 * big - 2.5 * ragged
    crack = np.maximum(crack, (worn & (plate == at)) * (1 - smooth(.8, 2.6, np.abs(line))))
crack *= top

bare = smooth(.4, 2., noise(15, 200, 1.) + .9 * bevel + .3 * rock_h + np.where(worn & (rim < .5), .8, -.35)) * ~grate
wet = smooth(-.2, 1.5, big + .5 * cloud + .9 * np.exp(-(beside / 45) ** 2)) * damp * (1 - rim)
moss = smooth(.35, 1.5, noise(5, 90, .9) + 1.7 * np.exp(-(beside / 9) ** 2) - .9) * (1 - .9 * smooth(0, 14, np.abs(u) - STRIP / 2 + RIM)) * np.where(damp, 1., .12) * ~grate

# --- concrete
light = 2. * sand + 2.3 * noise(4, 30, .7) + 4.5 * cloud + rock_l * (3 + 9 * bare) - 4 * bare + each(-7, 7) * (1 - rim)
light = made.even(light, .35, 2.)
light += -46 * joint - 44 * hole * (1 - .6 * filled) - 7 * lip - 34 * crack - 6 * bevel
light += np.where(worn, 3, 0) - 20 * wet - 6 * (1 - smooth(0, 30, inside)) * top
mean = np.where((damp & (rim < .5))[..., None], np.array([140., 138., 131.]), np.array([153., 151., 146.]))
colour = mean + light[..., None]
colour += (np.array([88., 92., 62.]) + 9 * sand[..., None] - colour) * (.62 * moss)[..., None]
colour += (np.array([46., 43., 38.]) + 5 * sand[..., None] - colour) * np.maximum(joint * .82, hole * (.9 - .55 * filled))[..., None]
height = .10 * sand + .12 * noise(8, 60, .9) + .30 * bare * rock_h + top * 4.5 - bevel * 1.1 + rim * 4.3
height += (each(-.012, .012) * u + each(-.006, .006) * v) * top    # no plate lies quite flat
height -= hole * 5 * (1 - .7 * filled) + crack * 1.5 + chip * .05 * smooth(40, 4, inside)
rough = 212 + 4 * sand + 16 * bare - 30 * wet + 22 * np.maximum(joint, hole) + 10 * moss

# --- grates: an iron edge, flat bars across the drain, thinner rods along it
in_u, in_v = half_u - FRAME, half_v - FRAME
pitch = 2 * in_v / (BARS + 1)
bar_d = np.abs((v + in_v + pitch / 2) % pitch - pitch / 2)
opening = np.minimum(in_u - np.abs(u), in_v - np.abs(v))    # millimeters inside the edge
bar = 1 - smooth(BAR / 2 - 1., BAR / 2 + .8, bar_d)
rod = 1 - smooth(2.6, 4.2, np.minimum.reduce([np.abs(u - r) for r in RODS]))
edge_iron = 1 - smooth(-.8, .8, opening)
iron = np.maximum.reduce([bar, rod * .96, edge_iron]) * top * grate
void = top * grate - iron
rust = smooth(-.5, 1.5, .8 * noise(10, 160, 1.1) + .5 * noise(2, 12, .6) + each(-.9, .9) + .9 * np.exp(-(np.abs(opening) / 9) ** 2)) * iron
dirt = smooth(.6, 2., noise(8, 70, 1.) + each(-.8, .5)) * void                    # silt and leaves caught below
worn_top = np.exp(-(bar_d / 2.2) ** 2) * (1 - edge_iron)
metal = np.array([118., 118., 115.]) + (4 * sand + 6 * cloud + 12 * worn_top)[..., None]
metal += (np.array([104., 76., 55.]) + (6 * sand + 7 * cloud)[..., None] - metal) * (.8 * rust)[..., None]
below = np.array([19., 18., 16.]) + (np.array([62., 54., 41.]) + 8 * sand[..., None] - 19) * (.7 * dirt)[..., None]
below = below + (10 * smooth(14, 0, opening))[..., None]
colour = np.where((top * grate > .5)[..., None], below + (metal - below) * iron[..., None], colour)
on = iron * grate
height = np.where(top * grate > .5, 4.6 + .04 * sand - 5 * (1 - on) - .8 * rod * (1 - bar) * (1 - edge_iron) + .15 * rust * noise(2, 9, .5), height)
rough = np.where(top * grate > .5, 235 + (128 + 88 * rust + 5 * sand - 235) * iron, rough)

made.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'base/textures/road'), 'drain_covers', colour, height, rough, .8, metal=iron * (1 - rust) ** 2 * grate, sizes=(512,))
