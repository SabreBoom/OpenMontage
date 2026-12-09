#!/usr/bin/env python3
"""V3 compositor: real product cutouts placed into Canva environments or code-made studio backdrops.
Outputs per composition: <name>_bg.jpg (scene + shadow), <name>_fg.png (product + its own light), <name>_flat.jpg (preview / deliverable).
Honesty rules: the product pixels are the store photo (only exposure/tint matched); no new mist, water, projection or tentacle motion is drawn."""
import json, sys, numpy as np
from PIL import Image, ImageFilter
W, H = 1080, 1920
OUT = '/home/user/v3/build/comp'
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

def studio(top, mid, floor_top, floor_bot, horizon=1300, glows=(), stars=0, noise=0.012, vign=0.35):
    y = np.linspace(0, 1, H)[:, None, None]
    top, mid, ft, fb = (np.array(c, np.float32) / 255 for c in (top, mid, floor_top, floor_bot))
    hz = horizon / H
    wall = top + (mid - top) * np.clip(y / hz, 0, 1)
    floor = ft + (fb - ft) * np.clip((y - hz) / (1 - hz), 0, 1)
    k = np.clip((y - hz) / 0.012 + 0.5, 0, 1)
    img = wall * (1 - k) + floor * k
    img = np.broadcast_to(img, (H, W, 3)).copy()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for (gx, gy, rad, col, amt) in glows:
        g = np.exp(-(((xx - gx) ** 2 + ((yy - gy) * 0.9) ** 2) / (2 * rad ** 2)))[..., None]
        img = img + g * np.array(col, np.float32)[None, None] / 255 * amt
    if stars:
        m = np.zeros((H, W), np.float32)
        n = stars
        ys = rng.integers(0, int(horizon * 0.95), n); xs = rng.integers(0, W, n)
        m[ys, xs] = rng.uniform(0.25, 1.0, n)
        m = gblur(m, 0.8) * 4
        img = img + m[..., None] * np.array([0.85, 0.88, 1.0])[None, None] * 0.55
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.46) / (H * 0.62)) ** 2)[..., None]
    img = img * (1 - vign * np.clip(r - 0.45, 0, 1) ** 1.4)
    img = img + rng.normal(0, noise, img.shape).astype(np.float32)
    return np.clip(img, 0, 1)

def place(cfg):
    bg = cover(cfg['bg'], tuple(cfg.get('focus', (0.5, 0.5)))) if isinstance(cfg['bg'], str) else cfg['bg']
    cut = Image.open(cfg['cut']).convert('RGBA')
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

def save(name, scene, fg_rgb, fg_a, flat):
    Image.fromarray((scene * 255).astype(np.uint8)).save(f'{OUT}/{name}_bg.jpg', quality=93)
    Image.fromarray((np.concatenate([fg_rgb, fg_a], -1) * 255).astype(np.uint8), 'RGBA').save(f'{OUT}/{name}_fg.png')
    Image.fromarray((flat * 255).astype(np.uint8)).save(f'{OUT}/{name}_flat.jpg', quality=93)
    print(name, flush=True)

