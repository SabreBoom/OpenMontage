#!/usr/bin/env python3
"""ZOREV creative engine — local image generation on CPU with stable-diffusion.cpp.

Default model: FLUX.2 [klein] 4B (Apache-2.0), Q8_0 GGUF, Qwen3-4B text encoder, FLUX.2 VAE, 4 steps.
Optional: Z-Image-Turbo (Apache-2.0) with --model zimage (8 steps, slower on CPU).
Reference editing: give "ref": "some.png" to keep a character/room and change light, expression or angle.
Upscale: Real-ESRGAN x4plus (BSD-3-Clause) then fit to the target size.

usage: python3 imagegen.py jobs.json
jobs.json: {"out_dir": "...", "model": "klein", "jobs": [
   {"name": "hearth_room", "prompt": "...", "w": 432, "h": 768, "seed": 11, "ref": null, "steps": 4,
    "upscale": true, "fit": [1080, 1920]}]}
"""
import json, os, subprocess, sys, time
from PIL import Image

CE = '/home/user/ce'
M = os.environ.get('CE_MODELS', f'{CE}/models')   # set CE_MODELS=/tmp/models to read a local copy (faster than network storage)
SD = f'{CE}/bin/sd-cli'
MODELS = {
    'klein': ['--diffusion-model', f'{M}/flux-2-klein-4b-Q8_0.gguf', '--llm', f'{M}/Qwen3-4B-Q8_0.gguf', '--vae', f'{M}/flux2-vae.safetensors',
              '--cfg-scale', '1.0', '--sampling-method', 'euler'],
    'zimage': ['--diffusion-model', f'{M}/z_image_turbo-Q8_0.gguf', '--llm', f'{M}/Qwen3-4B-Instruct-2507-Q8_0.gguf', '--vae', f'{M}/ae.safetensors',
               '--cfg-scale', '1.0', '--sampling-method', 'euler'],
}
STEPS = {'klein': 4, 'zimage': 8}


def run(job, model, out_dir, threads):
    raw = os.path.join(out_dir, f"{job['name']}_raw.png")
    final = os.path.join(out_dir, f"{job['name']}.png")
    if os.path.exists(final) and not job.get('force'):
        print('skip', job['name'], flush=True); return final
    cmd = [SD] + MODELS[model] + ['-p', job['prompt'], '--steps', str(job.get('steps', STEPS[model])),
                                  '-W', str(job.get('w', 432)), '-H', str(job.get('h', 768)), '-s', str(job.get('seed', 42)),
                                  '-t', str(threads), '-o', raw]
    if job.get('ref'):
        for r in ([job['ref']] if isinstance(job['ref'], str) else job['ref']):
            cmd += ['-r', r]
    if job.get('negative'):
        cmd += ['-n', job['negative']]
    t0 = time.time()
    if not os.path.exists(raw) or job.get('force'):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode or not os.path.exists(raw):
            print('FAIL', job['name'], r.stderr[-1500:], flush=True); return None
    t1 = time.time()
    mode = job.get('upscale', 'compact')
    if mode == 'compact':   # upscaled later in one pass by upscale.py (fast SRVGG model)
        print('done', job['name'], f'gen {t1 - t0:.0f}s (raw)', flush=True)
        return raw
    src = raw
    if mode == 'rrdb':
        up = os.path.join(out_dir, f"{job['name']}_x4.png")
        u = subprocess.run([SD, '-M', 'upscale', '--upscale-model', f'{M}/RealESRGAN_x4plus.pth', '-i', raw, '-o', up, '-t', str(threads)],
                           capture_output=True, text=True)
        if u.returncode == 0 and os.path.exists(up):
            src = up
        else:
            print('upscale failed, using lanczos', u.stderr[-400:], flush=True)
    W, H = job.get('fit', [1080, 1920])
    im = Image.open(src).convert('RGB')
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, (im.height - H) // 2
    im.crop((x0, y0, x0 + W, y0 + H)).save(final)
    print('done', job['name'], f'gen {t1 - t0:.0f}s total {time.time() - t0:.0f}s', flush=True)
    return final


if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    out_dir = spec['out_dir']; os.makedirs(out_dir, exist_ok=True)
    args = sys.argv[2:]
    budget = float(args.pop(args.index('--budget') + 1)) if '--budget' in args else 1e9
    if '--budget' in args:
        args.remove('--budget')
    only = set(a for a in args if not a.startswith('--'))
    start = time.time()
    for job in spec['jobs']:
        if only and job['name'] not in only:
            continue
        if job.get('optional') and job['name'] not in only and '--all' not in sys.argv:
            continue
        if not job.get('force') and (os.path.exists(os.path.join(out_dir, f"{job['name']}.png")) or
                                     os.path.exists(os.path.join(out_dir, f"{job['name']}_raw.png"))):
            continue
        if time.time() - start > budget:
            print('budget reached; stopping before', job['name'], flush=True); break
        run(job, job.get('model', spec.get('model', 'klein')), out_dir, spec.get('threads', os.cpu_count() or 4))
