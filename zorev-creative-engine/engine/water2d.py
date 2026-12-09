#!/usr/bin/env python3
"""ZOREV creative engine — procedural macro water: slow-motion drops landing in a still pool, as a seamless loop.

Pure numpy/OpenCV, CPU only. It is an abstract "sound check" shot, not a picture of any product's water effect.
  * the surface is a mirror of an out-of-focus bokeh backdrop, rippled by analytic ring-wave packets
    (exactly periodic, so the clip loops with no seam), with Fresnel, a dark basin and soft caustics
  * falling drops, the Worthington jet and a few splash beads are drawn as small refractive glass spheres
    (inverted, magnified backdrop inside, bright rim, specular dot), with shutter motion blur
  * depth of field from the surface depth (macro: near and far fall off), grade and vignette

usage: python3 water2d.py OUT.mp4 [spec.json]      spec keys: w h fps dur slow seed palette impacts[{t, x, z}] ...
"""
import json, math, subprocess, sys
from multiprocessing import Pool
import numpy as np
import cv2

DEF = dict(w=1080, h=1920, fps=30, dur=2.0, seed=4, palette='cool',
           horizon=0.36,            # horizon row (fraction of height)
           f=1500.0,                # focal length in px
           cam_h=22.5,              # camera height above the water (mm)
           focus=80.0,              # focus distance (mm)
           r_drop=2.0,              # drop radius (mm)
           wavelength=3.0, ring_speed=21.0, ring_decay=1.0, ring_amp=0.02, packet=2.2,
           disp=1.0,                # reflection distortion multiplier
           coc_far=13.0,            # blur radius (px) at infinity
           impacts=[dict(t=0.42, x=-1.0, z=62.0), dict(t=1.22, x=6.0, z=74.0), dict(t=1.78, x=-7.5, z=56.0)],
           fall=0.42,               # seconds a drop is visible before it lands
           jet=0.5,                 # seconds the rebound jet lasts
           grade=dict(gain=1.55, lift=0.01, sat=1.12))

PALETTES = {
    'cool': dict(bg_top=(8, 18, 40), bg_bot=(14, 44, 70), basin=(6, 22, 34),
                 lights=[(70, 170, 255), (40, 220, 230), (120, 120, 255), (60, 140, 220), (255, 190, 120), (170, 110, 255)]),
    'violet': dict(bg_top=(12, 6, 24), bg_bot=(22, 12, 44), basin=(10, 6, 20),
                   lights=[(190, 110, 255), (90, 160, 255), (255, 120, 210), (120, 220, 255), (255, 200, 140)]),
}


def smooth(x):
    return x * x * (3 - 2 * x)


