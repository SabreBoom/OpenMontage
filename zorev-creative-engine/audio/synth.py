#!/usr/bin/env python3
"""ZOREV creative engine: procedural sound design and original music, numpy only (no samples, no licences needed).

usage:
  python3 synth.py sfx OUT_DIR                 # writes the whole SFX kit as 48 kHz stereo WAVs
  python3 synth.py music STYLE SECONDS OUT.wav [bpm] [seed]   # STYLE: hearth | nova | nimbus | medusa
Every sound here is generated from oscillators, filtered noise and physical models; the output belongs to the project.
"""
import math, os, sys, wave
import numpy as np

SR = 48000
rng = np.random.default_rng(7)


# ------------------------------------------------------------------ helpers
def write(path, x):
    x = np.asarray(x, np.float32)
    if x.ndim == 1:
        x = np.stack([x, x], -1)
    peak = np.abs(x).max()
    if peak > 0.98:
        x = x * (0.98 / peak)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def t_(d):
    return np.arange(int(d * SR)) / SR


def env_ad(n, a, d, curve=4.0):
    t = np.arange(n) / SR
    att = np.clip(t / max(a, 1e-4), 0, 1)
    dec = np.exp(-np.maximum(t - a, 0) * curve / max(d, 1e-4))
    return att * dec


def onepole_lp(x, fc):
    a = math.exp(-2 * math.pi * fc / SR)
    y = np.empty_like(x); acc = 0.0
    # vectorised via cumulative trick is unstable; short loops are fine for short sounds
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def fft_filter(x, lo=None, hi=None, slope=2.0):
    """Zero-phase spectral band-limit with soft shoulders (fast for any length)."""
    n = len(x); X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1)) ** (2 * slope))
    if hi:
        g *= 1 / (1 + (f / hi) ** (2 * slope))
    return np.fft.irfft(X * g, n)


def pink(n):
    X = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR)
    X[1:] /= np.sqrt(f[1:]); X[0] = 0
    y = np.fft.irfft(X, n); return y / (np.abs(y).max() + 1e-9)


def reverb(x, seconds=1.6, wet=0.25, tone=6000, pre=0.012, width=0.6):
    """Convolution with a generated impulse response (decaying filtered noise), stereo decorrelated."""
    x = np.asarray(x, np.float32)
    mono = x if x.ndim == 1 else x.mean(-1)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = []
    for ch in range(2):
        ir = rng.standard_normal(n) * np.exp(-6.9 * t / seconds)
        ir = fft_filter(ir, lo=120, hi=tone)
        ir[:int(pre * SR)] = 0
        ir /= np.sqrt((ir ** 2).sum()) + 1e-9
        L = len(mono) + n
        y = np.fft.irfft(np.fft.rfft(mono, L) * np.fft.rfft(ir, L), L)[:len(mono)]
        out.append(y)
    wetsig = np.stack(out, -1)
    mid = wetsig.mean(-1, keepdims=True); wetsig = mid + (wetsig - mid) * width
    dry = np.stack([mono, mono], -1) if x.ndim == 1 else x
    return dry * (1 - wet) + wetsig * wet * 2.2


def place(buf, x, at):
    i = int(at * SR)
    if i >= len(buf):
        return
    x = x if x.ndim == 2 else np.stack([x, x], -1)
    j = min(len(buf), i + len(x))
    buf[i:j] += x[:j - i]


def pan(x, p):  # p in [-1, 1]
    l = math.cos((p + 1) * math.pi / 4); r = math.sin((p + 1) * math.pi / 4)
    return np.stack([x * l, x * r], -1)


# ------------------------------------------------------------------ SFX kit
def switch_click(bright=1.0):
    n = int(0.12 * SR)
    noise = rng.standard_normal(n)
    hi = fft_filter(noise, lo=2500, hi=9000) * env_ad(n, 0.0004, 0.006, 6) * 0.9 * bright
    thunk = np.sin(2 * math.pi * 190 * np.arange(n) / SR) * env_ad(n, 0.0008, 0.035, 5) * 0.5
    body = fft_filter(noise, lo=600, hi=2200) * env_ad(n, 0.0006, 0.012, 6) * 0.35
    x = hi + thunk + body
    second = np.zeros(n); k = int(0.011 * SR)
    second[k:] = (hi + body)[:n - k] * 0.35
    return reverb(x + second, 0.35, 0.12, 7000)


