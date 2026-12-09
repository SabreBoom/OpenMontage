Transcript note: Hearth scores 96% only because Whisper wrote the homophone "missed" for "mist"; every other word in all
four ads was heard as written.

## Visual and compliance review

Done by Claude by looking at rendered frames: dense frame strips of every preview, then the safe-zone frame sheets of the
finals in `qa/`. Three passes per ad: story and timing (previews), compliance / captions / safe zones (previews and finals),
technical QA (finals, tables above).

Fixes made after the first review pass:

- Nova: hook moved down to y 1000 so it no longer covers a face; end-card price colour and CTA ink changed for contrast;
  the s07 push-in softened to 1.15–1.45×.
- Nimbus: hook given a solid panel for legibility; s03 re-cut (clip 31417 from 0.5 s, reframed); shorter end-card disclosure
  so it fits on one line.
- Medusa: captions moved to y 1040 so they clear the performers; opening shot replaced with a crop of the store desk photo
  that leaves out the supplier's arrow graphics.
- Medusa, after final QA: music ducked 2 dB deeper under speech (voice-over-music gap 7.1 → 9.2 dB) and dipped another 5 dB
  under "You named your lamp?", because a Whisper check of the mix heard "lap"; the clean dialogue stem was always heard as
  "lamp". Re-mastered onto the same final picture; both Whisper models now hear "lamp".

What the final frame sheets show:

- Hooks, captions, chips, price and CTA sit inside the safe zone; nothing important sits in the lower-right button area.
- The **DRAMATIZATION** tag is on screen through every skit; each end card carries the disclosure line
  ("Dramatization · stock actors · AI-generated voices"; Nimbus: "Dramatization · stock actors · AI voices · sound added in edit").
- Dialogue is laid over hands, objects, rooms and product shots, or over performers whose mouths stay closed; no line is
  assigned to a performer on camera. Speakers are labelled as off-camera voices in the SRT files.
- Stock performers appear only in the problem/reaction beats, never next to a product claim, never holding or reviewing the
  product, and never described as customers. Each ad uses a different set of Mixkit performers; no clip is reused across ads.
- Every product shot is a real store photo (or a cut-out of one) moved by the camera only. No projection, mist, water or
  tentacle movement was drawn or simulated.
- Claims on screen match the live store as read on 2026-12-08: prices, "cool-mist flame effect · no real fire",
  "timer · remote · auto shut-off", "rotating projection · 13 discs", "adjustable focus", "humidifier + aroma",
  "7-color LED · USB powered", "color-shifting light", "rotating tentacles · touch + sound modes", "rechargeable · acrylic stand".
  No reviews, ratings, scarcity, urgency, health or sleep claims, and no delivery dates.
- Each ad has its own look inside one brand: Hearth amber and charcoal with serif word-reveal captions; Nova navy and violet
  with chat-bubble captions; Nimbus cloud blue and cream with soft rounded captions; Medusa charcoal with violet/cyan accents
  and terminal-style typewriter captions.

## What still needs a person (not verifiable here)

1. **Listen to all four ads on a phone.** Claude cannot hear audio; voices, pronunciation, music choice and sound-effect timing
   were checked only by measurement and transcript.
2. **Watch each stock shot at full speed** while its line plays and confirm no performer appears to be talking.
3. **Confirm the product photos** (store / supplier gallery images, including the charcoal studio shots and the Nova galaxy-room
   photo) may be used in paid ads and match the units you ship.
4. **Confirm Remotion licence eligibility** (free for individuals and companies with up to 3 people), or buy a company licence.

Until 1–4 are done, none of the four ads is cleared for paid advertising.
