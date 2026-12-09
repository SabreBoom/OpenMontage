#!/usr/bin/env python3
"""ZOREV creative engine: 2.5D camera renderer.

Turns one still image + its depth map into a camera move with real occlusion (steep-parallax ray march, the same idea
DepthFlow uses), optional depth of field, drifting dust particles and a per-frame colour grade.

usage:  python3 parallax.py shot.json [shot2.json ...]
shot.json:
{
  "image": "scene.png", "depth": "scene_depth.png",      # depth: 0 = far, 1 = near (16-bit PNG from depth.py)
  "out": "shot.mp4", "fps": 30, "dur": 2.0, "size": [1080, 1920],
  "cam": {"dx": [0.00, 0.03], "dy": [0, 0], "zoom": [1.06, 1.14], "push": [0.0, 0.18],
          "focus": 0.5, "ease": "inout", "shake": 0.0},
  "dof": {"focus": [0.85, 0.85], "amount": 0.0},
  "particles": {"n": 0, "color": [255, 214, 170], "size": [1.5, 4.5], "speed": 0.02, "alpha": 0.5, "seed": 3},
  "grade": [{"t": 0, "exposure": 0, "temp": 0, "sat": 1, "contrast": 1}, {"t": 1, ...}]
}
Camera terms: dx/dy = parallax shift of the nearest layer relative to the focus plane (fraction of width/height);
zoom = overall scale; push = extra scale for near layers (a dolly move, not a flat zoom); focus = depth that stays put.
Keep dx under ~0.04 and push under ~0.3 to avoid visible stretching at depth edges; never point a big move at faces.
"""
import json, os, subprocess, sys
from multiprocessing import Pool
import numpy as np
import cv2

STEPS = 40


def ease(t, kind):
    t = float(np.clip(t, 0, 1))
    if kind == 'linear':
        return t
    if kind == 'out':
        return 1 - (1 - t) ** 3
    if kind == 'in':
        return t ** 3
    return t * t * (3 - 2 * t) if kind == 'smooth' else (4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2)


def lerp(v, k):
    if isinstance(v, (list, tuple)) and len(v) == 2:
        return v[0] + (v[1] - v[0]) * k
    return v


