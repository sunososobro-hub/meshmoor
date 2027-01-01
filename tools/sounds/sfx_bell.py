#!/usr/bin/env python3
"""One stroke of a big temple bell, synthesized (no samples, public domain):
  base/sfx/ambience/temple_bell.wav   a hanging bronze bell struck with a log: low, 6 s, dies away to silence at the end
What makes it a bell and not a gong: a few partials that stand still in pitch, clearly apart, loudest at the stroke; each one is a close pair
(the casting is never quite round), so the ring swells and sinks slowly; the high ones die first. A gong slides in pitch and blooms into a wash of noise.
The ratios are an estimate after large East Asian bells, not measured from one.
Run from repo root:  python3 tools/sounds/sfx_bell.py   (needs numpy)"""
import os
import wave
import numpy as np

SR, LENGTH, FADE = 22050, 6.0, 1.6
LOW = 112.0                       # the hum that stays last, Hz
# ratio to LOW, loudness, seconds until it is 60 dB down, beat of the pair in Hz. The 250 to 800 Hz ones carry the sound on a phone, which plays nothing of the hum
PARTIALS = [(1, .80, 13, .45), (2.02, .62, 10, .7), (2.43, .55, 8.5, .9), (3.02, .38, 7.5, 1.1), (4.16, .52, 7, 1.3), (5.43, .38, 5.4, 1.7),
            (6.78, .28, 3.8, 2.1), (8.21, .17, 2.6, 2.6), (9.9, .09, 1.6, 3.1), (12.3, .06, 1.1, 0), (15.1, .035, .7, 0), (18.7, .02, .45, 0)]
rng = np.random.default_rng(456)


def ring(t):
    out = np.zeros_like(t)
    for ratio, loud, fall, beat in PARTIALS:
        f = LOW * ratio
        pair = np.sin(2 * np.pi * (f - beat / 2) * t) + .55 * np.sin(2 * np.pi * (f + beat / 2) * t)     # both start at zero: no click
        out += loud / 1.55 * 10 ** (-3 * t / fall) * pair
    return out


def log(t):
    """the end of the log on the bronze: a dull knock, no clink"""
    noise = np.convolve(rng.normal(0, 1, len(t)), np.hanning(28) / 14, 'same')
    return noise * np.exp(-t / .012) * .5 + np.sin(2 * np.pi * 74 * t) * np.exp(-t / .05) * .5


t = np.arange(int(LENGTH * SR)) / SR
out = (ring(t) + log(t)) * np.minimum(1, t / .003)
out *= np.sin(np.clip((LENGTH - t) / FADE, 0, 1) * np.pi / 2) ** 2
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'base', 'sfx', 'ambience', 'temple_bell.wav')
with wave.open(path, 'wb') as w:
    w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
    w.writeframes((out / np.abs(out).max() * .89 * 32767).astype('<i2').tobytes())
print('temple_bell.wav', os.path.getsize(path), 'bytes')
