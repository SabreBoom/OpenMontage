# ZOREV ad studio: production report (2026-12-02)

Four finished vertical ads, one per product, rendered and verified. Nothing was published, nothing was bought, and
the store was not touched.

## Deliverables
| File | Length | Size | Frame rate | Video | Audio | Loudness | File size | Delivery checks |
|---|---|---|---|---|---|---|---|---|
| `final-ads/01-hearth-flame-ad.mp4` | 25.6 s | 1080×1920 | 30/1 | H.264 High L4.2, 7774 kb/s, BT.709 | AAC-LC 48 kHz stereo 256 kb/s | -14.2 LUFS / -1.5 dBTP | 25.72 MB | ALL PASS |
| `final-ads/02-nova-planetarium-ad.mp4` | 25.8 s | 1080×1920 | 30/1 | H.264 High L4.2, 8670 kb/s, BT.709 | AAC-LC 48 kHz stereo 271 kb/s | -14.3 LUFS / -1.1 dBTP | 28.86 MB | ALL PASS |
| `final-ads/03-nimbus-rain-cloud-ad.mp4` | 28.8 s | 1080×1920 | 30/1 | H.264 High L4.2, 7695 kb/s, BT.709 | AAC-LC 48 kHz stereo 267 kb/s | -14.8 LUFS / -1.2 dBTP | 28.7 MB | ALL PASS |
| `final-ads/04-medusa-jellyfish-ad.mp4` | 23.0 s | 1080×1920 | 30/1 | H.264 High L4.2, 7109 kb/s, BT.709 | AAC-LC 48 kHz stereo 265 kb/s | -14.7 LUFS / -1.3 dBTP | 21.23 MB | ALL PASS |

Checks (`scripts/finish_ad.py`, ffprobe and ebur128): 1080x1920, 30/1 CFR, H.264 High, yuv420p, AAC 48 kHz stereo,
+faststart, length 20–30 s, −14 ±1 LUFS, true peak ≤ −1 dBTP, no black or dropped frames. Facts per file are in
`previews/<id>_qa.json`.

Other deliverables:
- **Thumbnails** (Reels covers, 1080×1920, designed in Figma): `thumbnails/01..04-*-thumbnail.jpg`
- **End cards** (Figma exports): `figma-assets/endcard-*.png`
- **Storyboards**: `storyboards/storyboards-figma.jpg` (8 frames per ad, with timings, VO and sound) and `storyboards/*-shotlist.md`
- **Scripts**: `scripts/final-scripts.md`; specs in `scripts/specs/*.json`
- **Captions**: burned in; also `captions/<id>.srt` for the platform's caption track, and `captions/<id>_captions.json`
- **Ad copy**: `ad-copy/ad-copy.md` (three primary texts per ad, plus headline, description, CTA and UTM URLs) and `ad-copy/meta-ads-bulk.csv`
- **Research**: `research/environment.md`, `research/store.md`, `research/creative-research.md` (14 references), `research/products.json`
- **QA**: `previews/contact-sheets/*.jpg` (one frame per second plus a loudness strip) and `previews/stills/`
- **Skill**: `skill/zorev-ad-studio/` (installed as `~/.claude/skills/zorev-ad-studio`), packaged as `skill/zorev-ad-studio.skill`
- **Figma file**: "ZOREV Ad Studio: design system and end cards" (key `4fnHq4J4WmrxjnX6F3zJXR`). Pages:
  - Design system: tokens, text styles, 6 components.
  - Storyboards.
  - End cards + thumbnails.

## The four ads
| Ad | Hook (0–3 s) | Story | Voice (ElevenLabs `eleven_v4`) | Music |
|---|---|---|---|---|
| Hearth | flame close-up, then her hand passes through the "flames". Sticker: "THAT'S NOT REAL FIRE?! 🔥" | grey room → remote click → warm colour floods back → mist proof → cozy → 3 light colours → hero → end card | Kaylin (bright, surprised) | Mixkit "Lo-Fi 02", low-passed during the "before" |
| Nova | galaxy on the ceiling. Sticker: "YOUR BEDROOM COULD LOOK LIKE THIS 🌌" | ordinary bedroom → product → click, dark, galaxy on the drop → tilt and focus → 3 galaxy designs with "13 interchangeable discs" → him under the stars | Jeffery S (expressive, curious) | "Vastness" switching to "Digital Clouds" at its drop, plus a sub boom |
| Nimbus | macro rain drops. Sticker: "RAINY NIGHT VIBES 🌧️" | rainy night outside → book under a blanket → cloud on the nightstand → she presses it → 6 s ASMR beat ("Rain. / Mist. / Cozy nights.") → hero | Gabby (soft, intimate) | "Forest Mist Whispers" plus a real rain bed, music dipped 9 dB in the ASMR beat |
| Medusa | jellyfish macro. Sticker: "YOUR DESK NEEDS THIS 🪼" | his desk in grey → glitch and flash on "Not anymore" → he taps, colour cycles → macro → his setup → "tentacles rotate on their own" → hero | Julius (young creator, confident) | "Brainiac", muffled during the "before" |

Each ad has one person, in one room. The people in the product clips differ between ads and stay consistent within
each ad. The Medusa clip with a different-looking man (`tap_a`) was dropped.

