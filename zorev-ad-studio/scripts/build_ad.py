"""Builds one ZOREV ad's Remotion props and its finished audio mix from scripts/specs/<id>.json.

  .tools/voice/venv/bin/python scripts/build_ad.py hearth        (any python with numpy, scipy, soundfile)

Audio (48 kHz stereo, every element placed on the ad's own timeline):
  voice   the chosen ElevenLabs take, cut into its spoken phrases and placed on the scene beats (10 ms fades)
  music   the licensed bed (Mixkit), low-passed ("muffled") where the room is still boring, ducked under every word
  ambience, sound effects at their cue times (Mixkit SFX + the Ghost Editor kit)
  master  two-pass loudnorm to -14 LUFS integrated, -1 dBTP (Instagram/Facebook delivery)
Captions: the take's word timings (ElevenLabs alignment), moved with their phrase, grouped 1-3 words per card,
skipped under the hook sticker, placed per shot (capY) inside the 9:16 safe area.
"""
import json
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = os.environ.get("AD_STUDIO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RP = f"{ROOT}/remotion-project"
KIT = os.environ.get("GHOST_LIBRARY") or os.path.expanduser("~/.claude/skills/ghost-editor/library")
SR = 48000
FPS = 30

aid = sys.argv[1]
S = json.load(open(f"{ROOT}/scripts/specs/{aid}.json"))
D = S["duration"]
N = int(round(D * SR))


def decode(path, ch=2):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()


def db(x):
    return 10 ** (x / 20)


def ramp_env(points, n=N):
    """piecewise-linear gain curve from (time, gain) points"""
    ts = np.array([p[0] for p in points]) * SR
    gs = np.array([p[1] for p in points])
    return np.interp(np.arange(n), ts, gs).astype(np.float32)


def place(dst, src, at, gain=1.0):
    i = int(round(at * SR))
    if i >= len(dst):
        return
    j = min(len(dst), i + len(src))
    if i < 0:
        src, i = src[-i:], 0
    dst[i:j] += src[: j - i] * gain


def fade(x, fi, fo):
    n = len(x)
    a, b = int(fi * SR), int(fo * SR)
    if a:
        x[:a] *= np.linspace(0, 1, a)[:, None]
    if b:
        x[n - b:] *= np.linspace(1, 0, b)[:, None]
    return x


# ---------------------------------------------------------------- voice
vo_take = decode(f"{ROOT}/{S['vo']['take']}", 1)[:, 0]
hp = butter(2, 75, "highpass", fs=SR, output="sos")
vo_take = sosfilt(hp, vo_take).astype(np.float32)
align = json.load(open(f"{ROOT}/{S['vo']['alignment']}"))["words"]
vo = np.zeros(N, np.float32)
words = []
for seg in S["vo"]["segments"]:
    a, b = int(seg["from"] * SR), int(seg["to"] * SR)
    piece = vo_take[a:b].copy()
    f = int(0.012 * SR)
    piece[:f] *= np.linspace(0, 1, f)
    piece[-f:] *= np.linspace(1, 0, f)
    place(vo, piece, seg["at"])
    shift = seg["at"] - seg["from"]
    for w in align:
        if w["a"] >= seg["from"] - 0.01 and w["b"] <= seg["to"] + 0.05:
            words.append({"w": w["w"], "a": round(w["a"] + shift, 3), "b": round(w["b"] + shift, 3)})
vo2 = np.stack([vo, vo], 1)

# voice activity -> ducking curve (attack 40 ms, release 320 ms, on 10 ms blocks)
blk = SR // 100
nb = N // blk + 1
pad = np.pad(vo, (0, nb * blk - N))
lvl = 20 * np.log10(np.sqrt((pad.reshape(nb, blk) ** 2).mean(1)) + 1e-9)
act = (lvl > -42).astype(np.float32)
env = np.zeros(nb, np.float32)
for i in range(1, nb):
    k = 0.22 if act[i] > env[i - 1] else 0.03
    env[i] = env[i - 1] + k * (act[i] - env[i - 1])
duck = np.interp(np.arange(N), np.arange(nb) * blk, env).astype(np.float32)

# ---------------------------------------------------------------- music
M = S["music"]
music = np.zeros((N, 2), np.float32)
lp = butter(4, 650, "lowpass", fs=SR, output="sos")
sections = M.get("sections") or [{"src": M["src"], "offset": M.get("offset", 0), "from": 0, "to": D, "db": M["db"],
                                   "fade_in": M.get("fade_in", 0.05)}]
for sec in sections:
    x = decode(f"{KIT}/music/{sec['src']}")
    a = int(sec.get("offset", 0) * SR)
    n = int(round((sec["to"] - sec["from"]) * SR))
    x = x[a:a + n]
    if len(x) < n:
        x = np.pad(x, ((0, n - len(x)), (0, 0)))
    x = fade(x, sec.get("fade_in", 0.02), sec.get("fade_out", 0.0)) * db(sec["db"])
    place(music, x, sec["from"])
if M.get("muffle"):
    wet = sosfilt(lp, music, axis=0).astype(np.float32) * db(M.get("muffle_db", -5))
    mix_w = np.zeros(N, np.float32)
    for a, b in M["muffle"]:
        mix_w = np.maximum(mix_w, ramp_env([(0, 0), (a - 0.08, 0), (a, 1), (b - 0.02, 1), (b + 0.06, 0), (D, 0)]))
    music = music * (1 - mix_w[:, None]) + wet * mix_w[:, None]
for a, b, g in M.get("dips", []):
    music *= ramp_env([(0, 1), (a - 0.5, 1), (a, db(g)), (b, db(g)), (b + 0.6, 1), (D, 1)])[:, None]
music *= (1 - duck * (1 - db(-M.get("duck_db", 8))))[:, None]
music = fade(music, 0, M.get("fade_out", 1.2))

# ---------------------------------------------------------------- ambience + sfx
zman = json.load(open(f"{ROOT}/sound-effects/manifest.json"))
kman = json.load(open(f"{KIT}/sfx/manifest.json"))
amb = np.zeros((N, 2), np.float32)
for A in S.get("ambience", []):
    x = decode(f"{ROOT}/sound-effects/{zman[A['id']]['file']}")
    a = int(A.get("offset", 0) * SR)
    n = int(round((A["to"] - A["from"]) * SR))
    x = x[a:a + n]
    x = fade(x, A.get("fade_in", 0.5), A.get("fade_out", 1.0)) * db(A["db"])
    tmp = np.zeros((N, 2), np.float32)
    place(tmp, x, A["from"])
    for a2, b2, g in A.get("boost", []):
        tmp *= ramp_env([(0, 1), (a2 - 0.6, 1), (a2, db(g)), (b2, db(g)), (b2 + 0.8, 1), (D, 1)])[:, None]
    tmp *= (1 - duck * (1 - db(-A.get("duck_db", 3))))[:, None]
    amb += tmp
sfx = np.zeros((N, 2), np.float32)
for e in S.get("sfx", []):
    path = f"{ROOT}/sound-effects/{zman[e['id']]['file']}" if "id" in e else f"{KIT}/sfx/{kman[e['kit']]['file']}"
    x = decode(path)
    if e.get("dur"):
        x = fade(x[: int(e["dur"] * SR)], 0, 0.05)
    place(sfx, x, e["at"], db(e.get("db", 0)))

# ---------------------------------------------------------------- master
os.makedirs(f"{RP}/public/audio", exist_ok=True)
pre = vo2 * db(0) + music + amb + sfx
peak = np.abs(pre).max()
if peak > 0.98:
    pre *= 0.98 / peak
stems = {"voiceovers": vo2, "music": music, "sound-effects": sfx + amb}
for d, x in stems.items():
    sf.write(f"{ROOT}/{d}/{aid}_{'vo' if d == 'voiceovers' else 'bed' if d == 'music' else 'fx'}.wav", x, SR, subtype="PCM_24")
tmp = f"{ROOT}/previews/{aid}_premaster.wav"
os.makedirs(f"{ROOT}/previews", exist_ok=True)
sf.write(tmp, pre, SR, subtype="FLOAT")
meas = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                      capture_output=True, text=True).stderr
mj = json.loads(meas[meas.rfind("{"): meas.rfind("}") + 1])
out = f"{RP}/public/audio/{aid}_mix.wav"
ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={mj['input_i']}:measured_TP={mj['input_tp']}:measured_LRA={mj['input_lra']}:"
      f"measured_thresh={mj['input_thresh']}:offset={mj['target_offset']}:linear=true")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"{ln},aresample=48000", "-c:a", "pcm_s24le", out], check=True)
