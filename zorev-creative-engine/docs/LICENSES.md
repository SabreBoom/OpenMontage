# Licence manifest: ZOREV ORIGINAL ads (December 2026)

Everything in the finished ads was made on CPU with free, commercially usable tools, or comes from the store's own
Shopify product media. No paid generation, no stock library, no cloud GPU, no ElevenLabs output, no Higgsfield footage.
Check the linked licence pages again before you scale spend: licences can change.

## What is in the pictures

| Asset | Source | Licence / basis | Notes |
|---|---|---|---|
| Product photos and cut-outs (Hearth, Nova, Nimbus, Medusa) | Your Shopify product media | Your store's listing images, used to advertise the same products | Pixels unchanged apart from crop, scale, exposure match and camera moves. No generated product anywhere. |
| Rooms and people (living room, bedrooms, gaming desk, 5 fictional adults, plain desk lamp) | FLUX.2 [klein] 4B, run locally with stable-diffusion.cpp | Model: Apache-2.0 (Black Forest Labs). Text encoder Qwen3-4B: Apache-2.0. VAE: Apache-2.0. stable-diffusion.cpp: MIT | Prompts in specs/images.json, seeds fixed. People are fictional; no real person, likeness or celebrity was prompted or referenced. |
| Upscaling | realesr-general-x4v3 (Real-ESRGAN family) | BSD-3-Clause | 432×768 → 1080×1920 |
| Depth maps | Depth-Anything-V2-Small (ONNX) | Apache-2.0 | Only the Small model is Apache; Base/Large are non-commercial and were not used. |
| 2.5D camera moves, relighting, composites, end-card backdrops | This engine (engine/parallax.py, composite.py, endcards.py) | Own code | Relighting changes light only; nothing is added to or removed from a scene. |
| Macro water intro (Nimbus) | This engine (engine/water2d.py) | Own code, procedural | Abstract CG sound-design shot, not product footage. |
| Blender water test | Blender 4.5 LTS | GPL-3.0 (tool; renders are yours) | Tested, not used in the finals. |

## What is in the sound

| Asset | Source | Licence / basis | Notes |
|---|---|---|---|
| Character voices (5 designed voices) | Qwen3-TTS-12Hz-1.7B-VoiceDesign, run locally | Apache-2.0 | Each voice was designed from a written description (voice/jobs/voices.json). No cloning, no real person's voice, no voice actor's recording. |
| Backup cloning path | Chatterbox Turbo (Resemble AI) | MIT, with the built-in Perth watermark kept on | Set up to clone only the voices designed above. On this CPU build it returned non-finite audio before watermarking, so it produced nothing and is not in the finals. |
| Music beds and sound effects | audio/synth.py | Own code, procedural | No samples, no stock library. |
| Transcription / naturalness scoring | faster-whisper (MIT) + Whisper small.en (MIT); UTMOS-22 via SpeechMOS | Internal QA only | Not part of any output. |

## Editing, type and render

| Tool | Licence | Notes |
|---|---|---|
| Remotion 4.0.x | Remotion License: free for individuals and companies of up to 3 people | ZOREV qualifies as a one-person business. If the team grows past 3, a company licence is needed. |
| FFmpeg | LGPL/GPL build (tool) | Encodes and loudness measurement |
| Fonts: Bricolage Grotesque, Instrument Serif, Quicksand, Bungee, Rubik, DM Mono, Noto Color Emoji | SIL Open Font License 1.1 | Bundled under edit/public/fonts with their licence files |

## Voice models looked at and not used

| Model | Why not |
|---|---|
| ElevenLabs (free tier) | Free-tier output is not cleared for commercial ads. Not used. |
| Pocket TTS (Kyutai) | Weights are gated behind a per-voice permission form; voices with non-commercial terms (expresso, EARS) are excluded. Not used. |
| Kokoro-82M, KittenTTS | Apache-2.0 and fine to use. In the audition Kokoro scored cleanest (UTMOS 4.02 vs Qwen 3.95) but moved its pitch less and can't be directed per character; KittenTTS missed about a third of the words. Kokoro af_heart is the first fallback. |

## People and endorsements

All people on screen are AI-generated, fictional adults. They are not customers, creators or stock performers, and
nothing in the ads says or suggests that a real person uses or recommends the products. See AI-DISCLOSURE.md.