def fluorescent_hum(d=2.0):
    t = t_(d)
    x = sum(np.sin(2 * math.pi * 120 * h * t + h) / h ** 1.3 for h in range(1, 9)) * 0.22
    x *= 1 + 0.12 * np.sin(2 * math.pi * 7.3 * t)
    whine = np.sin(2 * math.pi * 15600 * t) * 0.012
    hiss = fft_filter(rng.standard_normal(len(t)), lo=3000, hi=9000) * 0.02
    e = np.clip(t / 0.05, 0, 1) * np.clip((d - t) / 0.08, 0, 1)
    return (x + whine + hiss) * e


def whoosh(d=0.6, up=True):
    n = int(d * SR); t = np.arange(n) / SR
    noise = pink(n)
    # moving band: blend of two band-limited copies by time
    lo = fft_filter(noise, lo=150, hi=900); hi = fft_filter(noise, lo=1200, hi=7000)
    k = (t / d) if up else (1 - t / d)
    x = lo * (1 - k) + hi * k
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.6
    x = x * e / (np.abs(x).max() + 1e-9)
    return np.stack([x * (0.7 + 0.3 * k), x * (1.0 - 0.3 * k)], -1) * 0.8


def water_drop(f0=None, rise=None, amp=1.0):
    """Minnaert bubble 'plink': damped sine whose pitch rises as the bubble nears the surface (van den Doel model)."""
    f0 = f0 or rng.uniform(700, 1500)
    rise = rise if rise is not None else rng.uniform(0.15, 0.35)
    tau = 0.012 + 3.0 / f0 * 6
    n = int(min(0.25, tau * 6) * SR); t = np.arange(n) / SR
    f = f0 * (1 + rise * t / tau)
    ph = 2 * math.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t / tau)
    tick = fft_filter(rng.standard_normal(n), lo=2000, hi=9000) * env_ad(n, 0.0002, 0.003, 6) * 0.25
    return (x + tick) * amp * 0.6


def drip_bed(d=4.0, rate=3.0, seed=1, f_range=(650, 1600), wet=0.35):
    """Sparse drops landing in water: individual plinks + a soft trickle bed."""
    r = np.random.default_rng(seed)
    buf = np.zeros((int(d * SR), 2), np.float32)
    t = 0.05
    while t < d - 0.3:
        x = water_drop(r.uniform(*f_range), r.uniform(0.12, 0.4), r.uniform(0.4, 1.0))
        place(buf, pan(x, r.uniform(-0.5, 0.5)), t)
        t += r.exponential(1 / rate) + 0.05
    trickle = fft_filter(pink(len(buf)), lo=900, hi=5000) * 0.035
    buf += np.stack([trickle, np.roll(trickle, 311)], -1)
    return reverb(buf, 0.9, wet, 6500)


def sparkle(d=1.2, base=1568.0):
    t = t_(d); x = np.zeros_like(t)
    for i, ratio in enumerate([1, 1.5, 2, 2.52, 3, 4.1]):
        x += np.sin(2 * math.pi * base * ratio * t + i) * np.exp(-t * (3 + i * 1.2)) / (1 + i * 0.6)
    x *= np.clip(t / 0.004, 0, 1) * 0.35
    return reverb(x, 1.4, 0.35, 9000)


def soft_impact(d=0.8, f=55.0):
    t = t_(d)
    f_t = f * (1 + 1.5 * np.exp(-t * 30))
    x = np.sin(2 * math.pi * np.cumsum(f_t) / SR) * np.exp(-t * 6) * 0.9
    x += fft_filter(rng.standard_normal(len(t)), hi=900) * np.exp(-t * 25) * 0.3
    return reverb(x, 0.8, 0.18, 4000)


