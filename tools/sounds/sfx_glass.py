#!/usr/bin/env python3
"""A window pane broken in, synthesized (no samples, public domain): base/sfx/doors/glass_break.wav
Run from repo root:  python3 tools/sounds/sfx_glass.py"""
import math, os, random, struct, wave

SR = 44100
rng = random.Random(770)
n = int(SR * 1.1)
out = [0.0] * n


def ring(at, freq, decay, volume):
    """one shard: a high partial that dies fast"""
    start = int(at * SR)
    for i in range(start, min(n, start + int(decay * 6 * SR))):
        t = (i - start) / SR
        out[i] += volume * math.exp(-t / decay) * math.sin(2 * math.pi * freq * t)


# the blow, then the crack: noise with the low end taken out
low = 0.0
for i in range(int(SR * 0.35)):
    t = i / SR
    x = rng.uniform(-1, 1)
    low += 0.25 * (x - low)
    out[i] += (x - low) * math.exp(-t / 0.055) * 0.9 + math.sin(2 * math.pi * 140 * t) * math.exp(-t / 0.03) * 0.5
for _ in range(40):
    ring(rng.uniform(0, 0.08), rng.uniform(2500, 9000), rng.uniform(0.008, 0.05), rng.uniform(0.08, 0.3))
# pieces landing on the floor, sparser and softer
for _ in range(45):
    at = 0.18 + rng.random() ** 1.6 * 0.7
    ring(at, rng.uniform(3000, 8500), rng.uniform(0.006, 0.035), rng.uniform(0.04, 0.2) * (1.1 - at))

peak = max(abs(s) for s in out)
path = os.path.join(os.path.dirname(__file__), "..", "..", "base", "sfx", "doors", "glass_break.wav")
with wave.open(path, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(b"".join(struct.pack("<h", int(s / peak * 0.89 * 32767)) for s in out))
print(path, os.path.getsize(path))
