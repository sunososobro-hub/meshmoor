#!/usr/bin/env python3
"""Two sounds of a door, synthesized (no samples, public domain):
  base/sfx/doors/door_knock.wav   knuckles on a thin steel door: three knocks, a breath, one more
  base/sfx/doors/door_thump.wav   somebody throws their whole weight against a wooden door that is locked
Run from repo root:  python3 tools/sounds/sfx_knock.py   (needs numpy)"""
import os
import wave
import numpy as np

SR = 44100
rng = np.random.default_rng(1148)


def modes(t, partials, bend=0.0):
    """a panel that is struck: every partial dies by itself"""
    out = np.zeros_like(t)
    for freq, decay, volume in partials:
        out += volume * np.exp(-t / decay) * np.sin(2 * np.pi * freq * (t + bend * np.exp(-t / 0.01)) + rng.uniform(0, 6))
    return out


def noise(n, smooth):
    """noise with its high end taken off by a running mean of `smooth` samples"""
    raw = rng.normal(0, 1, n + smooth)
    return np.convolve(raw, np.ones(smooth) / smooth, 'valid')[:n] * np.sqrt(smooth)


def put(out, at, sound, volume):
    start = int(at * SR)
    end = min(len(out), start + len(sound))
    out[start:end] += sound[:end - start] * volume


def knock(hardness):
    t = np.arange(int(0.34 * SR)) / SR
    # a knuckle is soft: a dull tick, then the sheet and the air behind it
    tick = noise(len(t), 4) * np.exp(-t / 0.005) * 0.9
    sheet = modes(t, [(188, .04, .7), (305, .032, .7), (470, .027, .66), (742, .021, .6 * hardness), (1190, .014, .5 * hardness), (1870, .009, .34 * hardness)], .0006)
    attack = np.minimum(1, t / 0.0012)
    # the leaf shakes a little in its frame
    shake = noise(len(t), 5) * np.exp(-t / 0.05) * (np.sin(2 * np.pi * 47 * t) > 0.55) * 0.16 * hardness
    return (tick + sheet * 0.8 + shake) * attack


def thump():
    t = np.arange(int(0.7 * SR)) / SR
    body = modes(t, [(58, .11, 1), (91, .085, .8), (147, .055, .7), (236, .04, .55), (390, .03, .42), (610, .02, .28)], .002)
    cloth = noise(len(t), 12) * np.exp(-t / 0.025) * 0.7
    # the latch hits the plate twice
    latch = np.zeros_like(t)
    for at, volume in ((.035, .34), (.105, .2), (.19, .09)):
        u = np.maximum(0, t - at)
        latch += (t >= at) * volume * np.exp(-u / .012) * (np.sin(2 * np.pi * 2150 * u) + .7 * np.sin(2 * np.pi * 3310 * u))
    return (body + cloth + latch * 0.9) * np.minimum(1, t / 0.002)


def write(name, out):
    out = out - out.mean()
    out *= np.minimum(1, np.arange(len(out))[::-1] / (0.03 * SR))
    out = np.tanh(out / np.abs(out).max() * 1.3)
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'base', 'sfx', 'doors', name)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((out / np.abs(out).max() * 0.89 * 32767).astype('<i2').tobytes())
    print(path, os.path.getsize(path))


knocks = np.zeros(int(1.45 * SR))
for at, hardness, volume in ((0, .8, .82), (.21, 1, 1), (.43, .9, .9), (1.04, .7, .7)):
    put(knocks, at, knock(hardness), volume)
write('door_knock.wav', knocks)

hits = np.zeros(int(0.85 * SR))
put(hits, 0, thump(), 1)
write('door_thump.wav', hits)