def riser(d=1.0):
    t = t_(d)
    n = fft_filter(pink(len(t)), lo=400, hi=9000) * (t / d) ** 2
    tone = np.sin(2 * math.pi * np.cumsum(300 + 900 * (t / d) ** 2) / SR) * (t / d) ** 3 * 0.25
    return reverb((n * 0.6 + tone) * 0.7, 1.0, 0.3, 9000)


def blub(f=220.0):
    """Cartoon underwater 'bloop' for the jellyfish gag."""
    d = 0.22; t = t_(d)
    f_t = f * (1 + 1.2 * t / d)
    x = np.sin(2 * math.pi * np.cumsum(f_t) / SR) * env_ad(len(t), 0.004, 0.12, 4)
    return reverb(x * 0.7, 0.6, 0.25, 5000)


def room_tone(d=4.0, level=0.03, warm=True):
    x = fft_filter(pink(int(d * SR)), lo=40, hi=2500 if warm else 6000) * level
    return np.stack([x, np.roll(x, 1999)], -1)


def tape_stop(d=0.45):
    t = t_(d); f = 600 * (1 - t / d) ** 2 + 40
    x = np.sign(np.sin(2 * math.pi * np.cumsum(f) / SR)) * 0.15 * (1 - t / d)
    return fft_filter(x, hi=2000)


# ------------------------------------------------------------------ music
NOTE = {n: i for i, n in enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])}


def hz(name):  # 'A4'
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NOTE[n] + 12 * (o + 1) - 69) / 12)


def epiano(f, d, vel=0.8):
    """FM electric piano (1:1 carrier/modulator with decaying index, plus a bell partial)."""
    t = t_(d); idx = 2.2 * vel * np.exp(-t * 2.5) + 0.25
    mod = np.sin(2 * math.pi * f * t) * idx
    x = np.sin(2 * math.pi * f * t + mod) * np.exp(-t * 1.1)
    x += 0.18 * np.sin(2 * math.pi * f * 4.0 * t) * np.exp(-t * 7)
    a = np.clip(t / 0.004, 0, 1); r = np.clip((d - t) / 0.06, 0, 1)
    return x * a * r * vel


def pad(f, d, bright=1.0, det=0.004):
    t = t_(d); x = np.zeros_like(t)
    for k, dd in enumerate([-det, 0, det]):
        ph = 2 * math.pi * f * (1 + dd) * t + k
        saw = 2 * ((ph / (2 * math.pi)) % 1.0) - 1
        x += saw
    x = fft_filter(x / 3, hi=900 * bright + 300)
    a = np.clip(t / 0.8, 0, 1); r = np.clip((d - t) / 0.9, 0, 1)
    return x * a * r * 0.5


def pluck(f, d=0.6, tone=1.0):
    t = t_(d); x = (np.sin(2 * math.pi * f * t) + 0.35 * np.sin(2 * math.pi * 2 * f * t) * np.exp(-t * 8)) * np.exp(-t * 5.5 / tone)
    return x * np.clip(t / 0.002, 0, 1) * 0.5


def square(f, d, duty=0.5, dec=6.0):
    t = t_(d); ph = (f * t) % 1.0
    x = np.where(ph < duty, 1.0, -1.0) * np.exp(-t * dec) * np.clip(t / 0.002, 0, 1) * np.clip((d - t) / 0.01, 0, 1)
    return fft_filter(x, hi=7000) * 0.25


def kick(d=0.35, f0=52.0):
    t = t_(d); f = f0 * (1 + 3.0 * np.exp(-t * 35))
    return np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * 0.9


def snare_soft(d=0.25):
    t = t_(d); n = fft_filter(rng.standard_normal(len(t)), lo=900, hi=7000) * np.exp(-t * 18)
    tone = np.sin(2 * math.pi * 190 * t) * np.exp(-t * 25) * 0.4
    return (n * 0.5 + tone) * 0.6


