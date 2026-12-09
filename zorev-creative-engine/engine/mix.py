#!/usr/bin/env python3
"""ZOREV creative engine — soundtrack assembly: phone-real voices, sound design, music bed with ducking, stems, mastering.

Called by build_ad.py.  mix(spec, out_dir) -> dict with paths and measurements.
Voices are treated like people recording on a phone in a real room: low-cut, gentle presence, light compression,
a short room reverb (more for off-camera speakers), and a continuous room tone so cuts never drop to digital silence.
"""
import json, math, os, re, subprocess
import numpy as np

SR = 48000
CE = '/home/user/ce'


def load(path, sr=SR):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '2', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def write(path, x, codec='pcm_f32le'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', codec, path], stdin=subprocess.PIPE)
    p.stdin.write(np.ascontiguousarray(x, np.float32).tobytes()); p.stdin.close(); p.wait()


def db(v):
    return 10 ** (v / 20)


def spectral(x, lo=None, hi=None, bumps=()):
    """Zero-phase EQ in the frequency domain: high-pass, low-pass and bell bumps (f, gain_db, q)."""
    n = len(x); X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4)
    if hi:
        g *= 1 / np.sqrt(1 + (f / hi) ** 4)
    for fc, gd, q in bumps:
        bw = fc / q
        g *= 1 + (db(gd) - 1) * np.exp(-((f - fc) / bw) ** 2)
    return np.fft.irfft(X * g[:, None], n, axis=0)


def compress(x, thr_db=-24, ratio=3.0, att=0.004, rel=0.12):
    env = np.abs(x).max(1)
    hop = 64; m = len(env) // hop + 1
    blocks = np.pad(env, (0, m * hop - len(env))).reshape(m, hop).max(1)
    out = np.zeros(m); cur = 0.0
    a_att, a_rel = math.exp(-hop / (att * SR)), math.exp(-hop / (rel * SR))
    for i, v in enumerate(blocks):
        a = a_att if v > cur else a_rel
        cur = a * cur + (1 - a) * v; out[i] = cur
    lv = 20 * np.log10(np.maximum(out, 1e-6))
    gr = np.minimum(0, (thr_db - lv) * (1 - 1 / ratio))
    g = np.repeat(db(gr), hop)[:len(x)]
    return x * g[:, None] * db((-thr_db) * (1 - 1 / ratio) * 0.35)


def room(x, seconds=0.45, wet=0.14, seed=5):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR); t = np.arange(n) / SR
    out = []
    for ch in range(2):
        ir = rng.standard_normal(n) * np.exp(-6.9 * t / seconds)
        ir[:int(0.004 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum()) + 1e-9
        L = len(x) + n
        y = np.fft.irfft(np.fft.rfft(x[:, ch], L) * np.fft.rfft(ir, L), L)[:len(x)]
        out.append(y)
    w = spectral(np.stack(out, -1), lo=200, hi=6000)
    return x * (1 - wet) + w * wet * 2.0


def phone_voice(x, space='room', distance='near'):
    x = spectral(x, lo=110 if distance == 'near' else 160, hi=12500, bumps=[(2600, 2.5, 1.2), (220, -1.5, 1.0)])
    x = compress(x, -26, 2.6)
    wet = {'near': 0.10, 'mid': 0.18, 'far': 0.28}[distance]
    secs = {'room': 0.45, 'bedroom': 0.38, 'desk': 0.32, 'whisper': 0.28}.get(space, 0.4)
    return room(x, secs, wet)


def place(buf, x, at, gain_db=0.0, fade_in=0.0, fade_out=0.0, dur=None):
    i = int(round(at * SR))
    if dur is not None:
        x = x[:int(dur * SR)]
    x = x * db(gain_db)
    if fade_in > 0:
        k = min(len(x), int(fade_in * SR)); x[:k] *= np.linspace(0, 1, k)[:, None]
    if fade_out > 0:
        k = min(len(x), int(fade_out * SR)); x[len(x) - k:] *= np.linspace(1, 0, k)[:, None]
    if i < 0:
        x = x[-i:]; i = 0
    j = min(len(buf), i + len(x))
    if j > i:
        buf[i:j] += x[:j - i]


def loudness(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True)
    s = r.stderr.split('Summary:')[-1]
    I = float(re.search(r'I:\s+(-?[0-9.]+) LUFS', s).group(1))
    tp = float(re.search(r'Peak:\s+(-?[0-9.inf]+) dBFS', s.split('True peak:')[-1]).group(1))
    lra = float(re.search(r'LRA:\s+(-?[0-9.]+) LU', s).group(1))
    return I, tp, lra


def master(mix_path, out_path, target=-14.6, ceiling=-2.0):
    I, tp, _ = loudness(mix_path)
    gain = target - I
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mix_path, '-af',
                    f'volume={gain:.2f}dB,aresample=192000,alimiter=limit={db(ceiling):.4f}:attack=1:release=60:level=disabled,aresample=48000',
                    '-c:a', 'pcm_s24le', out_path], check=True)
    I2, tp2, lra2 = loudness(out_path)
    return {'input_I': I, 'input_TP': tp, 'gain_db': round(gain, 2), 'I': I2, 'TP': tp2, 'LRA': lra2}


