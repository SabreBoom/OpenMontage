#!/usr/bin/env python3
"""ZOREV creative engine — technical QA for finished ads (adapted from the V3 QA script).
usage: qa.py specs/hearth.json out/ZOREV-HEARTH-ORIGINAL.mp4 [...pairs]   -> build/qa_<id>.json, build/qa_<id>.jpg
Checks: container/stream specs, faststart, duration window, loudness + true peak, black frames, frozen video,
long silences, sample clipping, Whisper transcript vs script, and a frame sheet with the safe zone drawn on it."""
import json, re, subprocess, sys, os, io
import numpy as np
from PIL import Image, ImageDraw

ROOT = '/home/user/ce'


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(f):
    j = json.loads(sh(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', f]).stdout)
    v = [s for s in j['streams'] if s['codec_type'] == 'video'][0]
    a = [s for s in j['streams'] if s['codec_type'] == 'audio']
    return j, v, (a[0] if a else None)


def faststart(f):
    with open(f, 'rb') as fh:
        data = fh.read(4 * 1024 * 1024)
    i, order = 0, []
    while i + 8 <= len(data):
        size = int.from_bytes(data[i:i + 4], 'big'); typ = data[i + 4:i + 8].decode('latin1')
        order.append(typ)
        if size < 8: break
        i += size
        if typ in ('moov', 'mdat'): break
    return 'moov' in order and (('mdat' not in order) or order.index('moov') < order.index('mdat'))


def loud(f):
    r = sh(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-map', '0:a:0', '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    s = r.stderr.split('Summary:')[-1]
    I = float(re.search(r'I:\s+(-?[0-9.]+) LUFS', s).group(1))
    tp = float(re.search(r'Peak:\s+(-?[0-9.inf]+) dBFS', s.split('True peak:')[-1]).group(1))
    lra = float(re.search(r'LRA:\s+(-?[0-9.]+) LU', s).group(1))
    return I, tp, lra


def detect(f, vf=None, af=None):
    cmd = ['ffmpeg', '-hide_banner', '-nostats', '-i', f]
    cmd += (['-vf', vf, '-an'] if vf else ['-af', af, '-vn'])
    cmd += ['-f', 'null', '-']
    return sh(cmd).stderr


def clipped_samples(f):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '2', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    return int((np.abs(x) >= 0.999).sum()), float(20 * np.log10(np.abs(x).max() + 1e-12))


def transcript(f):
    from faster_whisper import WhisperModel
    m = WhisperModel('small.en', device='cpu', compute_type='int8', cpu_threads=2)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout
    audio = np.frombuffer(raw, np.float32).copy()          # decode with ffmpeg: avoids PyAV version issues
    segs, _ = m.transcribe(audio, language='en', word_timestamps=False)
    return [(round(s.start, 2), round(s.end, 2), s.text.strip()) for s in segs]


def norm(t):
    t = t.lower().replace('1 a.m.', 'one in the morning').replace('20', 'twenty').replace('1', 'one')
    return re.findall(r"[a-z']+", t)


def sheet(f, out, ts, W=270):
    tiles = []
    for t in ts:
        png = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', f, '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'],
                             capture_output=True).stdout
        im = Image.open(io.BytesIO(png)).convert('RGB')
        d = ImageDraw.Draw(im)
        d.rectangle([120, 270, 960, 1248], outline=(0, 255, 140), width=4)   # critical-content safe zone
        d.rectangle([960, 1248, 1080, 1920], outline=(255, 60, 90), width=4)  # keep lower-right clear
        im = im.resize((W, int(W * 1920 / 1080)))
        ImageDraw.Draw(im).text((4, 4), f'{t:.2f}s', fill=(255, 230, 0))
        tiles.append(im)
    cols = 6; rows = (len(tiles) + cols - 1) // cols
    sh_ = Image.new('RGB', (W * cols, tiles[0].height * rows), (14, 14, 14))
    for i, im in enumerate(tiles):
        sh_.paste(im, ((i % cols) * W, (i // cols) * im.height))
    sh_.save(out, quality=78)


def qa(spec_path, f):
    variant = None
    if '#' in spec_path:
        spec_path, variant = spec_path.split('#', 1)
    spec = json.load(open(spec_path))
    if variant:
        sys.path.insert(0, os.path.join(ROOT, 'engine'))
        from build_ad import apply_variant
        spec = apply_variant(spec, variant)
    spec['id'] = os.path.splitext(os.path.basename(f))[0]
    j, v, a = probe(f)
    dur = float(j['format']['duration'])
    res = {'id': spec['id'], 'file': os.path.basename(f), 'size_mb': round(os.path.getsize(f) / 1e6, 2), 'duration_s': round(dur, 3)}
    res['video'] = {'codec': v['codec_name'], 'profile': v.get('profile'), 'w': v['width'], 'h': v['height'], 'pix_fmt': v['pix_fmt'],
                    'r_frame_rate': v['r_frame_rate'], 'avg_frame_rate': v['avg_frame_rate'], 'nb_frames': v.get('nb_frames'),
                    'color': [v.get('color_primaries'), v.get('color_transfer'), v.get('color_space')]}
    res['audio'] = None if not a else {'codec': a['codec_name'], 'sample_rate': a['sample_rate'], 'channels': a['channels'],
                                       'bit_rate': a.get('bit_rate')}
    res['faststart'] = faststart(f)
    I, tp, lra = loud(f)
    res['loudness'] = {'I_LUFS': I, 'TP_dBTP': tp, 'LRA': lra}
    blk = re.findall(r'black_start:([0-9.]+) black_end:([0-9.]+)', detect(f, vf='blackdetect=d=0.2:pix_th=0.05'))
    res['black_segments'] = [(float(s), float(e)) for s, e in blk]
    frz = re.findall(r'freeze_start: ([0-9.]+)[\s\S]*?freeze_end: ([0-9.]+)', detect(f, vf='freezedetect=n=0.0008:d=1.2'))
    res['frozen_segments'] = [(float(s), float(e)) for s, e in frz]
    sil = re.findall(r'silence_start: ([0-9.]+)[\s\S]*?silence_end: ([0-9.]+)', detect(f, af='silencedetect=n=-50dB:d=1.5'))
    res['silences'] = [(float(s), float(e)) for s, e in sil]
    res['clipped_samples'], res['sample_peak_dBFS'] = clipped_samples(f)
    tr = transcript(f)
    res['transcript'] = tr
    heard = sum((norm(t[2]) for t in tr), [])
    want = sum((norm(l['text']) for l in spec['lines'] if l.get('text')), [])
    hit = sum(1 for w in want if w in heard)
    res['script_word_recall'] = round(hit / max(1, len(want)), 3)
    checks = {
        'size_1080x1920': (v['width'], v['height']) == (1080, 1920),
        'h264': v['codec_name'] == 'h264',
        'yuv420p': v['pix_fmt'] == 'yuv420p',
        'cfr_30': v['r_frame_rate'] == '30/1' and v['avg_frame_rate'] == '30/1',
        'aac_48k_stereo': bool(a) and a['codec_name'] == 'aac' and a['sample_rate'] == '48000' and a['channels'] == 2,
        'faststart': res['faststart'],
        'duration_in_window': spec.get('qa_min', 11.5) <= dur <= spec.get('qa_max', 18.5),
        'loudness_-16_-14': -16.0 <= I <= -14.0,
        'true_peak_le_-1': tp <= -1.0,
        'no_black_frames': not res['black_segments'],
        'no_frozen_video': not res['frozen_segments'],
        'no_long_silence': not res['silences'],
        'no_clipping': res['clipped_samples'] == 0,
        'script_heard': res['script_word_recall'] >= 0.85,
    }
    res['checks'] = checks
    res['pass'] = all(checks.values())
    ts = [0.1, 0.5, 1.0, 1.5, 2.0, 3.0] + [round(x, 2) for x in np.linspace(4.0, dur - 0.3, 12)]
    sheet(f, f"{ROOT}/build/qa_{spec['id']}.jpg", ts)
    return res


if __name__ == '__main__':
    out = []
    args = sys.argv[1:]
    for i in range(0, len(args), 2):
        r = qa(args[i], args[i + 1])
        out.append(r)
        print(json.dumps({k: r[k] for k in ('file', 'duration_s', 'loudness', 'checks', 'pass', 'script_word_recall')}, indent=1), flush=True)
    for r in out:
        json.dump([r], open(f"{ROOT}/build/qa_{r['id']}.json", 'w'), indent=1)