def hat(d=0.06, open_=False):
    t = t_(d if not open_ else 0.25)
    return fft_filter(rng.standard_normal(len(t)), lo=7000) * np.exp(-t * (60 if not open_ else 12)) * 0.25


def vinyl(d):
    n = int(d * SR); x = fft_filter(pink(n), lo=200, hi=4000) * 0.02
    clicks = np.zeros(n); idx = rng.integers(0, n, int(d * 6)); clicks[idx] = rng.uniform(0.1, 0.4, len(idx))
    return x + fft_filter(clicks, lo=1500) * 0.3


def chord(names):
    return [hz(n) for n in names]


def music(style, dur, bpm=None, seed=3):
    global rng
    rng = np.random.default_rng(seed)
    n = int(dur * SR); mix = np.zeros((n, 2), np.float32)
    beat = 60.0 / (bpm or {'hearth': 78, 'nova': 72, 'nimbus': 64, 'medusa': 112}[style])
    bars = int(dur / (beat * 4)) + 2
    if style == 'hearth':   # warm lo-fi: FM e-piano chords, soft kick/snare, vinyl
        prog = [chord(['F3', 'A3', 'C4', 'E4', 'G4']), chord(['E3', 'G3', 'B3', 'D4']), chord(['D3', 'F3', 'A3', 'C4', 'E4']),
                chord(['C3', 'E3', 'G3', 'B3', 'D4'])]
        bass = [hz('F2'), hz('E2'), hz('D2'), hz('C2')]
        for b in range(bars):
            t0 = b * 4 * beat; ch = prog[b % 4]
            for k, f in enumerate(ch):
                place(mix, pan(epiano(f, beat * 3.8, 0.55), (k - 2) * 0.18), t0 + k * 0.012)
            place(mix, pan(epiano(ch[-1] * 2, beat * 0.9, 0.3), 0.3), t0 + beat * 2.5)
            place(mix, pan(np.sin(2 * math.pi * bass[b % 4] * t_(beat * 3.5)) * env_ad(int(beat * 3.5 * SR), 0.01, beat * 3, 2) * 0.45, 0), t0)
            for q in range(4):
                tt = t0 + q * beat
                if q in (0, 2):
                    place(mix, pan(kick(0.3, 50) * 0.55, 0), tt)
                if q in (1, 3):
                    place(mix, pan(snare_soft() * 0.35, 0.05), tt + 0.02)
                place(mix, pan(hat() * 0.5, 0.25), tt + beat * 0.5 + 0.015)
        mix = reverb(mix, 1.8, 0.22, 5000)
        mix[:, 0] += vinyl(dur); mix[:, 1] += vinyl(dur)
        mix = np.stack([fft_filter(mix[:, 0], lo=35, hi=7500), fft_filter(mix[:, 1], lo=35, hi=7500)], -1)
    elif style == 'nova':   # dreamy: wide pad + twinkling arpeggio with echoes, swell
        prog = [chord(['D3', 'A3', 'E4', 'F#4']), chord(['B2', 'F#3', 'D4', 'E4']), chord(['G2', 'D3', 'B3', 'F#4']),
                chord(['A2', 'E3', 'C#4', 'E4'])]
        for b in range(bars):
            t0 = b * 4 * beat; ch = prog[b % 4]
            for k, f in enumerate(ch):
                place(mix, pan(pad(f, beat * 4.6, 1.2) * 0.55, (k - 1.5) * 0.4), t0)
            arp = [ch[1] * 2, ch[2] * 2, ch[3] * 2, ch[2] * 2, ch[3] * 2, ch[1] * 4, ch[3] * 2, ch[2] * 2]
            for s, f in enumerate(arp):
                x = pluck(f, 0.9, 1.4) * 0.35
                place(mix, pan(x, 0.5 if s % 2 else -0.5), t0 + s * beat * 0.5)
                place(mix, pan(x * 0.35, -0.6 if s % 2 else 0.6), t0 + s * beat * 0.5 + beat * 0.75)
        mix = reverb(mix, 3.2, 0.45, 7000, width=1.0)
    elif style == 'nimbus':  # near-silent bed: soft sine pad under the water, breathing slowly
        prog = [chord(['F3', 'C4', 'G4', 'A4']), chord(['D3', 'A3', 'E4', 'F4']), chord(['A#2', 'F3', 'C4', 'D4']), chord(['C3', 'G3', 'D4', 'E4'])]
        for b in range(bars):
            t0 = b * 4 * beat; ch = prog[b % 4]
            for k, f in enumerate(ch):
                t = t_(beat * 4.8)
                x = np.sin(2 * math.pi * f * t) * np.clip(t / 1.2, 0, 1) * np.clip((beat * 4.8 - t) / 1.4, 0, 1) * 0.22
                place(mix, pan(x, (k - 1.5) * 0.35), t0)
        mix = reverb(mix, 4.0, 0.5, 4000, width=1.0)
    elif style == 'medusa':  # playful chiptune-pop: square bass, bubbly arp, punchy drums
        prog = [['A2', 'C4', 'E4', 'A4'], ['F2', 'A3', 'C4', 'F4'], ['C3', 'E4', 'G4', 'C5'], ['G2', 'B3', 'D4', 'G4']]
        for b in range(bars):
            t0 = b * 4 * beat; ch = prog[b % 4]
            for q in range(8):
                tt = t0 + q * beat * 0.5
                place(mix, pan(square(hz(ch[0]) * (2 if q % 2 else 1), beat * 0.45, 0.5, 5) * 0.9, 0), tt)
            for s in range(16):
                f = hz(ch[1 + (s % 3)]) * (2 if s % 4 == 3 else 1)
                place(mix, pan(square(f, beat * 0.22, 0.25, 14) * 0.45, 0.35 if s % 2 else -0.35), t0 + s * beat * 0.25)
            for q in range(4):
                tt = t0 + q * beat
                place(mix, pan(kick(0.3, 55) * 0.8, 0), tt)
                if q in (1, 3):
                    place(mix, pan(snare_soft() * 0.6, 0), tt)
                place(mix, pan(hat() * 0.7, 0.2), tt + beat * 0.5)
        mix = reverb(mix, 1.2, 0.15, 8000)
    mix = mix[:n]
    fi, fo = int(0.05 * SR), int(0.6 * SR)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None]; mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
    mix = np.tanh(mix / (np.abs(mix).max() + 1e-9) * 1.2) * 0.8
    return mix


