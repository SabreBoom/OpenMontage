#!/usr/bin/env python3
"""ZOREV creative engine — Qwen3-TTS on CPU (Apache-2.0).
Modes:
  design  : Qwen3-TTS-12Hz-1.7B-VoiceDesign, voice described in words + delivery instruction per line
  custom  : Qwen3-TTS-12Hz-{0.6B,1.7B}-CustomVoice, built-in speaker + optional instruction
usage: python3 tts_qwen.py jobs.json OUT_DIR
jobs.json: {"mode": "design", "model": "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
            "lines": [{"id": "a1", "text": "...", "voice": "<voice description>", "style": "<delivery>", "seed": 7}]}
For custom mode each line has "speaker" (e.g. "Aiden") and optional "style".
Each line is generated on its own (short single-line requests keep pacing natural).
"""
import json, os, sys, time
import torch
import soundfile as sf
from qwen_tts import Qwen3TTSModel

torch.set_num_threads(os.cpu_count() or 4)
job = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
t0 = time.time()
model = Qwen3TTSModel.from_pretrained(job['model'], device_map='cpu', dtype=torch.float32, attn_implementation='sdpa')
print('loaded', job['model'], round(time.time() - t0, 1), 's', flush=True)
for L in job['lines']:
    path = os.path.join(out, f"{L['id']}.wav")
    if os.path.exists(path) and not job.get('overwrite'):
        continue
    torch.manual_seed(L.get('seed', 7))
    t1 = time.time()
    if job['mode'] == 'design':
        instruct = (L['voice'] + ' ' + L.get('style', '')).strip()
        wavs, sr = model.generate_voice_design(text=L['text'], language='English', instruct=instruct)
    else:
        kw = dict(text=L['text'], language='English', speaker=L['speaker'])
        if L.get('style'):
            kw['instruct'] = L['style']
        wavs, sr = model.generate_custom_voice(**kw)
    sf.write(path, wavs[0], sr)
    print(L['id'], round(time.time() - t1, 1), 's', round(len(wavs[0]) / sr, 2), 's audio', flush=True)
