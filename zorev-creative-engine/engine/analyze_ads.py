#!/usr/bin/env python3
"""Measure existing ads: length, cuts, dark/black stretches, brightness per second, loudness, speech start.
usage: python3 analyze_ads.py OUT.md video1.mp4 video2.mp4 ..."""
import json, re, subprocess, sys
import numpy as np

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def analyze(f):
    j = json.loads(run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', f]).stdout)
    dur = float(j['format']['duration'])
    # scene cuts
    sc = run(['ffmpeg', '-hide_banner', '-i', f, '-vf', "select='gt(scene,0.32)',showinfo", '-an', '-f', 'null', '-']).stderr
    cuts = [round(float(x), 2) for x in re.findall(r'pts_time:([0-9.]+)', sc)]
    # brightness per 0.5 s
    raw = run(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'fps=2,scale=64:-2,format=gray', '-f', 'rawvideo', '-']).stdout
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'fps=2,scale=64:114,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 114, 64).astype(np.float32) / 255
    luma = fr.mean((1, 2))
    dark = [round(i / 2, 1) for i, v in enumerate(luma) if v < 0.08]
    blk = re.findall(r'black_start:([0-9.]+) black_end:([0-9.]+)', run(['ffmpeg', '-hide_banner', '-i', f, '-vf', 'blackdetect=d=0.3:pix_th=0.06', '-an', '-f', 'null', '-']).stderr)
    sil = re.findall(r'silence_end: ([0-9.]+)', run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'silencedetect=n=-35dB:d=0.25', '-vn', '-f', 'null', '-']).stderr)
    ld = run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', 'ebur128', '-f', 'null', '-']).stderr
    I = re.findall(r'I:\s+(-?[0-9.]+) LUFS', ld)
    return dict(file=f.split('/')[-1], dur=round(dur, 1), cuts=len(cuts), first_cuts=cuts[:6], avg_shot=round(dur / (len(cuts) + 1), 2),
                black=[(round(float(a), 1), round(float(b), 1)) for a, b in blk], dark_seconds=dark,
                luma_first3=[round(float(v), 2) for v in luma[:6]], sound_starts=(float(sil[0]) if sil else 0.0), lufs=float(I[-1]) if I else None)

rows = [analyze(f) for f in sys.argv[2:]]
with open(sys.argv[1], 'w') as fh:
    fh.write('| file | length s | cuts | avg shot s | first cuts (s) | black (s) | very dark half-seconds | brightness 0-3 s | LUFS |\n|---|---|---|---|---|---|---|---|---|\n')
    for r in rows:
        fh.write(f"| {r['file']} | {r['dur']} | {r['cuts']} | {r['avg_shot']} | {r['first_cuts']} | {r['black']} | {len(r['dark_seconds'])} ({r['dark_seconds'][:8]}) | {r['luma_first3']} | {r['lufs']} |\n")
print(open(sys.argv[1]).read())