KIT = {
    'switch_on': lambda: switch_click(1.0), 'switch_off': lambda: switch_click(0.8), 'hum': lambda: fluorescent_hum(2.5),
    'whoosh_up': lambda: whoosh(0.55, True), 'whoosh_down': lambda: whoosh(0.5, False), 'whoosh_long': lambda: whoosh(1.0, True),
    'drop_single': lambda: reverb(water_drop(980, 0.25, 1.0), 0.8, 0.3, 7000), 'drip_bed': lambda: drip_bed(6.0, 3.2),
    'drip_dense': lambda: drip_bed(6.0, 9.0, seed=4, wet=0.4), 'sparkle': sparkle, 'sparkle_low': lambda: sparkle(1.4, 1046.5),
    'impact': soft_impact, 'riser': riser, 'blub': blub, 'blub_hi': lambda: blub(330.0), 'room_warm': lambda: room_tone(6, 0.03, True),
    'room_cool': lambda: room_tone(6, 0.025, False), 'tape_stop': tape_stop,
}

if __name__ == '__main__':
    if sys.argv[1] == 'sfx':
        for k, fn in KIT.items():
            write(os.path.join(sys.argv[2], f'{k}.wav'), fn())
            print('sfx', k, flush=True)
    elif sys.argv[1] == 'music':
        style, dur, out = sys.argv[2], float(sys.argv[3]), sys.argv[4]
        bpm = float(sys.argv[5]) if len(sys.argv) > 5 else None
        seed = int(sys.argv[6]) if len(sys.argv) > 6 else 3
        write(out, music(style, dur, bpm, seed))
        print('music', style, out, flush=True)