C = '/home/user/v3/src/canva/'; K = '/home/user/v3/src/cut/'
backs = {
 'hearth_end_back': lambda: studio((14, 11, 9), (30, 22, 16), (36, 28, 22), (10, 8, 7), 845, [(540, 600, 300, (255, 160, 70), 0.6), (540, 900, 420, (120, 70, 30), 0.25)], noise=0.012, vign=0.4),
 'hearth_thumb_back': lambda: studio((14, 11, 9), (30, 22, 16), (36, 28, 22), (10, 8, 7), 1005, [(540, 760, 320, (255, 160, 70), 0.6), (540, 1060, 420, (120, 70, 30), 0.25)], noise=0.012, vign=0.4),
 'nova_end_back': lambda: studio((6, 8, 26), (28, 18, 70), (20, 14, 48), (6, 5, 16), 845, [(540, 560, 330, (110, 70, 255), 0.55), (540, 860, 520, (40, 60, 160), 0.25)], stars=1200),
 'nova_thumb_back': lambda: studio((6, 8, 26), (28, 18, 70), (20, 14, 48), (6, 5, 16), 1005, [(540, 720, 330, (110, 70, 255), 0.55), (540, 1020, 520, (40, 60, 160), 0.25)], stars=1300),
 'nimbus_end_back': lambda: studio((6, 12, 24), (14, 30, 52), (10, 24, 44), (3, 8, 16), 845, [(540, 600, 320, (90, 150, 230), 0.45), (540, 900, 520, (40, 90, 160), 0.3)]),
 'nimbus_thumb_back': lambda: studio((6, 12, 24), (14, 30, 52), (10, 24, 44), (3, 8, 16), 1005, [(540, 760, 320, (90, 150, 230), 0.45), (540, 1060, 520, (40, 90, 160), 0.3)]),
 'medusa_end_back': lambda: studio((3, 3, 6), (8, 7, 13), (10, 9, 14), (2, 2, 4), 845, [(540, 560, 260, (255, 110, 210), 0.16), (260, 480, 200, (120, 70, 230), 0.25), (840, 520, 200, (30, 190, 220), 0.2)], noise=0.008, vign=0.4),
 'medusa_thumb_back': lambda: studio((8, 8, 14), (16, 16, 26), (22, 22, 30), (8, 8, 12), 1005, [(170, 640, 120, (150, 90, 255), 0.65), (930, 580, 140, (40, 210, 230), 0.55), (540, 560, 360, (60, 60, 120), 0.35), (300, 900, 90, (180, 120, 255), 0.5), (800, 880, 80, (60, 220, 240), 0.45)], noise=0.014),
 'nova_celestial': lambda: studio((6, 8, 26), (28, 18, 70), (20, 14, 48), (6, 5, 16), 1320, [(540, 900, 380, (110, 70, 255), 0.55), (540, 1330, 520, (40, 60, 160), 0.25)], stars=1400),
 'nova_navy': lambda: studio((8, 10, 30), (18, 20, 58), (26, 22, 60), (8, 8, 20), 1280, [(300, 760, 300, (130, 80, 255), 0.45), (820, 1000, 330, (40, 90, 230), 0.35)]),
 'nimbus_cloud': lambda: studio((196, 214, 232), (226, 232, 238), (238, 232, 222), (214, 206, 194), 1300, [(540, 860, 420, (255, 255, 255), 0.35)], noise=0.008, vign=0.18),
 'nimbus_water': lambda: studio((6, 12, 24), (14, 30, 52), (10, 24, 44), (3, 8, 16), 1300, [(540, 980, 360, (90, 150, 230), 0.45), (540, 1420, 520, (40, 90, 160), 0.3)]),
 'medusa_desk': lambda: studio((14, 14, 20), (24, 22, 32), (30, 28, 36), (12, 12, 16), 1290, [(250, 700, 300, (120, 70, 230), 0.5), (860, 820, 300, (30, 190, 220), 0.38)], noise=0.012),
 'medusa_setup': lambda: studio((8, 8, 14), (16, 16, 26), (22, 22, 30), (8, 8, 12), 1240, [(170, 620, 120, (150, 90, 255), 0.65), (930, 560, 140, (40, 210, 230), 0.55), (540, 520, 360, (60, 60, 120), 0.35), (330, 980, 90, (180, 120, 255), 0.5), (780, 1020, 80, (60, 220, 240), 0.45)], noise=0.014),
 'medusa_black': lambda: studio((3, 3, 6), (6, 6, 10), (8, 8, 12), (2, 2, 4), 1330, [(540, 880, 300, (255, 110, 210), 0.18)], noise=0.008, vign=0.4),
}
HG = dict(box=(0.05, 0.22, 0.95, 0.88), lo=0.38, sat=0.18, to=0.14)
comps = {
 # HEARTH (warm amber identity)
 'hearth_c1_wood':   dict(bg=C + 'H3_wood_tabletop.png', cut=K + 'hearth_lit.png', w=740, cx=540, by=1360, glass=HG, gain=0.92, tint=(1.0, 0.93, 0.84), emis_lo=0.42, shadow=dict(op=0.7, op2=0.3, sy=0.05), glow=dict(r=60, amt=0.55), refl=dict(op=0.12, len=0.18)),
 'hearth_c2_room':   dict(bg=C + 'H2_warm_evening_apartment.png', cut=K + 'hearth_lit.png', w=330, cx=590, by=1214, glass=HG, gain=0.80, tint=(1.0, 0.9, 0.78), emis_lo=0.42, shadow=dict(op=0.85, op2=0.3, sy=0.06, dy=-12), glow=dict(r=40, amt=0.5)),
 'hearth_c3_hero':   dict(bg=C + 'H4_amber_charcoal_backdrop.png', cut=K + 'hearth_lit.png', w=820, cx=540, by=1400, glass=HG, gain=0.95, tint=(1.0, 0.95, 0.88), emis_lo=0.42, shadow=dict(op=0.7, op2=0.3), glow=dict(r=70, amt=0.6), refl=dict(op=0.2, len=0.4)),
 # NOVA (navy / violet identity)
 'nova_c1_living':   dict(bg=C + 'N2_dark_living_room.png', cut=K + 'nova_black.png', w=300, cx=800, by=1088, gain=0.62, tint=(0.82, 0.86, 1.08), emis_lo=0.8, shadow=dict(op=0.7, op2=0.3, sy=0.06)),
 'nova_c2_bedroom':  dict(bg=C + 'N1_movie_night_bedroom.png', cut=K + 'nova_black.png', w=170, cx=958, by=1018, gain=0.62, tint=(0.85, 0.82, 1.1), emis_lo=0.8, shadow=dict(op=0.65, op2=0.25, sy=0.07)),
 'nova_c3_hero':     dict(bg='nova_celestial', cut=K + 'nova_black.png', w=640, cx=540, by=1420, gain=0.95, tint=(0.95, 0.95, 1.05), emis_lo=0.8, shadow=dict(op=0.75, op2=0.3), refl=dict(op=0.18, len=0.35)),
 'nova_c4_navy':     dict(bg='nova_navy', cut=K + 'nova_black.png', w=560, cx=540, by=1360, gain=0.95, tint=(0.95, 0.95, 1.05), emis_lo=0.8, shadow=dict(op=0.75, op2=0.3), refl=dict(op=0.16, len=0.3)),
 # NIMBUS (cloud blue / cream identity)
 'nimbus_c1_bedroom': dict(bg=C + 'B1_night_bedroom.png', cut=K + 'nimbus.png', w=250, cx=395, by=934, gain=0.78, tint=(0.92, 0.95, 1.06), emis_lo=0.95, shadow=dict(op=0.6, op2=0.25, sy=0.06)),
 'nimbus_c2_cloud':  dict(bg='nimbus_cloud', cut=K + 'nimbus.png', w=560, cx=540, by=1400, gain=1.0, tint=(1, 1, 1), emis_lo=0.95, shadow=dict(op=0.45, op2=0.2), refl=dict(op=0.1, len=0.2)),
 'nimbus_c3_hero':   dict(bg='nimbus_water', cut=K + 'nimbus.png', w=560, cx=540, by=1400, gain=0.9, tint=(0.95, 0.98, 1.05), emis_lo=0.95, shadow=dict(op=0.6, op2=0.25), refl=dict(op=0.26, len=0.5)),
 # MEDUSA (charcoal + restrained violet / cyan identity)
 'medusa_c1_desk':   dict(bg='medusa_desk', cut=K + 'medusa_pink.png', w=300, cx=540, by=1380, gain=0.9, tint=(1, 1, 1), emis_lo=0.5, emis_white=0.6, shadow=dict(op=0.6, op2=0.25), glow=dict(r=50, amt=0.45), refl=dict(op=0.14, len=0.25)),
 'medusa_c2_setup':  dict(bg='medusa_setup', cut=K + 'medusa_pink.png', w=270, cx=560, by=1330, gain=0.88, tint=(1, 1, 1), emis_lo=0.5, emis_white=0.6, shadow=dict(op=0.6, op2=0.25), glow=dict(r=46, amt=0.42), refl=dict(op=0.12, len=0.22)),
 'medusa_c3_hero':   dict(bg='medusa_black', cut=K + 'medusa_pink.png', w=330, cx=540, by=1440, gain=0.95, tint=(1, 1, 1), emis_lo=0.5, emis_white=0.6, shadow=dict(op=0.5, op2=0.2), glow=dict(r=60, amt=0.5), refl=dict(op=0.16, len=0.3)),
 # END CARDS (product base at y=860, between the wordmark and the name) and THUMBNAILS (product base at y=1000)
 'hearth_end':  dict(bg='hearth_end_back', cut=K + 'hearth_lit.png', w=740, cx=540, by=860, glass=HG, gain=0.95, tint=(1.0, 0.95, 0.88), emis_lo=0.42, shadow=dict(op=0.7, op2=0.3), glow=dict(r=60, amt=0.5), refl=dict(op=0.16, len=0.3)),
 'nova_end':    dict(bg='nova_end_back', cut=K + 'nova_black.png', w=430, cx=540, by=860, gain=0.95, tint=(0.95, 0.95, 1.05), emis_lo=0.8, shadow=dict(op=0.75, op2=0.3), refl=dict(op=0.16, len=0.3)),
 'nimbus_end':  dict(bg='nimbus_end_back', cut=K + 'nimbus.png', w=345, cx=540, by=860, gain=0.9, tint=(0.95, 0.98, 1.05), emis_lo=0.95, shadow=dict(op=0.6, op2=0.25), refl=dict(op=0.22, len=0.4)),
 'medusa_end':  dict(bg='medusa_end_back', cut=K + 'medusa_pink.png', w=190, cx=540, by=860, gain=0.95, tint=(1, 1, 1), emis_lo=0.5, emis_white=0.6, shadow=dict(op=0.5, op2=0.2), glow=dict(r=50, amt=0.5), refl=dict(op=0.16, len=0.3)),
 'hearth_thumb': dict(bg='hearth_thumb_back', cut=K + 'hearth_lit.png', w=700, cx=540, by=1020, glass=HG, gain=0.95, tint=(1.0, 0.95, 0.88), emis_lo=0.42, shadow=dict(op=0.7, op2=0.3), glow=dict(r=60, amt=0.55), refl=dict(op=0.16, len=0.3)),
 'nova_thumb':   dict(bg='nova_thumb_back', cut=K + 'nova_black.png', w=370, cx=540, by=1020, gain=0.95, tint=(0.95, 0.95, 1.05), emis_lo=0.8, shadow=dict(op=0.75, op2=0.3), refl=dict(op=0.16, len=0.3)),
 'nimbus_thumb': dict(bg='nimbus_thumb_back', cut=K + 'nimbus.png', w=300, cx=540, by=1020, gain=0.9, tint=(0.95, 0.98, 1.05), emis_lo=0.95, shadow=dict(op=0.6, op2=0.25), refl=dict(op=0.22, len=0.4)),
 'medusa_thumb': dict(bg='medusa_thumb_back', cut=K + 'medusa_pink.png', w=165, cx=540, by=1020, gain=0.9, tint=(1, 1, 1), emis_lo=0.5, emis_white=0.6, shadow=dict(op=0.6, op2=0.25), glow=dict(r=46, amt=0.45), refl=dict(op=0.12, len=0.22)),
}
want = sys.argv[1:] or list(comps)
cache = {}
for name in want:
    cfg = dict(comps[name])
    if cfg['bg'] in backs:
        if cfg['bg'] not in cache:
            cache[cfg['bg']] = backs[cfg['bg']]()
            Image.fromarray((cache[cfg['bg']] * 255).astype(np.uint8)).save(f"{OUT}/back_{cfg['bg']}.jpg", quality=93)
        cfg['bg'] = cache[cfg['bg']].copy()
    save(name, *place(cfg))
