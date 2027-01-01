#!/usr/bin/env python3
"""Two loops of the street in Taiwan, both electronic in real life too, synthesized (no samples, public domain):
  base/sfx/ambience/garbage_truck_tune.wav   the chime of the garbage truck: the first bars of Beethoven's "Fuer Elise" (1810) on a cheap
                                             tone generator through a horn loudspeaker, 9.6 s, repeats
  base/sfx/vehicle/ambulance_siren.wav       two tones in turn, low and high, through a horn loudspeaker, 1.8 s, repeats
Run from repo root:  python3 tools/sounds/sfx_street.py   (needs numpy)"""
import os
import wave
import numpy as np

SR = 22050
NOTE = {n: i for i, n in enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])}


def pitch(name):
    return 440 * 2 ** ((NOTE[name[:-1]] - 9) / 12 + int(name[-1]) - 4)


def horn(x):
    """a small horn: nothing low, nothing very high, a bump in the middle. By spectrum, so that a loop stays a loop"""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    keep = 1 / (1 + (420 / np.maximum(f, 1)) ** 6) / (1 + (f / 4200) ** 6) * (1 + .9 * np.exp(-((f - 1500) / 700) ** 2))
    return np.fft.irfft(np.fft.rfft(np.tanh(x * 1.6)) * keep, len(x))


def tone(freq, t):
    """a square wave without the harmonics that would fold back"""
    return sum(np.sin(2 * np.pi * freq * k * t) / k for k in range(1, 12, 2) if freq * k < SR * .45)


def echo(x, after=.085, share=.22):
    """off the houses across the street; goes round the end of the loop"""
    return x + share * np.roll(x, int(after * SR)) + share ** 2 * np.roll(x, int(2.3 * after * SR))


TUNE = [('E5', 1), ('D#5', 1), ('E5', 1), ('D#5', 1), ('E5', 1), ('B4', 1), ('D5', 1), ('C5', 1), ('A4', 2), (None, 1), ('C4', 1), ('E4', 1), ('A4', 1), ('B4', 2), (None, 1),
        ('E4', 1), ('G#4', 1), ('B4', 1), ('C5', 2), (None, 1), ('E4', 1), ('E5', 1), ('D#5', 1), ('E5', 1), ('D#5', 1), ('E5', 1), ('B4', 1), ('D5', 1), ('C5', 1), ('A4', 2), (None, 1),
        ('C4', 1), ('E4', 1), ('A4', 1), ('B4', 2), (None, 1), ('E4', 1), ('C5', 1), ('B4', 1), ('A4', 3), (None, 1)]


def tune():
    beat = 9.6 / sum(n for _, n in TUNE)
    out = np.zeros(int(9.6 * SR))
    at = 0
    for name, beats in TUNE:
        if name:
            n = int((beats * beat + .12) * SR)
            t = np.arange(n) / SR
            # an octave up, as those boxes play it; each note dies away a little
            sound = tone(pitch(name) * 2, t) * np.minimum(1, t / .004) * np.exp(-t / .55) * np.clip((n / SR - t) / .03, 0, 1)
            idx = (int(at * beat * SR) + np.arange(n)) % len(out)
            out[idx] += sound
        at += beats
    return echo(horn(out * .8))


def siren():
    n = int(1.8 * SR)
    t = np.arange(n) / SR
    # 0.45 s each; whole periods in the loop, so that it has no click
    high = 1 / (1 + np.exp(-np.sin(2 * np.pi * t / .9) * 26))
    freq = 700 + 250 * high
    freq *= round(freq.sum() / SR) / (freq.sum() / SR)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    return echo(horn(sum(np.sin(k * phase) / k ** 1.15 for k in range(1, 8))))


def write(path, x):
    x = x / np.abs(x).max() * .8
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    step = np.abs(np.diff(np.append(x, x[0])))
    print(path, f'{len(x) / SR:.2f} s', os.path.getsize(path), 'bytes; jump at the seam', round(float(step[-1]), 3), 'largest inside', round(float(step[:-1].max()), 3))


if __name__ == '__main__':
    write('base/sfx/ambience/garbage_truck_tune.wav', tune())
    write('base/sfx/vehicle/ambulance_siren.wav', siren())
