"""Cast concrete walls (viaducts, bridge piers, station columns, tunnels), as they come out of the formwork: neutral grey, upright marks of the boards,
faint joints, tie holes, air bubbles, soft clouds. No stones: those are for ground, see concrete_aged.py.

Writes base/textures/surface/concrete_formed_{c,n,mask}.webp at 512 px and concrete_formed_1024_{c,n,mask}.webp, seamless, up in the picture is up on the wall.
c = colour (sRGB), n = normal (OpenGL, +Y up), mask: R = roughness, G = metalness (0), B = tint amount (0), as terrain/concrete_aged_*.
One tile = 2 x 2 m: two boards of 1 x 2 m with six tie holes each. From 1.5 to 2.7 m, and not quite square, the boards and holes still have sizes found on sites.
Water marks, moss and damp are for the shader of the game: in the picture they would show the repeat.
  python3 tools/surfaces/concrete_formed.py [folder [picture.jpg]]      needs pillow, numpy and scipy
picture.jpg: the 1024 px colour once more for a viewer without normal maps, with faint runs under the holes and the relief shaded in; not for this library.
Fixed seed, so a rerun gives the same pictures. The sand comes from ambientCG Concrete049 (CC0), the rest is by code, see concrete.py."""
import os
import sys
import numpy as np
from PIL import Image
from concrete import ROOT, W, Concrete, smooth

MEAN = np.array([146., 145.5, 143.])                     # neutral, a little warmer than concrete_aged
JOINT_X, JOINT_Y = (.25, .75), .4                       # of the tile; away from the edges of the picture
HOLES = [(x, (JOINT_Y + (i + .5) / 3) % 1) for x in (.125, .375, .625, .875) for i in range(3)]
made = Concrete(2., 5590)
rng, MM, noise, blur = made.rng, made.mm, made.noise, made.blur
Y, X = np.mgrid[0:W, 0:W].astype(np.float32)


def away(a, at):
    """signed distance in millimeters from the line or point at `at` of the tile, the short way round"""
    return ((a - at * W + W / 2) % W - W / 2) / MM


# --- boards: each has its own marks, cut off at the joints
left = (X >= JOINT_X[0] * W) & (X < JOINT_X[1] * W)


def boards(*how, **more):
    a, b = noise(*how, **more), noise(*how, **more)
    return np.where(left, a, np.roll(b, int(JOINT_Y * W), 0))


fibre = boards(1.5, 9, .3, tall=45)                     # grain of the plywood
streak = boards(10, 130, .9, tall=9)                    # where water and cement ran down the board
cloud = .75 * noise(70, 480, 1.1) + .45 * boards(40, 260, 1., tall=2.2)
bend = noise(40, 400, 1.2)
lines = [np.abs(away(X, x) + .8 * bend) for x in JOINT_X] + [np.abs(away(Y, JOINT_Y) + .8 * np.roll(bend, W // 3, 1))]
near = np.minimum.reduce(lines)
strong = smooth(-1.5, 1., noise(30, 300, .9))           # a joint is tight here and leaks there
joint = (1 - smooth(1., 3.4, near)) * (.45 + .55 * strong)
leak = np.exp(-(near / 16) ** 2) * (.4 + .6 * strong)   # the skin beside a leaking joint lost its cement

# --- skin
rock, rock_h = made.sands()
grey = rock.mean(2)
rock_l = np.tanh((grey - grey.mean()) / grey.std() * .6) / .6
sand = noise(1.5, 6, .1)
bare = smooth(.5, 2.4, noise(20, 260, .9) + .8 * leak + .25 * rock_h)        # a few places where the sand shows
small, _ = made.spots(1500, 2.5, 11, 2.1)               # air against the board
bubble = smooth(.05, .5, small)
craze = made.hairlines(170, 1.5) * smooth(.5, 1.6, noise(60, 420, .9)) * .4

# --- tie holes: a cone 27 mm wide, filled back to some millimeters under the face
rim = noise(5, 30, .8)
cone = np.minimum.reduce([np.hypot(away(X, x), away(Y, y)) for x, y in HOLES]) + .5 * rim
hole = 1 - smooth(11.5, 14.5, cone)
ring = np.exp(-((cone - 16.5) / 3.) ** 2)               # the plastic cone left a brighter, smoother edge
plug = 1 - smooth(6., 9., cone)

# --- height, in millimeters
height = .10 * sand + .10 * noise(8, 60, .9) + .09 * fibre + .05 * streak + .22 * bare * rock_h
height -= bubble * 1.3 + joint * .9 + craze * .5 + hole * 2.6 - plug * .5
height += .35 * np.exp(-((near - 4.5) / 2.) ** 2) * strong                   # the fin of cement beside the joint

# --- colour
light = 2. * sand + 2.2 * noise(4, 30, .7) + 2.6 * fibre + 5. * streak + 7.5 * cloud
light += rock_l * (2.5 + 8 * bare) - 5 * bare - 5 * leak
light = made.even(light, .7, 1.9)
light -= bubble * 34 + joint * 30 + craze * 20 + hole * 30 - plug * 9 - ring * 6
tint = noise(90, 480, 1.1) * .8 - .1 * np.clip(light, -12, 12) * .6          # clouds differ a trace in warmth, too
colour = MEAN + light[..., None] + tint[..., None] * np.array([1., .1, -1.1])
colour += MEAN - colour.mean((0, 1))

# --- roughness: the film on the boards leaves a smooth skin, holes and sand are dull
rough = 196 - 9 * np.clip(streak, -1.5, 1.5) - 9 * np.clip(cloud, -1.5, 1.5) + 5 * sand + 4 * fibre + 26 * bare + 12 * leak
rough -= .6 * (blur(rough, 170) - rough.mean())
rough += (238 - rough) * np.maximum(np.maximum(bubble, joint), np.maximum(hole, craze))

flat = made.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'base/textures/surface'), 'concrete_formed', colour, height, rough, 1.25)
if len(sys.argv) > 2:
    run = np.zeros((W, W), np.float32)
    for x, y in HOLES:                                  # dust washed out of a hole, a hand long, no two alike
        down, side, wide = away(Y, y) % (made.meters * 1000), away(X, x), rng.uniform(5, 9)
        run += smooth(4, 16, down) * np.exp(-down / rng.uniform(70, 150)) * np.exp(-((side + 1.5 * bend) / (wide + down * .02)) ** 2)
    shade = np.clip((np.roll(height, 1, 0) - np.roll(height, -1, 0)) * MM, -1.2, 1.2)        # light from above: lower lips bright, upper ones dark
    extra = made.shrink(-9 * run + 2.2 * streak - 7 * shade, 1024)
    flat = np.clip(flat + (extra - extra.mean())[..., None], 0, 255)
    Image.fromarray(np.round(flat).astype(np.uint8)).save(sys.argv[2], quality=88, subsampling=0, optimize=True)
    print(f'{sys.argv[2]}: {os.path.getsize(sys.argv[2]) / 1000:.0f} KB')
