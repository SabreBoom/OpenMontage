#!/usr/bin/env python3
"""ZOREV creative engine — Chatterbox Turbo / Nano on CPU (MIT). Every output keeps Resemble's Perth watermark.
Voices come only from reference clips we have rights to (our own Qwen3-TTS designed voices, or CC0 donations).
usage: python3 tts_chatterbox.py jobs.json OUT_DIR
jobs.json: {"nano": false, "lines": [{"id": "a1", "text": "Wait... [chuckle] that's a lamp?", "ref": "ref_maya.wav", "seed": 3}]}
"""
import json, os, sys, time
import torch, torchaudio as ta
from chatterbox.tts_turbo import ChatterboxTurboTTS

torch.set_num_threads(os.cpu_count() or 4)
job = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
t0 = time.time()
model = ChatterboxTurboTTS.from_pretrained(device='cpu')   # chatterbox-tts ships Turbo, original and multilingual; no 'Nano' build
print('loaded turbo', round(time.time() - t0, 1), 's', flush=True)
for L in job['lines']:
    path = os.path.join(out, f"{L['id']}.wav")
    if os.path.exists(path) and not job.get('overwrite'):
        continue
    torch.manual_seed(L.get('seed', 3))
    t1 = time.time()
    wav = model.generate(L['text'], audio_prompt_path=L['ref'])
    ta.save(path, wav, model.sr)
    print(L['id'], round(time.time() - t1, 1), 's', round(wav.shape[-1] / model.sr, 2), 's audio', flush=True)
