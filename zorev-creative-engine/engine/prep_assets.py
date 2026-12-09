#!/usr/bin/env python3
"""ZOREV creative engine — asset prep after generation: upscale raws, depth maps, relit variants, product composites.
Run with the vk venv (torch, onnxruntime, opencv):   /tmp/vk/bin/python engine/prep_assets.py [upscale] [depth] [relight] [comps]
"""
import glob, json, os, subprocess, sys

CE = '/home/user/ce'
IMG = f'{CE}/build/img'
steps = set(sys.argv[1:]) or {'upscale', 'crops', 'depth', 'relight', 'comps', 'endcards', 'depth2'}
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

if 'crops' in steps or 'upscale' in steps:
    # reframes of finished images, e.g. keep a stray prop out of frame (specs/crops.json: {"jobs": [{"src", "out", "box": [x0,y0,x1,y1] fractions}]})
    from PIL import Image
    jobs = json.load(open(f'{CE}/specs/crops.json'))['jobs'] if os.path.exists(f'{CE}/specs/crops.json') else []
    for j in jobs:
        src = f"{CE}/{j['src']}"; out = f"{CE}/{j['out']}"
        if not os.path.exists(src) or (os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(src)):
            continue
        im = Image.open(src).convert('RGB'); W, H = im.size
        if j.get('inpaint'):   # remove stray generated lettering (e.g. garbled text on a T-shirt): bright pixels in a box
            import cv2, numpy as np
            a = np.asarray(im).copy(); g = a.mean(-1) / 255.0
            x0, y0, x1, y1 = [round(v * n) for v, n in zip(j['inpaint']['box'], (W, H, W, H))]
            m = np.zeros(g.shape, np.uint8); m[y0:y1, x0:x1] = (g[y0:y1, x0:x1] > j['inpaint'].get('thr', 0.45)).astype(np.uint8) * 255
            m = cv2.dilate(m, np.ones((5, 5), np.uint8))
            a = cv2.inpaint(a, m, 7, cv2.INPAINT_TELEA)
            Image.fromarray(a).save(out); print('cleaned', os.path.basename(out), int((m > 0).sum()), 'px', flush=True)
            continue
        x0, y0, x1, y1 = j['box']
        im.crop((round(x0 * W), round(y0 * H), round(x1 * W), round(y1 * H))).resize((W, H), Image.LANCZOS).save(out)
        print('crop', os.path.basename(out), flush=True)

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
        if not (os.path.exists(src) and os.path.exists(dep)):
            print('skip relight (source not ready)', j['out'], flush=True); continue
        if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(src):
            continue
        subprocess.run([sys.executable, f'{CE}/engine/composite.py', 'relight', src, dep, j['mode'], out], check=True)

if 'comps' in steps and os.path.exists(f'{CE}/specs/comps.json'):
    subprocess.run([sys.executable, f'{CE}/engine/composite.py', f'{CE}/specs/comps.json'], check=True)

if 'endcards' in steps:
    subprocess.run([sys.executable, f'{CE}/engine/endcards.py'], check=True)

if 'depth2' in steps:   # depth for composites made above
    subprocess.run([sys.executable, __file__, 'depth'], check=True)
