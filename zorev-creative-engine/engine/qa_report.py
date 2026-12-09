#!/usr/bin/env python3
"""Summarise build/qa_*.json into a markdown QA report.  usage: python3 qa_report.py OUT.md"""
import glob, json, sys

rows = []
for f in sorted(glob.glob('/home/user/ce/build/qa_ZOREV-*.json')):
    rows += json.load(open(f))
out = ['# QA report: ZOREV ORIGINAL ads', '',
       'Automatic checks on every delivered file (engine/qa.py). Listening and product-in-hand checks still need a person.', '',
       '| file | length s | MB | video | audio | loudness (LUFS / dBTP) | script heard | black / frozen | pass |', '|---|---|---|---|---|---|---|---|---|']
for r in rows:
    v, a, c = r['video'], r['audio'] or {}, r['checks']
    fails = [k for k, ok in c.items() if not ok]
    out.append(f"| {r['file']} | {r['duration_s']} | {r['size_mb']} | {v['codec']} {v['profile']} {v['w']}×{v['h']} {v['pix_fmt']} {v['r_frame_rate']} | "
               f"{a.get('codec')} {a.get('sample_rate')} Hz {a.get('channels')} ch | {r['loudness']['I_LUFS']} / {r['loudness']['TP_dBTP']} | "
               f"{r['script_word_recall']:.0%} | {len(r['black_segments'])} / {len(r['frozen_segments'])} | "
               f"{'yes' if r['pass'] else 'no: ' + ', '.join(fails)} |")
out += ['', 'Checks: 1080×1920, H.264 High, yuv420p, 30 fps constant, AAC 48 kHz stereo, +faststart, 11.5–18.5 s, -16…-14 LUFS,',
        'true peak ≤ -1 dBTP, no black or frozen stretches, no silence over 1.5 s, no clipping, ≥85% of the script heard by Whisper.', '']
for r in rows:
    out.append(f"- **{r['file']}** heard: " + ' / '.join(t[2].strip() for t in r['transcript']))
open(sys.argv[1], 'w').write('\n'.join(out) + '\n'); print('wrote', sys.argv[1], len(rows), 'files')
