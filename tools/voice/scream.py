#!/usr/bin/env python3
"""Screams of the living, made from the frightened lines in base/voice (higher, longer, shaking, a little driven).
Stand-ins until real screams are recorded. Run from the library root; needs ffmpeg with rubberband."""
import subprocess

# name: (line, semitones up, times as long, shake depth)
OUT = {
    'found_f_1': ('woman_young/help', 6, 1.35, .35), 'found_f_2': ('woman_young/stay_back', 7, 1.0, .5),
    'found_m_1': ('man_young/help', 5, 1.3, .35), 'found_m_2': ('man_threatened/who_is_there', 6, 1.2, .5),
    'chase_f_1': ('woman_young/run', 4, 1.0, .15), 'chase_f_2': ('woman_young/anyone_there', 4, .9, .2),
    'chase_m_1': ('man_young/run', 3, 1.0, .15), 'chase_m_2': ('man_threatened/stay_back', 4, .9, .2),
    'bitten_f_1': ('woman_young/stay_back', 5, 1.5, .7), 'bitten_f_2': ('woman_young/help', 4, 1.6, .8),
    'bitten_m_1': ('man_young/dont_want_to_die', 4, 1.1, .6), 'bitten_m_2': ('man_threatened/let_me_go', 5, 1.2, .7),
}

for name, (line, up, stretch, shake) in OUT.items():
    filters = (f'silenceremove=start_periods=1:start_threshold=-40dB,'
               f'rubberband=pitch={2 ** (up / 12):.4f}:tempo={1 / stretch:.4f},vibrato=f=8:d={shake},'
               'volume=9dB,asoftclip=type=tanh,highpass=f=180,loudnorm=I=-16:TP=-1.5,afade=t=in:d=0.02')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'base/voice/{line}.mp3', '-af', filters,
                    '-ac', '1', '-ar', '32000', '-c:a', 'pcm_s16le', f'base/sfx/scream/{name}.wav'], check=True)
    print(name)
