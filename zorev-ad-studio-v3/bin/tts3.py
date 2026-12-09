"""Kokoro-82M (Apache-2.0) line renderer, American + British pipelines, voice blends.
usage: tts3.py lines.json outdir   (line: {id, voice, speed?, text, force?})"""
import json, sys, os, numpy as np, soundfile as sf
from kokoro import KPipeline
lines = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
pipes = {}
def pipe_for(v):
    lang = v.strip()[0]  # 'a' american, 'b' british
    if lang not in pipes: pipes[lang] = KPipeline(lang_code=lang, repo_id='hexgrad/Kokoro-82M')
    return pipes[lang]
cache = {}
def voice(p, v):
    if ':' not in v: return v
    if v not in cache:
        parts = [(x.split(':')[0], float(x.split(':')[1])) for x in v.split(',')]
        cache[v] = sum(w * p.load_voice(n) for n, w in parts) / sum(w for _, w in parts)
    return cache[v]
for ln in lines:
    p = f"{out}/{ln['id']}.wav"
    if os.path.exists(p) and not ln.get('force'): continue
    pp = pipe_for(ln['voice'])
    chunks = [a for _, _, a in pp(ln['text'], voice=voice(pp, ln['voice']), speed=ln.get('speed', 1.0), split_pattern=None)]
    audio = np.concatenate([c.numpy() if hasattr(c, 'numpy') else c for c in chunks])
    sf.write(p, audio, 24000)
    print(ln['id'], round(len(audio)/24000, 2), flush=True)
