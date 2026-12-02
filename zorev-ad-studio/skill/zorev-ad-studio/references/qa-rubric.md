# QA rubric (score each 1–10; ship at ≥ 8 everywhere, fix and re-render below that)

Score from the finished MP4's contact sheet (`contact_sheet.py`, one frame per second + loudness strip) and from
the `previews/<id>_qa.json` facts. Write the scores and the fixes into the production report.

| Category | 10 looks like | Common fixes |
|---|---|---|
| Hook (0–3 s) | payoff visual + sticker on frame 0, product not covered, sound starts immediately | sticker `from: 0`, move sticker y (330 ↔ 1120–1150), cut first shot tighter |
| Story / pacing | 5 beats readable with sound off; no shot > 3.8 s without new info; end card ≤ 4.5 s | split long shots, add a detail cut on a word |
| Visual quality | sharp, graded to the palette, no black/frozen frames, no AI artefacts on hands/faces in close-up | pick a different in-point, lower zoom (max ~1.28 on 720p sources) |
| People / continuity | one person, one room per ad; no identity change between clips | drop the mismatching clip (Medusa `tap_a` shows a different man) |
| Captions | every spoken word, lit on time, 1–3 words, inside the safe area, never over a face/product | `capY` per shot, `skip` under the hook |
| Audio | voice clear over music (ducked 7–9 dB), −14 ±1 LUFS, TP ≤ −1, SFX on the actions, no clicks at VO cuts | duck_db, SFX dB, segment `from/to` on silence |
| Brand / offer accuracy | live price, exact shipping rule, verified offer, Cormorant/Instrument Sans, palette | re-check `products.json`; Medusa never "free shipping" alone |
| Compliance | no invented claims, AI-disclosure label present, licences recorded | see `compliance.md` |
| Delivery spec | `checks ALL PASS` in `finish_ad.py` | – |
