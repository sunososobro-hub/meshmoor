#!/usr/bin/env python3
"""The sounds of an electric train, synthesized (no samples, CC0). The three loops have no seam:
  base/sfx/vehicle/rail_roll_loop.wav    wheels on rails: a low rumble and the hiss of steel on steel
  base/sfx/vehicle/rail_motor_loop.wav   the hum of the motors, made at 174.61 Hz (F3): play it faster for a higher note
  base/sfx/vehicle/rail_brake_loop.wav   brakes: a soft squeal over rushing air
  base/sfx/vehicle/rail_clack.wav        one axle over a joint or a switch
  base/sfx/vehicle/rail_door_open.wav    air let out, the leaves slide apart and stop
  base/sfx/vehicle/rail_door_close.wav   three plain beeps, the leaves slide and meet
Run from repo root:  python3 tools/sounds/sfx_rail.py   (needs numpy)"""
import os
import wave
import numpy as np

SR = 22050
rng = np.random.default_rng(521)


def noise(seconds, shape):
    """noise with the loudness `shape(f)` at each pitch, which goes round without a seam"""
    n = int(seconds * SR)
    f = np.fft.rfftfreq(n, 1 / SR)
    spectrum = shape(np.maximum(f, 1)) * np.exp(2j * np.pi * rng.random(len(f)))
    spectrum[0] = 0
    x = np.fft.irfft(spectrum, n)
    return x / np.sqrt(np.mean(x ** 2))


def band(low, high, steep=4):
    return lambda f: 1 / (1 + (low / f) ** steep) / (1 + (f / high) ** steep)


def whole(freq, seconds):
    """the nearest pitch that fits a whole number of times into the loop"""
    return round(freq * seconds) / seconds


def sway(seconds, times, depth):
    """louder and softer, a whole number of times in the loop"""
    t = np.arange(int(seconds * SR)) / SR
    return 1 + depth * np.sin(2 * np.pi * t * times / seconds + rng.random() * 6)


def roll():
    s = 4
    low = noise(s, lambda f: band(38, 150)(f) / np.sqrt(f)) * sway(s, 9, .16) * sway(s, 5, .12)
    body = noise(s, lambda f: band(180, 620)(f) / np.sqrt(f)) * sway(s, 7, .14)
    hiss = noise(s, band(1500, 4200, 3)) * sway(s, 11, .1)
    return low + .42 * body + .07 * hiss


def motor():
    s = 2
    t = np.arange(s * SR) / SR
    root = 174.61
    # several motors, none quite in tune with the others
    x = np.zeros(len(t))
    for off, loud in ((0, 1), (.5, .6), (-1, .5)):
        f = whole(root, s) + off
        for k, a in ((1, 1), (2, .42), (3, .3), (4, .1), (5, .14), (6, .05), (8, .04)):
            x += loud * a * np.sin(2 * np.pi * f * k * t + k * off * 2.1)
    return x + .35 * noise(s, band(300, 1100))


def brake():
    s = 2
    t = np.arange(s * SR) / SR
    air = noise(s, band(900, 3800, 3)) * sway(s, 5, .1)
    squeal = sum(a * np.sin(2 * np.pi * whole(f, s) * t + 1.3 * np.sin(2 * np.pi * n * t / s))
                 for f, a, n in ((1830, 1, 7), (2440, .45, 9), (3120, .25, 11)))
    return air + .33 * squeal * sway(s, 6, .35)


def hit(n, at, pitch, falls, loud):
    """something heavy struck: a few dull tones that die away at once"""
    t = np.maximum(0, np.arange(n) / SR - at)
    on = (np.arange(n) / SR >= at) * np.minimum(1, t / .0012)
    return loud * on * sum(a * np.sin(2 * np.pi * pitch * k * t) * np.exp(-t / (falls / k ** .6)) for k, a in ((1, 1), (1.62, .5), (2.71, .3), (4.4, .16)))


def puff(n, at, falls, low, high, loud, rise=.001):
    t = np.maximum(0, np.arange(n) / SR - at)
    on = (np.arange(n) / SR >= at) * np.minimum(1, t / rise)
    return loud * on * np.exp(-t / falls) * noise(n / SR, band(low, high))[:n]


def clack():
    n = int(.34 * SR)
    return hit(n, .004, 74, .07, 1) + puff(n, .004, .016, 500, 3200, .42) + puff(n, .006, .06, 90, 420, .4)


def slide(n, start, end, loud):
    """the leaves on their rail: starts, runs, slows"""
    at = np.arange(n) / SR
    share = np.clip((at - start) / (end - start), 0, 1)
    return loud * np.sin(np.pi * share) ** .6 * noise(n / SR, band(260, 1900, 3))[:n] * (1 + .25 * np.sin(2 * np.pi * 31 * at))


def door_open():
    n = int(1.9 * SR)
    return puff(n, .02, .16, 1400, 6500, .5, .02) + slide(n, .2, 1.5, .3) + hit(n, 1.48, 96, .06, .8) + puff(n, 1.48, .03, 300, 1800, .3)


def door_close():
    n = int(3 * SR)
    at = np.arange(n) / SR
    beeps = sum(((at >= a) & (at < a + .17)) * np.minimum(1, np.minimum(at - a, a + .17 - at) / .012) *
                (np.sin(2 * np.pi * 988 * at) + .22 * np.sin(2 * np.pi * 1976 * at)) for a in (.04, .36, .68))
    return .42 * beeps + slide(n, 1.1, 2.4, .3) + hit(n, 2.38, 88, .07, 1) + puff(n, 2.38, .04, 250, 2000, .4) + puff(n, 2.5, .12, 1800, 6500, .22, .02)


def write(name, x):
    path = f'base/sfx/vehicle/{name}.wav'
    x = x / np.abs(x).max() * .8
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    step = np.abs(np.diff(np.append(x, x[0])))
    print(path, f'{len(x) / SR:.2f} s', os.path.getsize(path), 'bytes; rms', round(float(np.sqrt(np.mean(x ** 2))), 3),
          'jump at the seam', round(float(step[-1]), 3), 'largest inside', round(float(step[:-1].max()), 3))


if __name__ == '__main__':
    for name, made in (('roll_loop', roll), ('motor_loop', motor), ('brake_loop', brake), ('clack', clack), ('door_open', door_open), ('door_close', door_close)):
        write('rail_' + name, made())
