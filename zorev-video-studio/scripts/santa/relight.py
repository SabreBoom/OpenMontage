"""Lights a character's take with the product's own glow, the way it would fall in the room.

  .tools/motion/venv/bin/python scripts/santa/relight.py <take.mp4> <out.mp4> --mode hearth|nimbus|medusa --start S [--ramp R]

The gift sits on the table in front of them, so its light comes from below the
face, falls off with distance, and the rest of the room dims a little once it
is on. Each product moves its light the way the real one does (from the
listings): Hearth flickers warm like a flame, Nimbus cycles its seven colors,
Medusa drifts through pink, violet, blue and teal. Frames before --start are
untouched; --ramp eases the light in. Audio is copied.
"""
import argparse
import subprocess

import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("out")
ap.add_argument("--mode", required=True, choices=["hearth", "nimbus", "medusa"])
ap.add_argument("--start", type=float, default=0.0)
ap.add_argument("--ramp", type=float, default=0.0)
a = ap.parse_args()

cap = cv2.VideoCapture(a.src)
fps = cap.get(cv2.CAP_PROP_FPS)
W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
ok, first = cap.read()
cap.release()

import face_alignment  # noqa: E402

fa = face_alignment.FaceAlignment(face_alignment.LandmarksType.TWO_D, device="cpu", flip_input=False)
x1, y1, x2, y2 = fa.face_detector.detect_from_image(cv2.cvtColor(first, cv2.COLOR_BGR2RGB))[0][:4]
fw = x2 - x1
cx, cy = (x1 + x2) / 2, (y1 + y2) / 2

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
# the light source: on the table in front of them, below the chin
lx, ly = cx + 0.15 * fw, cy + 1.9 * fw
d2 = ((xx - lx) / (2.1 * fw)) ** 2 + ((yy - ly) / (2.6 * fw)) ** 2
key = np.exp(-d2 * 1.15)
# a little more on the lower face than the forehead (light from below)
key *= np.clip(0.75 + 0.35 * (yy - (cy - 0.6 * fw)) / (1.6 * fw), 0.6, 1.15)
key = cv2.GaussianBlur(key, (0, 0), 0.25 * fw)
key = (key / key.max()).astype(np.float32)[..., None]
vig = np.clip(1 - 0.55 * (((xx - cx) / (0.95 * W)) ** 2 + ((yy - cy) / (0.95 * H)) ** 2), 0.55, 1).astype(np.float32)[..., None]



def smooth_noise(n_frames, hz, seed):
    r = np.random.default_rng(seed)
    knots = r.uniform(-1, 1, int(n_frames / fps * hz) + 4)
    xs = np.arange(n_frames) / fps * hz
    i = np.floor(xs).astype(int)
    u = xs - i
    u = u * u * (3 - 2 * u)
    return knots[i] * (1 - u) + knots[i + 1] * u


tt = np.arange(n) / fps
if a.mode == "hearth":
    amb_to, k0 = 0.9, 0.30
    inten = k0 + 0.07 * smooth_noise(n, 1.7, 1) + 0.045 * smooth_noise(n, 6.5, 2)
    colors = np.tile(np.array([60, 135, 255], np.float32), (n, 1))  # BGR, flame orange
else:
    if a.mode == "nimbus":
        amb_to, k0, step = 0.62, 0.40, 1.7
        # BGR: cool blue-white while the drops start (the cloud reads white-blue), aqua, then the warm peach the
        # color shot ends on, so the light on the face matches the product shot around it
        pal = [(255, 185, 120), (250, 200, 110), (235, 215, 120), (170, 195, 235), (150, 180, 245), (190, 150, 230),
               (255, 150, 170)]
    else:  # medusa
        amb_to, k0, step = 0.58, 0.42, 2.0
        pal = [(200, 120, 255), (255, 110, 175), (255, 160, 90), (220, 230, 80), (160, 170, 255)]
    pal = np.array(pal, np.float32)
    ph = np.maximum(tt - a.start, 0) / step
    i = np.floor(ph).astype(int)
    u = ph - i
    u = (u * u * (3 - 2 * u))[:, None]
    colors = pal[i % len(pal)] * (1 - u) + pal[(i + 1) % len(pal)] * u
    inten = k0 + 0.03 * smooth_noise(n, 0.8, 3)
on = np.clip((tt - a.start) / a.ramp, 0, 1) if a.ramp > 0 else (tt >= a.start).astype(float)

enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                        "-r", str(fps), "-i", "-", "-i", a.src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf",
                        "12", "-pix_fmt", "yuv420p", "-c:a", "copy", a.out], stdin=subprocess.PIPE)
cap = cv2.VideoCapture(a.src)
for k in range(n):
    ok, f = cap.read()
    if not ok:
        break
    w = on[k]
    if w > 0:
        img = f.astype(np.float32)
        amb = 1 - (1 - amb_to) * w
        tint = colors[k] / 255.0
        gain = inten[k] * w
        light = amb * (vig if amb < 0.99 else 1) + key * gain * 1.35 * tint
        out = img * light + key * gain * 18 * tint  # a touch of colored spill in the shadows
        f = np.clip(out, 0, 255).astype(np.uint8)
    enc.stdin.write(np.ascontiguousarray(f).tobytes())
enc.stdin.close()
if enc.wait() != 0:
    raise SystemExit("encode failed")
print(f"relit {a.mode} from {a.start:.2f}s (face {int(fw)} px at {int(cx)},{int(cy)}) -> {a.out}")
