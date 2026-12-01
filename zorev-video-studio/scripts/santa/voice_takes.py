"""Every line of the Secret Santa series in several Chatterbox takes (MIT, CPU).

  .tools/voice/venv/bin/python scripts/santa/voice_takes.py public/santa/series.json [--seeds 1,2,3] [--only ep1-3,ep2-1]

Each character keeps one timbre all series long: their Kokoro voice (Apache-2.0,
public/santa/voices/refs/<voice>.wav) is the Chatterbox reference. Per line,
`ex` (exaggeration) and `cfg` set the delivery. Writes
public/santa/voices/takes/<line>_s<seed>.wav (skips takes that exist).
"""
import argparse
import json
import os

import torch
import torchaudio as ta
from chatterbox.tts import ChatterboxTTS

ap = argparse.ArgumentParser()
ap.add_argument("spec")
ap.add_argument("--seeds", default="1,2,3")
ap.add_argument("--only", default="")
a = ap.parse_args()
spec = json.load(open(a.spec))
seeds = [int(s) for s in a.seeds.split(",")]
only = set(filter(None, a.only.split(",")))
out = "public/santa/voices/takes"
os.makedirs(out, exist_ok=True)

torch.set_num_threads(4)
model = ChatterboxTTS.from_pretrained(device="cpu")
by_voice = {}
for ep in spec["episodes"]:
    for ln in ep["lines"]:
        if not only or ln["id"] in only:
            by_voice.setdefault(spec["cast"][ln["who"]]["voice"], []).append(ln)
for voice, lines in by_voice.items():
    model.prepare_conditionals(f"public/santa/voices/refs/{voice}.wav", exaggeration=0.5)
    for ln in lines:
        for s in seeds:
            path = f"{out}/{ln['id']}_s{s}.wav"
            if os.path.exists(path):
                continue
            torch.manual_seed(s)
            wav = model.generate(ln["text"], exaggeration=ln["ex"], cfg_weight=ln["cfg"], temperature=0.8)
            ta.save(path, wav, model.sr)
            print(f"{path}: {wav.shape[-1] / model.sr:.2f}s  ({voice}) {ln['text']}", flush=True)
print("VOICE-TAKES-DONE")
