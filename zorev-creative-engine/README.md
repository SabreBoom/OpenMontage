# zorev-creative-engine

A $0, CPU-only ad engine for ZOREV. It turns a JSON spec into a finished 9:16 ad: generated rooms and people,
the real product composited in from your Shopify photos, 2.5D camera moves, designed voices, procedural music and
sound, a Remotion edit, a broadcast-safe master and a QA report.

No GPU, no paid API, no stock library. It runs on a 4-core CPU box (the Higgsfield sandbox "xl" size).

## Folder map

| Path | What it does |
|---|---|
| `engine/imagegen.py` | Local image generation with stable-diffusion.cpp + FLUX.2 [klein] 4B (Apache-2.0). ~3.5 min per 432×768 image on 4 cores. |
| `engine/upscale.py` | Real-ESRGAN general x4v3 (BSD-3) upscaler to 1080×1920. |
| `engine/depth.py` | Depth-Anything-V2-Small (Apache-2.0) depth maps. |
| `engine/composite.py` | Puts a real product cut-out into a scene (exposure/tint match, contact + soft shadow, reflection, light wrap, glow) and relights scenes (harsh / night / dusk / warm) from their depth map. |
| `engine/parallax.py` | 2.5D camera: steep-parallax ray march over the depth map, dolly push, aim, shake, depth of field, grade keyframes, particles. |
| `engine/water2d.py` | Procedural slow-motion macro water that loops exactly (Nimbus intro). |
| `engine/endcards.py` | End-card plates per personality with the real product. |
| `engine/mix.py` | Dialogue chain (room/whisper/phone spaces), ducking, stems, master to -14.6 LUFS / -2 dBTP. |
| `engine/build_ad.py` | Builds one ad from a spec: shots → mix → Remotion → master → MP4. `--variant` builds an alternate opening. |
| `engine/qa.py` | Technical QA: format, duration, loudness, black/freeze frames, frame sheet. |
| `engine/prep_assets.py` | One pass after image generation: upscale, crops/cleanup, depth, relights, composites, end cards. |
| `engine/boot.sh` | Brings up Blender, the Remotion project and the Python venvs on a fresh box from caches in /home/user/ce. |
| `audio/synth.py` | Procedural SFX kit and four music beds (lo-fi e-piano, dreamy pad, rain pad, chiptune). |
| `voice/` | Qwen3-TTS VoiceDesign and Chatterbox Turbo runners, Kokoro/KittenTTS auditions, scoring, take picker, stitcher. |
| `edit/` | Remotion 4 project: one data-driven composition, four personalities (captions, chips, end cards, fonts). |
| `specs/` | Everything that defines the ads: images, composites, crops, relights, and one spec per ad with its variants. |
| `blender/water_macro.py` | Blender Cycles water test (kept for reference; the finals use water2d). |

## Run it (on the render box)

```bash
bash sync.sh <commit-sha>                        # pull this folder into /home/user/ce
bash engine/boot.sh vk vq edit                   # venvs + Remotion from the local caches
python3 engine/imagegen.py specs/images.json --budget 560          # repeat until all images exist (~3.5 min each)
bash voice/run_qwen.sh voice/jobs/run1_qwen_design.json build/voice/takes
/tmp/vk/bin/python voice/score.py build/voice/takes voice/jobs/final_texts.json build/voice/scores_run1.json
python3 voice/pick.py build/voice/scores_run1.json build/voice/takes build/voice/final voice/jobs/slots.json
/tmp/vk/bin/python engine/prep_assets.py          # upscale, crops, depth, relights, composites, end cards
/tmp/vk/bin/python engine/build_ad.py specs/hearth.json --render preview
/tmp/vk/bin/python engine/build_ad.py specs/hearth.json --render final --name ZOREV-HEARTH-ORIGINAL
/tmp/vk/bin/python engine/build_ad.py specs/hearth.json --render final --variant hookA --name ZOREV-HEARTH-HOOK-A
/tmp/vk/bin/python engine/qa.py specs/hearth.json out/ZOREV-HEARTH-ORIGINAL.mp4 'specs/hearth.json#hookA' out/ZOREV-HEARTH-HOOK-A.mp4
```

Background jobs on the sandbox stop at 15 minutes, so long steps are written to skip finished work and resume.

## Make a new ad

1. Add the scenes and people you need to `specs/images.json` (prompt, seed, size). Leave an empty surface where the
   product will go. People must be fictional adults.
2. Add a composite to `specs/comps.json`: background, product cut-out, width in px at the product's **real size**
   (check the dimensions in the store description), bottom-centre position, light match.
3. Write the spec (copy one in `specs/`): `shots` (parallax blocks, images, videos or `water`), `lines` (voice takes and
   when they start), `hooks`, `chips`, `tags`, `sfx`, `ambience`, `music`, `end`, and `variants` for alternate openings.
4. Every claim on screen must come from the live product description; prices and offers from the store that day.

## Hard rules baked in
- Product pixels are only ever Shopify photos (camera moves and exposure/tint matching only).
- Generated people carry an on-screen "AI-generated person" tag; end cards carry the AI note.
- No fake lip-sync: people are stills with camera motion; voices play as voice-over.
- Relighting changes light only. Procedural effects never stand in for the product's own effect.
- No paid credits or APIs. Licences: docs/LICENSES.md.
