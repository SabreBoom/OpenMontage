"""Lip-syncs only the moments a character speaks, inside a longer acted take.

  python3 scripts/santa/lipsync_windows.py <key> <motion.mp4> <voice.wav> <out.mp4> --windows 0.20-2.45,6.10-7.95 [--work 720]

The take (LivePortrait, scripts/motion/animate.py) carries the acting: listening,
reactions, blinks. MuseTalk v1.5 (MIT, CPU) redraws the mouth only inside the
windows (seconds on the take), on a square around the face; every other frame
stays the acted take. Window edges cross-fade over 3 frames so the mouth never
pops. --work scales the face square before MuseTalk (its mouth is 256 px anyway;
a smaller square makes the per-frame face detection much faster). Afterwards
scripts/lipsync/restore_detail.py puts back the skin detail around the mouth.
"""
import argparse
import os
import shutil
import subprocess
import tempfile

import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("key")
ap.add_argument("motion")
ap.add_argument("voice")
ap.add_argument("out")
ap.add_argument("--windows", required=True)
ap.add_argument("--work", type=int, default=0)
args = ap.parse_args()
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
MT = os.path.join(ROOT, ".tools/lipsync/MuseTalk")
FPS = 25
motion, voice, out = (os.path.abspath(p) for p in (args.motion, args.voice, args.out))
ff = ["ffmpeg", "-v", "error", "-y"]

cap = cv2.VideoCapture(motion)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
cap.release()
wins = []
for w in args.windows.split(","):
    a, b = (float(x) for x in w.split("-"))
    fa, fb = max(0, int(round(a * FPS))), min(n, int(round(b * FPS)))
    if fb > fa:
        wins.append((fa, fb))

tmp = tempfile.mkdtemp(prefix=f"lw_{args.key}_", dir=os.path.join(MT, "results"))
probe = os.path.join(tmp, "first.png")
first = wins[0][0]
subprocess.run(ff + ["-i", motion, "-vf", f"select=eq(n\\,{first})", "-frames:v", "1", probe], check=True)
det = subprocess.run([os.path.join(ROOT, ".tools/lipsync/venv/bin/python"), "-c", f"""
import sys, cv2, numpy as np
sys.path.insert(0, 'musetalk/utils')
from face_detection import FaceAlignment, LandmarksType
img = cv2.imread({probe!r})
fa = FaceAlignment(LandmarksType._2D, flip_input=False, device='cpu')
x1, y1, x2, y2 = fa.get_detections_for_batch(np.asarray([img]))[0][:4]
print(img.shape[1], img.shape[0], x1, y1, x2, y2)
"""], cwd=MT, capture_output=True, text=True, check=True)
fw, fh, x1, y1, x2, y2 = map(float, det.stdout.split()[-6:])
side = int(min(fw, fh, max(x2 - x1, y2 - y1) * 2.4)) // 2 * 2
cx, cy = (x1 + x2) / 2, (y1 + y2) / 2 + 0.06 * (y2 - y1)
bx = int(min(max(cx - side / 2, 0), fw - side)) // 2 * 2
by = int(min(max(cy - side / 2, 0), fh - side)) // 2 * 2
work = args.work if 0 < args.work < side else side

# the windows, back to back: picture (face square) and sound
cond_v, cond_a = os.path.join(tmp, f"{args.key}_cond.mp4"), os.path.join(tmp, f"{args.key}_cond.wav")
parts_v = "".join(f"[s{i}]trim=start_frame={fa}:end_frame={fb},setpts=PTS-STARTPTS[v{i}];" for i, (fa, fb) in enumerate(wins))
split = f"[0:v]crop={side}:{side}:{bx}:{by},scale={work}:{work}:flags=area,split={len(wins)}" + "".join(
    f"[s{i}]" for i in range(len(wins))) + ";"
vf = split + parts_v + "".join(f"[v{i}]" for i in range(len(wins))) + f"concat=n={len(wins)}:v=1:a=0[v]"
subprocess.run(ff + ["-i", motion, "-filter_complex", vf, "-map", "[v]", "-r", str(FPS), "-c:v", "libx264", "-crf", "10",
                     "-pix_fmt", "yuv420p", cond_v], check=True)
af = "".join(f"[0:a]apad=whole_dur={n / FPS},atrim={fa / FPS}:{fb / FPS},asetpts=PTS-STARTPTS[a{i}];"
             for i, (fa, fb) in enumerate(wins)) + "".join(f"[a{i}]" for i in range(len(wins))) + \
    f"concat=n={len(wins)}:v=0:a=1[o]"
subprocess.run(ff + ["-i", voice, "-filter_complex", af, "-map", "[o]", "-ar", "16000", "-ac", "1", cond_a], check=True)

task = os.path.join(tmp, "task.yaml")
open(task, "w").write(f'task_0:\n video_path: "{cond_v}"\n audio_path: "{cond_a}"\n result_name: "{args.key}_ls.mp4"\n')
env = dict(os.environ, OMP_NUM_THREADS="4", MKL_NUM_THREADS="4")
subprocess.run([os.path.join(ROOT, ".tools/lipsync/venv/bin/python"), "-m", "scripts.inference",
                "--inference_config", task, "--result_dir", tmp,
                "--unet_model_path", "models/musetalkV15/unet.pth", "--unet_config", "models/musetalkV15/musetalk.json",
                "--version", "v15", "--batch_size", "4", "--fps", str(FPS)], cwd=MT, env=env, check=True)
ls_path = os.path.join(tmp, "v15", f"{args.key}_ls.mp4")

# paste the redrawn square back inside the windows, cross-fading the edges
ls = cv2.VideoCapture(ls_path)
ls_frames = []
while True:
    ok, f = ls.read()
    if not ok:
        break
    ls_frames.append(f)
weight, src = np.zeros(n), np.full(n, -1)
k = 0
for fa, fb in wins:
    for i in range(fa, fb):
        src[i] = min(k, len(ls_frames) - 1)
        e = min(i - fa, fb - 1 - i)
        weight[i] = min(1.0, (e + 1) / 3.0)
        k += 1
enc = subprocess.Popen(ff + ["-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-i", voice, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "12", "-pix_fmt",
                             "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", f"{n / FPS}", out], stdin=subprocess.PIPE)
cap = cv2.VideoCapture(motion)
for i in range(n):
    ok, f = cap.read()
    if not ok:
        break
    if src[i] >= 0 and ls_frames:
        sq = ls_frames[src[i]]
        if sq.shape[0] != side:
            sq = cv2.resize(sq, (side, side), interpolation=cv2.INTER_CUBIC)
        roi = f[by:by + side, bx:bx + side].astype(np.float32)
        f[by:by + side, bx:bx + side] = (roi * (1 - weight[i]) + sq.astype(np.float32) * weight[i]).astype(np.uint8)
    enc.stdin.write(np.ascontiguousarray(f).tobytes())
enc.stdin.close()
if enc.wait() != 0:
    raise SystemExit("encode failed")
shutil.rmtree(tmp, ignore_errors=True)
subprocess.run([os.path.join(ROOT, ".tools/motion/venv/bin/python"), os.path.join(ROOT, "scripts/lipsync/restore_detail.py"),
                motion, out], check=True)
print(f"{args.key}: {len(wins)} windows ({sum(b - a for a, b in wins)} frames) lip-synced on a {side}px square "
      f"(work {work}px) at ({bx},{by}) -> {out}")
