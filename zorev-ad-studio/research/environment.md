# Environment audit (2026-12-02)

## Hardware
| Item | Value | Consequence |
|---|---|---|
| CPU | 4 vCPU Xeon @ 2.1 GHz | Remotion renders at ~5–6 fps (a 26 s ad in ~2.5 min) |
| RAM | 15 GB | fine for Remotion, FFmpeg, whisper.cpp small.en |
| GPU | **none** | local diffusion video (Wan 2.2, LTX-Video via ComfyUI) is not feasible: CPU inference of a 5 s 720p clip takes hours, and quality at CPU-friendly sizes is not ad-grade |
| Disk | ~29 GB free at start | enough for 4K stock originals + 1080p intermediates |

## Software verified
| Tool | Version | Used for |
|---|---|---|
| Remotion | 4.0.547 (Chrome headless shell 158) | assembly, motion graphics, captions, end cards |
| FFmpeg / ffprobe | 6.1.1 | footage prep (scale, retime, crop), mux, H.264/AAC delivery, loudness (ebur128/loudnorm), verification |
| whisper.cpp | small.en | transcript verification of every voiceover take |
| Python 3.13 + numpy/scipy/soundfile/librosa | (zorev-video-studio voice venv) | audio mix, ducking, take analysis |
| OpenCV / Pillow | – | black-frame QA, contact sheets, grain tiles |
| Ghost Editor skill | HyperFrames 0.8.159 | licensed music library (Mixkit), SFX kit, stock fetcher (`broll_fetch.py`) |
| OpenMontage (upstream) | lib.checkpoint | project records |
| Playwright + Chromium | preinstalled | store inspection (Pexels search is behind Cloudflare: blocked headless) |
| Blender | **not installed** | not needed: no 3D asset of the products exists and photoreal product modelling from 3 photos would look worse than the real footage |
| ComfyUI | **not installed** | no GPU (see above) |

## Connected services (MCP) and what they cost
| Service | Status | Used | Cost |
|---|---|---|---|
| ElevenLabs (creative) | free tier, 10,000 credits/month | 4 voiceovers × 2 takes, `eleven_v4` | **2,268 credits of the included 10,000; $0** |
| Figma | Starter plan (3 pages, 1 variable mode) | design system, end cards, thumbnails, storyboards | $0 |
| Shopify (admin) | connected | **not used** (owner declined the admin query); public storefront JSON/HTML used instead | $0 |
| Canva | Seedance video needs a paid plan | not used | $0 |
| Cloudinary | 13/50 free image credits left | not used | $0 |
| Higgsfield | 0 credits | not used (the user's existing Higgsfield clips were reused) | $0 |
| Pexels | MCP failed to connect; site search blocked (Cloudflare) | not used | $0 |

## Decision
Real footage first: the store's own product photos, the user's own product clips (already generated earlier with
Higgsfield, 720×1280), and licensed Mixkit 4K stock for "before" moments. Everything else (grading, motion,
captions, end cards, sound) is built locally in Remotion + FFmpeg. No paid generation, no new credits.
