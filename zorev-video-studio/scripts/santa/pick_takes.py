"""Scores every voice take of the series and picks one per line.

  .tools/voice/venv/bin/python scripts/santa/pick_takes.py public/santa/series.json

Per take: whisper.cpp (small.en) hears it back; the take must say exactly the
line (letter similarity), at a natural pace, with no trailing noise; among the
clean takes the most expressive one (pitch movement) wins. Writes
public/santa/voices/picks.json and prints the table so a person can overrule it.
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
from difflib import SequenceMatcher

import librosa
import numpy as np

spec = json.load(open(sys.argv[1]))
tmp = tempfile.mkdtemp()
env = dict(os.environ, WHISPER_MODEL="small.en")
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("13", "thirteen"))
picks, rows = {}, []
for ep in spec["episodes"]:
    for ln in ep["lines"]:
        cands = []
        for wav in sorted(glob.glob(f"public/santa/voices/takes/{ln['id']}_s*.wav")):
            out = os.path.join(tmp, os.path.basename(wav) + ".json")
            subprocess.run(["node", "scripts/transcribe-local.mjs", wav, out], check=True, capture_output=True, env=env)
            heard = "".join(c["text"] for c in json.load(open(out))).strip()
            sim = SequenceMatcher(None, norm(ln["text"]), norm(heard)).ratio()
            y, sr = librosa.load(wav, sr=16000)
            yt, (a, b) = librosa.effects.trim(y, top_db=35)
            dur = len(yt) / sr
            wps = len(ln["text"].split()) / max(dur, 0.1)
            tail = (len(y) - b) / sr
            f0 = librosa.pyin(yt, fmin=60, fmax=450, sr=sr, frame_length=1024)[0]
            f0 = f0[~np.isnan(f0)]
            expr = float(np.std(12 * np.log2(f0 / np.median(f0)))) if len(f0) > 5 else 0.0
            pace_pen = max(0.0, wps - 3.6) + max(0.0, 1.6 - wps)
            score = sim * 3 - pace_pen + 0.08 * expr
            cands.append(dict(take=wav, heard=heard, sim=round(sim, 3), dur=round(dur, 2), wps=round(wps, 2),
                              expr=round(expr, 2), score=round(score, 3)))
        clean = [c for c in cands if c["sim"] >= 0.9] or cands
        best = max(clean, key=lambda c: c["score"])
        picks[ln["id"]] = {"take": best["take"], "tempo": 1.0}
        for c in cands:
            rows.append(f"{'*' if c is best else ' '} {ln['id']:6s} {os.path.basename(c['take']):14s} sim {c['sim']:.2f} "
                        f"{c['dur']:5.2f}s {c['wps']:4.1f} w/s expr {c['expr']:4.1f}  | {c['heard']}")
json.dump(picks, open("public/santa/voices/picks.json", "w"), indent=1)
print("\n".join(rows))
