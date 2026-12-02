---
name: zorev-ad-studio
description: "Produce finished, conversion-focused vertical (9:16, 1080x1920, 30 fps) product video ads for the ZOREV store (zorev.org: Hearth, Nova, Nimbus, Medusa, or any new ZOREV product) from real footage, a cloned voice-over, licensed music/SFX, word-synced captions and a branded end card, rendered with Remotion and finished with FFmpeg to Instagram/Facebook/TikTok spec. Use this skill whenever the user wants a ZOREV ad, Reel, TikTok, UGC-style product video, a new ad variant or hook test for one of these products, a re-cut of the existing ads, thumbnails/end cards/ad copy for them, or asks to 'make another video like the Hearth/Nova/Nimbus/Medusa ad', even if they don't say 'skill' or name every step."
---

# ZOREV Ad Studio

Turns one product into one finished, verified ad MP4 (plus thumbnail, end card and copy). The pipeline was built and
proven on four ads (Hearth, Nova, Nimbus, Medusa, Dec 2026); the code lives in `scripts/` and `assets/remotion/` of
this skill, and the working project is `zorev-ad-studio/` in the OpenMontage repo.

Why it's built this way: the machine is CPU-only, so local diffusion video is out. Real footage of the product
(store photos, the owner's own product clips, licensed 4K stock for "before" moments) + strong editing beats
AI-looking B-roll anyway. Everything is deterministic and re-renderable from one JSON spec per ad.

## The non-negotiables (read first)
These come straight from the owner's brief; breaking one makes the ad unusable no matter how good it looks.
- **Truth from the live store only.** Prices, offers and features come from `https://zorev.org/products.json` and the
  product/shipping pages (public). Never use the Shopify admin (the owner declined it), never invent discounts,
  timers, scarcity, reviews or health claims. Medusa ($34.99) is under the $50 free-shipping threshold: never say
  "free shipping" for it alone. See `references/compliance.md`.
- **No spending.** Use included allowances only (ElevenLabs free credits, Figma Starter). Don't buy credits, don't
  publish ads, don't touch the store or account settings.
- **One person per ad, in one consistent place.** Never cut between different-looking people or mismatched rooms
  (the owner rejected that). People in the product clips are AI-generated: keep the "Includes AI-generated footage" label.
- **Never claim a video exists until `finish_ad.py` printed `checks ALL PASS`** for that file.

## Pipeline (one ad = one spec)
1. **Facts** — fetch `products.json` + the product page; write price, variants, verified features and the current
   offers into `research/store.md`. Re-check before every new batch (prices change).
2. **Footage** — list what exists: store photos (`product-assets/<id>/`), product clips, licensed stock. Contact-sheet
   every clip (frames at 8 times) and pick in-points by eye. Stock: Mixkit clips **only with a 2160p file** (that's
   the free commercial licence) via Ghost Editor's `broll_fetch.py get mixkit:<id>`; Pexels search is Cloudflare-
   blocked in headless sandboxes. Then `python3 scripts/tools/prep_footage.py` → 1080x1920 30 fps `.rt` (every source
   frame once, 1.25x) and `.rs` (real speed, frame-blended) versions in `remotion-project/public/footage/`.
3. **Script + voice** — 5 beats: hook (0–3 s), problem/before, activation/reveal, benefits/details, hero + CTA; end
   card last ~4 s. Write the VO as one take with `eleven_v4` audio tags (`[surprised]`, `[whispers]`, `[pause]`…),
   one distinct library voice per product (`references/voices.md`), `creative_generate_speech` (default 2 takes,
   never re-call to "retry": each call spends credits). Download both takes, keep the ElevenLabs word alignment from
   the generation result as `voiceovers/alignment/<id>.json`, transcribe both takes with
   `scripts/tools/whisper_words.py` to confirm every word is right, pick the take by expressiveness
   (pitch spread via librosa) and fit to the product's tone.
4. **Spec** — `scripts/specs/<id>.json` (format: `references/spec-format.md`): VO segments placed on the beats, shots
   with in-points/zoom/grade, hook sticker, chips, FX, music, SFX, end card, `claims_check`.
5. **Build** — `<python with numpy scipy soundfile> scripts/build_ad.py <id>`: places the VO phrases, mixes music
   (muffled where the room is still "before", ducked 7–9 dB under every word), ambience and SFX, masters to −14 LUFS /
   −1.5 dBTP, and writes Remotion props with word-synced caption cards (clamped at shot cuts) + an SRT.
6. **Look before rendering** — `node stills.mjs <id> <t1> <t2> …` (in `remotion-project/`) renders single frames; check
   the hook doesn't cover the product, captions sit in the safe area, text is readable on bright shots.
7. **Render + finish** — `bash scripts/render_all.sh <id>`: Remotion picture (silent) → `finish_ad.py` muxes the mix,
   repairs renderer black frames, encodes H.264 High/AAC 256k/faststart/BT.709 and runs the delivery checks
   (1080x1920, 30/1, H.264 High, AAC 48 k stereo, 20–30 s, −14±1 LUFS, TP ≤ −1). ~2.5 min render per 26 s ad.
8. **QA** — `python3 scripts/tools/contact_sheet.py final-ads/<file>.mp4 previews/contact-sheets/<id>.jpg 1.0`: look at
   every second + the loudness strip; score each category (`references/qa-rubric.md`), fix the spec, re-render.
9. **Package** — Figma end card + thumbnail (`references/figma.md`), ad copy (3 primary texts A/B/C, headline,
   description, CTA, UTM URL) in `ad-copy/`, `python3 scripts/tools/write_docs.py` for scripts/shot lists, update
   `production-report.md`.

## Craft rules that made these ads work
- Open on the payoff (flame, galaxy, rain, glow), never on a box. Hook sticker visible on frame 0.
- "Before" lives in the *same* world: drain the colour/light of the product's own room (grade `sat≈0.1, bright≈0.68,
  cool tint`), then ease back to full colour on the activation (0.3–0.55 s ramp) with a click + bloom + punch-in.
- Sound sells: a click before every activation, an impact/bloom on the reveal (Nova: music drop + sub boom exactly
  on the galaxy), real rain/drips pushed up when narration stops (Nimbus ASMR beat).
- Captions: 1–3 words, spoken word lit in the product accent, 9 px ink outline, centre y≈1150 (or 760/1236 per shot
  to clear faces/products). Keep key text out of the top 14 %, bottom 35 %, 6 % sides.
- End card (y 250–1420): store photo, name in Cormorant, live price in accent, verified shipping/offer line, one CTA
  "Shop at ZOREV.org →".
- `references/creative-playbook.md` has the per-product beat sheets and what each research example taught.

## Files
- `scripts/build_ad.py`, `scripts/finish_ad.py`, `scripts/render_all.sh` — the core pipeline
- `scripts/tools/` — `prep_footage.py`, `whisper_words.py`, `contact_sheet.py`, `write_docs.py`
- `assets/remotion/` — the `ZorevAd` composition (Shot, Captions, Texts, EndCard, Fx), fonts (OFL), grain tiles,
  `stills.mjs`. Copy into a project's `remotion-project/` and symlink a Remotion 4.0.547 `node_modules`; run
  `build_ad.py` once first (Root.tsx imports `props/hearth.json` as the default props).
- `assets/example-spec-hearth.json` — a complete, rendered spec to copy from.
- `references/` — spec format, compliance, voices, Figma, QA rubric, creative playbook
- Paths: scripts resolve the project root from their own location; override with `AD_STUDIO`, `SOURCE_CLIPS`,
  `GHOST_LIBRARY`, `WHISPER_CPP` env vars.
