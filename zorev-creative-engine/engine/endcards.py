#!/usr/bin/env python3
"""ZOREV creative engine — end-card plates: a procedural backdrop per personality + the real product cut-out with a
contact shadow and reflection (same placement code as every other composite). Writes build/comp/<ad>_end_{bg,fg,flat}.png
usage: python3 endcards.py
"""
import os, sys
import numpy as np
CE = '/home/user/ce'
sys.path.insert(0, f'{CE}/engine')
import composite as C  # noqa: E402

W, H = 1080, 1920
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rng = np.random.default_rng(3)


def radial(cx, cy, r, col, amt):
    g = np.exp(-(((xx - cx) ** 2 + ((yy - cy) * 0.9) ** 2) / (2 * r * r)))[..., None]
    return g * np.array(col, np.float32)[None, None] / 255 * amt


def grad(top, bot):
    t = (yy / H)[..., None]
    return np.array(top, np.float32) / 255 * (1 - t) + np.array(bot, np.float32) / 255 * t


def grain(img, amt):
    return np.clip(img + rng.normal(0, amt, img.shape).astype(np.float32), 0, 1)


def hearth_bg():
    b = grad((246, 234, 218), (232, 214, 192)) + radial(540, 640, 360, (255, 190, 120), 0.35)
    floor = (yy > 840)[..., None] * 0.0
    return grain(np.clip(b + floor, 0, 1), 0.01)


def nova_bg():
    b = grad((8, 10, 30), (2, 3, 10)) + radial(540, 600, 420, (70, 80, 200), 0.35) + radial(540, 1500, 600, (120, 90, 40), 0.10)
    m = np.zeros((H, W), np.float32); n = 900
    ys = rng.integers(0, H, n); xs = rng.integers(0, W, n); m[ys, xs] = rng.uniform(0.3, 1.0, n)
    m = C.gblur(m, 0.7) * 3.5
    b = b + m[..., None] * np.array([0.95, 0.92, 0.8])[None, None] * 0.6
    return grain(np.clip(b, 0, 1), 0.012)


def nimbus_bg():
    b = grad((236, 243, 251), (214, 228, 244)) + radial(540, 700, 380, (255, 255, 255), 0.35)
    return grain(np.clip(b, 0, 1), 0.006)


def medusa_bg():
    b = grad((14, 8, 30), (5, 3, 12)) + radial(380, 560, 260, (176, 124, 255), 0.45) + radial(720, 640, 240, (92, 242, 232), 0.30)
    return grain(np.clip(b, 0, 1), 0.012)


K = f'{CE}/src/cut'
CARDS = {
    'hearth_end': dict(bgf=hearth_bg, cut=f'{K}/hearth_lit.png', w=640, cx=540, by=830, gain=0.98, tint=(1.0, 0.96, 0.9), emis_lo=0.42,
                       glass=dict(box=(0.05, 0.22, 0.95, 0.88), lo=0.38, sat=0.18, to=0.14), shadow=dict(op=0.45, op2=0.2), glow=dict(r=50, amt=0.35),
                       refl=dict(op=0.10, len=0.18)),
    'nova_end': dict(bgf=nova_bg, cut=f'{K}/nova_black.png', w=420, cx=540, by=800, gain=1.0, tint=(0.95, 0.95, 1.05), emis_lo=0.8,
                     shadow=dict(op=0.7, op2=0.3), refl=dict(op=0.16, len=0.3)),
    'nimbus_end': dict(bgf=nimbus_bg, cut=f'{K}/nimbus.png', w=330, cx=540, by=880, gain=1.0, tint=(1, 1, 1), emis_lo=0.95,
                       shadow=dict(op=0.35, op2=0.15), refl=dict(op=0.12, len=0.25)),
    'medusa_end': dict(bgf=medusa_bg, cut=f'{K}/medusa_pink.png', w=210, cx=540, by=790, gain=0.98, tint=(1, 1, 1), emis_lo=0.5, emis_white=0.6,
                       shadow=dict(op=0.5, op2=0.2), glow=dict(r=50, amt=0.5), refl=dict(op=0.16, len=0.3)),
}

if __name__ == '__main__':
    out = f'{CE}/build/comp'
    for name, cfg in CARDS.items():
        cfg = dict(cfg); cfg['bg'] = cfg.pop('bgf')()
        C.save(out, name, *C.place(cfg))
