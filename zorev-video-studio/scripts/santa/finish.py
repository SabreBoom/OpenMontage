"""Final delivery file: Ghost Editor's master + the on-screen AI disclosure.

  python3 scripts/santa/finish.py <master.mp4> <out.mp4>

A small, steady "AI-generated · staged skit" label in the top-left safe area
(the people, voices and scenes are AI-generated), then Instagram's delivery
spec: H.264 High, 1080x1920, 30 fps, BT.709, AAC (an AAC mix is copied untouched; the no-music
version's lossless mix gets its one AAC pass here).
A frame the renderer dropped to black between two lit frames (seen once at 0.03 s: it would
make the reel's first frame and thumbnail black) is replaced by the frame before it.
"""
import subprocess
import sys

import cv2
import numpy as np

src, out = sys.argv[1], sys.argv[2]
font = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
label = "AI-generated · staged skit"
vf = (f"drawtext=fontfile={font}:text='{label}':x=46:y=262:fontsize=29:fontcolor=white@0.86:"
      "shadowcolor=black@0.55:shadowx=0:shadowy=2,format=yuv420p")
acodec = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name", "-of",
                         "csv=p=0", src], capture_output=True, text=True).stdout.strip()
audio = ["-c:a", "copy"] if acodec == "aac" else ["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2"]
enc = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-level", "4.2", "-r", "30", "-g", "60",
       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", *audio,
       "-movflags", "+faststart", out]

# isolated black frames (renderer glitches)
cap = cv2.VideoCapture(src)
W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
lum = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    lum.append(float(f[::8, ::8].mean()))
cap.release()
bad = {i for i in range(1, len(lum) - 1) if lum[i] < 20 and lum[i] < 0.5 * min(lum[i - 1], lum[i + 1])}
if not bad:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", vf, *enc], check=True)
else:
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30",
                          "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a", "-vf", vf, *enc], stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(src)
    prev = None
    for i in range(len(lum)):
        ok, f = cap.read()
        if not ok:
            break
        if i in bad and prev is not None:
            f = prev
        p.stdin.write(np.ascontiguousarray(f).tobytes())
        prev = f
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("encode failed")
print("->", out, f"(repaired black frame(s) {sorted(bad)})" if bad else "")
