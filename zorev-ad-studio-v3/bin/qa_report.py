#!/usr/bin/env python3
"""Write the V3 QA report (Markdown) from build/qa_results_<ad>.json, build/<ad>/loudness.json and build/<ad>/timeline_manifest.json.
usage: qa_report.py OUT.md [review-notes.md]"""
import json, os, sys

ROOT = '/home/user/v3'
ADS = ['hearth', 'nova', 'nimbus', 'medusa']
out = sys.argv[1]
notes = sys.argv[2] if len(sys.argv) > 2 else None
CHECK_NAMES = {
    'size_1080x1920': '1080×1920', 'h264': 'H.264', 'yuv420p': 'yuv420p', 'cfr_30': '30 fps CFR',
    'aac_48k_stereo': 'AAC 48 kHz stereo', 'faststart': 'faststart (moov before mdat)', 'duration_20_28': 'duration 20–28 s',
    'loudness_-16_-14': 'integrated −16…−14 LUFS', 'true_peak_le_-1': 'true peak ≤ −1 dBTP', 'no_black_frames': 'no black frames (≥0.2 s)',
    'no_frozen_video': 'no frozen video (≥1.2 s)', 'no_long_silence': 'no silence (≥1.5 s at −50 dB)', 'no_clipping': 'no clipped samples',
    'script_heard': 'Whisper hears ≥85% of script words',
}
rows = []
for ad in ADS:
    p = f'{ROOT}/build/qa_results_{ad}.json'
    if not os.path.exists(p):
        continue
    r = json.load(open(p))[0]
    m = json.load(open(f'{ROOT}/build/{ad}/timeline_manifest.json'))
    lv = json.load(open(f'{ROOT}/build/{ad}/loudness.json'))
    rows.append((ad, r, m, lv))

L = ['# ZOREV V3 — QA report', '',
     'Automated checks ran on the delivered MP4 files with `project/bin/qa_v3.py`: ffprobe stream specs, a byte-level faststart check, '
     'EBU R128 loudness and true peak (ffmpeg `ebur128=peak=true`), blackdetect, freezedetect, silencedetect, a clipped-sample count, '
     'and a faster-whisper `base.en` transcript compared with the script. Frame sheets with the safe zone drawn on them are in `qa/` '
     '(green box = x 120–960, y 270–1248 where hooks and captions must sit; red box = lower-right area kept clear for the platform buttons).', '',
     '## Summary', '',
     '| File | Duration | Size | Video | Audio | Loudness | True peak | LRA | Script heard | Automated result |',
     '|---|---|---|---|---|---|---|---|---|---|']
for ad, r, m, lv in rows:
    v, a = r['video'], r['audio']
    fps = v['avg_frame_rate'].split('/')[0]
    L.append(f"| {r['file']} | {r['duration_s']:.2f} s ({v['nb_frames']} frames) | {r['size_mb']} MB | {v['w']}×{v['h']} H.264 {v['profile']}, "
             f"{v['pix_fmt']}, {fps} fps CFR, BT.709 | AAC {int(a['sample_rate']) // 1000} kHz, {a['channels']} ch, {int(a['bit_rate']) // 1000} kb/s | "
             f"{r['loudness']['I_LUFS']} LUFS | {r['loudness']['TP_dBTP']} dBTP | {r['loudness']['LRA']} LU | "
             f"{r['script_word_recall'] * 100:.0f}% | {'PASS' if r['pass'] else 'FAIL'} |")
L += ['', '## Every automated check', '', '| Check | ' + ' | '.join(ad.capitalize() for ad, *_ in rows) + ' |',
      '|---|' + '---|' * len(rows)]
for k, name in CHECK_NAMES.items():
    L.append(f'| {name} | ' + ' | '.join(('✅' if r['checks'].get(k) else '❌') for _, r, _, _ in rows) + ' |')
L += ['', 'Black, frozen and silent segments found: ' + '; '.join(
    f"{ad}: {len(r['black_segments'])} black, {len(r['frozen_segments'])} frozen, {len(r['silences'])} silent" for ad, r, _, _ in rows) + '.',
      'Clipped samples: ' + ', '.join(f"{ad} {r['clipped_samples']} (sample peak {r['sample_peak_dBFS']:.1f} dBFS)" for ad, r, _, _ in rows) + '.', '',
      '## Mastering', '',
      'Each mix was measured, gained to about −14.8 LUFS integrated and passed through a 4× oversampled limiter at −2.0 dBTP before the AAC encode '
      '(AAC adds a few tenths of a dB of peak).', '',
      '| Ad | Mix before mastering | Gain applied | Final integrated | Final true peak | Final LRA |', '|---|---|---|---|---|---|']
for ad, r, m, lv in rows:
    L.append(f"| {ad.capitalize()} | {lv.get('input_I')} LUFS / {lv.get('input_TP')} dBTP | {lv.get('gain_db'):+.1f} dB | {lv.get('final_I')} LUFS | "
             f"{lv.get('final_TP')} dBTP | {lv.get('final_LRA')} LU |")
L += ['', '## Speech over music', '',
      'Measured on the stems wherever a voice is active (target: voice 8–12 dB or more above the music).', '',
      '| Ad | Voice RMS | Music under voice | Gap |', '|---|---|---|---|']
for ad, r, m, lv in rows:
    vm = m.get('voice_vs_music') or {}
    gap = (vm['voice_rms_db'] - vm['music_under_voice_db']) if vm.get('voice_rms_db') is not None else None
    L.append(f"| {ad.capitalize()} | {vm.get('voice_rms_db')} dBFS | {vm.get('music_under_voice_db')} dBFS | {gap:.1f} dB |")
L += ['', '## What the transcript heard', '',
      'Whisper `base.en` on the final file, compared with the script lines. Numbers are normalised ("1 a.m." = "one in the morning").', '']
for ad, r, m, lv in rows:
    L.append(f"**{ad.capitalize()}** — script: " + ' / '.join(f"{x['speaker']}: “{x['text']}”" for x in m['lines']))
    L.append('')
    L.append('Heard: ' + ' / '.join(f"[{s:.1f}–{e:.1f} s] {t}" for s, e, t in r['transcript']))
    L.append('')
if notes and os.path.exists(notes):
    L += ['', open(notes).read().strip(), '']
open(out, 'w').write('\n'.join(L) + '\n')
print(out)