chk = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
summ = chk[chk.rfind("Summary:"):]
I = float(summ.split("I:")[1].split("LUFS")[0])
TP = float(summ.split("Peak:")[1].split("dBFS")[0])

# ---------------------------------------------------------------- captions
skips = S["captions"].get("skip", [])
shots = S["shots"]


def cap_y(t):
    for s in shots:
        if s["from"] <= t < s["to"]:
            return s.get("capY", S["captions"].get("y", 1150))
    return S["captions"].get("y", 1150)


cuts = sorted({round(x["from"], 3) for x in shots} | {round(S["endcard"]["from"], 3)})
groups, cur = [], []
spoken = [w for w in words if not any(a <= w["a"] < b for a, b in skips)]
for i, w in enumerate(spoken):
    cur.append(w)
    nxt = spoken[i + 1] if i + 1 < len(spoken) else None
    end_punct = w["w"][-1] in ".?!,…" or w["w"].endswith("...")
    gap = (nxt["a"] - w["b"]) if nxt else 9
    if len(cur) >= 3 or end_punct or gap > 0.35 or nxt is None:
        groups.append(cur)
        cur = []
cap = []
for k, g in enumerate(groups):
    a = g[0]["a"] - 0.04
    nxt_a = groups[k + 1][0]["a"] - 0.04 if k + 1 < len(groups) else 1e9
    b = min(nxt_a, g[-1]["b"] + 0.45)
    for cut in cuts:
        if g[-1]["b"] <= cut < b:
            b = cut
            break
    ws = [{"w": w["w"].replace("...", "…"), "a": w["a"], "b": w["b"]} for w in g]
    cap.append({"a": round(a, 3), "b": round(b, 3), "y": cap_y(a + 0.05), "words": ws})

