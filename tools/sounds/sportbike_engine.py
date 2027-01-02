"""The voice of a big four-cylinder motorcycle, computed from how the engine works; no recording is used (CC0).
  python3 tools/sounds/sportbike_engine.py <folder>     writes sportbike_*.wav, 48 kHz mono 16 bit; needs numpy, scipy
An inline four with a flat crank fires every half turn: pressure pulses of four slightly unequal cylinders run through their header
pipes, the collector and the silencer; the intake, hissing gas, valves, gears and the starter are added. Loops are whole engine cycles of
a periodic input, run until the pipes have settled, so the end meets the beginning."""
import os, sys, wave, numpy as np
from scipy.signal import butter, sosfilt, lfilter

R = 48000; ORDER = (0, 1, 3, 2)                         # cylinder that fires at each half turn: 1-2-4-3
STRONG = np.array([1.0, .93, 1.05, .965])              # no two cylinders are quite the same: this is what makes the half orders
LATE = np.array([0, .006, -.005, .004])                 # of a half turn

def band(x, lo, hi, n=2): return sosfilt(butter(n, [lo, hi], 'band', fs=R, output='sos'), x)
def low(x, f, n=2): return sosfilt(butter(n, f, 'low', fs=R, output='sos'), x)
def high(x, f, n=2): return sosfilt(butter(n, f, 'high', fs=R, output='sos'), x)

def pipe(x, metres, c, back, soft=.35):
    """a wave that runs to the open end and comes back upside down, a little duller each time"""
    d = max(2, int(round(2 * metres / c * R))); a = np.zeros(d + 3); a[0] = 1; a[d:d + 3] = back * np.array([soft / 2, 1 - soft, soft / 2]); return lfilter([1.], a, x)

def engine(rpm, load, seed, rough=1., mech=1., cut=None):
    """rpm, load 0..1 per sample; cut: 0..1 per sample, how much of the firing is missing (closed throttle)"""
    n = len(rpm); rng = np.random.default_rng(seed); fires = np.cumsum(rpm / 60 * 2 / R); fires = np.concatenate([[0], fires[:-1]]); N = int(np.ceil(fires[-1])) + 2
    cyl = np.array([ORDER[i % 4] for i in range(N)]); scatter = (.07 * rough * (1 - load.mean() * .7)); amp = STRONG[cyl] * (1 + scatter * rng.standard_normal(N)); shift = LATE[cyl] + .010 * rough * rng.standard_normal(N)
    return render(n, fires, N, amp, shift, rpm, load, rng, mech, cut)

def render(n, fires, N, amp, shift, rpm, load, rng, mech, cut):
    gas = 1 if cut is None else 1 - .80 * cut
    ex, jet, intake, tick = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n); base = np.floor(fires).astype(int)
    for k in range(-1, 3):                              # pulses that still sound now
        i = base - k; ok = i >= 0; j = np.clip(i, 0, N - 1); deg = (fires - i - np.where(ok, shift[j], 0)) * 180; on = ok & (deg > 0); d = np.where(on, deg, 0.)
        blow = (d / 16) * np.exp(1 - d / 16) * (1 + .5 * load) + .34 * np.exp(-((d - 105) / 42) ** 2) - .22 * np.exp(-((d - 205) / 36) ** 2)
        ex += np.where(on, amp[j] * blow, 0); jet += np.where(on, amp[j] * (d / 22) * np.exp(1 - d / 22), 0)
        di = np.where(on, deg - 20, 0); intake += np.where(on, -np.exp(-((di - 70) / 38) ** 2) * amp[(j + 2) % N], 0)
        for a, s in ((38, 1.), (118, .7)): u = (d - a) / 360 / np.maximum(rpm, 200) * 60; tick += np.where(on & (u > 0), s * (.7 + .6 * ((j * 7919) % 13) / 13) * np.exp(-np.maximum(u, 0) * 1500) * (u < .01), 0)
    w = rng.standard_normal(n); hot = 430 + 110 * load.mean(); ex = ex * gas * (.35 + .65 * load)
    hiss = band(w, 700, 6500, 1) * np.maximum(jet, 0) ** 1.4 * gas * (.07 + .22 * load)
    x = ex + .5 * hiss; x = pipe(x, .42, hot, .46); x = np.diff(x, prepend=x[0]) * 9 + .22 * x          # sound is the change of the flow
    x = np.tanh(x * (.8 + .9 * load)) / (.8 + .5 * load)                                                 # big waves grow steep
    x = pipe(x, .95, hot * .92, .34, .5); edge = 420 + 900 * load.mean(); can = 1.15 * low(low(x, edge, 1), 3200, 1) + .75 * band(x, 45, 300, 1) + .10 * band(x, 900, 2600, 1) + .05 * hiss   # packing eats the treble, less of it at full throttle
    box = band(np.diff(intake, prepend=intake[0]) * 14, 130, 420, 1) + .5 * band(intake * w, 300, 1600, 1) * .5
    rattle = band(tick * w, 1800, 7000, 1); turn = 2 * np.pi * np.cumsum(rpm / 60) / R
    gears = .5 * np.sin(turn * 24.5 + .3 * np.sin(turn)) + .3 * np.sin(turn * 41 + .2 * np.sin(turn * .5)) + .25 * np.sin(turn * 17)
    hum = band(w, 250, 1400, 1)
    y = can + (.10 + .55 * load) * box * gas + mech * (.055 * low(rattle, 4200, 1) + .008 * gears * (.3 + rpm / 9000) + .014 * hum * (.4 + rpm / 8000))
    y = y + .28 * np.concatenate([np.zeros(130), y[:-130]])                                              # off the road, 2.7 ms later
    return low(high(y, 30), 7500, 1)

