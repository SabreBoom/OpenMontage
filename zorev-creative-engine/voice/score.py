#!/usr/bin/env python3
"""ZOREV creative engine — objective voice audition scores (a stand-in for ears, not a replacement).
  * transcript accuracy (faster-whisper small.en) against the intended text
  * UTMOS-22 strong (SpeechMOS) predicted naturalness, 1-5
  * pitch movement (semitone range of voiced frames) and speaking rate
usage: python3 score.py audition_dir lines.json OUT.json
lines.json: {"<file stem>": "<intended text>", ...}
"""
import json, os, re, sys, glob
import numpy as np, librosa, torch
torch.set_num_threads(int(os.environ.get('SCORE_THREADS', '2')))
from faster_whisper import WhisperModel

d, lines, outp = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
asr = WhisperModel('small.en', device='cpu', compute_type='int8')
try:
    mos = torch.hub.load('tarepan/SpeechMOS:v1.2.0', 'utmos22_strong', trust_repo=True)
except Exception as e:
    print('UTMOS unavailable:', e); mos = None
norm = lambda s: re.findall(r"[a-z']+", s.lower())
res = {}
for f in sorted(glob.glob(os.path.join(d, '*.wav'))):
    stem = os.path.basename(f)[:-4]
    text = lines.get(stem) or lines.get(stem.split('__')[-1]) or ''
    y, sr = librosa.load(f, sr=16000)
    segs, _ = asr.transcribe(y.astype(np.float32), language='en', beam_size=5)   # array input: avoids PyAV version issues
    heard = ' '.join(s.text.strip() for s in segs)
    want = norm(re.sub(r'\[[a-z ]+\]', ' ', text)); got = norm(heard)
    recall = sum(1 for w in want if w in got) / max(1, len(want))
    f0, vflag, _ = librosa.pyin(y, fmin=70, fmax=400, sr=16000, frame_length=1024)
    v = f0[vflag & ~np.isnan(f0)] if f0 is not None else np.array([])
    st = float(12 * np.log2(np.percentile(v, 95) / np.percentile(v, 5))) if len(v) > 10 else 0.0
    m = float(mos(torch.from_numpy(y).unsqueeze(0), 16000).item()) if mos is not None else None
    dur = len(y) / 16000
    res[stem] = {'heard': heard, 'recall': round(recall, 2), 'utmos': None if m is None else round(m, 2), 'pitch_range_st': round(st, 1),
                 'dur_s': round(dur, 2), 'words_per_s': round(len(want) / max(dur, 0.1), 2)}
    print(stem, res[stem], flush=True)
json.dump(res, open(outp, 'w'), indent=1)
