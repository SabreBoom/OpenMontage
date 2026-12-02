# Voices (ElevenLabs, `eleven_v4`)

One distinct voice per product, matched to the person on screen (gender/age/energy), so the ad never sounds like
the same narrator four times. Voice ids come from `creative_list_voices` (never from memory); these were verified
on 2026-12-02 and used on the free tier without consuming voice slots.

| Product | Voice | voice_id | Direction | Take used |
|---|---|---|---|---|
| Hearth | Kaylin – Bright, upbeat & energetic (US, young F) | `AYQJi30bKdh5rHiPdUGX` | casual, surprised, energetic | take 2 |
| Nova | Jeffery S – Cool, Expressive & Excited (US M) | `xsYWBkbz4Rx81JLaT6yH` | enthusiastic, curious | take 1 (emphasised "THIS") |
| Nimbus | Gabby – Soft Young Australian (F) | `7AT99iuMA9sXzwoSxG9H` | calm, warm, soft, intimate | take 2 (calmer) |
| Medusa | Julius – conversational African-American (US, young M) | `VlUmeC1Uzj3NnwiVR9K9` | young creator, confident | take 2 (beat after "setup?") |

## Writing the take
- One continuous take per ad reads more alive than per-line generations; the editor cuts it into phrases.
- Audio tags that worked: `[surprised]`, `[short pause]`, `[excited]`, `[warmly]`, `[curious]`, `[scoffs]`,
  `[softly]`, `[whispers]`, `[pause]`, `[chuckles]`, `[confident]`. Tags are not spoken (Whisper confirmed).
- Ellipses (`…`) give natural trailing beats ("missing something… watch this").
- Cost: ~2 credits per character per take; 2 takes ≈ 510–610 credits per ad.

## After generating
1. Download both takes (signed URLs expire in a few hours).
2. Save the word alignment from the generation result (`words` with start/end) → `voiceovers/alignment/<id>.json`.
   Whisper's own word times drift up to ~0.45 s, too loose for word-lit captions, so the TTS alignment drives timing.
3. `scripts/tools/whisper_words.py <take> <out.json>` on both takes: the transcript must match the script exactly.
4. Pick the take: librosa pYIN pitch spread (more = livelier; less for the calm product) + pauses where the edit
   needs beats.
