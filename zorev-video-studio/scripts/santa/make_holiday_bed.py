"""The Secret Santa theme: an original, cozy holiday bed, synthesised from scratch
(no samples, no third-party recordings), so it is ours to use commercially.
The same theme under all four episodes ties the series together.

  python3 scripts/santa/make_holiday_bed.py public/santa/audio/holiday-bed.wav [seconds]

D major, 100 BPM, I-vi-IV-V: a celesta-like bell melody, light sleigh-bell
jingles, a plucked bass and a soft pad.
"""
import sys
import wave

import numpy as np

SR = 48000
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 21.0
BPM = 100
Q = 60 / BPM
BAR = 4 * Q
rng = np.random.default_rng(11)
t = np.arange(int(SR * DUR)) / SR
mix = np.zeros_like(t)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def note(start, f, dur, partials, decay, amp, attack=0.004, rand_phase=True):
    i0 = int(start * SR)
    n = int(min(dur, DUR - start) * SR)
    if n <= 0:
        return
    tt = np.arange(n) / SR
    env = (1 - np.exp(-tt / attack)) * np.exp(-tt * decay)
    sig = sum(a * np.sin(2 * np.pi * f * r * tt + (rng.uniform(0, 6.28) if rand_phase else 0.0)) * np.exp(-tt * decay * (1 + 0.6 * k))
              for k, (r, a) in enumerate(partials))
    mix[i0:i0 + n] += amp * env * sig


# D - Bm - G - A, one chord per bar, looped
chords = [[50, 57, 62, 66, 69], [47, 54, 59, 62, 66], [43, 50, 55, 59, 62], [45, 52, 57, 61, 64]]
bars = int(np.ceil(DUR / BAR))

# soft pad
for b in range(bars):
    ch = chords[b % 4]
    a0 = b * BAR
    env = np.clip((t - a0) / 0.5, 0, 1) * np.clip((a0 + BAR + 0.4 - t) / 0.6, 0, 1)
    for n in ch[1:]:
        f = midi(n)
        for det in (-0.1, 0.1):
            mix[:] += 0.009 * env * np.sin(2 * np.pi * f * (1 + det / 100) * t + rng.uniform(0, 6.28))

# plucked bass on 1 and 3 (root, fifth)
for b in range(bars):
    root = chords[b % 4][0] - 12
    for k, n in enumerate([root, root + 7, root, root + 7]):
        if k % 2:
            continue
        note(b * BAR + k * Q, midi(n), 1.2, [(1, 1.0), (2, 0.45), (3, 0.15)], 3.6, 0.10, attack=0.012, rand_phase=False)

# celesta melody (original): two 4-bar phrases, the second resolves home
mel = [  # (beat offset in bar, midi, length in beats)
    [(0, 78, 1), (1, 81, 1), (2, 86, 1), (3, 81, 1)],
    [(0, 78, 1), (1, 74, 1), (2, 71, 1.5), (3.5, 74, 0.5)],
    [(0, 79, 1), (1, 83, 1), (2, 86, 1), (3, 83, 1)],
    [(0, 81, 1), (1, 85, 1), (2, 88, 1.5), (3.5, 85, 0.5)],
    [(0, 78, 1), (1, 81, 0.5), (1.5, 83, 0.5), (2, 86, 1), (3, 81, 1)],
    [(0, 83, 1), (1, 81, 1), (2, 78, 1), (3, 74, 1)],
    [(0, 79, 0.5), (0.5, 81, 0.5), (1, 83, 1), (2, 86, 1), (3, 88, 1)],
    [(0, 85, 1), (1, 88, 1), (2, 90, 2)],
]
bell = [(1, 1.0), (2.0, 0.28), (3.0, 0.08), (4.07, 0.12)]
for b in range(bars):
    for off, n, ln in mel[b % 8]:
        st = b * BAR + off * Q
        note(st, midi(n), 2.2, bell, 2.6, 0.2)
        note(st + 0.006, midi(n) * 1.003, 1.4, [(1, 1.0)], 3.5, 0.03)  # slight double for shimmer

# sleigh bells on the off-beats, a little busier on 2 and 4
from numpy.fft import irfft, rfft  # noqa: E402

for b in range(bars):
    for e in range(8):
        st = max(0.0, b * BAR + e * Q / 2 + rng.normal(0, 0.004))
        i0 = int(st * SR)
        n = int(0.22 * SR)
        if i0 + n >= len(mix):
            continue
        noise = rng.normal(0, 1, n)
        spec = rfft(noise)
        fr = np.fft.rfftfreq(n, 1 / SR)
        shape = np.zeros_like(fr)
        for c in (5200, 6800, 8300, 9900):  # jingle resonances
            shape += np.exp(-((fr - c) / 450) ** 2)
        jing = irfft(spec * shape, n)
        jing /= np.abs(jing).max() + 1e-9
        tt = np.arange(n) / SR
        env = (1 - np.exp(-tt / 0.002)) * np.exp(-tt * (22 if e % 2 == 0 else 14))
        mix[i0:i0 + n] += (0.035 if e % 4 in (2, 3) else 0.022) * env * jing

# clean low end: 2nd-order high-pass at 90 Hz (no rumble under the voices), then fades, normalise
from scipy.signal import butter, sosfiltfilt  # noqa: E402

mix = sosfiltfilt(butter(2, 90, "highpass", fs=SR, output="sos"), mix)
fade = np.clip(t / 0.4, 0, 1) * np.clip((DUR - t) / 1.6, 0, 1)
mix *= fade
mix /= np.abs(mix).max() + 1e-9
mix *= 0.7
stereo = np.stack([mix, np.roll(mix, int(0.011 * SR)) * 0.96 + mix * 0.04], axis=1)
pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print(f"{sys.argv[1]}: {DUR:.1f}s holiday bed")