def load_depth(path, shape):
    d = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32)
    d = d / (65535.0 if d.max() > 255 else 255.0)
    if d.ndim == 3:
        d = d[..., 0]
    return cv2.resize(d, (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1)


class Shot:
    def __init__(self, spec):
        self.s = spec
        W, H = spec.get('size', [1080, 1920])
        img = cv2.imread(spec['image'], cv2.IMREAD_COLOR)
        # cover-fit the source to the output frame
        sc = max(W / img.shape[1], H / img.shape[0])
        img = cv2.resize(img, (round(img.shape[1] * sc), round(img.shape[0] * sc)), interpolation=cv2.INTER_LANCZOS4)
        fx, fy = spec.get('crop', [0.5, 0.5])
        x0 = int((img.shape[1] - W) * fx); y0 = int((img.shape[0] - H) * fy)
        self.img = img[y0:y0 + H, x0:x0 + W].astype(np.float32) / 255.0
        raw = cv2.imread(spec['depth'], cv2.IMREAD_UNCHANGED).astype(np.float32)
        raw = raw / (65535.0 if raw.max() > 255 else 255.0)
        if raw.ndim == 3:
            raw = raw[..., 0]
        dep = cv2.resize(raw, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_CUBIC)[y0:y0 + H, x0:x0 + W].clip(0, 1)
        # grow near regions by a pixel or two so foreground edges own their border (less halo), then smooth
        dep = cv2.max(dep, cv2.dilate(dep, np.ones((3, 3), np.uint8)) - 0.02)
        self.depth = cv2.GaussianBlur(dep, (0, 0), 1.2)
        self.W, self.H = W, H
        self.ms = spec.get('march_scale', 0.5)
        self.small_depth = cv2.resize(self.depth, (int(W * self.ms), int(H * self.ms)), interpolation=cv2.INTER_AREA)
        dof = spec.get('dof', {})
        self.dof_amt = dof.get('amount', 0.0)
        if self.dof_amt > 0:
            self.b1 = cv2.GaussianBlur(self.img, (0, 0), 3.0)
            self.b2 = cv2.GaussianBlur(self.img, (0, 0), 8.0)
        self.frames = int(round(spec.get('dur', 2.0) * spec.get('fps', 30)))

    def cam(self, i):
        c = self.s.get('cam', {})
        k = ease(i / max(1, self.frames - 1), c.get('ease', 'inout'))
        sh = c.get('shake', 0.0)
        t = i / self.s.get('fps', 30)
        jx = sh * (np.sin(t * 7.1) * 0.6 + np.sin(t * 13.7 + 1.3) * 0.4)
        jy = sh * (np.sin(t * 6.3 + 2.1) * 0.6 + np.sin(t * 11.9) * 0.4)
        z = lerp(c.get('zoom', 1.08), k)
        lim = lambda v: float(np.clip(v, 0.5 / max(z, 1.0), 1 - 0.5 / max(z, 1.0)))
        return dict(ax=lim(lerp(c.get('cx', 0.5), k)), ay=lim(lerp(c.get('cy', 0.5), k)),
                    dx=lerp(c.get('dx', 0), k) + jx, dy=lerp(c.get('dy', 0), k) + jy, zoom=z,
                    push=lerp(c.get('push', 0), k), focus=c.get('focus', 0.5),
                    dof_focus=lerp(self.s.get('dof', {}).get('focus', 0.8), k))

    def maps(self, p):
        """Ray-march at march_scale and return full-res sampling maps + the depth that was hit."""
        ms = self.ms
        w, h = int(self.W * ms), int(self.H * ms)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
        Dx, Dy = p['dx'] * w, p['dy'] * h
        hit_x = np.zeros((h, w), np.float32); hit_y = np.zeros((h, w), np.float32); hit_d = np.zeros((h, w), np.float32)
        done = np.zeros((h, w), bool)
        prev_diff = None; prev_h = None

        def q(hh):
            s = 1.0 / (p['zoom'] * (1.0 + p['push'] * (hh - p['focus'])))
            return ((p['ax'] * (w - 1) + (xx - cx) * s + Dx * (hh - p['focus'])).astype(np.float32),
                    (p['ay'] * (h - 1) + (yy - cy) * s + Dy * (hh - p['focus'])).astype(np.float32))

        for k in range(STEPS + 1):
            hh = 1.0 - k / STEPS
            qx, qy = q(hh)
            d = cv2.remap(self.small_depth, qx, qy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            diff = d - hh
            new = (~done) & (diff >= 0)
            if new.any():
                if prev_diff is not None:  # refine between the last miss and this hit
                    t = np.clip(prev_diff / np.minimum(prev_diff - diff, -1e-6), 0, 1)
                    hs = prev_h + (hh - prev_h) * t
                    rx, ry = q(hs)
                else:
                    rx, ry, hs = qx, qy, np.full_like(qx, hh)
                hit_x[new] = rx[new]; hit_y[new] = ry[new]; hit_d[new] = hs[new]
                done |= new
            prev_diff, prev_h = diff, hh
            if done.all():
                break
        rest = ~done
        if rest.any():
            qx, qy = q(0.0); hit_x[rest] = qx[rest]; hit_y[rest] = qy[rest]
        up = lambda a: cv2.resize(a, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        return up(hit_x) / ms, up(hit_y) / ms, up(hit_d)

    def grade(self, img, i):
        g = self.s.get('grade')
        if not g:
            return img
        t = i / max(1, self.frames - 1)
        keys = sorted(g, key=lambda e: e['t'])
        a = keys[0]; b = keys[-1]
        for e0, e1 in zip(keys, keys[1:]):
            if e0['t'] <= t <= e1['t']:
                a, b = e0, e1
                break
        k = 0 if b['t'] == a['t'] else ease((t - a['t']) / (b['t'] - a['t']), a.get('ease', 'smooth'))
        val = lambda n, dflt: a.get(n, dflt) + (b.get(n, dflt) - a.get(n, dflt)) * k
        out = img * (2.0 ** val('exposure', 0.0))
        temp = val('temp', 0.0)  # + warm, - cool
        out = out * np.array([1 - 0.12 * temp, 1 - 0.02 * temp, 1 + 0.12 * temp], np.float32)  # BGR order
        lum = out.mean(-1, keepdims=True)
        out = lum + (out - lum) * val('sat', 1.0)
        out = 0.5 + (out - 0.5) * val('contrast', 1.0)
        lift = val('lift', 0.0)
        out = out + lift * (1 - out)
        return np.clip(out, 0, 1)

    def particles(self, frame, i, p):
        pc = self.s.get('particles')
        if not pc or not pc.get('n'):
            return frame
        rng = np.random.default_rng(pc.get('seed', 3))
        n = pc['n']
        base = rng.random((n, 3)).astype(np.float32)  # x, y, z(0 far..1 near)
        vel = (rng.random((n, 2)).astype(np.float32) - 0.5) * pc.get('speed', 0.02) + np.array([0.004, -0.010], np.float32)
        t = i / self.s.get('fps', 30)
        x = (base[:, 0] + vel[:, 0] * t) % 1.0; y = (base[:, 1] + vel[:, 1] * t) % 1.0; z = base[:, 2]
        W, H = self.W, self.H
        cx, cy = (W - 1) / 2, (H - 1) / 2
        s = p['zoom'] * (1.0 + p['push'] * (z - p['focus']))
        sx = cx + (x * W - cx) * s - p['dx'] * W * (z - p['focus'])
        sy = cy + (y * H - cy) * s - p['dy'] * H * (z - p['focus'])
        size = pc.get('size', [1.5, 4.5]); col = np.array(pc.get('color', [255, 214, 170])[::-1], np.float32) / 255
        layer = np.zeros((H, W), np.float32)
        tw = 0.6 + 0.4 * np.sin(t * (2 + base[:, 0] * 4) + base[:, 1] * 20)
        for k in range(n):
            r = size[0] + (size[1] - size[0]) * z[k]
            xi, yi = int(sx[k]), int(sy[k])
            R = int(r * 3) + 1
            if xi < -R or yi < -R or xi >= W + R or yi >= H + R:
                continue
            x0, x1, y0, y1 = max(0, xi - R), min(W, xi + R + 1), max(0, yi - R), min(H, yi + R + 1)
            gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            blob = np.exp(-((gx - sx[k]) ** 2 + (gy - sy[k]) ** 2) / (2 * r * r)) * tw[k] * (0.35 + 0.65 * z[k])
            layer[y0:y1, x0:x1] += blob
        a = pc.get('alpha', 0.5)
        return np.clip(frame + layer[..., None] * col * a, 0, 1)

    def frame(self, i):
        p = self.cam(i)
        mx, my, md = self.maps(p)
        out = cv2.remap(self.img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        if self.dof_amt > 0:
            b1 = cv2.remap(self.b1, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            b2 = cv2.remap(self.b2, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            coc = np.clip(np.abs(md - p['dof_focus']) * self.dof_amt * 2.5, 0, 1)[..., None]
            out = np.where(coc < 0.5, out + (b1 - out) * (coc * 2), b1 + (b2 - b1) * ((coc - 0.5) * 2))
        out = self.grade(out, i)
        out = self.particles(out, i, p)
        return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


_shot = None


def _init(spec):
    global _shot
    cv2.setNumThreads(1)
    _shot = Shot(spec)


def _render(i):
    return _shot.frame(i).tobytes()


def render(spec):
    W, H = spec.get('size', [1080, 1920])
    fps = spec.get('fps', 30)
    n = int(round(spec.get('dur', 2.0) * fps))
    os.makedirs(os.path.dirname(os.path.abspath(spec['out'])), exist_ok=True)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', str(spec.get('crf', 14)), '-pix_fmt', 'yuv420p', spec['out']],
                           stdin=subprocess.PIPE)
    workers = spec.get('workers', os.cpu_count() or 2)
    with Pool(workers, initializer=_init, initargs=(spec,)) as pool:
        for buf in pool.imap(_render, range(n), chunksize=2):
            enc.stdin.write(buf)
    enc.stdin.close(); enc.wait()
    print('shot', spec['out'], n, 'frames', flush=True)


if __name__ == '__main__':
    for path in sys.argv[1:]:
        render(json.load(open(path)))
