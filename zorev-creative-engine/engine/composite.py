#!/usr/bin/env python3
"""ZOREV creative engine — product compositing and relighting.

composite: put an authentic Shopify product cut-out into a generated scene with contact shadow, soft shadow, glossy
           reflection, light wrap and the product's own glow. Product pixels stay the store photo (exposure/tint only).
relight:   procedural light changes of a whole scene from its depth map (harsh overhead "big light", night, dusk), so
           one generated image can play several lighting states without changing a single object in it.

usage: python3 composite.py comps.json      (list of {"name", "bg", "cut", "w", "cx", "by", ...} like comp3)
       python3 composite.py relight IN.png DEPTH.png MODE OUT.png     MODE: harsh | night | dusk | warm
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter

W, H = 1080, 1920
rng = np.random.default_rng(7)


def cover(path, focus=(0.5, 0.5)):
    im = Image.open(path).convert('RGB')
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x0 = int((im.width - W) * focus[0]); y0 = int((im.height - H) * focus[1])
    return np.asarray(im.crop((x0, y0, x0 + W, y0 + H))).astype(np.float32) / 255


def gblur(a, r):
    if r <= 0: return a
    if a.ndim == 3:
        return np.stack([gblur(a[..., c], r) for c in range(a.shape[2])], -1)
    try:
        return np.asarray(Image.fromarray(a.astype(np.float32), 'F').filter(ImageFilter.GaussianBlur(r)), np.float32)
    except Exception:
        return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


def place(cfg):
    """cfg: bg (path or array), cut (RGBA cut-out of the real store photo), w (px), cx, by (bottom-centre), focus,
    gain/tint/emis_lo/emis_white (exposure match, emissive parts keep their own light), shadow, refl, glow, glass, wrap."""
    bg = cover(cfg['bg'], tuple(cfg.get('focus', (0.5, 0.5)))) if isinstance(cfg['bg'], str) else cfg['bg']
    cut = Image.open(cfg['cut']).convert('RGBA')
    if cfg.get('fill'):  # back a see-through window of the cut-out with dark smoked glass (holes left by background removal)
        fx0, fy0, fx1, fy1 = cfg['fill']['box']
        back = Image.new('RGBA', cut.size, (0, 0, 0, 0))
        col = tuple(int(v * 255) for v in cfg['fill'].get('rgb', (0.09, 0.06, 0.05))) + (255,)
        back.paste(Image.new('RGBA', (round((fx1 - fx0) * cut.width), round((fy1 - fy0) * cut.height)), col), (round(fx0 * cut.width), round(fy0 * cut.height)))
        back.alpha_composite(cut); cut = back
    w = cfg['w']; h = round(cut.height * w / cut.width)
    cut = cut.resize((w, h), Image.LANCZOS)
    c = np.asarray(cut).astype(np.float32) / 255
    if cfg.get('glass'):  # the white-background store photo shows the window lit from behind; match the dark glass of the other store photos
        g = cfg['glass']; gx0, gy0, gx1, gy1 = (int(g['box'][0] * w), int(g['box'][1] * h), int(g['box'][2] * w), int(g['box'][3] * h))
        reg = c[gy0:gy1, gx0:gx1, :3]
        lum = (reg * [0.299, 0.587, 0.114]).sum(-1, keepdims=True); sa = reg.max(-1, keepdims=True) - reg.min(-1, keepdims=True)
        m = np.clip((lum - g.get('lo', 0.4)) / 0.15, 0, 1) * np.clip((g.get('sat', 0.16) - sa) / 0.08, 0, 1)
        c[gy0:gy1, gx0:gx1, :3] = reg * (1 - m) + reg * g.get('to', 0.16) * m
        cut = Image.fromarray((c * 255).astype(np.uint8), 'RGBA')
    rgb, a = c[..., :3], c[..., 3:4]
    # exposure/tint match (emissive areas keep their own light)
    luma = (rgb * [0.299, 0.587, 0.114]).sum(-1, keepdims=True)
    sat = rgb.max(-1, keepdims=True) - rgb.min(-1, keepdims=True)
    emis = np.clip((luma - cfg.get('emis_lo', 0.55)) / 0.25, 0, 1) * np.clip(sat / 0.25 + cfg.get('emis_white', 0.0), 0, 1)
    gain = cfg.get('gain', 1.0); tint = np.array(cfg.get('tint', (1, 1, 1)), np.float32)
    lit = np.clip(rgb * gain * tint, 0, 1)
    rgb2 = lit * (1 - emis) + rgb * emis
    cx, by = cfg['cx'], cfg['by']
    x0, y0 = int(cx - w / 2), int(by - h)
    canvas_a = np.zeros((H, W, 1), np.float32); canvas_rgb = np.zeros((H, W, 3), np.float32)
    xs0, ys0 = max(0, x0), max(0, y0); xs1, ys1 = min(W, x0 + w), min(H, y0 + h)
    canvas_rgb[ys0:ys1, xs0:xs1] = rgb2[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
    canvas_a[ys0:ys1, xs0:xs1] = a[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
    # light wrap: let the scene bleed a touch into the product edges
    if cfg.get('wrap', 0.22) > 0:
        inner = np.clip(gblur(1 - canvas_a, 5) * canvas_a * 2.2, 0, 1)
        canvas_rgb = canvas_rgb * (1 - inner * cfg.get('wrap', 0.22)) + gblur(bg, 14) * inner * cfg.get('wrap', 0.22)
    # shadows on the scene
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sh = cfg.get('shadow', {})
    sw, shh = w * sh.get('sx', 0.48), w * sh.get('sy', 0.05)
    contact = np.exp(-(((xx - cx - sh.get('dx', 0)) / sw) ** 2 + ((yy - by - sh.get('dy', 2)) / shh) ** 2) * 2.2)[..., None]
    soft = np.exp(-(((xx - cx - sh.get('dx', 0) * 2.5) / (sw * 1.5)) ** 2 + ((yy - by - shh) / (shh * 3.2)) ** 2) * 1.6)[..., None]
    scene = bg * (1 - contact * sh.get('op', 0.6) - soft * sh.get('op2', 0.25))
    # glossy reflection
    if cfg.get('refl'):
        fl = np.asarray(cut.transpose(Image.FLIP_TOP_BOTTOM)).astype(np.float32) / 255
        rh = int(h * cfg['refl'].get('len', 0.45))
        fr = fl[:rh]; fade = np.linspace(cfg['refl'].get('op', 0.22), 0, rh)[:, None, None]
        ry0 = by + cfg['refl'].get('gap', 2)
        rys1 = min(H, ry0 + rh)
        seg = fr[:rys1 - ry0]
        ra = seg[..., 3:4] * fade[:rys1 - ry0]
        rr = gblur(seg[..., :3] * np.array(cfg.get('tint', (1, 1, 1))) * cfg.get('gain', 1), 1.5)
        sl = scene[ry0:rys1, xs0:xs1]
        scene[ry0:rys1, xs0:xs1] = sl * (1 - ra[:, xs0 - x0:xs1 - x0]) + rr[:, xs0 - x0:xs1 - x0] * ra[:, xs0 - x0:xs1 - x0]
    # the product's own light (emissive parts only), subtle
    fg_rgb, fg_a = canvas_rgb, canvas_a
    if cfg.get('glow'):
        em = canvas_a * 0
        em[ys0:ys1, xs0:xs1] = (emis * a)[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
        src = canvas_rgb * em
        halo = gblur(src, cfg['glow'].get('r', 40)) * cfg['glow'].get('amt', 0.8)
        scene = 1 - (1 - scene) * (1 - np.clip(halo, 0, 1))
    flat = scene * (1 - fg_a) + fg_rgb * fg_a
    return np.clip(scene, 0, 1), np.clip(fg_rgb, 0, 1), np.clip(fg_a, 0, 1), np.clip(flat, 0, 1)



def save(out_dir, name, scene, fg_rgb, fg_a, flat):
    os.makedirs(out_dir, exist_ok=True)
    Image.fromarray((scene * 255).astype(np.uint8)).save(f'{out_dir}/{name}_bg.png')
    Image.fromarray((np.concatenate([fg_rgb, fg_a], -1) * 255).astype(np.uint8), 'RGBA').save(f'{out_dir}/{name}_fg.png')
    Image.fromarray((flat * 255).astype(np.uint8)).save(f'{out_dir}/{name}_flat.png')
    print('comp', name, flush=True)


# ------------------------------------------------------------------ relight
def relight(img, depth, mode):
    """img, depth: float arrays (H, W, 3) / (H, W) in 0..1. Returns a relit copy. Nothing is added or removed."""
    h, w = depth.shape
    yy = np.linspace(0, 1, h)[:, None]
    lum = img.mean(-1, keepdims=True)
    if mode == 'harsh':      # flat cold overhead "big light": lifted, washed out, top-weighted, blue-white, flattened shadows
        top = (1.35 - 0.6 * yy) ** 1.3
        lum = img.mean(-1, keepdims=True)
        flat = img / np.maximum(lum, 0.05) * (0.35 + 0.65 * np.sqrt(np.clip(lum, 0, 1)))   # fill the shadows: overhead light kills mood
        out = flat * 1.5 * top[..., None]
        g = out.mean(-1, keepdims=True); out = g + (out - g) * 0.3
        out = out * np.array([0.88, 0.97, 1.16], np.float32)
        out = 0.16 + out * 0.86
        bloom = np.exp(-(((np.linspace(0, 1, w)[None, :] - 0.5) / 0.35) ** 2 + (yy / 0.28) ** 2))   # glare from the ceiling fixture
        out = out + bloom[..., None] * np.array([0.22, 0.24, 0.27], np.float32)
        return np.clip(out, 0, 1)
    if mode == 'night':      # lamps off: dark, blue, near objects slightly brighter from window spill
        out = img * (0.22 + 0.10 * depth[..., None])
        out = out * np.array([0.70, 0.85, 1.25], np.float32)
        return np.clip(out, 0, 1)
    if mode == 'dusk':       # golden-hour: warm, lower, long light
        out = img * (0.75 + 0.15 * (1 - yy))[..., None] * np.array([1.12, 0.96, 0.78], np.float32)
        return np.clip(out, 0, 1)
    if mode == 'warm':       # cosy lamp light: warmer, deeper shadows, a touch more contrast
        out = img * np.array([1.08, 0.98, 0.84], np.float32)
        out = 0.5 + (out - 0.5) * 1.08
        return np.clip(out, 0, 1)
    raise SystemExit(f'unknown mode {mode}')


if __name__ == '__main__':
    if sys.argv[1] == 'relight':
        img = np.asarray(Image.open(sys.argv[2]).convert('RGB')).astype(np.float32) / 255
        dep = np.asarray(Image.open(sys.argv[3])).astype(np.float32)
        dep = dep / (65535.0 if dep.max() > 255 else 255.0)
        if dep.ndim == 3: dep = dep[..., 0]
        dep = np.asarray(Image.fromarray(dep).resize((img.shape[1], img.shape[0]), Image.BILINEAR))
        out = relight(img, dep, sys.argv[4])
        Image.fromarray((out * 255).astype(np.uint8)).save(sys.argv[5]); print('relit', sys.argv[5])
    else:
        spec = json.load(open(sys.argv[1]))
        for cfg in spec['comps']:
            cfg = dict(cfg)
            if isinstance(cfg['bg'], str) and not os.path.exists(cfg['bg']):
                print('skip (no background yet)', cfg['name']); continue
            save(spec['out_dir'], cfg.pop('name'), *place(cfg))
