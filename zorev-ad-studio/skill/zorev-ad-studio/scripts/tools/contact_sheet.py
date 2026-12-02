"""QA contact sheet of a finished ad: one frame every `step` seconds, time-stamped, plus the audio loudness strip.

  python3 contact_sheet.py <video.mp4> <out.jpg> [step=1.0]
"""
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

src, out = sys.argv[1], sys.argv[2]
step = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
dur = n / fps
times = np.arange(0.05, dur, step)
TW, TH, cols = 216, 384, 7
rows = (len(times) + cols - 1) // cols
sheet = Image.new("RGB", (cols * TW, rows * (TH + 22) + 90), (16, 16, 18))
d = ImageDraw.Draw(sheet)
for k, t in enumerate(times):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps))
    ok, f = cap.read()
    if not ok:
        continue
    im = Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)).resize((TW, TH))
    x, y = (k % cols) * TW, (k // cols) * (TH + 22)
    sheet.paste(im, (x, y))
    d.text((x + 4, y + TH + 4), f"{t:5.2f}s", fill=(255, 220, 120))
# loudness strip (momentary, 100 ms)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True).stdout
a = np.frombuffer(raw, np.float32)
blk = 800
lv = [20 * np.log10(np.sqrt(np.mean(a[i:i + blk] ** 2)) + 1e-9) for i in range(0, len(a) - blk, blk)]
W = cols * TW
y0 = rows * (TH + 22) + 10
for i, v in enumerate(lv):
    x = int(i / len(lv) * W)
    h = int(np.clip((v + 60) / 60, 0, 1) * 70)
    d.line([(x, y0 + 75), (x, y0 + 75 - h)], fill=(120, 200, 255), width=max(1, W // len(lv)))
for s in range(int(dur) + 1):
    x = int(s / dur * W)
    d.line([(x, y0 + 75), (x, y0 + 80)], fill=(200, 200, 200))
sheet.save(out, quality=85)
print(out, len(times), "frames")
