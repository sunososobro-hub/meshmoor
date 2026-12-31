#!/usr/bin/env python3
"""Screams of the living, made from the frightened lines in base/voice (higher, longer, shaking, a little driven).
Stand-ins until real screams are recorded. Run from the library root; needs ffmpeg with rubberband, numpy, scipy."""
import subprocess
import wave

import numpy as np
from scipy.signal import butter, sosfilt

# name: (line, semitones up, times as long, shake depth)
# only the lines no recorded cut has replaced yet; add none back over a recorded file
OUT = {
    'found_f_1': ('woman_young/help', 6, 1.35, .35), 'chase_f_2': ('woman_young/anyone_there', 4, .9, .2),
    'bitten_f_2': ('woman_young/help', 4, 1.6, .8),
}
# these three still hold the first build: 'bitten_f_1', 'bitten_m_2', 'chase_m_2'

for name, (line, up, stretch, shake) in OUT.items():
    filters = (f'silenceremove=start_periods=1:start_threshold=-40dB,'
               f'rubberband=pitch={2 ** (up / 12):.4f}:tempo={1 / stretch:.4f},vibrato=f=8:d={shake}')
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'base/voice/{line}.mp3', '-af', filters,
                          '-ac', '1', '-ar', '32000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    # the drive and the level are done here: ffmpeg's own filters for them gave silent or NaN files on short lines
    x = np.tanh(np.nan_to_num(np.frombuffer(raw, '<f4').astype('f8')) * 2.8)
    x = sosfilt(butter(2, 180, 'highpass', fs=32000, output='sos'), x)
    x *= min(10 ** (-17 / 20) / np.sqrt((x ** 2).mean()), 10 ** (-1.5 / 20) / np.abs(x).max())
    x[:640] *= np.linspace(0, 1, 640)
    x[-1280:] *= np.linspace(1, 0, 1280)
    with wave.open(f'base/sfx/scream/{name}.wav', 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(32000)
        w.writeframes(np.round(x * 32767).astype('<i2').tobytes())
    print(name)
