# ZOREV creative engine: ORIGINAL ads log (Dec 9, 2026)

## What was delivered
- 4 finished ads, 1080×1920, 30 fps CFR, H.264 High, AAC 48 kHz stereo, -14.7 LUFS, 13.0–14.3 s:
  ZOREV-HEARTH-ORIGINAL, ZOREV-NOVA-ORIGINAL, ZOREV-NIMBUS-ORIGINAL, ZOREV-MEDUSA-ORIGINAL.
- 2 alternate opening hooks per product (HOOK-A, HOOK-B): 8 more MP4s.
- Thumbnails, SRT captions, ad copy (docs/AD-COPY.md), licence manifest, AI disclosure, QA report,
  voice audition WAVs + scores, generated images, 2.5D shots, music and SFX, the engine code.

## Links

| File | Link |
|---|---|
| ZOREV-HEARTH-ORIGINAL | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/7f18a2f9-dfb5-4209-89e9-955963e70533.mp4 |
| ZOREV-NOVA-ORIGINAL | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/b250b492-e32c-40f5-b7c1-58d97769e99e.mp4 |
| ZOREV-NIMBUS-ORIGINAL | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/ec1cb5fb-e2a1-4396-8ce6-798bc307bbe4.mp4 |
| ZOREV-MEDUSA-ORIGINAL | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/533ae575-b9e0-4f70-a6a6-32d181552fb1.mp4 |
| ZOREV-HEARTH-HOOK-A | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/29e4fc76-7d1b-4b95-bc44-0056fcec67ab.mp4 |
| ZOREV-HEARTH-HOOK-B | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/ec8d8289-8442-4a43-9362-70229221c4f7.mp4 |
| ZOREV-NOVA-HOOK-A | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/444eb033-2e81-4421-827a-53bef3b328fd.mp4 |
| ZOREV-NOVA-HOOK-B | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/68fd6dde-6354-4b2d-92d3-bc9bd1b1ba8e.mp4 |
| ZOREV-NIMBUS-HOOK-A | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/4f69d1a2-c4af-4eaf-814d-9dd1e7e37bca.mp4 |
| ZOREV-NIMBUS-HOOK-B | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/f4b74929-8008-48ab-aa90-be4dffab4225.mp4 |
| ZOREV-MEDUSA-HOOK-A | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/7ed9497c-95fb-4968-8356-b2eb954d04b3.mp4 |
| ZOREV-MEDUSA-HOOK-B | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/30650100-ed17-418e-8167-0e48b8e984b4.mp4 |
| Thumbnails (Hearth, Nova, Nimbus, Medusa) | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/93088b57-39ac-4b89-b5d9-628c713332ba.jpg · https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/3d4f8982-83e0-4ed5-8e00-8d80ab4f5b8f.jpg · https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/d4b4e7bc-7e16-46ce-b7b3-fe7c0ace555a.jpg · https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/9dd8da2f-1fe6-40ac-90be-bce783bf0eed.jpg |
| Full package (zip, 261 MB) | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/40892388-343a-40c9-add8-77f66201ba8c.zip |

## Engine
- Code: GitHub SabreBoom/openmontage, branch `zorev-creative-engine`, folder `zorev-creative-engine/`.
- CPU only, $0: FLUX.2 [klein] 4B via stable-diffusion.cpp (images), Real-ESRGAN general x4v3 (upscale),
  Depth-Anything-V2-Small (depth), own 2.5D parallax renderer, own procedural water (water2d), Qwen3-TTS VoiceDesign (voices),
  procedural music/SFX, Remotion 4 edit, FFmpeg master + QA.
- Render box: Higgsfield sandbox (xl = 4 CPU / 16 GB, no GPU). Background jobs capped at 15 min; everything resumes.

## Decisions
- Product pixels only ever from Shopify photos; real sizes respected in composites (Medusa is 8.5 × 16.6 cm).
- AI people tagged on screen + end-card AI note in every version (NY synthetic-performer law).
- No fake lip-sync: people are stills with camera motion; voices play as voice-over.
- Nimbus intro water is procedural CG, named in the end-card note; not product footage.
- Blender water test dropped for the finals (too dark/slow on CPU); procedural water2d used instead.
- Voices: Qwen3-TTS VoiceDesign in the finals (most expressive, directable). Audition: Kokoro scored cleanest (UTMOS 4.02 vs 3.95), KittenTTS missed a third of the words, Chatterbox Turbo returned NaN audio on CPU before its watermark step (not forced).
- Store not modified. Prices and offers verified read-only on 2026-12-09.

## Open items for the owner
- Listen to every final with headphones before paying to run it (voices were checked by transcript + score, not by ear).
- Record 10-second phone clips of each real product working (Hearth mist, Nimbus rain, Nova rotating, Medusa tentacles):
  the engine can swap them in for the photo shots; real motion will beat camera moves on stills.
- Test: ORIGINAL vs HOOK-A vs HOOK-B per product, judge on 3-second view rate and hold rate.
