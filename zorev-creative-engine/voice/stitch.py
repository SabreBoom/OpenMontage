#!/usr/bin/env python3
"""Stitch audition takes into the test conversation:  A "Wait... that's actually a lamp?" / B "Yeah." / A "Okay, that's pretty cool."
Writes <dir>/conversations/<A>__x__<B>.wav (48 kHz mono, -20 dBFS RMS per line) for every A/B pair found.
usage: python3 stitch.py AUDITION_DIR"""
import glob, itertools, os, subprocess, sys
import numpy as np

d = sys.argv[1]; out = os.path.join(d, 'conversations'); os.makedirs(out, exist_ok=True)
SR = 48000

def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).copy()
    nz = np.where(np.abs(x) > 0.01)[0]
    x = x[max(0, nz[0] - 800): nz[-1] + 2400] if len(nz) else x
    return x * (10 ** (-20 / 20) / max(1e-4, np.sqrt(np.mean(x ** 2))))

takes = {}
for p in glob.glob(os.path.join(d, '*.wav')):
    stem = os.path.basename(p)[:-4]; parts = stem.split('__')
    if len(parts) == 4:
        takes.setdefault('__'.join(parts[:3]), {})[parts[3]] = p
speakers = sorted(k for k, v in takes.items() if 'a1' in v and 'a2' in v)
answer = sorted(k for k, v in takes.items() if 'a3' in v)
n = 0
for a in speakers:
    eng = a.split('__')[0]
    for b in answer:
        if b.split('__')[0] != eng or b.split('__')[1] == a.split('__')[1]:
            continue
        gap = lambda s: np.zeros(int(SR * s), np.float32)
        conv = np.concatenate([load(takes[a]['a1']), gap(0.35), load(takes[b]['a3']), gap(0.3), load(takes[a]['a2'])])
        conv = np.clip(conv, -0.98, 0.98)
        path = os.path.join(out, f'{a}__x__{b.split("__", 1)[1]}.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', path], input=conv.tobytes())
        n += 1
print('conversations:', n, '->', out)
