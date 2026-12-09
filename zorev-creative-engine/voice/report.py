#!/usr/bin/env python3
"""Write docs/VOICE-AUDITION.md from the audition scores and the final picks (numbers only; ears still decide).
usage: python3 report.py build/voice/audition_scores.json build/voice/final/picks.json OUT.md"""
import json, sys
from collections import defaultdict

sc = json.load(open(sys.argv[1])) if sys.argv[1] != '-' else {}
picks = json.load(open(sys.argv[2]))
ENG = {'qd': 'Qwen3-TTS 1.7B VoiceDesign (Apache-2.0)', 'cb': 'Chatterbox Turbo, cloning our designed voices (MIT, Perth watermark on)',
       'kk': 'Kokoro-82M (Apache-2.0)', 'kt': 'KittenTTS nano (Apache-2.0)'}
rows = defaultdict(list)
for stem, r in sc.items():
    p = stem.split('__')
    if len(p) != 4:
        continue
    rows[p[0]].append((p[1], p[2], p[3], r))
out = ['# Voice audition', '',
       'Test conversation, the same for every voice:  A "Wait... that\'s actually a lamp?" / B "Yeah." / A "Okay, that\'s pretty cool."', '',
       'The WAVs are in `voice/audition/` (single lines) and `voice/audition/conversations/` (the three lines stitched, A × B).',
       'I cannot listen to audio here. The numbers below are machine estimates: transcript recall (faster-whisper),',
       'UTMOS-22 naturalness (1–5, higher sounds more natural) and pitch movement in semitones (flat delivery reads as robotic).',
       'Pick by ear; use the numbers only to skip obvious misses.', '']
import statistics as st
out += ['## Summary', '', '| model | takes | naturalness (UTMOS avg) | words heard right | pitch movement (semitones avg) |', '|---|---|---|---|---|']
for eng, items in sorted(rows.items()):
    rs = [r for *_, r in items]
    out.append(f"| {ENG.get(eng, eng)} | {len(rs)} | {st.mean(r['utmos'] for r in rs):.2f} | {st.mean(r['recall'] for r in rs):.0%} | {st.mean(r['pitch_range_st'] for r in rs):.1f} |")
out += ['', 'How to read it: Kokoro is the cleanest by score (its af_heart voice is the single best take set), but it sounds read rather than',
        'spoken (less pitch movement) and only offers fixed preset voices with a speed knob. Qwen3-TTS VoiceDesign is the most',
        'expressive and the only one that can be directed per character (age, accent, whisper, documentary narrator) and per line,',
        'which is why the four ads use it. KittenTTS misread a third of the words. If a Qwen voice sounds off to you, Kokoro af_heart',
        'is the first swap to try for the women\'s lines.', '',
        'Chatterbox Turbo (MIT) installed and ran on this CPU box, but this build returned non-finite audio before its Perth watermark',
        'step, so it produced no takes. The watermark stays mandatory, so it was not forced through. Chatterbox has no "Nano" build.',
        'Pocket TTS was not used: gated weights and per-voice permissions, with some voices non-commercial.', '']
for eng, items in sorted(rows.items()):
    out += [f'## {ENG.get(eng, eng)}', '', '| voice | style | line | heard | recall | UTMOS | pitch range (st) | length s |', '|---|---|---|---|---|---|---|---|']
    for v, sty, ln, r in sorted(items):
        out.append(f"| {v} | {sty} | {ln} | {r['heard']} | {r['recall']} | {r['utmos']} | {r['pitch_range_st']} | {r['dur_s']} |")
    u = [r['utmos'] for *_, r in items if r['utmos'] is not None]
    if u:
        out += ['', f'Average UTMOS: **{sum(u) / len(u):.2f}** over {len(u)} takes.', '']
out += ['## Takes used in the four ads', '', '| line | take | heard | UTMOS | length s |', '|---|---|---|---|---|']
for lid, r in sorted(picks.items()):
    out.append(f"| {lid} | {r['take']} | {r['heard']} | {r['utmos']} | {r['dur_s']} |")
out += ['', 'All finals use Qwen3-TTS VoiceDesign voices designed from text (voice/jobs/voices.json). Nobody\'s voice was cloned.',
        'Not used: ElevenLabs free tier (not cleared for commercial use), Pocket TTS (gated weights; some voices non-commercial).']
open(sys.argv[3], 'w').write('\n'.join(out) + '\n'); print('wrote', sys.argv[3])