# ---------------------------------------------------------------- shots -> props
def src_of(clip, rate):
    return f"footage/{clip}.{rate}.mp4"


def start_of(rate, t_in):
    return round(t_in * (24 / 30) if rate == "rt" else t_in, 3)


props_shots = []
for s in shots:
    base = {k: s[k] for k in ("from", "to", "zoom", "focus", "pan", "grade", "gradeFrom", "gradeRamp", "fadeIn", "fadeOut") if k in s}
    if "clip" in s:
        base.update(kind="video", src=src_of(s["clip"], s["rate"]), start=start_of(s["rate"], s["in"]))
    elif "stock" in s:
        base.update(kind="video", src=f"footage/{s['stock']}.rs.mp4", start=s.get("in", 0))
    elif "image" in s:
        base.update(kind="image", src=s["image"])
    elif "black" in s:
        base.update(kind="black")
    elif "stack" in s:
        base.update(kind="stack", layers=[{"src": src_of(l["clip"], l["rate"]), "start": start_of(l["rate"], l["in"]),
                                            "focusY": l.get("focusY", 0.3), "grade": l.get("grade", {"sat": 1.1})} for l in s["stack"]])
    props_shots.append(base)

props = {
    "id": aid, "duration": D, "accent": S["accent"], "accent2": S["accent2"], "glow": S["glow"],
    "shots": props_shots, "captions": cap, "texts": S["texts"], "fx": S["fx"], "endcard": S["endcard"],
    "audio": f"audio/{aid}_mix.wav", "disclosure": "Includes AI-generated footage", "grain": 0.06, "vignette": 0.32,
}
json.dump(props, open(f"{RP}/props/{aid}.json", "w"), indent=1)
json.dump({"words": words, "groups": cap}, open(f"{ROOT}/captions/{aid}_captions.json", "w"), indent=1)
# SRT for upload (burned-in captions are in the video; this file is for the platform's own caption track)
def ts(x):
    h, r = divmod(x, 3600)
    m, s_ = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s_):02d},{int(round((s_ - int(s_)) * 1000)):03d}"


with open(f"{ROOT}/captions/{aid}.srt", "w") as fh:
    seg_lines = []
    for seg in S["vo"]["segments"]:
        ws = [w for w in words if seg["at"] - 0.01 <= w["a"] <= seg["at"] + (seg["to"] - seg["from"]) + 0.05]
        if ws:
            seg_lines.append((ws[0]["a"], ws[-1]["b"] + 0.2, " ".join(w["w"] for w in ws)))
    for i, (a, b, txt) in enumerate(seg_lines, 1):
        fh.write(f"{i}\n{ts(a)} --> {ts(b)}\n{txt}\n\n")
print(f"{aid}: {len(props_shots)} shots, {len(cap)} caption cards, {len(words)} words | mix {I:.1f} LUFS, TP {TP:.1f} dBFS -> {out}")
