# Figma: design system, end cards, thumbnails, storyboards

File: **"ZOREV Ad Studio: design system and end cards"**, key `4fnHq4J4WmrxjnX6F3zJXR` (team plan: Starter →
max 3 pages, variables limited to 1 mode, so product palettes are separate variables, not modes).

Pages
- **Design system** — variables `ZOREV` (brand/ink, charcoal, graphite, cream, stone, zorev-orange, white;
  hearth|nova|nimbus|medusa/accent, glow, deep), text styles (Display/Product name = Cormorant Medium 150,
  Hook/Sticker = Instrument Sans Bold 82, Caption/Word = Instrument Sans Bold 78, Commerce/*, Label/*), components
  `Hook sticker` (2:78), `Chip` (2:83), `CTA pill` (2:85), `Caption card` (2:87), `End card` (2:91),
  `Safe zone 9:16 (Meta Reels)` (2:106).
- **Storyboards** — one row per ad: frames from the rendered ad at each beat + time, VO, on-screen text, sound.
- **End cards + thumbnails** — End card instances per product (photo, live price/offer, accent colours) and 9:16
  Reels covers (frame from the ad + hook sticker + product chip, text inside the centre 3:4 grid crop).

Workflow (Figma MCP)
1. `create_session` with the file key; load the `figma-use` and `figma-generate-design` skills before `use_figma`.
2. Images: `use_figma` cannot fetch URLs or use `createImageAsync`. Upload local JPGs with `upload_assets`
   (no nodeIds → it creates frames on the given page and returns `imageHash`), then copy each `imageHash` into the
   target fills inside `use_figma`, and delete the temporary frames. (Instance sub-layer ids can't be upload targets.)
3. The server renderer drops colour emoji: keep emoji out of Figma text (they're in the video's hook stickers).
4. Export with `download_assets` (`defaultFormat: png|jpg`) and `curl` the returned URL into `figma-assets/` or
   `thumbnails/` (URLs expire quickly).
5. Each `use_figma` call is atomic: on error nothing persists, so fix and retry the whole script.
