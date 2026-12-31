#!/usr/bin/env python3
"""The tongue of the dead, shooting out, sticking and coming back, cut from the library's own wet sounds (gurgle, chew):
base/sfx/zombie/tongue_{out,stick,back}.wav. Stand-ins until recorded ones take their names.
Run from repo root:  python3 tools/sounds/sfx_tongue.py"""
import os, wave
import numpy as np

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'base', 'sfx', 'zombie')
rng = np.random.default_rng(788)


def load(name):
    with wave.open(os.path.join(DIR, name + '.wav')) as w:
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype('f8') / 32768, w.getframerate()


gurgle, SR = load('gurgle')
chew, _ = load('chew')


def bend(x, rates):
    """played faster or slower, the rate going from the first to the last"""
    at = np.cumsum(np.linspace(rates[0], rates[1], int(len(x) / (sum(rates) / 2))))
    return np.interp(at[at < len(x) - 1], np.arange(len(x)), x)


def loudest(x, seconds):
    n = int(seconds * SR)
    power = np.convolve(x ** 2, np.ones(n), 'valid')
    start = int(np.argmax(power))
    return x[start:start + n].copy()


def whoosh(seconds, rise):
    n = int(seconds * SR)
    noise = rng.uniform(-1, 1, n)
    low = np.convolve(noise, np.ones(12) / 12, 'same')
    t = np.linspace(0, 1, n)
    return (low - np.convolve(low, np.ones(90) / 90, 'same')) * np.sin(np.pi * (t if rise else 1 - t)) ** 2


def mix(*parts):
    out = np.zeros(max(len(p) for p, _ in parts))
    for p, v in parts:
        out[:len(p)] += p / max(1e-9, np.abs(p).max()) * v
    return out


def save(name, x, peak):
    edge = int(SR * .008)
    x = x / np.abs(x).max() * peak
    x[:edge] *= np.linspace(0, 1, edge)
    x[-edge * 4:] *= np.linspace(1, 0, edge * 4)
    with wave.open(os.path.join(DIR, name + '.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    print(name, round(len(x) / SR, 2), 's')


save('tongue_out', mix((bend(loudest(gurgle, .34), (1.3, 2.4)), .8), (whoosh(.22, True), .7)), .85)
slap = rng.uniform(-1, 1, int(.07 * SR)) * np.exp(-np.arange(int(.07 * SR)) / SR / .012)
save('tongue_stick', mix((np.convolve(slap, np.ones(6) / 6, 'same'), .9), (bend(loudest(chew, .22), (1.25, .8)), .8)), .85)
save('tongue_back', mix((bend(loudest(gurgle, .6), (1.7, .75)), .85), (bend(loudest(chew, .3), (1., .9)), .4), (whoosh(.3, False), .3)), .8)
