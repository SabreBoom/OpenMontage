#!/usr/bin/env python3
"""ZOREV creative engine — fast 4x upscaling on CPU with Real-ESRGAN realesr-general-x4v3 (SRVGGNetCompact, BSD-3-Clause).
The compact network is ~10x faster than RRDB x4plus on CPU and gentler on skin.
usage: python3 upscale.py weights.pth in.png out.png [fit_w fit_h] [denoise 0..1]
"""
import sys
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image


class SRVGGNetCompact(nn.Module):
    def __init__(self, num_in_ch=3, num_out_ch=3, num_feat=64, num_conv=32, upscale=4):
        super().__init__()
        self.upscale = upscale
        body = [nn.Conv2d(num_in_ch, num_feat, 3, 1, 1), nn.PReLU(num_parameters=num_feat)]
        for _ in range(num_conv):
            body += [nn.Conv2d(num_feat, num_feat, 3, 1, 1), nn.PReLU(num_parameters=num_feat)]
        body += [nn.Conv2d(num_feat, num_out_ch * upscale * upscale, 3, 1, 1)]
        self.body = nn.ModuleList(body)
        self.upsampler = nn.PixelShuffle(upscale)

    def forward(self, x):
        out = x
        for layer in self.body:
            out = layer(out)
        return self.upsampler(out) + F.interpolate(x, scale_factor=self.upscale, mode='nearest')


def load(weights):
    sd = torch.load(weights, map_location='cpu')
    sd = sd.get('params_ema', sd.get('params', sd))
    m = SRVGGNetCompact(); m.load_state_dict(sd, strict=True); m.eval()
    return m


@torch.no_grad()
def upscale(model, img, tile=384, pad=12):
    x = torch.from_numpy(np.asarray(img.convert('RGB')).astype(np.float32) / 255).permute(2, 0, 1)[None]
    _, _, H, W = x.shape
    out = torch.zeros(1, 3, H * 4, W * 4)
    for y0 in range(0, H, tile):
        for x0 in range(0, W, tile):
            ya, xa = max(0, y0 - pad), max(0, x0 - pad)
            yb, xb = min(H, y0 + tile + pad), min(W, x0 + tile + pad)
            o = model(x[:, :, ya:yb, xa:xb])
            oy, ox = (y0 - ya) * 4, (x0 - xa) * 4
            h, w = (min(H, y0 + tile) - y0) * 4, (min(W, x0 + tile) - x0) * 4
            out[:, :, y0 * 4:y0 * 4 + h, x0 * 4:x0 * 4 + w] = o[:, :, oy:oy + h, ox:ox + w]
    return Image.fromarray((out[0].clamp(0, 1).permute(1, 2, 0).numpy() * 255 + 0.5).astype(np.uint8))


if __name__ == '__main__':
    torch.set_num_threads(4)
    m = load(sys.argv[1])
    im = Image.open(sys.argv[2])
    up = upscale(m, im)
    if len(sys.argv) > 5:
        W, H = int(sys.argv[4]), int(sys.argv[5])
        s = max(W / up.width, H / up.height)
        up = up.resize((round(up.width * s), round(up.height * s)), Image.LANCZOS)
        x0, y0 = (up.width - W) // 2, (up.height - H) // 2
        up = up.crop((x0, y0, x0 + W, y0 + H))
    up.save(sys.argv[3]); print('upscaled', sys.argv[3], up.size)