def loop(rpm, load, seconds, seed, drift=.004, rough=1., mech=1.):
    cycles = max(2, round(seconds * rpm / 120)); n = int(round(cycles * 120 / rpm * R)); t = np.arange(n) / n; rng = np.random.default_rng(seed)
    wob = sum(a * np.sin(2 * np.pi * (k * t + rng.random())) for k, a in ((1, .5), (2, .35), (3, .3), (5, .2))); r = rpm * (1 + drift * wob); r *= cycles * 2 / (r.sum() / 60 / R)
    l = np.clip(load + .05 * np.sin(2 * np.pi * (2 * t + .3)), 0, 1); N = cycles * 4; laps = 4 + int(.35 * R / n)
    cyl = np.array([ORDER[i % 4] for i in range(N)]); amp = STRONG[cyl] * (1 + .07 * rough * (1 - load * .7) * rng.standard_normal(N)); shift = LATE[cyl] + .010 * rough * rng.standard_normal(N)
    w = rng.standard_normal(n); fires = np.cumsum(np.tile(r, laps) / 60 * 2 / R); fires = np.concatenate([[0], fires[:-1]])

    class Same:                                         # the same noise every lap
        def standard_normal(s, m): return np.resize(w, m)
    y = render(n * laps, fires, N * laps + 2, np.resize(amp, N * laps + 2), np.resize(shift, N * laps + 2), np.tile(r, laps), np.tile(l, laps), Same(), mech, None)
    return y[-n:]

def curve(seconds, pts):
    t = np.arange(int(seconds * R)) / R; x, y = zip(*pts); y = np.interp(t, x, y); k = int(.03 * R); return np.convolve(np.pad(y, (k, k), 'edge'), np.hanning(k) / np.hanning(k).sum(), 'same')[k:-k]

def fade(y, a, b):
    y = y.copy(); i, o = int(a * R), int(b * R); y[:i] *= np.linspace(0, 1, i) ** 1.5; y[-o:] *= np.linspace(1, 0, o) ** 1.5; return y

def start():
    """the starter turns it over three times, it catches, flares and falls to idle"""
    T = 2.6; rpm = curve(T, [(0, 120), (.08, 230), (.62, 285), (.70, 900), (.95, 2750), (1.15, 2600), (1.75, 1380), (2.1, 1230), (T, 1250)]); load = curve(T, [(0, .02), (.64, .02), (.72, .75), (.95, .45), (1.2, .12), (T, .10)]); n = len(rpm); rng = np.random.default_rng(3)
    live = curve(T, [(0, 0), (.62, 0), (.70, 1), (T, 1)]); y = engine(rpm, load, 5, 1.3, 1.1) * live
    crank = np.cumsum(rpm / 60) / R; motor = curve(T, [(0, 0), (.03, 1), (.66, 1), (.74, 0), (T, 0)]); push = .5 + .5 * np.cos(2 * np.pi * crank * 2)       # slower against each compression
    ph = 2 * np.pi * np.cumsum(rpm / 60 * 62 * (1 - .10 * push)) / R; whirr = np.sin(ph) + .5 * np.sin(2 * ph + .4) + .35 * np.sin(3.02 * ph) + .45 * band(rng.standard_normal(n), 700, 2600, 1)
    clack = band(rng.standard_normal(n) * np.exp(-np.arange(n) / R / .006), 500, 5000, 1) * 1.6
    return fade(y + motor * (.055 * whirr * (.55 + .45 * push) + .10 * low(push * rng.standard_normal(n), 260)) + .10 * clack, .002, .10)

