# What is real and what is AI in the ZOREV ORIGINAL ads

## Real
- **Every product you see.** Hearth, Nova, Nimbus and Medusa only ever appear as your Shopify product photos or cut-outs
  of them. Camera moves, crops and exposure/tint matching are the only changes. No generated or redrawn product.
- **Every product claim.** On-screen chips, end cards and voice lines only say what the live product description says
  (checked 2026-12-09): see AD-COPY.md.
- **Prices and offers** as set in the store that day.

## AI-generated or procedural
- **People.** Five fictional adults (Hearth woman, Nova man, Nimbus woman, Medusa gamer). Made locally with FLUX.2 [klein] 4B.
  They are not customers or creators and do not endorse anything. They are stills with camera motion only: nothing
  animates a mouth, so there is no fake lip-sync. The lines play like a voice-over.
- **Voices.** Designed from text descriptions with Qwen3-TTS VoiceDesign. Not cloned from anyone.
- **Rooms.** The living room, bedrooms and gaming desk are generated. Night and "big light" versions of a room are the
  same picture relit from its depth map.
- **Nimbus intro water.** A procedural CG slow-motion water shot, used as a sound-design hook. It is not footage of
  the Nimbus and does not show its rain effect; the real product appears in your photos right after.
- **Music and sound effects.** Synthesised in code.

## On-screen disclosure (in every version)
- A small "AI-generated person" tag sits in a corner whenever a generated person is on screen.
- Each end card carries a one-line note, for example "AI-generated people & voices · real product photos"
  (Nimbus: "AI-generated person & voice · CG water intro · real product photos").

Why it is on: New York's synthetic-performer disclosure law (in force since June 2026) requires a conspicuous notice
in ads that use AI-generated people, and Meta and TikTok ask advertisers to label realistic AI people. With the tag on,
you do not need to exclude New York from targeting. If you ever want versions without the tag, remove the "tags"
blocks and the end-card "disclosure" line from the spec and rebuild, and then exclude New York.

## What still needs a human
- Listen to every final with headphones before paying to run it. The voices were checked by transcription and
  automatic naturalness scores, not by ear.
- Compare each ad against the product in hand once (colors, size, mist and rain look) so nothing reads bigger or
  brighter than what arrives.