class Water:
    def __init__(self, spec):
        s = dict(DEF); s.update(spec or {}); self.s = s
        self.W, self.H = s['w'], s['h']
        self.vh = s['horizon'] * self.H
        self.P = s['dur']
        rng = np.random.default_rng(s['seed'])
        pal = PALETTES[s['palette']]
        # ---- backdrop canvas: covers the visible sky and its mirror image below the horizon (+ margins)
        self.m = 420                                   # margin px for distortion lookups
        top = -int(self.H - self.vh) - self.m          # lowest mirrored row we can need
        self.y0 = top
        bh = int(self.vh) - top + self.m
        bw = self.W + 2 * self.m
        yy = np.linspace(0, 1, bh)[:, None, None]
        bg = np.array(pal['bg_top'], np.float32) * (1 - yy) + np.array(pal['bg_bot'], np.float32) * yy
        bg = np.repeat(bg, bw, 1) / 255.0
        lights = np.zeros((bh, bw, 3), np.float32)
        for i in range(80):
            cx = rng.uniform(0, bw); cy = rng.uniform(0, bh - self.m * 0.6)
            r = rng.uniform(10, 52) * (1.9 if rng.random() < 0.12 else 1.0); col = np.array(pal['lights'][rng.integers(len(pal['lights']))], np.float32) / 255
            amp = rng.uniform(0.35, 1.0) * (0.45 if r > 80 else 1.0)
            x0, x1 = int(max(0, cx - r - 4)), int(min(bw, cx + r + 4)); y0_, y1 = int(max(0, cy - r - 4)), int(min(bh, cy + r + 4))
            if x1 <= x0 or y1 <= y0_:
                continue
            gy, gx = np.mgrid[y0_:y1, x0:x1].astype(np.float32)
            d = np.sqrt((gx - cx) ** 2 + (gy - cy) ** 2) / r
            disk = np.clip((1.0 - d) / 0.08, 0, 1)                   # soft-edged disk
            ring = np.exp(-((d - 0.9) / 0.07) ** 2) * 0.35            # bokeh edge brightening
            lights[y0_:y1, x0:x1] += (disk * (0.75 + ring))[..., None] * col * amp
        lights = cv2.GaussianBlur(lights, (0, 0), 3.0)
        glow = np.exp(-(((np.arange(bw)[None, :] - bw * 0.55) / (bw * 0.45)) ** 2 + ((np.arange(bh)[:, None] - bh * 0.62) / (bh * 0.35)) ** 2))
        bg = bg + glow[..., None] * np.array(pal['lights'][0], np.float32) / 255 * 0.16
        self.back = np.clip(bg + lights * 0.9, 0, 4).astype(np.float32)
        self.back_soft = cv2.GaussianBlur(self.back, (0, 0), 10)
        self.basin = np.array(pal['basin'], np.float32) / 255
        # ---- geometry of the water region (computed at half resolution for the wave field)
        self.hw, self.hh = self.W // 2, self.H // 2
        v = (np.arange(self.hh) + 0.5) * 2
        u = (np.arange(self.hw) + 0.5) * 2
        self.U, self.V = np.meshgrid(u, v)
        below = self.V > self.vh + 1
        dv = np.maximum(self.V - self.vh, 1.0)
        self.Z = np.where(below, s['f'] * s['cam_h'] / dv, 1e5).astype(np.float32)
        self.X = ((self.U - self.W / 2) * self.Z / s['f']).astype(np.float32)
        self.below = below
        # view elevation for Fresnel
        self.tan_a = (dv / s['f']).astype(np.float32)
        # depth-of-field circle of confusion (px, full res) per row
        zf = s['focus']
        zz = np.where(below, self.Z, 1e5)
        coc = s['coc_far'] * np.abs(1 / zf - 1 / zz) / (1 / zf)
        self.coc = cv2.resize(coc.astype(np.float32), (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        sky = (np.arange(self.H) < self.vh)[:, None]
        self.coc = np.where(sky, s['coc_far'] * 1.15, self.coc).astype(np.float32)
        # splash beads per impact (fixed random)
        self.beads = []
        for imp in s['impacts']:
            b = []
            for k in range(3):
                ang = rng.uniform(-math.pi, math.pi)
                b.append(dict(vx=math.cos(ang) * rng.uniform(9, 16), vz=math.sin(ang) * rng.uniform(6, 12),
                              vy=rng.uniform(26, 38), r=rng.uniform(0.2, 0.36)))
            self.beads.append(b)

    # ------------------------------------------------------------------ wave field
    def field(self, t):
        """surface slopes (hx, hz) at half res; exact periodic sum of ring packets."""
        s = self.s
        hx = np.zeros_like(self.Z); hz = np.zeros_like(self.Z); hsum = np.zeros_like(self.Z)
        k = 2 * math.pi / s['wavelength']
        for imp in s['impacts']:
            for per in (-2, -1, 0):
                tau = t - imp['t'] - per * self.P
                if tau <= 0 or tau > 4 * s['ring_decay'] + 0.5:
                    continue
                dx = self.X - imp['x']; dz = self.Z - imp['z']
                r = np.sqrt(dx * dx + dz * dz) + 1e-3
                R = s['ring_speed'] * tau
                sig = s['packet'] * (1 + 0.9 * tau)
                env = np.exp(-((r - R) / sig) ** 2) * math.exp(-tau / s['ring_decay']) / np.sqrt(1 + r / 6.0)
                ph = k * (r - R)
                # crater: a dip that collapses right after impact
                cr = math.exp(-tau / 0.09) * 1.6
                crater = -cr * np.exp(-(r / 1.8) ** 2)
                h = s['ring_amp'] * (env * np.cos(ph) * (1 + 0.6 * math.exp(-tau / 0.25))) + s['ring_amp'] * crater
                # analytic radial derivative of the packet
                denv = env * (-2 * (r - R) / sig ** 2 - 0.5 / (6.0 + r))
                dh = s['ring_amp'] * ((denv * np.cos(ph) - env * k * np.sin(ph)) * (1 + 0.6 * math.exp(-tau / 0.25))
                                      + crater * (-2 * r / 1.8 ** 2))
                hx += dh * dx / r; hz += dh * dz / r; hsum += h
        return hx, hz, hsum

    # ------------------------------------------------------------------ glass bead (drop) renderer
    def bead(self, L, cu, cv, rp, alpha=1.0, stretch=1.0):
        """refractive sphere of radius rp px at (cu, cv); stretch >1 elongates vertically (speed)."""
        if rp < 0.6:
            return
        ry = rp * stretch
        x0, x1 = int(max(0, cu - rp - 3)), int(min(self.W, cu + rp + 4))
        y0, y1 = int(max(0, cv - ry - 3)), int(min(self.H, cv + ry + 4))
        if x1 <= x0 or y1 <= y0:
            return
        gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        nx = (gx - cu) / rp; ny = (gy - cv) / ry
        d2 = nx * nx + ny * ny
        cov = np.clip((1.0 - np.sqrt(d2)) * rp * 0.9 + 0.5, 0, 1) * alpha
        if cov.max() <= 0:
            return
        nz = np.sqrt(np.clip(1 - d2, 0, 1))
        # inside: inverted, magnified backdrop (what a water lens shows)
        su = cu - nx * rp * 3.2 + self.m
        sv = cv - ny * ry * 3.2 - self.y0
        su = np.clip(su, 0, self.back.shape[1] - 1).astype(np.float32); sv = np.clip(sv, 0, self.back.shape[0] - 1).astype(np.float32)
        inner = cv2.remap(self.back_soft, su, sv, cv2.INTER_LINEAR) * 1.25
        fres = 0.06 + 0.94 * (1 - nz) ** 4
        rim_col = cv2.remap(self.back_soft, np.clip(cu + nx * rp * 2.5 + self.m, 0, self.back.shape[1] - 1).astype(np.float32),
                            np.clip(cv - 60 - np.abs(ny) * 40 - self.y0, 0, self.back.shape[0] - 1).astype(np.float32), cv2.INTER_LINEAR)
        col = inner * (1 - fres[..., None]) + (rim_col * 1.6 + 0.08) * fres[..., None]
        spec = np.exp(-(((nx + 0.38) / 0.16) ** 2 + ((ny + 0.42) / 0.12) ** 2)) * 1.4
        spec2 = np.exp(-(((nx - 0.3) / 0.22) ** 2 + ((ny - 0.5) / 0.1) ** 2)) * 0.35
        col = col + (spec + spec2)[..., None]
        lay, al = L
        lay[y0:y1, x0:x1] = lay[y0:y1, x0:x1] * (1 - cov[..., None]) + col * cov[..., None]
        al[y0:y1, x0:x1] = al[y0:y1, x0:x1] * (1 - cov) + cov

    def column(self, L, cu, v_bot, v_top, w_bot, w_top):
        """smooth glassy column (rebound jet) from screen row v_bot up to v_top, half-widths in px."""
        if v_bot - v_top < 2:
            return
        wmax = max(w_bot, w_top)
        x0, x1 = int(max(0, cu - wmax - 3)), int(min(self.W, cu + wmax + 4))
        y0, y1 = int(max(0, v_top - 2)), int(min(self.H, v_bot + 2))
        if x1 <= x0 or y1 <= y0:
            return
        gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        q = np.clip((v_bot - gy) / max(1.0, v_bot - v_top), 0, 1)
        w = w_bot + (w_top - w_bot) * q
        w = w * (1 + 0.9 * np.clip(1 - q / 0.14, 0, 1) ** 2)          # flare into the surface
        nx = (gx - cu) / np.maximum(w, 0.5)
        inside = np.clip((1 - np.abs(nx)) * w * 0.9 + 0.5, 0, 1) * (gy >= v_top - 0.5) * (gy <= v_bot + 0.5)
        cap = np.exp(-((gy - v_top) / max(1.0, w_top)) ** 2)  # rounded top
        nz = np.sqrt(np.clip(1 - nx * nx, 0, 1))
        su = np.clip(cu - nx * w * 4 + self.m, 0, self.back.shape[1] - 1).astype(np.float32)
        sv = np.clip(gy - 40 - self.y0, 0, self.back.shape[0] - 1).astype(np.float32)
        inner = cv2.remap(self.back_soft, su, sv, cv2.INTER_LINEAR) * 1.2
        fres = 0.08 + 0.92 * (1 - nz) ** 3
        col = inner * (1 - fres[..., None]) + (inner * 1.8 + 0.1) * fres[..., None]
        col = col + (np.exp(-((nx + 0.35) / 0.18) ** 2) * 0.9 + cap * 0.3)[..., None]
        lay, al = L
        lay[y0:y1, x0:x1] = lay[y0:y1, x0:x1] * (1 - inside[..., None]) + col * inside[..., None]
        al[y0:y1, x0:x1] = al[y0:y1, x0:x1] * (1 - inside) + inside

    def project(self, x, y, z):
        s = self.s
        return self.W / 2 + s['f'] * x / z, self.vh + s['f'] * (s['cam_h'] - y) / z

    # ------------------------------------------------------------------ frame
    def frame(self, i):
        s = self.s
        t = (i / s['fps']) % self.P
        hx, hz, h = self.field(t)
        hx = cv2.GaussianBlur(hx, (0, 0), 1.3); hz = cv2.GaussianBlur(hz, (0, 0), 1.3)
        hx = cv2.resize(hx, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        hz = cv2.resize(hz, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        hh = cv2.resize(h, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        uu, vv = np.meshgrid(np.arange(self.W, dtype=np.float32), np.arange(self.H, dtype=np.float32))
        below = vv > self.vh
        dv = np.maximum(vv - self.vh, 1.0)
        tan_a = dv / s['f']
        # mirrored lookup with slope distortion (2 f slope px)
        zr = cv2.resize(self.Z, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        k = 2 * s['f'] * s['disp'] * np.clip((vv - self.vh) / (0.07 * self.H), 0, 1) ** 1.5 * np.clip(s['focus'] / zr, 0, 1.3) ** 0.6
        mu = uu + k * hx
        mv = self.vh - dv - k * hz * 0.85
        su = np.clip(mu + self.m, 0, self.back.shape[1] - 1).astype(np.float32)
        sv = np.clip(mv - self.y0, 0, self.back.shape[0] - 1).astype(np.float32)
        refl = cv2.remap(self.back, su, sv, cv2.INTER_LINEAR)
        # Fresnel (water n = 1.33): grazing near the horizon, steeper near the camera; tilt by the slope
        cos_i = np.clip(np.sin(np.arctan(tan_a)) + hz * 0.6, 0.0, 1.0)
        R = 0.02 + 0.98 * (1 - cos_i) ** 5
        R = np.clip(R * 1.2 + 0.22, 0, 1)
        # basin seen through the water: dark, with soft caustics from the curvature
        lap = cv2.Laplacian(cv2.GaussianBlur(hh, (0, 0), 3), cv2.CV_32F)
        caus = np.clip(-lap * 900, -0.3, 1.2)
        trans = self.basin[None, None, :] * (1 + 0.8 * np.exp(-dv / 500))[..., None] * (1 + caus[..., None] * 0.6)
        water = refl * R[..., None] + trans * (1 - R[..., None])
        sky = cv2.remap(self.back, (uu + self.m).astype(np.float32), (vv - self.y0).astype(np.float32), cv2.INTER_LINEAR)
        img = np.where(below[..., None], water, sky)
        # thin bright waterline at the horizon (meniscus glow), softened by the far blur
        img += (np.exp(-((vv - self.vh) / 3.0) ** 2) * 0.06)[..., None]
        # depth of field: three blur levels blended by circle of confusion
        b1 = cv2.GaussianBlur(img, (0, 0), 3.5); b2 = cv2.GaussianBlur(img, (0, 0), 9); b3 = cv2.GaussianBlur(img, (0, 0), 16)
        c = self.coc
        w1 = np.clip(c / 3.5, 0, 1); w2 = np.clip((c - 3.5) / 5.5, 0, 1); w3 = np.clip((c - 9) / 7, 0, 1)
        img = img * (1 - w1[..., None]) + b1 * w1[..., None]
        img = img * (1 - w2[..., None]) + b2 * w2[..., None]
        img = img * (1 - w3[..., None]) + b3 * w3[..., None]
        # drops, jets and beads (sharp: they sit near the focus plane)
        sh = 1.0 / s['fps'] * 0.5           # half-open shutter
        L = (np.zeros_like(img), np.zeros(img.shape[:2], np.float32))
        for n, imp in enumerate(s['impacts']):
            for per in (-1, 0, 1):
                tau = t - imp['t'] - per * self.P
                # falling drop (before impact)
                if -s['fall'] <= tau < 0:
                    sub = 5
                    for j in range(sub):
                        tj = tau - sh * j / sub
                        if tj >= 0:
                            continue
                        y = -tj * 62.0 + 0.5 * 30.0 * tj * tj       # mm above the water (slow motion)
                        cu, cv = self.project(imp['x'], y + s['r_drop'], imp['z'])
                        rp = s['f'] * s['r_drop'] / imp['z']
                        self.bead(L, cu, cv, rp, alpha=1.0 / sub * 1.6, stretch=1.12)
                # rebound jet + top bead
                if 0.04 < tau < s['jet']:
                    q = (tau - 0.04) / (s['jet'] - 0.04)
                    hj = 7.5 * math.sin(math.pi * min(1, q * 1.15)) * (1 - 0.25 * q)
                    if hj > 0.2:
                        cu, vb = self.project(imp['x'], 0.0, imp['z'])
                        _, vt = self.project(imp['x'], hj, imp['z'])
                        wb = s['f'] * s['r_drop'] * 0.36 * (0.6 + 0.4 * (1 - q)) / imp['z']
                        self.column(L, cu, vb, vt, wb, wb * 0.5)
                        self.bead(L, cu, vt, wb * 0.95, alpha=1.0)
                    if q > 0.35:
                        qq = (q - 0.35) / 0.65
                        yb = 7.5 * (0.9 + 0.9 * qq - 1.9 * qq * qq) + 1.0
                        if yb > 0:
                            cu, cv = self.project(imp['x'] + 0.3 * qq, yb, imp['z'])
                            self.bead(L, cu, cv, s['f'] * s['r_drop'] * 0.5 / imp['z'])
                # splash beads (tiny, parabolic)
                if 0.02 < tau < 0.42:
                    for b in self.beads[n]:
                        tb = tau - 0.02
                        x = imp['x'] + b['vx'] * tb; z = imp['z'] + b['vz'] * tb
                        y = b['vy'] * tb - 0.5 * 160.0 * tb * tb
                        if y > 0:
                            cu, cv = self.project(x, y, z)
                            self.bead(L, cu, cv, s['f'] * b['r'] / z, alpha=0.9)
        lay = cv2.GaussianBlur(L[0], (0, 0), 0.9); al = cv2.GaussianBlur(L[1], (0, 0), 0.9)
        img = img * (1 - al[..., None]) + lay
        # grade: gentle S-curve, saturation, vignette
        g = s['grade']
        img = np.clip(img * g['gain'] + g['lift'], 0, None)
        img = img / (1 + img * 0.35)          # soft shoulder
        lum = img.mean(-1, keepdims=True)
        img = lum + (img - lum) * g['sat']
        r2 = ((uu - self.W / 2) / (self.W * 0.75)) ** 2 + ((vv - self.H * 0.52) / (self.H * 0.62)) ** 2
        img = img * (1 - 0.38 * np.clip(r2, 0, 1.4))[..., None]
        out = np.clip(img, 0, 1) ** (1 / 1.0)
        return (out * 255 + 0.5).astype(np.uint8)


_W = None


def _init(spec):
    global _W
    _W = Water(spec)


def _frame(i):
    return cv2.cvtColor(_W.frame(i), cv2.COLOR_RGB2BGR).tobytes()


def render(out, spec=None, workers=4):
    s = dict(DEF); s.update(spec or {})
    n = int(round(s['dur'] * s['fps']))
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f"{s['w']}x{s['h']}", '-r', str(s['fps']),
                           '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    with Pool(workers, initializer=_init, initargs=(s,)) as pool:
        for buf in pool.imap(_frame, range(n), chunksize=2):
            ff.stdin.write(buf)
    ff.stdin.close(); ff.wait()
    return out


if __name__ == '__main__':
    spec = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
    if '--still' in sys.argv:          # quick look: a few frames as PNG
        Wt = Water(spec)
        for i in [int(x) for x in sys.argv[sys.argv.index('--still') + 1].split(',')]:
            cv2.imwrite(sys.argv[1].replace('.mp4', f'_{i:03d}.png'), cv2.cvtColor(Wt.frame(i), cv2.COLOR_RGB2BGR))
    else:
        render(sys.argv[1], spec, int(spec.get('workers', 4)))
        print('water ->', sys.argv[1])
