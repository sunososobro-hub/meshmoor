"""Original procedural four-cylinder petrol engine assets (CC0).
Run: python tools/sounds/car_engine.py <output-directory>
Requires numpy, scipy. 24 kHz mono PCM; looping signals are periodic.
"""
from pathlib import Path
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt

RATE = 24000
RNG = np.random.default_rng(570)

def exhaust(phase, drive):
    # Four-cylinder four-stroke firing frequency: two pulses per revolution.
    # Phase-locked harmonics and attenuated upper harmonics model muffler/intake.
    x = np.zeros_like(phase)
    for h in range(1, 13):
        w = (1 + 0.5 * drive * min(h, 4)) / (h ** 1.36)
        x += w * np.sin(h * phase - 0.23 * h * h)
    return np.tanh(x * 0.8)

def filtered_noise(n, low, high, periodic=False):
    x = RNG.normal(0, 1, n)
    if periodic:
        f = np.fft.rfftfreq(n, 1 / RATE)
        response = (1 / (1 + (low / np.maximum(f, 1)) ** 6)) * (1 / (1 + (f / high) ** 6))
        y = np.fft.irfft(np.fft.rfft(x) * response, n)
    else:
        y = sosfilt(butter(2, [low, high], btype="band", fs=RATE, output="sos"), x)
    return y / max(np.std(y), 1e-9)

def loop(freq, load):
    t = np.arange(RATE * 2) / RATE
    # All modulation periods divide two seconds: no wrap discontinuity.
    phase = 2 * np.pi * freq * t + 0.17 * np.sin(2*np.pi*2*t) + 0.04*np.sin(2*np.pi*7*t)
    mechanical = 0.08 * np.sin(phase*2 + .8) + 0.035 * np.sin(phase*5 + .4)
    air = filtered_noise(len(t), 180, 1800, True) * (0.035 + 0.055 * load)
    rattle = filtered_noise(len(t), 75, 300, True) * 0.035
    return (exhaust(phase, load) * (0.73 + .06*np.sin(2*np.pi*3*t)) + mechanical + air + rattle)

def transient(start):
    duration = 1.28 if start else .95
    t = np.arange(round(RATE*duration))/RATE
    if start:
        freq = np.interp(t, [0,.17,.32,.48,.8,duration], [5,12,17,44,31,26])
        env = np.interp(t, [0,.04,.19,.4,.58,.92,duration], [0,.24,.32,.72,.62,.28,0])
        starter = .12 * np.sin(2*np.pi*(115*t+25*t*t)) * np.clip(1-t/.43,0,1)
    else:
        freq = np.interp(t,[0,.13,.45,.8,duration],[28,25,13,3,1])
        env = np.interp(t,[0,.035,.2,.52,duration],[0,.55,.38,.15,0])
        starter = 0
    phase = 2*np.pi*np.cumsum(freq)/RATE
    return (exhaust(phase,.28)*env + starter*env + filtered_noise(len(t),150,2000)*env*.08)

def write(path, samples):
    samples = samples - np.mean(samples)
    # Consistent clip peak for the game's recording-level normalization.
    samples = samples * (0.83 / max(np.max(np.abs(samples)),1e-9))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(np.round(samples*32767).astype("<i2").tobytes())

def main():
    folder = Path(sys.argv[1]); folder.mkdir(parents=True,exist_ok=True)
    assets = {"car_start":transient(True),"car_idle_loop":loop(26,.16),
              "car_drive_loop":loop(80,.8),"car_stop":transient(False)}
    for key,samples in assets.items():
        write(folder/(key+".wav"),samples)
        print(key, "duration", round(len(samples)/RATE,3), "wrap_delta", round(float(abs(samples[0]-samples[-1])),4))

if __name__ == "__main__":
    main()
