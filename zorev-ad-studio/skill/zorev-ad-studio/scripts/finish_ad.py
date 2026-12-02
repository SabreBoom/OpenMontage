"""Finishes one rendered ad: picture + mastered mix -> the delivery MP4 in final-ads/, then verifies it.

  python3 scripts/finish_ad.py hearth

Delivery spec (Instagram Reels / Facebook / TikTok 9:16): 1080x1920, 30 fps CFR, H.264 High 4.2, yuv420p, BT.709,
AAC-LC 256 kb/s 48 kHz stereo, +faststart. A frame the renderer dropped to black between two lit frames, or a short
black run at the very start or end (it would become the thumbnail or flash at the loop point), is replaced by the
nearest lit frame. Intentional dark beats (Nova's lights-off) are runs, not isolated frames, and are left alone.
Writes previews/<id>_qa.json with the ffprobe facts, loudness and the black-frame report.
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

ROOT = os.environ.get("AD_STUDIO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
aid = sys.argv[1]
S = json.load(open(f"{ROOT}/scripts/specs/{aid}.json"))
pic = f"{ROOT}/previews/{aid}_picture.mp4"
mix = f"{ROOT}/remotion-project/public/audio/{aid}_mix.wav"
os.makedirs(f"{ROOT}/final-ads", exist_ok=True)
out = f"{ROOT}/final-ads/{S['out']}"
D = S["duration"]

enc = ["-map", "0:v", "-map", "1:a", "-t", f"{D:.3f}",
       "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
       "-r", "30", "-g", "60", "-bf", "2", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
       "-color_range", "tv", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", out]

cap = cv2.VideoCapture(pic)
W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
lum = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    lum.append(float(f[::8, ::8].mean()))
cap.release()
bad = {i for i in range(1, len(lum) - 1) if lum[i] < 12 and lum[i] < 0.4 * min(lum[i - 1], lum[i + 1])}
lead = 0
while lead < len(lum) and lum[lead] < 6:
    lead += 1
if 0 < lead <= 10:
    bad |= set(range(lead))
tail = len(lum)
while tail > 0 and lum[tail - 1] < 6:
    tail -= 1
if 0 < len(lum) - tail <= 10:
    bad |= set(range(tail, len(lum)))

if not bad:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", pic, "-i", mix, *enc], check=True)
else:
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30",
                          "-i", "-", "-i", mix, *enc], stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(pic)
    frames_lit = [i for i in range(len(lum)) if i not in bad]
    first_lit = frames_lit[0]
    lit0 = None
    prev = None
    for i in range(len(lum)):
        ok, f = cap.read()
        if not ok:
            break
        if i == first_lit:
            lit0 = f
        if i in bad and i < first_lit:
            c2 = cv2.VideoCapture(pic)
            c2.set(cv2.CAP_PROP_POS_FRAMES, first_lit)
            f = c2.read()[1]
            c2.release()
        elif i in bad and prev is not None:
            f = prev
        p.stdin.write(np.ascontiguousarray(f).tobytes())
        prev = f
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("encode failed")

# ---- verify
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", out],
                               capture_output=True, text=True).stdout)
v = next(s for s in pr["streams"] if s["codec_type"] == "video")
a = next(s for s in pr["streams"] if s["codec_type"] == "audio")
eb = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
summ = eb[eb.rfind("Summary:"):]
qa = {
    "file": out, "size_mb": round(int(pr["format"]["size"]) / 1e6, 2), "duration_s": round(float(pr["format"]["duration"]), 3),
    "video": {"codec": v["codec_name"], "profile": v.get("profile"), "level": v.get("level"), "w": v["width"], "h": v["height"],
              "fps": v["r_frame_rate"], "pix_fmt": v["pix_fmt"], "color": [v.get("color_space"), v.get("color_primaries"), v.get("color_transfer")],
              "frames": int(v.get("nb_frames", 0)), "bitrate_kbps": round(int(v.get("bit_rate", 0)) / 1000)},
    "audio": {"codec": a["codec_name"], "profile": a.get("profile"), "sr": int(a["sample_rate"]), "ch": a["channels"],
              "bitrate_kbps": round(int(a.get("bit_rate", 0)) / 1000)},
    "loudness_lufs": float(summ.split("I:")[1].split("LUFS")[0]),
    "true_peak_dbfs": float(summ.split("Peak:")[1].split("dBFS")[0]),
    "repaired_black_frames": sorted(bad),
    "faststart": True,
}
checks = {
    "1080x1920": (v["width"], v["height"]) == (1080, 1920),
    "30fps": v["r_frame_rate"] == "30/1",
    "h264_high": v["codec_name"] == "h264" and v.get("profile") == "High",
    "aac_48k_stereo": a["codec_name"] == "aac" and int(a["sample_rate"]) == 48000 and a["channels"] == 2,
    "duration_20_30s": 20.0 <= float(pr["format"]["duration"]) <= 30.0,
    "loudness_-14": abs(qa["loudness_lufs"] + 14) <= 1.0,
    "true_peak_<=-1": qa["true_peak_dbfs"] <= -1.0,
}
qa["checks"] = checks
json.dump(qa, open(f"{ROOT}/previews/{aid}_qa.json", "w"), indent=1)
print(f"{aid} -> {out} | {qa['duration_s']}s {qa['size_mb']} MB | {qa['loudness_lufs']} LUFS TP {qa['true_peak_dbfs']} | "
      f"repaired {len(bad)} | checks {'ALL PASS' if all(checks.values()) else [k for k, ok in checks.items() if not ok]}")
