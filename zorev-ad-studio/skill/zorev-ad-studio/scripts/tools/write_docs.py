"""Writes the human-readable script + shot list for each ad from its spec (single source of truth).

  python3 scripts/tools/write_docs.py   -> scripts/final-scripts.md, storyboards/<id>-shotlist.md
"""
import json
import os

ROOT = os.environ.get("AD_STUDIO") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IDS = ["hearth", "nova", "nimbus", "medusa"]
VOICES = {"hearth": "Kaylin (bright, upbeat, energetic, US)", "nova": "Jeffery S (cool, expressive, excited, US)",
          "nimbus": "Gabby (soft, young, Australian)", "medusa": "Julius (conversational, confident, US)"}


def fmt(t):
    return f"{t:05.2f}"


out = ["# Final scripts (as rendered)\n",
       "Generated from `scripts/specs/*.json`. VO = ElevenLabs `eleven_v4`, one take per ad, cut into phrases and placed on the scene beats.\n"]
for aid in IDS:
    S = json.load(open(f"{ROOT}/scripts/specs/{aid}.json"))
    al = json.load(open(f"{ROOT}/{S['vo']['alignment']}"))
    out.append(f"\n## {S['name']} · `{S['out']}` · {S['duration']} s\n")
    out.append(f"Voice: **{VOICES[aid]}** (`{al['voice_id']}`), take `{os.path.basename(S['vo']['take'])}` · palette: {S['palette']}\n")
    out.append("\n| Time | Scene | Voiceover |\n|---|---|---|\n")
    for seg in S["vo"]["segments"]:
        words = [w["w"] for w in al["words"] if w["a"] >= seg["from"] - 0.01 and w["b"] <= seg["to"] + 0.05]
        dur = seg["to"] - seg["from"]
        out.append(f"| {fmt(seg['at'])}–{fmt(seg['at'] + dur)} | {seg['scene']} | {' '.join(words)} |\n")
    hooks = [t for t in S["texts"]]
    out.append("\nOn-screen text: " + "; ".join(f"{t['type']} \"{t['text'].replace(chr(10), ' / ')}\" ({fmt(t['from'])}–{fmt(t['to'])})" for t in hooks) + "\n")
    e = S["endcard"]
    out.append(f"\nEnd card ({fmt(e['from'])}–{fmt(S['duration'])}): {e['name']} · {e['price']}" + (f" · {e['shipping']}" if e.get("shipping") else "") +
               f" · {e.get('offer', '')} · Shop at {e['url']}\n")
    # shot list
    sl = [f"# {S['name']} shot list (as rendered)\n\n| # | Time | Source | In | Move | Grade / note |\n|---|---|---|---|---|---|\n"]
    for i, s in enumerate(S["shots"], 1):
        if "clip" in s:
            src, inn = f"{s['clip']} ({'real speed' if s['rate'] == 'rs' else '1.25x retime'})", s["in"]
        elif "stock" in s:
            src, inn = f"Mixkit {s['stock'][1:]} (4K, free licence)", s["in"]
        elif "image" in s:
            src, inn = f"store photo {os.path.basename(s['image'])}", "–"
        elif "stack" in s:
            src, inn = "3-up: " + ", ".join(l["clip"] for l in s["stack"]), "–"
        else:
            src, inn = "black (lights off)", "–"
        mv = f"zoom {s['zoom'][0]}→{s['zoom'][1]}" if "zoom" in s else "–"
        g = s.get("grade", {})
        note = ", ".join(f"{k} {v}" for k, v in g.items() if k in ("sat", "bright", "contrast")) or "as shot"
        if "gradeFrom" in s:
            note += f"; opens on the 'before' grade, eases to colour in {s['gradeRamp']} s"
        sl.append(f"| {i} | {fmt(s['from'])}–{fmt(s['to'])} | {src} | {inn} | {mv} | {note} |\n")
    sl.append(f"| {len(S['shots']) + 1} | {fmt(e['from'])}–{fmt(S['duration'])} | end card ({os.path.basename(e['image'])}) | – | slow zoom | brand card |\n")
    sl.append("\n**Sound:** music `" + (S["music"].get("src") or " → ".join(x["src"] for x in S["music"]["sections"])) +
              f"` ducked {S['music']['duck_db']} dB under the voice; SFX: " + ", ".join(f"{x.get('id', x.get('kit'))} @{x['at']}" for x in S["sfx"]) + "\n")
    os.makedirs(f"{ROOT}/storyboards", exist_ok=True)
    open(f"{ROOT}/storyboards/{aid}-shotlist.md", "w").write("".join(sl))
open(f"{ROOT}/scripts/final-scripts.md", "w").write("".join(out))
print("ok")
