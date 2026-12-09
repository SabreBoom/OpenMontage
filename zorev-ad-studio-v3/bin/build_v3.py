#!/usr/bin/env python3
"""ZOREV ad studio V3 builder: spec -> prepared media + voice timing + captions + 6-stem audio mix + Remotion props (+ render, master).

usage:
  build_v3.py specs/hearth.json                          # prepare, mix, write props/SRT/manifest (no render)
  build_v3.py specs/hearth.json --render preview [--safe] # half-scale review render
  build_v3.py specs/hearth.json --render final            # full render + loudness master -> out/ZOREV-<ID>-V3-FINAL.mp4
  build_v3.py specs/hearth.json --remaster                # re-master + re-mux an existing final raw render

Time expressions: a number (s) or "<lineid>.s|e[+-x]", "<shotid>.from|to[+-x]", "end.from[+-x]".
Lines: "at" (absolute) or "after": <line id> + "gap" (negative = overlap). Lines may not refer to shots.
Every shot carries an asset class (AUTHENTIC_PRODUCT_MOTION, LICENSED_HUMAN_MOTION, GENERATED_STILL, GENERATED_MOTION,
COMPOSITED_STILL, ANIMATED_STILL, GRAPHIC_ASSET) that goes to the manifest.
"""
import hashlib, json, os, re, subprocess, sys
import numpy as np

ROOT = '/home/user/v3'
RP = os.environ.get('ZOREV_RP', '/tmp/rp3')
SR = 48000
FPS = 30
LABEL = 'INTERNAL PREVIEW — NOT CLEARED FOR PAID ADVERTISING'


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise SystemExit(f"FAILED: {' '.join(map(str, cmd))[:400]}\n{r.stdout[-1500:]}\n{r.stderr[-2500:]}")
    return r


def load(path, filt=None):
    cmd = ['ffmpeg', '-v', 'error', '-i', path]
    if filt:
        cmd += ['-af', filt]
    cmd += ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def write_wav(path, x, fmt='pcm_s24le'):
    x = np.clip(x, -1, 1).astype(np.float32)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', fmt, path],
                         stdin=subprocess.PIPE)
    p.stdin.write(x.tobytes()); p.stdin.close(); p.wait()


def db(g):
    return 10 ** (g / 20)


def trim_silence(x, thr_db=-42, pre=0.03, post=0.08):
    e = np.abs(x).max(1)
    win = int(0.01 * SR)
    env = np.convolve(e, np.ones(win) / win, 'same')
    idx = np.where(env > db(thr_db))[0]
    if not len(idx):
        return x
    a = max(0, idx[0] - int(pre * SR)); b = min(len(x), idx[-1] + int(post * SR))
    y = x[a:b].copy()
    f = int(0.006 * SR)
    y[:f] *= np.linspace(0, 1, f)[:, None]; y[-f:] *= np.linspace(1, 0, f)[:, None]
    return y


# voice chains (EQ + compression per role). Narration is a clean close VO; the two off-camera speakers sit in the room.
CHAIN = {
    'N': 'highpass=f=75,equalizer=f=180:t=q:w=1:g=1.2,equalizer=f=3400:t=q:w=1.1:g=1.8,equalizer=f=7500:t=q:w=1:g=-1.0,'
         'acompressor=threshold=-23dB:ratio=2.6:attack=6:release=110:makeup=2,aecho=0.88:0.18:14:0.04',
    'A': 'highpass=f=95,equalizer=f=2800:t=q:w=1.2:g=1.6,acompressor=threshold=-22dB:ratio=2.5:attack=6:release=90:makeup=2,'
         'aecho=0.85:0.3:21|37:0.1|0.06',
    'B': 'highpass=f=130,lowpass=f=8200,equalizer=f=2500:t=q:w=1.2:g=1.0,acompressor=threshold=-22dB:ratio=2.4:attack=6:release=90:makeup=1,'
         'aecho=0.8:0.5:31|57|83:0.16|0.11|0.07,volume=-1dB',
}


def loudness(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-map', '0:a:0', '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)
    s = r.stderr.split('Summary:')[-1]
    I = float(re.search(r'I:\s+(-?[0-9.]+) LUFS', s).group(1))
    lra = float(re.search(r'LRA:\s+(-?[0-9.]+) LU', s).group(1))
    tp = float(re.search(r'Peak:\s+(-?[0-9.inf]+) dBFS', s.split('True peak:')[-1]).group(1))
    return I, tp, lra


