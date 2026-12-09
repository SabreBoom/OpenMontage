# ZOREV V3 — four original vertical ads

Made December 2026 as a new project. V1 and V2 were not touched, Shopify was only read, and nothing was bought ($0 spent).

## Status: not yet cleared for paid advertising

All four files pass the automated checks (specs, loudness, true peak, black/frozen frames, transcript; see `docs/qa-report.md`).
They are **not cleared for paid use** until you have:

1. listened to each ad on a phone (audio was verified by measurement and transcript only);
2. watched each stock shot at full speed and confirmed nobody appears to be talking while a line plays;
3. confirmed you may use the store / supplier product photos in paid ads and that they match the units you ship;
4. confirmed Remotion's free licence covers you (individuals and companies with up to 3 people), or bought a company licence.

Before posting, read `docs/ai-disclosure.md` (the voices are synthetic; the platform AI label steps are listed there).

## The ads

| File | Product | Length | Concept |
|---|---|---|---|
| `videos/ZOREV-HEARTH-V3-FINAL.mp4` | Hearth Flame Mist Diffuser, $59.99 | 24.0 s | "My room looked like a waiting room." An inner-voice narrator walks through a tidy but lifeless apartment, finds Hearth, and the room turns warm. Amber and charcoal, serif word-reveal captions. |
| `videos/ZOREV-NOVA-V3-FINAL.mp4` | Nova Home Planetarium Projector, $59.99 | 25.0 s | "We never even started the movie." Two off-camera voices can't pick a film; the ceiling turns into a galaxy and the movie is forgotten. Navy and violet, chat-bubble captions. |
| `videos/ZOREV-NIMBUS-V3-FINAL.mp4` | Nimbus Rain Cloud Diffuser, $54.99 | 27.0 s | "Why is it raining inside?" Rain at 1 a.m., a worried "Is something leaking?", and the reveal: it's a rain cloud on the nightstand. Cloud blue and cream, soft rounded captions. |
| `videos/ZOREV-MEDUSA-V3-FINAL.mp4` | Medusa Jellyfish Mood Lamp, $34.99 | 23.3 s | "I got a desk pet." Two friends off camera: "You named your lamp?" "Obviously." Charcoal with violet/cyan accents, terminal-style typewriter captions. |

Every file: 1080×1920, H.264 High, yuv420p, 30 fps constant, AAC 48 kHz stereo, about −15 LUFS, true peak under −1 dBTP, faststart.

## Folder map

| Folder | What is in it |
|---|---|
| `videos/` | The four MP4 masters |
| `thumbnails/` | 1080×1920 PNG covers, one per ad |
| `captions/` | SRT caption files with speaker labels |
| `docs/` | `ad-copy.md` (headlines, primary text, verified URLs), `ai-disclosure.md`, `license-manifest.md` + `.json`, `qa-report.md`, `RESUME.md` |
| `qa/` | Frame sheets with the safe zone drawn on them, raw QA results |
| `lifestyle-images/` | `canva-ai-scenes/` (7 AI room scenes, no people, Canva) and `product-composites/` (real store photos placed into scenes) |
| `project/` | Editable source: Remotion code, ad specs (JSON timelines), build scripts, voice takes, product cut-outs, composite layers, and per-ad props, timeline manifests, mixes and six stems each (FLAC) |
| `FILES.txt` | Every file with its size |

## Editing and rebuilding

The ads are data-driven: each `project/specs/<ad>.json` holds the shots, lines, captions, chips, music, SFX and end card.
Build notes are in `docs/RESUME.md`. In short (run inside `project/` on a machine with Python 3, ffmpeg, Node and the
Remotion packages from `remotion/package.json`; the scripts expect the project at `/home/user/v3`, so adjust `ROOT` if needed):

```
python3 bin/mk_get.py video <id>:<slug> ...        # re-download the Mixkit items listed in docs/license-manifest.md
python3 bin/comp3.py                               # composites, end cards, thumbnail backgrounds
python3 bin/build_v3.py specs/<ad>.json --render preview
python3 bin/build_v3.py specs/<ad>.json --render final
python3 bin/build_v3.py specs/<ad>.json --remix    # audio-only change, re-mastered onto the existing final render
python3 bin/qa_v3.py specs/<ad>.json out/ZOREV-<AD>-V3-FINAL.mp4
```

Left out on purpose: the raw Mixkit stock clips, music and SFX files (their licence allows use in your projects, not
redistribution as files; every item, page and licence check is listed in the manifest) and render intermediates.
The music, ambience and SFX stems contain those library sounds as part of each ad's mix; use them only inside these ads.

The thumbnail and end-card layouts also exist as editable frames in Figma (link in `docs/RESUME.md`).