def mix(spec, out_dir):
    D = spec['duration']; n = int(D * SR)
    st = {k: np.zeros((n, 2), np.float32) for k in ('dialogue', 'music', 'sfx', 'ambience')}
    for a in spec.get('ambience', []):
        x = load(os.path.join(CE, a['src']))
        reps = int(np.ceil((a.get('to', D) - a.get('from', 0)) * SR / len(x))) + 1
        x = np.tile(x, (reps, 1))
        place(st['ambience'], x, a.get('from', 0), a.get('gain', -12), a.get('fade_in', 0.1), a.get('fade_out', 0.3), a.get('to', D) - a.get('from', 0))
    for s in spec.get('sfx', []):
        x = load(os.path.join(CE, s['src']))
        place(st['sfx'], x, s['at'], s.get('gain', -6), s.get('fade_in', 0), s.get('fade_out', 0.02), s.get('dur'))
    for L in spec.get('lines', []):
        x = load(os.path.join(CE, L['wav']))
        # trim leading/trailing silence so 'at' means the first syllable
        lv = np.abs(x).max(1); idx = np.where(lv > db(-42))[0]
        if len(idx):
            x = x[max(0, idx[0] - int(0.02 * SR)): idx[-1] + int(0.08 * SR)]
        x = x / (np.abs(x).max() + 1e-9) * db(-6)
        x = phone_voice(x, L.get('space', 'room'), L.get('distance', 'near'))
        if L.get('rate') and L['rate'] != 1.0:
            tmp = os.path.join(out_dir, f"_rate_{L['id']}.wav"); write(tmp, x)
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-af', f"atempo={L['rate']}", tmp + '.r.wav'], check=True)
            x = load(tmp + '.r.wav')
        L['_dur'] = len(x) / SR
        place(st['dialogue'], x, L['at'], L.get('gain', 0), 0.005, 0.03)
    m = spec.get('music')
    if m:
        x = load(os.path.join(CE, m['src']))
        tmp = np.zeros((n, 2), np.float32)
        place(tmp, x[int(m.get('offset', 0) * SR):], m.get('at', 0), m.get('gain', -16), m.get('fade_in', 0.05), 0)
        for seg in m.get('levels', []):   # [from, to, db, ramp]
            a_, b_, g_, r_ = seg[0], seg[1], seg[2], (seg[3] if len(seg) > 3 else 0.2)
            t = np.arange(n) / SR
            w = np.clip(np.minimum((t - a_) / r_ + 0.5, (b_ - t) / r_ + 0.5), 0, 1)
            tmp *= ((1 - w) + w * db(g_))[:, None]
        voice = np.abs(st['dialogue']).max(1)
        hop = int(0.01 * SR)
        act = np.array([voice[i:i + hop].max() > db(-38) for i in range(0, n, hop)], np.float32)
        g = np.zeros_like(act); cur = 0.0
        for i, a_ in enumerate(act):
            k = 0.01 / (0.04 if a_ > cur else 0.4); cur += (a_ - cur) * min(1, k); g[i] = cur
        g = np.repeat(g, hop)[:n]
        tmp *= (1 - g * (1 - db(m.get('duck', -9))))[:, None]
        fo = int(m.get('fade_out', 0.8) * SR); end_i = int(min(D, m.get('to', D)) * SR)
        tmp[max(0, end_i - fo):end_i] *= np.linspace(1, 0, end_i - max(0, end_i - fo))[:, None]; tmp[end_i:] = 0
        st['music'] = tmp
    os.makedirs(os.path.join(out_dir, 'stems'), exist_ok=True)
    for k, v in st.items():
        write(os.path.join(out_dir, 'stems', f"{spec['id']}_{k}.wav"), v)
    mixd = sum(st.values())
    peak = float(np.abs(mixd).max())
    if peak > 0.95:
        mixd = np.tanh(mixd / 0.95) * 0.95
    mix_path = os.path.join(out_dir, 'mix.wav'); write(mix_path, mixd)
    vact = np.abs(st['dialogue']).max(1) > db(-40)
    rms = lambda a: float(20 * np.log10(np.sqrt(np.mean(a ** 2)) + 1e-9))
    vm = {'voice_rms_db': round(rms(st['dialogue'][vact]), 1) if vact.any() else None,
          'music_under_voice_db': round(rms(st['music'][vact]), 1) if vact.any() else None}
    master_path = os.path.join(out_dir, 'master.wav')
    lv = master(mix_path, master_path)
    lines = [{'id': L['id'], 'text': L.get('text', ''), 'at': L['at'], 'dur': round(L['_dur'], 3)} for L in spec.get('lines', [])]
    return {'mix': mix_path, 'master': master_path, 'voice_vs_music': vm, 'loudness': lv, 'lines': lines}


if __name__ == '__main__':
    import sys
    sp = json.load(open(sys.argv[1]))
    print(json.dumps(mix(sp, sys.argv[2]), indent=1))
