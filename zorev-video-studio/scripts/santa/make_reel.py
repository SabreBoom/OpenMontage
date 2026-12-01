"""Writes an episode's Ghost Editor project: reel.json, B-roll, music and the house SFX.

  python3 scripts/santa/make_reel.py ep1 <project dir>

Run after assemble_plate.py, transcribe.py and face_track.py (the project's
assets/talk.mp4, build/words.whisper.json and build/face.json). The plate is one
take; everything else is Ghost Editor beats on the episode's own times:
  - a title hook ("SECRET SANTA n/4") over the first line, above the head
  - karaoke-fill captions in the product's colour, placed around the face
  - the product cutaways as full-screen (or split-screen) B-roll beats
  - the Secret Santa theme (scripts/santa/make_holiday_bed.py), ducked under
    every line; Nimbus adds its rain under the reveal
  - the plan's SFX and the end card with the CTA over the last product shot
"""
import json
import os
import shutil
import subprocess
import sys

ep, P = sys.argv[1], sys.argv[2]
S = os.path.expanduser("~/.claude/skills/ghost-editor")
root = f"public/santa/{ep}"
E = json.load(open(f"{root}/episode.json"))
ACCENT = {"Nova": "#9FD8FF", "Hearth": "#FFB45E", "Nimbus": "#8FE3FF", "Medusa": "#FF8AD8"}[E["product"]]
END, TOTAL = E["end"], E["total"]
lines = E["lines"]
os.makedirs(f"{P}/broll", exist_ok=True)
os.makedirs(f"{P}/assets", exist_ok=True)

# the house click (original, synthesised for the ZOREV skits) joins the SFX kit once
man_p = f"{S}/library/sfx/manifest.json"
man = json.load(open(man_p))
if "light-switch" not in man:
    shutil.copy("public/skit/sfx_click.wav", f"{S}/library/sfx/zorev-light-switch.wav")
    man["light-switch"] = {"file": "zorev-light-switch.wav", "role": "ui", "tags": ["switch", "button", "lights-off"],
                           "duration": 0.12, "peak_db": -1.7, "source": "original, synthesised for the ZOREV skits"}
    json.dump(man, open(man_p, "w"), indent=1)

# music: the theme, plus rain from the reveal on Nimbus
bed = "public/santa/audio/holiday-bed.wav"
music = f"{P}/assets/music.wav"
amb = E.get("music", {}).get("ambience")
if amb:
    t0 = round(amb["start"] if "start" in amb else 0, 3)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", bed, "-i", amb["file"], "-filter_complex",
                    f"[1:a]aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d={amb.get('fade', 0.8)},"
                    f"adelay={int(t0 * 1000)}:all=1,volume={amb.get('db', 0)}dB[r];"
                    f"[0:a][r]amix=inputs=2:normalize=0:duration=first[o]", "-map", "[o]", "-t", str(TOTAL + 0.5), music],
                   check=True)
else:
    shutil.copy(bed, music)

face = json.load(open(f"{P}/build/face.json"))
mids = sorted((r[5] + r[6]) / 2 for r in face["samples"] if r[1] is not None)
oy = round(100 * mids[len(mids) // 2] / face["h"]) if mids else 36

beats = [{"type": "title", "at": 0.05, "words": [{"text": w, "at": round(0.05 + 0.14 * i, 2)} for i, w in enumerate(E["texts"]["hook"].split())],
          "to": round(min(lines[0]["end"] + 0.1, 2.6), 2), "y": 140, "size": 76, "anim": "pop", "color": "#ffffff",
          "glow": ACCENT, "tracking": "-1px"}]
for b in E["broll"]:
    src = os.path.basename(b["src"])
    shutil.copy(f"public/santa/broll/{src}", f"{P}/broll/{src}")
    beat = {"type": "broll", "src": f"broll/{src}", "in": b.get("in", 0), "zoom": b.get("zoom", [1.0, 1.06])}
    beat["at"] = round(b["start"], 3) if b["start"] < END - 0.01 else "outro+0"
    beat["to"] = round(b["end"], 3) if b["end"] < END - 0.01 else "end"
    if b.get("mode") == "split":
        beat.update(mode="split", h=b.get("h", 960), shift=b.get("shift", 560))
    beats.append(beat)
ec = E["texts"]["endcard"]
beats.append({"type": "endcard", "at": "outro+0.2", "title": ec["title"], "line": ec["line"], "url": ec["url"]})
# the product name lands big above the CTA card (after it, so it sits over the dim)
beats.append({"type": "title", "at": "outro+0.05", "to": "end", "y": 330, "size": 132, "anim": "blur", "color": "#ffffff",
              "glow": ACCENT, "tracking": "-3px", "sfx": "none",
              "words": [{"text": "ZOREV", "at": "outro+0.05"}, {"text": E["product"].upper(), "at": "outro+0.3"}]})

sfx = []
for s in E["sfx"]:
    sfx.append({"at": round(s["start"], 3), "id": s.get("kit", "light-switch"), "db": s.get("db", 0)})

pushes = []
recv = [ln for ln in lines if ln["look"] == "lit"]
if recv:
    first = recv[0]
    pushes.append({"at": round(first["start"] - 0.35, 3), "z": 1.07, "up": 0.6, "until": round(first["end"] + 0.1, 3), "down": 0.25})
    last = recv[-1]
    pushes.append({"at": round(last["start"] - 0.1, 3), "z": 1.1, "up": 0.5, "until": round(min(last["end"] + 0.4, END), 3), "down": 0.2})

reel = {
    "title": f"ZOREV Secret Santa {E['n']}/4: {E['product']}",
    "source": "assets/talk.mp4", "words": "build/words.whisper.json", "face": "build/face.json", "fps": 30,
    "platform": "instagram", "sfxProfile": "restrained",
    "outro": round(TOTAL - END, 3),
    "takes": [{"a": 0.0, "b": END, "note": "the assembled skit plate (one take)"}],
    "zoom": {"origin": f"50% {oy}%", "snaps": [], "pushes": pushes, "snapSfx": False},
    "captions": {"style": "karaoke-fill", "accent": ACCENT, "group": 3,
                 "fixes": {"pria": "Priya", "prya": "Priya", "maia": "Maya", "kevan": "Kevin"}},
    "brand": {"accent": ACCENT, "accentDark": ACCENT, "ink": "#141414", "onAccent": "#141414"},
    "music": {"src": "assets/music.wav", "db": -13, "fadeIn": 0.2, "fadeOut": 1.4,
              "duck": [{"from": round(ln["start"], 3), "to": round(ln["end"], 3), "db": -6} for ln in lines]},
    "beats": beats,
    "sfx": sfx,
}
json.dump(reel, open(f"{P}/reel.json", "w"), indent=1)
print(f"{ep}: reel.json with {len(beats)} beats, {len(sfx)} sfx, zoom origin {reel['zoom']['origin']} -> {P}/reel.json")
