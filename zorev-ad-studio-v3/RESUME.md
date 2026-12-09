# ZOREV V3 — resume notes

Four original vertical ads (Hearth, Nova, Nimbus, Medusa). Separate from V1/V2; nothing in those projects was touched.
Shopify was used read-only. $0 spent.

## Where things are

| What | Where |
|---|---|
| Editable project (code, specs, scripts, docs) | GitHub `SabreBoom/openmontage`, branch `zorev-v3-original-ads`, folder `zorev-ad-studio-v3/` |
| Render box (media, builds, renders) | Higgsfield sandbox `/home/user/v3` (used only as a Linux render machine; no Higgsfield generation) |
| Local render copy of Remotion | `/tmp/rp3` (node_modules symlinked to `/tmp/rp/node_modules`; rebuild with `/home/user/v2/bin/setup_local.sh`) |
| Kokoro venv / rembg venv | `/tmp/kvenv`, `/tmp/rbvenv` (run rembg with `PYTHONPATH` unset) |
| Canva originals | `/home/user/v3/src/canva/*.png`; Canva media ids in `docs/license-manifest.md`; scratch export design `DAHdL9ypEVM` (copy of "ZOREV launch — story", original untouched) |
| Product cut-outs / composites | `/home/user/v3/src/cut/`, `/home/user/v3/build/comp/` (built by `bin/comp3.py`) |
| Stock + music + SFX | `/home/user/v3/src/mixkit/{video,music,sfx}` with `licenses.json` (licence read on each item page) |
| Voices | `/home/user/v3/voice/lines/*.wav` from `voice/lines.json` (`bin/tts3.py`) |
| Editable thumbnail + end-card layouts | Figma file https://www.figma.com/design/6d7TiGcJzml5sJQaxCtcYS (section "ZOREV V3", thumbnail frames 1:2–1:5, end-card frames 1:6–1:9) |
| Delivery folder | `/home/user/zorev-ad-studio-v3-final/` and `/home/user/zorev-ad-studio-v3-final.zip` (built by `bin/package_v3.py`) |

## Delivered 2026-12-09 (Higgsfield file links)

| File | Link |
|---|---|
| ZOREV-HEARTH-V3-FINAL.mp4 | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/08432cdd-e8c8-40f0-8c05-3dd69e996751.mp4 |
| ZOREV-NOVA-V3-FINAL.mp4 | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/40adaf66-4e34-4ecf-be37-f3c5aedc66f8.mp4 |
| ZOREV-NIMBUS-V3-FINAL.mp4 | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/5ac7a4c7-edae-48db-86aa-28358efc22fb.mp4 |
| ZOREV-MEDUSA-V3-FINAL.mp4 | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/aa99b471-980a-430f-a428-160eb1b6d5a8.mp4 |
| Thumbnails (Hearth, Nova, Nimbus, Medusa) | …/8f9b8db9-f875-4e96-9cff-06f1e8ccb7de.png, …/d0d7e807-7f98-4133-a58e-46edb8d24ec0.png, …/b9a6b1d1-809a-455a-b67c-357c199c99cf.png, …/21f97a77-6044-42e1-ad13-f761042d1e02.png (same host and folder as above) |
| zorev-ad-studio-v3-final.zip (204 MB, everything) | https://d2ol7oe51mr4n9.cloudfront.net/user_3J9tFOQyyNvq01OChF8uTGvwlWw/05f64816-12b4-4cb1-87d8-aa9f005a0c0b.zip |

## Rebuild

```
python3 bin/comp3.py                                   # composites, end cards, thumbnail backgrounds
python3 bin/build_v3.py specs/<ad>.json --render preview
python3 bin/build_v3.py specs/<ad>.json --render final   # -> out/ZOREV-<AD>-V3-FINAL.mp4
python3 bin/build_v3.py specs/<ad>.json --remix          # audio-only change: new mix/stems/props, re-mastered onto the final render
python3 bin/qa_v3.py specs/hearth.json out/ZOREV-HEARTH-V3-FINAL.mp4 ...   # then: cp build/qa_results.json build/qa_results_<ad>.json
(cd /tmp/rp3 && npx remotion still src/index.ts ZorevV3Thumb /home/user/v3/out/ZOREV-<AD>-V3-THUMB.png --props=/home/user/v3/thumbs/<ad>.json)
python3 bin/package_v3.py                                # folder + zip (runs manifest_v3.py and qa_report.py)
```

## Facts used (verified in Shopify 2026-12-08)

Hearth $59.99, Nova $59.99, Nimbus $54.99, Medusa $34.99; Buy 2 save 10% / 3 save 15% / 4 save 20% (active, no end date);
free US shipping on orders $50+, $4.95 below. No product videos exist in Shopify.

## Blockers recorded

- Canva AI image quota ran out after 7 images; the remaining backdrops are code-made graphics (GRAPHIC_ASSET).
- Mixkit's bot check blocks bursts of requests; fetch slowly.
- Workspace proxy blocks Shopify CDN, Mixkit, Canva export and Higgsfield hosts; all media work happens in the sandbox.

## Open owner checks before paid use

1. Listen to all four ads (audio was verified by measurement and transcript only).
2. Confirm rights to the store/supplier product photos used, and that they match the units shipped.
3. Confirm Remotion free-licence eligibility (≤3 people) or buy a Remotion company licence.
