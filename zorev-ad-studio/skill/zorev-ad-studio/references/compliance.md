# Claims, offers and disclosure rules

The ads are only worth running if every word is true on the day they go live. Ad platforms reject — and customers
refund — on exaggerated claims, so this file is the gate before any render.

## Where truth comes from
1. `https://zorev.org/products.json?limit=50` — price, compare-at (none as of Dec 2026), variants, images.
2. Product pages (`/products/<handle>`) — feature copy, the set-discount block, shipping line.
3. `/policies/shipping-policy` and `/cart` — free-shipping threshold and fee.
Use plain `curl -A "Mozilla/5.0"`; do **not** use the Shopify admin API (the owner declined it).

## Verified offers (re-check each batch)
- Free standard US shipping on orders of **$50+**; $4.95 under $50.
- Set discounts: any 2 → 10 %, any 3 → 15 %, 4+ → 20 %; mix any products; applied automatically in the cart.

## Product rules
| Product | Price (Dec 2026) | Must not say / show |
|---|---|---|
| Hearth | $59.99 | real fire, heat, "warms the room"; combustion. Say "mist and light", "no real flame". |
| Nova | $59.99 | brightness numbers, "covers the whole room", sharper-than-real galaxy footage. 13 discs is verified. |
| Nimbus | $54.99 | sleep aid, health, humidity/medical benefits. Mood words only (rain, mist, cozy). |
| Medusa | $34.99 | "free shipping" on its own (under $50). State the threshold exactly. Never show or call it a living animal. |

## Never invent
Countdowns, "selling fast", stock levels, review counts or star ratings, "as seen on", discount codes,
before/after numbers. If it isn't on the live store, it isn't in the ad.

## Disclosure
The product clips with people were AI-generated (Higgsfield, made by the owner). Keep the small
"Includes AI-generated footage" label (top-left, y≈206) for the whole ad, and tick Meta's AI-disclosure option
when the owner uploads. Stock: Mixkit clips only with a 2160p file (free commercial licence). Music/SFX: Mixkit
licences (no attribution needed); record the source of each in the production report.

## Spend
Included allowances only: ElevenLabs free credits (≈300 credits per 2-take voiceover), Figma Starter
(3 pages, 1 variable mode). No credit purchases, no paid generators, no publishing, no store edits.
