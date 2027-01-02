"""Old outdoor concrete ground (quays, yards, breakwater tops): cold grey, worn down to its sand and stones, with pits, pop-outs and hairline cracks.

Writes base/textures/terrain/concrete_aged_{c,n,mask}.webp at 512 px and concrete_aged_1024_{c,n,mask}.webp, seamless. One tile = 3 x 3 m.
c = colour (sRGB), n = normal (OpenGL, +Y up), mask: R = roughness, G = metalness (0), B = tint amount (0), as terrain/concrete_*.
No big stains, cracks or puddles: they would show the repeat. Such weathering is for the shader of the game.
The sand comes from surface/concrete_pebble_1024 (ambientCG Concrete049, CC0), turned and laid over itself so that it does not repeat inside the tile;
stones, cement, wear, pits and cracks are by code. What it shares with the concrete of walls is in concrete.py.
  python3 tools/surfaces/concrete_aged.py [folder]      needs pillow, numpy and scipy
Fixed seed, so a rerun gives the same pictures."""
import os
import sys
import numpy as np
from concrete import ROOT, W, Concrete, smooth

MEAN = np.array([141., 143.5, 144.])                     # cold grey, as light as terrain/concrete
made = Concrete(3., 5390)
rng, MM, noise, blur, spots, hairlines = made.rng, made.mm, made.noise, made.blur, made.spots, made.hairlines


def gravel(count, small, large, power):
    """Stones cast into the floor, cut by wear, sizes in millimeters: (how far inside a stone 0..1, its lightness, its hue), stones do not overlap"""
    u = rng.random(count)
    r = np.sort((small ** -power + u * (large ** -power - small ** -power)) ** (-1 / power) / 2 * MM)[::-1]
    at, taken = rng.random((count, 2)) * W, np.zeros((W, W), bool)
    bend = noise(4, 22, .9)
    inside, tone, hue = (np.zeros((W, W), np.float32) for _ in range(3))
    for (cy, cx), r0 in zip(at, r):
        if taken[int(cy), int(cx)]:
            continue
        k = int(r0 * 1.7 + 3)
        ys, xs = np.arange(int(cy) - k, int(cy) + k + 1), np.arange(int(cx) - k, int(cx) + k + 1)
        dy, dx = ys[:, None] - cy, xs[None] - cx
        d = np.zeros((2 * k + 1, 2 * k + 1))            # a polygon of four to seven sides, longer one way
        n, turn, long = rng.integers(4, 8), rng.random() * np.pi, rng.uniform(1, 1.8)
        px, py = (dx * np.cos(turn) + dy * np.sin(turn)) / long, dy * np.cos(turn) - dx * np.sin(turn)
        for i in range(n):
            a = (i + rng.uniform(-.28, .28)) * 2 * np.pi / n
            d = np.maximum(d, (px * np.cos(a) + py * np.sin(a)) / (r0 * rng.uniform(.72, 1.)))
        d = .85 * d + .15 * np.hypot(px, py) / r0        # corners are worn round
        cell = np.ix_(ys % W, xs % W)
        v = np.clip((1 - d + bend[cell] * .09) * r0 / (2.2 * MM), 0, 1)      # full 2.2 mm from the rim
        if (taken[cell] & (v > 0)).any():
            continue
        on = v > 0
        taken[cell] |= on
        for target, x in ((inside, v), (tone, rng.standard_normal()), (hue, rng.standard_normal())):
            target[cell] = np.where(on, x, target[cell])
    return inside, tone, hue


# --- what the floor is made of
rock, rock_h = made.sands()
grey = rock.mean(2)
rock_l = (grey - grey.mean()) / grey.std()
rock_l = np.tanh(rock_l * .62) / .62                    # the photograph has white and black stones, this floor does not
hue = rock - grey[..., None]
hue = (hue - hue.mean((0, 1))) * .12                    # a trace of their colour is left

stone, tone, warm = gravel(26000, 6, 38, 1.45)

# --- how far the cement is worn off. A stone shows when the wear at its place is deeper than the cement over it
wear = .85 * noise(60, 420, .8) + .5 * noise(12, 90, .7)
cover = np.clip(tone * .35 + warm * .45, -1.2, 1.2)     # some stones lie deeper than others
show = stone * smooth(-.35, .75, wear - cover + .3 * noise(3, 14, .4) + .05)
bare = smooth(-.5, 1.1, wear + .7 * rock_h)             # sand out of the cement
polish = smooth(-1.6, 2.2, noise(25, 420, .9) + .3 * wear + .5 * noise(3, 20, .4))           # trodden smooth, a little lighter
chalk = smooth(-.4, 2.2, noise(15, 260, .9) + .6 * noise(4, 30, .5)) * (1 - polish) * (1 - show)        # the skin crumbles to powder

# --- holes and lines
pits, _ = spots(6000, 3, 17, 1.7)                     # air bubbles
pops, pop_tag = spots(150, 14, 38, 2.)                 # a stone has come out
pit = smooth(.05, .5, pits)
pop = smooth(.02, .45, pops)
where = smooth(-.3, .5, noise(200, 700, .9))
crack = hairlines(300, 3.4) * where * (.25 + .75 * smooth(-1., .6, noise(15, 200, .9)))
craze = hairlines(60, 2.) * smooth(.3, 1.4, noise(60, 400, .9)) * .5
line = np.maximum(crack, craze)

# --- height, in millimeters
sand = noise(1.5, 6, .1)
rim = show * (1 - show) * 4                             # the cement is washed out around a stone
height = .2 * sand * (1 - .5 * polish) * (1 - .6 * show) + .14 * noise(8, 60, .9)
height += bare * .3 * rock_h * (1 - .5 * polish) * (1 - show) + show * (.45 + .12 * tone) - rim * .4
height -= chalk * (.2 + .12 * noise(2, 9, .3)) + pit * 1.6 + pop * 2.8 + line * 1.

# --- colour: steps of lightness on a cold grey
light = 3.5 * sand + 3. * noise(4, 30, .7) + 3.5 * noise(40, 260, 1.)
light += (bare * 11 + 3) * rock_l * (1 - show) - bare * 4 + polish * 5 + chalk * 7
light += show * (2 + 27 * np.tanh(tone * .9) + 6 * rock_l) - rim * 12
light -= pit * 50 + pop * (24 + 20 * pop_tag) + line * 30
light += 5 * np.clip(height - blur(height, 7), -1.2, 1.2)                # dust and shade in the low places
light = made.even(light)
tint = show * np.clip(warm, -.8, 1.6) * 3.
colour = MEAN + light[..., None] * np.array([1., 1., .98]) + hue * (bare * (1 - show))[..., None]
colour[..., 0] += tint
colour[..., 2] -= tint
colour += MEAN - colour.mean((0, 1))

# --- roughness: trodden floor and stones shine a little, holes and powder do not
rough = 226 - 48 * polish - 30 * show * (.4 + .6 * polish) + 16 * chalk + 6 * sand + 6 * noise(6, 50, .7)
rough += (242 - rough) * np.maximum(np.maximum(pit, pop), np.maximum(line, rim) * .7)
rough -= .6 * (blur(rough, 170) - rough.mean())

made.write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'base/textures/terrain'), 'concrete_aged', colour, height, rough, 1.25)
