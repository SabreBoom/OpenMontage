"""Cuts an episode's character takes into one continuous plate for Ghost Editor.

  python3 scripts/santa/assemble_plate.py ep1 <project dir>

The plate is the "phone recording" Ghost Editor edits: the shot-reverse-shot of
the takes in edit order (episode.json "edit"), 1080x1920 at 30 fps, with the
whole dialogue as its sound (already -16 LUFS), keyframes every second, and the
last shot held to the end of the outro so the reel never ends on black.
Product cutaways are not in the plate: they are Ghost Editor B-roll beats.
"""
import json
import os
import subprocess
import sys

ep = sys.argv[1]
P = sys.argv[2]
root = f"public/santa/{ep}"
E = json.load(open(f"{root}/episode.json"))
os.makedirs(f"{P}/assets", exist_ok=True)
inputs, chains = [], []
for i, s in enumerate(E["edit"]):
    tk = E["takes"][s["take"]]
    a, b = s["start"] - tk["start"], s["end"] - tk["start"]
    if i == len(E["edit"]) - 1:
        b = E["total"] - tk["start"]
    inputs += ["-i", f"{root}/takes/{s['take']}/take.mp4"]
    chains.append(f"[{i}:v]trim=start={a:.4f}:end={b:.4f},setpts=PTS-STARTPTS,fps=30,"
                  f"tpad=stop_mode=clone:stop_duration=1,trim=duration={b - a:.4f},setsar=1[v{i}]")
n = len(E["edit"])
inputs += ["-i", f"{root}/dialogue.wav"]
fc = ";".join(chains) + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0," \
     f"tpad=stop_mode=clone:stop_duration=2,trim=duration={E['total']:.4f},format=yuv420p[v]"
out = f"{P}/assets/talk.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-map", f"{n}:a",
                "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-g", "30", "-keyint_min", "30",
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", "48000", "-t", f"{E['total']:.4f}",
                "-movflags", "+faststart", out], check=True)
print(f"{ep}: plate {E['total']:.2f}s from {n} shots -> {out}")