def blip():
    """clutch in, a stab of throttle, clutch out a gear lower"""
    T = .95; rpm = curve(T, [(0, 5300), (.08, 5050), (.13, 5100), (.30, 8700), (.36, 8800), (.55, 7300), (.72, 7000), (T, 6800)]); load = curve(T, [(0, .10), (.09, .10), (.14, 1), (.29, 1), (.35, .15), (T, .08)]); cut = curve(T, [(0, .6), (.10, .3), (.14, 0), (.30, 0), (.38, .7), (T, .8)])
    return fade(engine(rpm, load, 8, .8, 1., cut), .012, .16)

def overrun():
    """the throttle shuts at high revs: a hollow burble and unburnt fuel that goes off in the pipe"""
    T = 1.9; rpm = curve(T, [(0, 9600), (.10, 9500), (.9, 6900), (T, 4700)]); load = curve(T, [(0, .9), (.06, .9), (.12, .07), (T, .05)]); cut = curve(T, [(0, 0), (.07, 0), (.13, .85), (T, .9)]); n = len(rpm); y = engine(rpm, load, 9, 2.2, 1., cut); rng = np.random.default_rng(21); p = np.zeros(n)
    fires = np.cumsum(rpm / 60 * 2 / R)
    for t, a in ((.235, .75), (.30, .45), (.43, 1.), (.475, .5), (.66, .8), (.86, .38), (.91, .62), (1.19, .45), (1.50, .28)):
        i = int(np.searchsorted(fires, np.ceil(fires[int(t * R)]))); m = min(n - i, int(.09 * R)); u = np.arange(m) / R       # bangs wait for an exhaust valve
        p[i:i + m] += a * (np.exp(-u / .0045) * (1 - np.exp(-u / .00025)) * (1.6 + .9 * rng.standard_normal(m)) + .30 * np.exp(-u / .018) * rng.standard_normal(m))
    p = np.tanh(pipe(p, .42, 470, .5) * 1.5); p = pipe(p, .95, 430, .42, .5); p = 1.0 * band(p, 75, 420, 1) + .60 * band(p, 420, 1900, 1) + .06 * high(p, 2400, 1)
    return fade(y + .85 * p, .012, .30)

def loudness(x):
    """ITU-R BS.1770 for one channel: LUFS"""
    for b, a in (((1.53512485958697, -2.69169618940638, 1.19839281085285), (1, -1.69065929318241, .73248077421585)), ((1, -2, 1), (1, -1.99004745483398, .99007225036621))): x = lfilter(b, a, x)
    k = int(.4 * R); e = np.array([np.mean(x[i:i + k] ** 2) for i in range(0, max(1, len(x) - k), k // 4)]); e = e[-.691 + 10 * np.log10(e + 1e-12) > -70]; g = -.691 + 10 * np.log10(e.mean()) - 10; return -.691 + 10 * np.log10(e[-.691 + 10 * np.log10(e) > g].mean())

def write(path, y, lufs, closed):
    y = y - y.mean(); y = y * 10 ** ((lufs - loudness(np.tile(y, 2) if closed else y)) / 20); top = np.abs(y).max()
    if top > .84: y = np.tanh(y / .84 * .9) * .84 if not closed else y * .84 / top
    with wave.open(path, 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(R); f.writeframes(np.round(y * 32767).astype('<i2').tobytes())

#              revolutions, load, seconds: the revs a loop was made at are its playback rate 1
LOOPS = {'idle': (1250, .10, 2.3, .012, 1.4, 1.5), 'low': (3500, .35, 2.06, .004, 1., 1.), 'mid': (6500, .70, 2.0, .003, .8, .9), 'high': (10500, 1., 2.0, .002, .6, .9)}
LEVEL = {'idle': -21.9, 'low': -17, 'mid': -14.5, 'high': -13.2, 'start': -19, 'blip': -15.6, 'overrun': -17}

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for i, (k, (rpm, load, sec, drift, rough, mech)) in enumerate(LOOPS.items()): write(f'{out}/sportbike_{k}_loop.wav', loop(rpm, load, sec, 11 + i, drift, rough, mech), LEVEL[k], True)
    for k, f in (('start', start), ('blip', blip), ('overrun', overrun)): write(f'{out}/sportbike_{k}.wav', f(), LEVEL[k], False)
