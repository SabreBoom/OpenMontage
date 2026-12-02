# ZOREV store facts (source of truth: the live public store, checked 2026-12-02)

Sources: `https://zorev.org/products.json` (saved as `products.json`), product pages, `/policies/shipping-policy`,
`/cart` (saved as `page_*.html`). The Shopify admin was **not** used.

## Prices (live, no compare-at / no sale price)
| Product | Price | Variants | Images used |
|---|---|---|---|
| Hearth Flame Mist Diffuser | **$59.99** | Black / Wood Base, Light Wood Grain, Bronze (USB 5V) | `product-assets/hearth/01..05` |
| Nova Home Planetarium Projector | **$59.99** | Black, White | `product-assets/nova/01..03` |
| Nimbus Rain Cloud Diffuser | **$54.99** | – | `product-assets/nimbus/01..03` |
| Medusa Jellyfish Mood Lamp | **$34.99** | – | `product-assets/medusa/01..05` |

## Offers (verified on every product page, cart and shipping policy)
- Announcement bar: "Free US shipping on orders over $50" · "Build a set, save up to 20%"
- Shipping policy: "Free standard shipping on orders of $50 or more", "$4.95 standard shipping on orders under $50"
- Set discounts: "Buy any 2 items and save 10%", "Buy any 3 and save 15%", "Buy 4 or more and save 20%"
- "You can mix products, and the discount is applied automatically in your cart" / "The discount applies itself in your cart"
- No countdowns, no stock scarcity, no review counts are used in the ads (none were verified, so none were invented).

**Medusa ($34.99) is under the $50 threshold**: its ad never says "free shipping" on its own. The end card states the
exact rule ("Free US shipping on orders over $50") next to the bundle offer, which is how a buyer gets there.

## Product facts used in the scripts (from the product descriptions)
- **Hearth**: cool mist lit by warm light that flickers like flame; "No real flame. Nothing to burn."; light colour
  orange, blue or purple; humidifier + aroma diffuser; timer and remote. *Not claimed*: heat, room-heating.
- **Nova**: 13 interchangeable discs (SKU "Slides13"), each a different celestial scene; adjustable focus; rotating
  projection. *Not claimed*: brightness numbers, whole-room coverage.
- **Nimbus**: drips like real rain into its base; glows in seven colours; humidifier + aroma diffuser. *Not claimed*:
  sleep, health, or any medical benefit.
- **Medusa**: colour-shifting light, tentacles rotate on their own, touch control, rechargeable. Shown as a lamp,
  never as a living animal.

## Brand (zorev.org theme CSS)
- Type: headings **Cormorant** 500, body **Instrument Sans** 400–600, accent Anonymous Pro (not used in video).
- Colours: ink `#08080A`, charcoal `#1C1C20`, graphite `#2A2A30`, cream `#F4F1EA`, stone `#D9D5CC`, accent orange `#EE9441`.
- Voice: calm, premium, "ambient objects for the home".