## QA scores (out of 10, scored from the final files)
| Category | Hearth | Nova | Nimbus | Medusa | Notes |
|---|---|---|---|---|---|
| Hook | 9 | 9 | 9 | 9 | the payoff visual and the sticker are on frame 0 (fixed in pass 2) |
| Story / pacing | 9 | 9 | 9 | 9 | 5 beats, readable with the sound off; end card ~4.2–4.4 s |
| Visual quality | 8 | 8 | 8 | 8 | the 720p product clips are upscaled to 1080, so they're slightly soft at full zoom; graded to each palette |
| People / continuity | 10 | 9 | 10 | 10 | Nova's "before" is a stock bedroom with no person in it |
| Captions | 9 | 9 | 9 | 9 | word-lit, safe area, cut at shot boundaries (pass 2) |
| Audio | 8 | 8 | 9 | 8 | scored from measurements and waveform: VO ducking, SFX on the actions, −14 LUFS |
| Brand / offer accuracy | 10 | 10 | 10 | 10 | live prices; free shipping only where true; Medusa states the $50 rule |
| Compliance | 10 | 10 | 10 | 10 | no invented claims; AI-footage label on screen |
| Delivery spec | 10 | 10 | 10 | 10 | ALL PASS |

What changed between passes:
- **Pass 1 (all four rendered):** hook stickers moved off the product (Nimbus and Medusa); a dark backdrop added
  behind the Nimbus list text; Nova's "before" bedroom re-cropped to show the lamp and bed; Medusa tentacle chip
  added; AI label moved to y 206; Hearth chip moved off the flame window; audio true-peak headroom −1.5 dBTP for AAC.
- **Pass 2 (final):** hook visible on frame 0; caption cards end at shot cuts; Nimbus rain shot brightened, first line
  and sound start sooner.

## Tools used
- **Remotion 4.0.547:** composition `ZorevAd` with shots and grades, word captions, hook stickers, chips, light FX,
  grain and end card.
- **FFmpeg 6.1:**
  - footage prep (Lanczos 720→1080, 24→30 fps retime or frame-blend, 4K stock 9:16 crops);
  - two-pass loudnorm, H.264/AAC delivery, ffprobe verification.
- **ElevenLabs** (connector, free tier): 4 voices, 2 takes each.
- **whisper.cpp small.en (Whisper):** every take transcribed to verify the words.
  - Caption timing uses ElevenLabs' own word alignment, because Whisper's word times drifted up to 0.46 s.
- **Figma** (connector): design system, end cards, thumbnails, storyboards.
- **Ghost Editor library:** licensed Mixkit music, SFX kit, Mixkit stock fetcher.
- **Python** (numpy, scipy, librosa):
  - audio mix: ducking, low-pass "before" sections;
  - take analysis;
  - QA contact sheets.
- **Skill Creator:** structure, validation and packaging of the `zorev-ad-studio` skill.
- **Not used:**
  - ComfyUI, Wan 2.2, LTX-Video and Blender: no GPU, not installed, and real footage looked better.
  - Higgsfield, Canva video, Cloudinary generation: paid or out of credits.
  - Shopify admin: declined by the owner.

## Sources and licences
- **Product clips:** the owner's own Higgsfield generations (AI people), from `zorev-video-studio/public/source/hf/`.
- **Product photos:** zorev.org product images (public CDN).
- **Stock video:** Mixkit Stock Video Free License (commercial use). Only clips offered in 2160p were used, which is
  the licensed tier:
  - 3112, master bedroom;
  - 22729, forest in the rain;
  - 1724, reading a book;
  - 1751, rain on water.
- **Music:** Mixkit Stock Music Free License: Lo-Fi 02 (Lily J), Vastness (Andrew Ev), Digital Clouds and Brainiac
  (Alejandro Magaña), Forest Mist Whispers (Mixkit #148).
- **Sound effects:** Mixkit Sound Effects Free License (`sound-effects/manifest.json` lists each one with its id),
  plus the Ghost Editor kit (deep boom, reverse whoosh).
- **Fonts:** Instrument Sans and Cormorant (SIL Open Font License), the zorev.org theme fonts.

## Costs
| Service | Used | Cost |
|---|---|---|
| ElevenLabs | 2,268 of 10,000 included monthly credits | $0 |
| Figma | Starter plan (hit the MCP tool-call limit at the very end) | $0 |
| Mixkit | free licences | $0 |
| Everything else | local CPU | $0 |

## Limitations (honest)
- **Footage:**
  - No new footage was filmed or generated; the product clips are the owner's earlier AI generations (720p, upscaled).
  - A GPU would allow ComfyUI, Wan or LTX for extra angles.
  - The "before" shots come from grading the same clips or from licensed stock.
- **AI people:** the people are AI-generated, so the ads carry an "Includes AI-generated footage" label. Tick Meta's
  AI-disclosure box when uploading.
- **Audio:** I can't listen to audio; the mixes were judged by loudness, ducking curves, waveforms and Whisper
  transcripts. A human listen before spend is recommended.
- **Stock search:** Pexels search is blocked from this sandbox (Cloudflare), so stock came from Mixkit only.
- **Figma:**
  - The Starter plan allows 3 pages and 1 variable mode, so product palettes are separate variables.
  - The plan's MCP call limit stopped the export of the design-system board PNG; the board is in the Figma file.
  - The server renderer drops colour emoji, so the Figma thumbnails have no emoji; the videos keep them.
- **Data freshness:** prices and offers were verified on 2026-12-02. Re-check before launching (`research/store.md`).
- **Skill evals:** test cases are written in the skill's `evals/` folder but were not run, because each run would
  render video and spend voice credits.
