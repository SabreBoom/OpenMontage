# Ad spec format (`scripts/specs/<id>.json`)

One JSON file fully describes one ad. `build_ad.py` turns it into Remotion props + the mastered mix;
`write_docs.py` turns it into the script and shot list. Times are seconds on the ad timeline (30 fps, 1080x1920).

```jsonc
{
  "id": "hearth",                       // file stem everywhere (props/hearth.json, audio/hearth_mix.wav …)
  "name": "Hearth",
  "out": "01-hearth-flame-ad.mp4",      // delivery file name in final-ads/
  "duration": 25.6,                     // 20–30 s; end card included
  "accent": "#F4A259", "accent2": "#2B211C", "glow": "#FF8A3D",   // caption highlight, chip/CTA, bloom colour
  "palette": "warm amber, charcoal, soft orange",

  "vo": {
    "take": "voiceovers/raw/hearth_take2.mp3",            // chosen ElevenLabs take
    "alignment": "voiceovers/alignment/hearth.json",      // {"words": [{"w","a","b"}]} from the generation result
    "segments": [                                         // each phrase cut from the take and placed on a beat
      {"from": 0.06, "to": 2.56, "at": 0.24, "scene": "S1 hook"}   // take time from..to lands at ad time `at`
    ]
  },
  "captions": {"skip": [[0, 3.0]], "y": 1150},          // no captions under the hook sticker; default centre y

  "shots": [                                            // back to back, cover 0 … endcard.from
    {"clip": "hearth_orange_pushin", "rate": "rs", "in": 7.0,     // product clip; rs = real speed, rt = 1.25x retime
     "from": 0.0, "to": 1.25,
     "zoom": [1.2, 1.28], "focus": [0.5, 0.64],                    // Ken Burns scale + transform origin (0..1)
     "grade": {"sat": 1.1, "contrast": 1.05},                      // CSS-filter grade (+ optional tint/tintOpacity/tintBlend)
     "gradeFrom": {"sat": 0.08, "bright": 0.66}, "gradeRamp": 0.55, // optional: open on the "before" look, ease to grade
     "capY": 760},                                                 // optional caption centre for this shot
    {"stock": "m3112", "in": 1.0, "from": 4.4, "to": 6.4},       // Mixkit 4K stock (prepared as footage/m3112.rs.mp4)
    {"image": "stills/nova/01_….jpg", "from": 6.4, "to": 7.3},   // store photo (cover-cropped)
    {"black": true, "from": 7.3, "to": 7.7},                      // lights-off beat
    {"stack": [{"clip": "…", "rate": "rs", "in": 2.0, "focusY": 0.36}, …], "from": 16.3, "to": 18.15}  // 3-up bands
  ],
  "texts": [
    {"type": "hook", "text": "THAT'S NOT\nREAL FIRE?! 🔥", "from": 0.0, "to": 2.95, "y": 330},  // line 2 in accent
    {"type": "chip", "text": "13 interchangeable discs ✨", "from": 16.35, "to": 18.1, "y": 600},
    {"type": "list", "text": "…", "from": 14.45, "to": 20.35, "y": 470, "items": [{"text": "Rain.", "at": 14.6}]},
    {"type": "super", "text": "Hearth", "from": 19.0, "to": 21.0}                                // optional name super
  ],
  "fx": [                                               // flash | leak | dark | glitch | punch
    {"type": "flash", "at": 6.93, "dur": 0.32, "color": "#ffc48a", "strength": 0.7},
    {"type": "punch", "at": 6.95, "dur": 0.35, "strength": 0.05}
  ],
  "music": {"src": "lo-fi-02.mp3", "offset": 0.0, "db": -15, "duck_db": 9, "fade_in": 0.05, "fade_out": 1.2,
            "muffle": [[3.0, 6.95]], "muffle_db": -5,  // low-passed + quieter while the room is still "before"
            "dips": [[14.4, 20.4, -9]]},               // optional gain dips (ASMR beat)
  // or "sections": [{"src","offset","from","to","db","fade_in","fade_out"}, …] to switch tracks on a drop
  "ambience": [{"id": "rain-light-atmosphere", "offset": 4, "from": 0, "to": 28.8, "db": -21, "boost": [[14.4, 20.4, 7]], "duck_db": 3}],
  "sfx": [{"id": "switch-tap", "at": 6.78, "db": -3},   // id = sound-effects/manifest.json (Mixkit)
          {"kit": "cinematic-deep-boom", "at": 7.68, "db": -7}],  // kit = Ghost Editor SFX library
  "endcard": {"from": 21.2, "name": "Hearth", "tagline": "Flame mist diffuser", "price": "$59.99",
              "shipping": "Free US Shipping",             // omit for products under the $50 threshold
              "offer": "Bundle any 2 & save 10% · applied in cart", "url": "ZOREV.org",
              "image": "stills/hearth/01_zorev-hearth-charcoal-studio.jpg", "imageFocus": [0.5, 0.5]},
  "claims_check": ["$59.99 live price (products.json)", "…"]  // every claim in the ad and where it was verified
}
```

## Library cues (what exists)
- Music (Ghost Editor library, Mixkit licence): `lo-fi-02` (warm lo-fi), `vastness` (space drone), `digital-clouds`
  (chill electronic, drop at 28.0 s), `forest-mist-whispers` (atmospheric piano), `brainiac` (driving electronic),
  `cyberpunk-city`, `staring-at-the-night-sky`, `chillax`, `classical-7`, … (`library/music/manifest.json`).
- SFX (`sound-effects/manifest.json`, Mixkit SFX licence): rain loops, drips, sparkle/magic sweeps, whooshes,
  switch tap, clicks, trailer impact. Ghost kit: `cinematic-deep-boom`, `whoosh-reverse`, `riser-short`, `ding-1` …
