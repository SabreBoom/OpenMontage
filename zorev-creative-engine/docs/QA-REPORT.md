# QA report: ZOREV ORIGINAL ads

Automatic checks on every delivered file (engine/qa.py). Listening and product-in-hand checks still need a person.

| file | length s | MB | video | audio | loudness (LUFS / dBTP) | script heard | black / frozen | pass |
|---|---|---|---|---|---|---|---|---|
| ZOREV-HEARTH-HOOK-A.mp4 | 13.4 | 8.08 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.7 / -1.9 | 100% | 0 / 0 | yes |
| ZOREV-HEARTH-HOOK-B.mp4 | 13.4 | 8.07 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.7 / -1.8 | 100% | 0 / 0 | yes |
| ZOREV-HEARTH-ORIGINAL.mp4 | 13.4 | 8.38 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.7 / -1.9 | 100% | 0 / 0 | yes |
| ZOREV-MEDUSA-HOOK-A.mp4 | 14.3 | 7.96 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.9 / -1.9 | 100% | 0 / 0 | yes |
| ZOREV-MEDUSA-HOOK-B.mp4 | 14.3 | 7.49 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.9 / -1.9 | 100% | 0 / 0 | yes |
| ZOREV-MEDUSA-ORIGINAL.mp4 | 14.3 | 7.95 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.9 / -1.9 | 100% | 0 / 0 | yes |
| ZOREV-NIMBUS-HOOK-A.mp4 | 13.0 | 5.91 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.7 / -1.9 | 100% | 0 / 0 | yes |
| ZOREV-NIMBUS-HOOK-B.mp4 | 13.0 | 5.89 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.7 / -1.9 | 100% | 0 / 0 | yes |
| ZOREV-NIMBUS-ORIGINAL.mp4 | 13.0 | 5.91 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.7 / -1.9 | 100% | 0 / 0 | yes |
| ZOREV-NOVA-HOOK-A.mp4 | 14.4 | 9.29 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.6 / -2.0 | 90% | 0 / 0 | yes |
| ZOREV-NOVA-HOOK-B.mp4 | 14.4 | 9.26 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.7 / -1.9 | 100% | 0 / 0 | yes |
| ZOREV-NOVA-ORIGINAL.mp4 | 14.4 | 9.24 | h264 High 1080×1920 yuv420p 30/1 | aac 48000 Hz 2 ch | -14.6 / -2.0 | 90% | 0 / 0 | yes |

Checks: 1080×1920, H.264 High, yuv420p, 30 fps constant, AAC 48 kHz stereo, +faststart, 11.5–18.5 s, -16…-14 LUFS,
true peak ≤ -1 dBTP, no black or frozen stretches, no silence over 1.5 s, no clipping, ≥85% of the script heard by Whisper.
Nova's 90%: Whisper writes "13" and "4" as digits; the words are all there.

What Whisper heard in each file:

- **ZOREV-HEARTH-HOOK-A.mp4**: No, absolutely not much better / The big light is banned
- **ZOREV-HEARTH-HOOK-B.mp4**: Much better. / The big light is banned.  (hook B is a text-only opening by design)
- **ZOREV-HEARTH-ORIGINAL.mp4**: No, absolutely not much better / The big light is banned
- **ZOREV-MEDUSA-HOOK-A / HOOK-B / ORIGINAL**: Everyone else has a normal desk lamp. / Then there's mine! / The rare desk jellyfish, observed here in its natural habitat. / Yes, it changes color. Yes, the tentacles move.
- **ZOREV-NIMBUS-HOOK-A / HOOK-B / ORIGINAL**: Turn your sound up for this. / It's a rain cloud on my nightstand.
- **ZOREV-NOVA-HOOK-A / ORIGINAL**: Why does my room look like this at midnight? / Wait... / It's moving. / 13 different skies. / I've only tried 4.
- **ZOREV-NOVA-HOOK-B**: Why does my room look like this at midnight? / Wait! / It's moving! / Thirteen different skies. / I've only tried four.

Visual review (frame sheets at the hook, payoff and end card of every file): product or its effect on screen by 2 s,
payoff before 5 s, captions inside the Meta safe area (top 269 px / bottom 672 px), AI tag visible whenever a generated
person is on screen, end-card prices and offers match the store.
