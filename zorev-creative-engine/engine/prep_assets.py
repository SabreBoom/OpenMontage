#!/usr/bin/env python3
"""ZOREV creative engine — asset prep after generation: upscale raws, depth maps, relit variants, product composites.
Run with the vk venv (torch, onnxruntime, opencv):   /tmp/vk/bin/python engine/prep_assets.py [upscale] [depth] [relight] [comps]
"""
import glob, json, os, subprocess, sys

CE = '/home/user/ce'
IMG = f'{CE}/build/img'
steps = set(sys.argv[1:]) or {'upscale', 'depth', 'relight', 'comps'}
sys.path.insert(0, f'{CE}/engine')

if 'upscale' in steps:
    import upscale as up
    from PIL import Image
    model = None
    for raw in sorted(glob.glob(f'{IMG}/*_raw.png')):
        final = raw.replace('_raw.png', '.png')
        if os.path.exists(final) or os.path.basename(raw).startswith('bench'):
            continue
        model = model or up.load(f'{CE}/models/realesr-general-x4v3.pth')
        im = up.upscale(model, Image.open(raw))
        W, H = 1080, 1920
        s = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        x0, y0 = (im.width - W) // 2, (im.height - H) // 2
        im.crop((x0, y0, x0 + W, y0 + H)).save(final)
        print('upscaled', os.path.basename(final), flush=True)

if 'depth' in steps:
    import depth as dp, onnxruntime as ort, cv2, numpy as np
    so = ort.SessionOptions(); so.intra_op_num_threads = 4
    sess = ort.InferenceSession(f'{CE}/models/depth_anything_v2_small.onnx', so, providers=['CPUExecutionProvider'])
    todo = [p for p in sorted(glob.glob(f'{IMG}/*.png')) if not p.endswith(('_raw.png', '_depth.png', '_x4.png')) and 'bench' not in p]
    todo += sorted(glob.glob(f'{CE}/src/store/*.jpg'))
    todo += sorted(glob.glob(f'{CE}/build/comp/*_flat.png'))
    for p in todo:
        out = p.rsplit('.', 1)[0] + '_depth.png'
        if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(p):
            continue
        d = dp.predict(sess, cv2.imread(p, cv2.IMREAD_COLOR))
        cv2.imwrite(out, (d * 65535).astype(np.uint16))
        print('depth', os.path.basename(out), flush=True)

if 'relight' in steps:
    jobs = json.load(open(f'{CE}/specs/relight.json'))['jobs'] if os.path.exists(f'{CE}/specs/relight.json') else []
    for j in jobs:
        src = f"{CE}/{j['src']}"; dep = src.rsplit('.', 1)[0] + '_depth.png'; out = f"{CE}/{j['out']}"
        if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(src):
            continue
        subprocess.run([sys.executable, f'{CE}/engine/composite.py', 'relight', src, dep, j['mode'], out], check=True)

if 'comps' in steps and os.path.exists(f'{CE}/specs/comps.json'):
    subprocess.run([sys.executable, f'{CE}/engine/composite.py', f'{CE}/specs/comps.json'], check=True)
