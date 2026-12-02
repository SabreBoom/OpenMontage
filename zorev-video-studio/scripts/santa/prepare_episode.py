"""Turns one Secret Santa episode plan into everything the render needs.

  python3 scripts/santa/prepare_episode.py public/santa/series.json ep1

Reads the episode's lines (series.json), the picked voice takes
(public/santa/voices/picks.json) and the plan (public/santa/<ep>/plan.json),
places every line on the episode timeline and resolves every time written as
an event: "L2.e+0.25" is 0.25 s after line 2 ends, "L3.s" is when line 3
starts, "L4.m" its middle, "end" the plate's last frame (last line + tail).
Writes into public/santa/<ep>/:
  dialogue.wav   the whole dialogue, -16 LUFS, plate length + outro
  episode.json   lines with word times, the edit, B-roll and SFX in seconds
  takes/<take>/  voice.wav (only that character's lines; silence elsewhere),
                 ad.json (their lines, take-relative), acting.json (overlay for
                 scripts/motion/animate.py), and in episode.json the seconds
                 the take is on screen and the lip-sync windows
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from align_words import align  # noqa: E402

SR = 48000
CHAIN = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
         "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
         "highpass=f=70,equalizer=f=170:t=q:w=0.9:g=2.5,equalizer=f=3200:t=q:w=1.2:g=1.5,"
         "equalizer=f=7500:t=q:w=1.5:g=-1.5,acompressor=threshold=-20dB:ratio=3:attack=6:release=90:makeup=2")
ff = ["ffmpeg", "-v", "error", "-y"]

series = json.load(open(sys.argv[1]))
ep_id = sys.argv[2]
ep = next(e for e in series["episodes"] if e["id"] == ep_id)
root = Path("public/santa") / ep_id
plan = json.load(open(root / "plan.json"))
picks = json.load(open("public/santa/voices/picks.json"))
tmp = Path(tempfile.mkdtemp())


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout)


def words_of(wav, text):
    raw = tmp / (Path(wav).stem + ".json")
    env = dict(os.environ, WHISPER_MODEL="small.en")
    subprocess.run(["node", "scripts/transcribe-local.mjs", str(wav), str(raw)], check=True, capture_output=True, env=env)
    heard = [c for c in json.loads(raw.read_text()) if c["text"].strip()]
    return align(text.split(), heard)


# 1. place the lines
t = 0.0
lines = []
for i, ln in enumerate(ep["lines"]):
    t += plan["pauses"][i]
    clean = tmp / f"line{i}.wav"
    pick = picks[ln["id"]]
    subprocess.run(ff + ["-i", pick["take"], "-af", f"{CHAIN},atempo={pick.get('tempo', 1.0)}", "-ar", str(SR), "-ac", "1",
                         str(clean)], check=True)
    d = dur(clean)
    timed, loose = words_of(clean, ln["text"])
    for w in timed:
        w["start"], w["end"] = round(t + w.pop("startMs") / 1000, 3), round(t + w.pop("endMs") / 1000, 3)
    lines.append(dict(id=ln["id"], who=ln["who"], look=ln["look"], text=ln["text"], start=round(t, 3),
                      end=round(t + d, 3), words=timed, loose=loose, wav=str(clean)))
    t += d
END = round(t + plan.get("tail", 0.45), 3)
TOTAL = round(END + plan.get("outro", 2.6), 3)


def ev(x):
    """event expression -> seconds on the episode timeline"""
    if isinstance(x, (int, float)):
        return float(x)
    m = re.fullmatch(r"\s*(end|total|L(\d+)\.([sem]))\s*([+-]\s*[\d.]+)?\s*", x) or re.fullmatch(r"\s*([\d.]+)\s*", x)
    if not m:
        raise SystemExit(f"bad time {x!r}")
    if m.re.pattern.startswith(r"\s*([\d.]"):
        return float(m.group(1))
    if m.group(1) == "end":
        base = END
    elif m.group(1) == "total":
        base = TOTAL
    else:
        ln = lines[int(m.group(2)) - 1]
        base = {"s": ln["start"], "e": ln["end"], "m": (ln["start"] + ln["end"]) / 2}[m.group(3)]
    return round(base + (float(m.group(4).replace(" ", "")) if m.group(4) else 0.0), 3)


# 2. the whole dialogue at -16 LUFS
inputs, filters = [], []
for k, ln in enumerate(lines):
    inputs += ["-i", ln["wav"]]
    filters.append(f"[{k}:a]adelay={int(ln['start'] * 1000)}:all=1[a{k}]")
mixin = "".join(f"[a{k}]" for k in range(len(lines)))
filters.append(f"{mixin}amix=inputs={len(lines)}:normalize=0,loudnorm=I=-16:TP=-2:LRA=9,aresample={SR},"
               f"apad=whole_dur={TOTAL},atrim=0:{TOTAL}[o]")
subprocess.run(ff + inputs + ["-filter_complex", ";".join(filters), "-map", "[o]", "-ac", "2", str(root / "dialogue.wav")],
               check=True)

# 3. the edit: plate segments, full-screen B-roll windows, visibility per take
segs, t0 = [], 0.0
for s in plan["edit"]:
    t1 = ev(s["to"])
    segs.append(dict(take=s["take"], start=round(t0, 3), end=round(t1, 3)))
    t0 = t1
broll = []
for b in plan.get("broll", []):
    broll.append(dict(b, start=ev(b["from"]), end=ev(b["to"])))
full_cover = [(b["start"], b["end"]) for b in broll if b.get("mode") != "split"]


def minus(win, cuts):
    out = [win]
    for c0, c1 in cuts:
        nxt = []
        for a, b in out:
            if c1 <= a or c0 >= b:
                nxt.append((a, b))
                continue
            if c0 > a:
                nxt.append((a, c0))
            if c1 < b:
                nxt.append((c1, b))
        out = nxt
    return [(round(a, 3), round(b, 3)) for a, b in out if b - a > 0.04]


# 4. takes: voice (own lines only), captions, acting, on-screen seconds, lip-sync windows
import soundfile as sf  # noqa: E402

dlg, _ = sf.read(root / "dialogue.wav")
takes = {}
for name, tk in plan["takes"].items():
    who = name.split("@")[0]
    a, b = ev(tk["from"]), min(ev(tk["to"]), TOTAL)
    d = root / "takes" / name
    d.mkdir(parents=True, exist_ok=True)
    own = [ln for ln in lines if ln["who"] == who and ln["look"] != "vo" and ln["start"] < b and ln["end"] > a]
    mask = np.zeros(len(dlg))
    for ln in own:
        i0, i1 = int((ln["start"] - 0.05) * SR), int((ln["end"] + 0.08) * SR)
        mask[max(i0, 0):i1] = 1.0
    ramp = np.convolve(mask, np.ones(int(0.04 * SR)) / int(0.04 * SR), mode="same")
    seg = (dlg * ramp[:, None])[int(a * SR):int(b * SR)]
    sf.write(d / "voice.wav", seg, SR)
    caps = [{"text": ln["text"], "startMs": round((ln["start"] - a) * 1000), "endMs": round((ln["end"] - a) * 1000),
             "words": [{"text": w["text"], "startMs": round((w["start"] - a) * 1000), "endMs": round((w["end"] - a) * 1000)}
                       for w in ln["words"]]} for ln in own]
    if not caps:  # a silent take still needs a (dummy) caption track for the motion script
        caps = [{"text": ".", "startMs": 0, "endMs": 10, "words": [{"text": ".", "startMs": 0, "endMs": 10}]}]
    (d / "ad.json").write_text(json.dumps({"captions": caps, "speechEndMs": caps[-1]["endMs"]}, indent=1))
    act = tk.get("acting", {})
    rel = lambda x: round(ev(x) - a, 3)
    acting = {"curves": {k: ({"mode": v["mode"], "keys": [[rel(p[0]), p[1]] for p in v["keys"]]} if isinstance(v, dict)
                             else [[rel(p[0]), p[1]] for p in v]) for k, v in act.get("curves", {}).items()},
              "blinks": [rel(x) for x in act.get("blinks", [])],
              "mute_blinks": [[rel(x), rel(y)] for x, y in act.get("mute_blinks", [])]}
    (d / "acting.json").write_text(json.dumps(acting, indent=1))
    on = []
    for s in segs:
        if s["take"] == name:
            on += minus((max(s["start"], a), min(s["end"], b)), full_cover)
    vis = [(round(x - a, 3), round(y - a, 3)) for x, y in on]
    lips = []
    for ln in own:
        for x, y in on:
            s0, s1 = max(ln["start"] - 0.12, x - 0.1), min(ln["end"] + 0.18, y + 0.1)
            if s1 - s0 > 0.1:
                lips.append((round(s0 - a, 3), round(s1 - a, 3)))
    takes[name] = dict(still=tk["still"], start=a, end=b, seconds=round(b - a, 3), visible=vis, lipsync=lips,
                       relight=tk.get("relight") and dict(tk["relight"], start=rel(tk["relight"].get("from", "0"))))

sfx = [dict(s, start=ev(s["at"])) for s in plan.get("sfx", [])]
music = plan.get("music", {})
if "ambience" in music:
    music = dict(music, ambience=dict(music["ambience"], start=ev(music["ambience"]["from"])))
texts = plan.get("texts", {})
out = dict(id=ep_id, product=ep["product"], n=ep["n"], end=END, total=TOTAL, outro=plan.get("outro", 2.6), lines=[
    {k: v for k, v in ln.items() if k != "wav"} for ln in lines], edit=segs, broll=broll, sfx=sfx, takes=takes,
    texts=texts, music=music)
(root / "episode.json").write_text(json.dumps(out, indent=1))
for ln in lines:
    print(f"{ln['who']:7s} {ln['look']:4s} {ln['start']:5.2f}-{ln['end']:5.2f}  {ln['text']}"
          + (f"  (loose: {ln['loose']})" if ln["loose"] else ""))
for n, tk in takes.items():
    print(f"take {n:13s} {tk['start']:5.2f}-{tk['end']:5.2f}  on screen {tk['visible']}  lips {tk['lipsync']}")
print(f"plate ends {END:.2f}s, total {TOTAL:.2f}s -> {root / 'episode.json'}")
