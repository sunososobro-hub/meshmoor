#!/usr/bin/env python3
"""Sea, beach and storm sounds of base/sfx/ambience, cut from three 8 s takes (Google AI generated).
The takes are on branch source/sea-sounds (sea-sounds-source/). Usage: sfx_sea.py <folder with the three wav files>"""
import pathlib, sys, wave
import numpy as np

SR = 44100
OUT = pathlib.Path(__file__).resolve().parents[2] / 'base/sfx/ambience'
# name, from s, to s, fade in s, fade out s
CUTS = {'1_impact': [
    ('sea_hit_seawall', .03, 1.05, .008, .15), ('sea_splash_fall', 1.05, 2.02, .03, .15),
    ('sea_burst_tetrapods', 2.06, 2.95, .02, .15), ('sea_surge_cave', 2.97, 4.0, .02, .15),
    ('sea_drain_rocks', 4.0, 5.02, .04, .15), ('sea_hit_cliff', 5.02, 6.0, .01, .15),
    ('sea_runoff_ledge', 6.0, 7.03, .03, .15), ('sea_lap_harbour', 7.05, 8.04, .02, .15)],
  '2_beach': [
    ('beach_wave_curl', .04, 1.0, .02, .12), ('beach_surf_rush', 1.0, 2.05, .04, .12),
    ('beach_backwash', 2.05, 3.0, .04, .1), ('beach_pebbles', 3.0, 5.04, .05, .3),
    ('beach_ripples', 5.05, 6.05, .03, .08), ('beach_wade_run', 6.06, 7.04, .01, .06),
    ('beach_jump_in', 7.05, 8.04, .02, .2)],
  '3_storm': [
    ('thunder_near', 4.34, 6.43, .02, .35), ('storm_boat_tyre', 6.43, 7.02, .01, .08),
    ('storm_rope_mast', 7.02, 8.04, .008, .2)]}
# name, take, from s, to s: steady noise, made into a 4 s loop
LOOPS = [('storm_sea_loop', '3_storm', .08, 1.02), ('rain_tin_loop', '3_storm', 2.2, 2.98),
         ('rain_sea_loop', '3_storm', 3.02, 3.96)]


def read(path):
    with wave.open(str(path)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (SR, 1, 2), path
        return np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768


def save(name, x, peak_db, rms_db):
    """as loud as rms_db allows without the peak passing peak_db"""
    g = min(10 ** (peak_db / 20) / np.abs(x).max(), 10 ** (rms_db / 20) / np.sqrt((x ** 2).mean()))
    with wave.open(str(OUT / f'{name}.wav'), 'wb') as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes(np.round(x * g * 32767).astype(np.int16).tobytes())


def loop(x, seconds=4.0, grain=.24):
    """overlapping pieces from random places, laid round a circle: no seam and no short repeat.
    Square-root Hann windows at half overlap keep the loudness of noise even."""
    rng = np.random.default_rng(612)
    n, hop = int(grain * SR) // 2 * 2, int(grain * SR) // 2
    total = round(seconds * SR / hop) * hop
    win = np.sin(np.pi * (np.arange(n) + .5) / n)
    y = np.zeros(total)
    for at in range(0, total, hop):
        s = rng.integers(0, len(x) - n)
        y[(at + np.arange(n)) % total] += x[s:s + n] * win
    return y


def main(src):
    for take, cuts in CUTS.items():
        x = read(pathlib.Path(src) / f'{take}.wav')
        for name, a, b, fi, fo in cuts:
            y = x[int(a * SR):int(b * SR)].copy()
            y -= y.mean()
            i, o = int(fi * SR), int(fo * SR)
            y[:i] *= np.linspace(0, 1, i)
            y[-o:] *= np.linspace(1, 0, o) ** 2
            save(name, y, -4, -18)
    for name, take, a, b in LOOPS:
        y = loop(read(pathlib.Path(src) / f'{take}.wav')[int(a * SR):int(b * SR)])
        save(name, y - y.mean(), -4, -22)


if __name__ == '__main__':
    main(sys.argv[1])