def master_audio(mix_wav, out_wav, target=-14.6, ceiling=-2.0):
    I, tp, lra = loudness(mix_wav)
    gain = target - I
    lim = db(ceiling)
    for _ in range(4):
        run(['ffmpeg', '-v', 'error', '-y', '-i', mix_wav, '-af',
             f'volume={gain:.2f}dB,aresample=192000,alimiter=limit={lim:.4f}:attack=2:release=60:level=0,aresample=48000',
             '-c:a', 'pcm_s24le', out_wav])
        I2, tp2, lra2 = loudness(out_wav)
        if abs(I2 - target) <= 0.25:
            break
        gain += target - I2
    return {'input_I': I, 'input_TP': tp, 'gain_db': round(gain, 2), 'I': I2, 'TP': tp2, 'LRA': lra2}


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'


class Spec:
    def __init__(self, path):
        self.s = json.load(open(path))
        self.id = self.s['id']
        self.work = f"{ROOT}/build/{self.id}"
        self.pub = f"{RP}/public/v3/{self.id}"
        os.makedirs(self.work, exist_ok=True); os.makedirs(self.pub, exist_ok=True)
        self.lines, self.shots, self.end_from = {}, {}, None

    def T(self, v):
        if isinstance(v, (int, float)):
            return float(v)
        m = re.match(r'^([a-z0-9_]+)\.(s|e|from|to)([+-][0-9.]+)?$', v.strip())
        if not m:
            raise SystemExit(f'bad time expr {v}')
        ref, kind, off = m.group(1), m.group(2), float(m.group(3) or 0)
        if ref == 'end':
            base = self.end_from
        elif kind in ('s', 'e'):
            L = self.lines[ref]; base = L['start'] if kind == 's' else L['end']
        else:
            S = self.shots[ref]; base = S['from'] if kind == 'from' else S['to']
        return base + off

    # ------------------------------------------------------------ voices
    def place_lines(self):
        prev = None
        for ln in self.s['lines']:
            x = load(f"{ROOT}/voice/lines/{ln['wav']}")
            x = trim_silence(x, ln.get('thr', -42))
            if ln.get('tempo'):
                tmp, out = f'{self.work}/_t_in.wav', f'{self.work}/_t_out.wav'
                write_wav(tmp, x); run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-af', f"atempo={ln['tempo']}", out]); x = load(out)
            tmp_in, tmp_out = f"{self.work}/_l.wav", f"{self.work}/line_{ln['id']}.wav"
            write_wav(tmp_in, x)
            run(['ffmpeg', '-v', 'error', '-y', '-i', tmp_in, '-af', CHAIN[ln['who']] + f",volume={ln.get('gain_db', 0)}dB", tmp_out])
            y = load(tmp_out)
            dur = len(x) / SR
            if 'at' in ln:
                start = self.T(ln['at'])
            else:
                after = self.lines[ln.get('after', prev)]
                start = after['end'] + ln.get('gap', 0.2)
            self.lines[ln['id']] = dict(ln, start=start, end=start + dur, audio=y)
            prev = ln['id']

    # ------------------------------------------------------------ shots
    def place_shots(self):
        try:
            self.end_from = self.T(self.s['end']['from'])
        except (KeyError, TypeError):
            self.end_from = None
        prev_to = 0.0
        for sh in self.s['shots']:
            f = self.T(sh['from']) if 'from' in sh else prev_to
            self.shots[sh['id']] = dict(sh, **{'from': f, 'to': f})
            self.shots[sh['id']]['to'] = self.T(sh['to'])
            prev_to = self.shots[sh['id']]['to']
        self.end_from = self.T(self.s['end']['from'])
        self.duration = self.T(self.s['duration'])

    def prep_image(self, src, name, keep_alpha=False):
        srcp = src if src.startswith('/') else f"{ROOT}/{src}"
        ext = 'png' if keep_alpha else 'jpg'
        out = f"{self.pub}/{name}.{ext}"
        if keep_alpha:
            run(['ffmpeg', '-v', 'error', '-y', '-i', srcp, '-vf', "scale='min(2160,iw)':-2:flags=lanczos", out])
        else:
            run(['ffmpeg', '-v', 'error', '-y', '-i', srcp, '-vf', "scale='min(2160,iw)':-2:flags=lanczos", '-q:v', '2', out])
        return f"v3/{self.id}/{name}.{ext}"

    def prep_video(self, sh, final):
        src = f"{ROOT}/{sh['src']}"
        out = f"{self.pub}/{sh['id']}.mp4"
        rate = sh.get('rate', 1.0)
        need = (sh['to'] - sh['from']) * rate + 0.6
        key = hashlib.md5(json.dumps([src, sh.get('in', 0), round(need, 2), sh.get('cropx'), sh.get('crop'), sh.get('vf'), final]).encode()).hexdigest()
        if os.path.exists(out) and os.path.exists(out + '.key') and open(out + '.key').read() == key:
            return f"v3/{self.id}/{sh['id']}.mp4"
        probe = json.loads(run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'json', src]).stdout)
        w, h = probe['streams'][0]['width'], probe['streams'][0]['height']
        vf = []
        if sh.get('crop'):  # [cx, cy, height_fraction] -> 9:16 window centred at (cx, cy) of the frame, height = frac * ih
            cx, cy, hf = sh['crop']
            ch = int(h * hf) // 2 * 2; cw = int(ch * 9 / 16) // 2 * 2
            x0 = int(min(max(0, cx * w - cw / 2), w - cw)); y0 = int(min(max(0, cy * h - ch / 2), h - ch))
            vf.append(f'crop={cw}:{ch}:{x0}:{y0}')
        elif w > h * 9 / 16 + 2:
            vf.append(f"crop=ih*9/16:ih:(iw-ih*9/16)*{sh.get('cropx', 0.5)}:0")
        vf.append('scale=1080:1920:flags=lanczos')
        vf.append('fps=30')
        vf.append('setsar=1')
        if sh.get('vf'):
            vf.append(sh['vf'])
        run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{sh.get('in', 0):.3f}", '-t', f'{need:.3f}', '-i', src, '-vf', ','.join(vf),
             '-an', '-c:v', 'libx264', '-preset', 'medium' if final else 'veryfast', '-crf', '14' if final else '20', '-g', '15',
             '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out])
        open(out + '.key', 'w').write(key)
        return f"v3/{self.id}/{sh['id']}.mp4"

    # ------------------------------------------------------------ captions
    def captions(self):
        cuts_end = self.end_from
        caps = []
        for ln in self.s['lines']:
            if ln.get('cap') is False:
                continue
            L = self.lines[ln['id']]
            text = ln.get('captext', ln['text'])
            if ln.get('join') and caps:
                c = caps[-1]; c['text'] = (c['text'] + ' ' + text).strip(); c['_end'] = L['end']; c['hi'] += ln.get('hi', [])
                continue
            caps.append({'_start': L['start'], '_end': L['end'], 'text': text, 'who': ln['who'], 'hi': list(ln.get('hi', [])),
                         'hold': ln.get('hold', 0.3)})
        out = []
        for i, c in enumerate(caps):
            a = c['_start'] - 0.05
            b = max(c['_end'] + c['hold'], a + 0.9)
            nxt = caps[i + 1]['_start'] - 0.06 if i + 1 < len(caps) else 1e9
            b = min(b, nxt, cuts_end)
            out.append({'from': round(a, 3), 'to': round(b, 3), 'text': c['text'], 'who': c['who'], 'hi': c['hi']})
        return out

    # ------------------------------------------------------------ audio (6 stems)
    def mix(self):
        n = int((self.duration + 0.5) * SR)
        st = {k: np.zeros((n, 2), np.float32) for k in ('narration', 'dialogue', 'music', 'ambience', 'product', 'sfx')}

        def put(buf, x, t, g=0.0):
            i = int(round(t * SR))
            if i >= n: return
            if i < 0: x = x[-i:]; i = 0
            x = x[: n - i] * db(g)
            buf[i:i + len(x)] += x

        for L in self.lines.values():
            put(st['narration' if L['who'] == 'N' else 'dialogue'], L['audio'], L['start'])
        for e in self.s.get('sfx', []):
            x = load(f"{ROOT}/{e['src']}", e.get('filt'))
            if e.get('in'):
                x = x[int(e['in'] * SR):]
            dur = self.T(e['to']) - self.T(e['at']) if e.get('to') else e.get('dur')
            if dur:
                x = x[: int(dur * SR)]
                fo = min(len(x), int(e.get('fade', 0.15) * SR)); x[-fo:] *= np.linspace(1, 0, fo)[:, None]
            if e.get('fade_in'):
                fi = min(len(x), int(e['fade_in'] * SR)); x[:fi] *= np.linspace(0, 1, fi)[:, None]
            put(st['product' if e.get('product') else 'sfx'], x, self.T(e['at']), e.get('gain_db', -12))
        for a in self.s.get('ambience', []):
            x = load(f"{ROOT}/{a['src']}", a.get('filt'))
            if a.get('in'):
                x = x[int(a['in'] * SR):]
            t0, t1 = self.T(a.get('from', 0)), self.T(a.get('to', self.duration))
            L = int((t1 - t0) * SR)
            reps = int(np.ceil(L / max(1, len(x))))
            x = np.concatenate([x] * reps)[:L]
            fi = min(L // 2, int(a.get('fade', 0.4) * SR)); x[:fi] *= np.linspace(0, 1, fi)[:, None]
            fo = min(L // 2, int(a.get('fade_out', a.get('fade', 0.4)) * SR)); x[-fo:] *= np.linspace(1, 0, fo)[:, None]
            put(st['product' if a.get('product') else 'ambience'], x, t0, a.get('gain_db', -30))
        m = self.s.get('music')
        if m:
            t0 = self.T(m.get('at', 0))
            off_s = m.get('offset', 0)
            if m.get('sync'):
                off_s = m['sync'][0] - (self.T(m['sync'][1]) - t0)
            off = int(max(0.0, off_s) * SR)
            filt = m.get('filt', 'highpass=f=35,equalizer=f=2800:t=q:w=1.4:g=-1.5')
            x = load(f"{ROOT}/{m['src']}", filt)[off:]
            L = n - int(t0 * SR)
            x = x[:L]
            if m.get('muffle_until') is not None:
                mh = m.get('muffle_hz', 700)
                lp = load(f"{ROOT}/{m['src']}", f"lowpass=f={mh},lowpass=f={mh},volume={m.get('muffle_db', 1)}dB")[off:][:len(x)]
                tm = self.T(m['muffle_until']) - t0
                k = np.clip((np.arange(len(x)) / SR - tm) / m.get('muffle_ramp', 0.12) + 0.5, 0, 1)[:, None]
                x = lp * (1 - k) + x * k
            env = np.ones(len(x), np.float32)
            tt = np.arange(len(x)) / SR
            for seg in m.get('levels', []):
                a_, b_, g = self.T(seg[0]) - t0, self.T(seg[1]) - t0, seg[2]; r = seg[3] if len(seg) > 3 else 0.3
                w = np.clip(np.minimum((tt - a_) / r + 0.5, (b_ - tt) / r + 0.5), 0, 1)
                env *= (1 - w) + w * db(g)
            fi, fo = int(m.get('fade_in', 0.3) * SR), int(m.get('fade_out', 1.5) * SR)
            env[:fi] *= np.linspace(0, 1, fi)
            end_i = int((self.duration - t0) * SR)
            if 0 < end_i <= len(env):
                env[end_i - fo:end_i] *= np.linspace(1, 0, fo); env[end_i:] = 0
            mtmp = np.zeros_like(st['music'])
            put(mtmp, x * env[:, None], t0, m.get('gain_db', -16))
            voice = st['narration'] + st['dialogue']
            lvl = np.abs(voice).max(1)
            hop = int(0.01 * SR)
            act = np.array([lvl[i:i + hop].max() > db(-40) for i in range(0, n, hop)], np.float32)
            g = np.zeros_like(act); cur = 0.0
            for i, a_ in enumerate(act):
                k = 0.01 / (0.04 if a_ > cur else 0.45)
                cur += (a_ - cur) * min(1, k); g[i] = cur
            g = np.repeat(g, hop)[:n]
            st['music'] += mtmp * (1 - g * (1 - db(m.get('duck_db', -9))))[:, None]
        os.makedirs(f"{self.work}/stems", exist_ok=True)
        D = int(self.duration * SR)
        for k, v in st.items():
            write_wav(f"{self.work}/stems/{self.id}_{k}.wav", v[:D])
        mixd = sum(st.values())[:D]
        peak = float(np.abs(mixd).max())
        if peak > 0.89:
            mixd = np.tanh(mixd / 0.89) * 0.89
        write_wav(f"{self.work}/mix.wav", mixd)
        write_wav(f"{self.pub}/mix.wav", mixd, 'pcm_s16le')
        # speech-vs-music check: music level under speech should sit well below the voice
        voice = (st['narration'] + st['dialogue'])[:D]
        vl = np.abs(voice).max(1) > db(-40)
        rms = lambda a: 20 * np.log10(np.sqrt(np.mean(a ** 2)) + 1e-9)
        self.vm = {'voice_rms_db': round(float(rms(voice[vl])), 1) if vl.any() else None,
                   'music_under_voice_db': round(float(rms(st['music'][:D][vl])), 1) if vl.any() else None}
        return f"v3/{self.id}/mix.wav"

    # ------------------------------------------------------------ props, SRT, manifest
    def props(self, final=False, safe=False):
        shots = []
        for sid, sh in self.shots.items():
            d = {'id': sid, 'kind': sh.get('kind', 'video'), 'from': round(sh['from'], 3), 'to': round(sh['to'], 3)}
            if d['kind'] == 'video':
                d['src'] = self.prep_video(sh, final); d['start'] = 0
            elif d['kind'] == 'image':
                d['src'] = self.prep_image(sh['src'], sid)
            elif d['kind'] == 'layers':
                d['layers'] = []
                for j, L in enumerate(sh['layers']):
                    LL = {k: v for k, v in L.items() if k != 'src'}
                    LL['src'] = self.prep_image(L['src'], f"{sid}_L{j}", keep_alpha=L['src'].endswith('.png'))
                    d['layers'].append(LL)
            for k in ('zoom', 'focus', 'rot', 'origin', 'grade', 'gradeTo', 'color', 'inFx', 'inDur', 'outFx', 'outDur', 'tint', 'tintOp', 'rate'):
                if k in sh:
                    d[k] = sh[k]
            shots.append(d)
        T = lambda o, keys: {k: (self.T(v) if k in keys else v) for k, v in o.items()}
        e = dict(self.s['end']); e['from'] = round(self.end_from, 3)
        e['bg'] = self.prep_image(e['bg'], 'end_bg')
        e['product'] = self.prep_image(e['product'], 'end_product', keep_alpha=True)
        caps = self.captions()
        p = {'id': self.id, 'duration': round(self.duration, 3), 'theme': self.s['theme'], 'shots': shots, 'captions': caps,
             'hooks': [T(h, ('from', 'to')) for h in self.s.get('hooks', [])],
             'chips': [T(c, ('from', 'to')) for c in self.s.get('chips', [])],
             'flashes': [dict(f, at=self.T(f['at'])) for f in self.s.get('flashes', [])],
             'end': e, 'audio': self.mix(), 'safeOverlay': safe}
        if self.s.get('tag'):
            p['tag'] = T(self.s['tag'], ('from', 'to'))
        if self.s.get('rights_unresolved') or '--label' in sys.argv:
            p['watermark'] = LABEL
        os.makedirs(f"{RP}/props/v3", exist_ok=True)
        path = f"{RP}/props/v3/{self.id}.json"
        json.dump(p, open(path, 'w'), indent=1, ensure_ascii=False)
        json.dump(p, open(f"{self.work}/remotion_props.json", 'w'), indent=1, ensure_ascii=False)
        names = self.s.get('speakers', {'N': 'NARRATOR', 'A': 'A', 'B': 'B'})
        with open(f"{self.work}/ZOREV-{self.id.upper()}-V3.srt", 'w') as fh:
            for i, c in enumerate(caps, 1):
                fh.write(f"{i}\n{srt_time(c['from'])} --> {srt_time(c['to'])}\n{names.get(c['who'], c['who'])}: {c['text']}\n\n")
        man = {'id': self.id, 'duration_s': p['duration'], 'frames': round(p['duration'] * FPS), 'fps': FPS, 'size': [1080, 1920],
               'internal_preview_label': p.get('watermark'), 'voice_vs_music': self.vm, 'shots': [], 'lines': []}
        for sid, sh in self.shots.items():
            man['shots'].append({'id': sid, 'start_s': round(sh['from'], 3), 'end_s': round(sh['to'], 3), 'start_frame': round(sh['from'] * FPS),
                                 'end_frame': round(sh['to'] * FPS), 'kind': sh.get('kind', 'video'),
                                 'source': sh.get('src') or [L['src'] for L in sh.get('layers', [])] or sh.get('color'),
                                 'source_in_s': sh.get('in', 0), 'rate': sh.get('rate', 1), 'crop': sh.get('crop') or sh.get('cropx'),
                                 'asset_class': sh.get('class'), 'license': sh.get('license'), 'note': sh.get('note', '')})
        for lid, L in self.lines.items():
            man['lines'].append({'id': lid, 'speaker': names.get(L['who'], L['who']), 'voice': L.get('voice'), 'text': L['text'],
                                 'start_s': round(L['start'], 3), 'end_s': round(L['end'], 3), 'source_wav': L['wav']})
        man.update(captions=caps, hooks=p['hooks'], chips=p['chips'], flashes=p['flashes'], music=self.s.get('music'), sfx=self.s.get('sfx'),
                   ambience=self.s.get('ambience'), end=e, tag=p.get('tag'))
        json.dump(man, open(f"{self.work}/timeline_manifest.json", 'w'), indent=1, ensure_ascii=False)
        return path


def render(spec_id, props, mode):
    out_dir = f"{ROOT}/renders"; os.makedirs(out_dir, exist_ok=True)
    run(['cp', '-r', f'{ROOT}/remotion/src/.', f'{RP}/src/'])
    raw = f"{out_dir}/{spec_id}_{mode}_raw.mp4"
    conc = os.environ.get('ZOREV_CONCURRENCY', subprocess.run(['nproc'], capture_output=True, text=True).stdout.strip())
    cmd = ['npx', 'remotion', 'render', 'src/index.ts', 'ZorevV3', raw, f'--props={props}', '--codec=h264', '--audio-codec=aac',
           '--audio-bitrate=320k', '--pixel-format=yuv420p', f'--concurrency={conc}', '--timeout=180000', '--log=error']
    cmd += ['--scale=0.5', '--crf=26'] if mode == 'preview' else ['--crf=12']
    r = subprocess.run(cmd, cwd=RP, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    return raw


def finalize(sp, raw):
    master = f"{sp.work}/master.wav"
    lv = master_audio(f"{sp.work}/mix.wav", master)
    out = f"{ROOT}/out/ZOREV-{sp.id.upper()}-V3-FINAL.mp4"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-i', master, '-map', '0:v:0', '-map', '1:a:0',
         '-c:v', 'libx264', '-profile:v', 'high', '-level:v', '4.1', '-preset', 'slow', '-crf', '18', '-maxrate', '16M', '-bufsize', '32M',
         '-pix_fmt', 'yuv420p', '-r', '30', '-fps_mode', 'cfr', '-g', '60', '-bf', '2',
         '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
         '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-ac', '2', '-shortest', '-movflags', '+faststart', out])
    I, tp, lra = loudness(out)
    lv.update(final_I=I, final_TP=tp, final_LRA=lra)
    json.dump(lv, open(f"{sp.work}/loudness.json", 'w'), indent=1)
    return out, lv


if __name__ == '__main__':
    sp = Spec(sys.argv[1])
    if '--remaster' in sys.argv:
        print('final', *finalize(sp, f"{ROOT}/renders/{sp.id}_final_raw.mp4"), flush=True)
        sys.exit(0)
    if '--remix' in sys.argv:  # audio-only change: rebuild mix, stems, props, SRT and manifest (final clips, cached) and re-master onto the existing final render
        sp.place_lines(); sp.place_shots()
        props = sp.props(final=True)
        print('props', props, 'duration', round(sp.duration, 2), 'voice/music', sp.vm, flush=True)
        print('final', *finalize(sp, f"{ROOT}/renders/{sp.id}_final_raw.mp4"), flush=True)
        sys.exit(0)
    sp.place_lines(); sp.place_shots()
    mode = sys.argv[sys.argv.index('--render') + 1] if '--render' in sys.argv else None
    props = sp.props(final=(mode == 'final'), safe='--safe' in sys.argv)
    print('props', props, 'duration', round(sp.duration, 2), 'voice/music', sp.vm, flush=True)
    for lid, L in sp.lines.items():
        print(f"  {lid:5} {L['who']} {L['start']:6.2f}-{L['end']:6.2f}  {L['text']}")
    for sid, S in sp.shots.items():
        print(f"  {sid:5} {S['from']:6.2f}-{S['to']:6.2f}  {S.get('src') or S.get('kind')} in={S.get('in', 0)}")
    if mode:
        raw = render(sp.id, props, mode)
        print('render', raw, flush=True)
        if mode == 'final':
            print('final', *finalize(sp, raw), flush=True)
