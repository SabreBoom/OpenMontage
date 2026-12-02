"""Renders every character take of an episode, one CPU job at a time.

  python3 scripts/santa/render_takes.py ep1 [ep2 ...] [--only jordan@lit]

Per take (public/santa/<ep>/takes/<take>/): LivePortrait acting
(scripts/motion/animate.py: voice-driven nods, blinks and turns + the plan's
acting overlay, only the on-screen seconds) -> MuseTalk lip-sync on the
character's own lines (scripts/santa/lipsync_windows.py) -> the product's light
on their face when the plan asks for it (scripts/santa/relight.py) -> take.mp4.
Steps whose output exists are skipped, so a rerun picks up where it stopped.
"""
import json
import os
import shutil
import subprocess
import sys
import time

MOTION_PY = ".tools/motion/venv/bin/python"
args = [x for x in sys.argv[1:] if not x.startswith("--")]
only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
eps = [x for x in args if x.startswith("ep")]


def run(cmd, log):
    t0 = time.time()
    with open(log, "w") as fh:
        r = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT)
    if r.returncode:
        raise SystemExit(f"FAILED ({r.returncode}): {' '.join(cmd)} -> see {log}")
    return time.time() - t0


for ep in eps:
    root = f"public/santa/{ep}"
    E = json.load(open(f"{root}/episode.json"))
    for name, tk in E["takes"].items():
        if only and name not in only:
            continue
        d = f"{root}/takes/{name}"
        key = f"{ep}-{name.replace('@', '-')}"
        motion, lips, final = f"{d}/motion.mp4", f"{d}/lips.mp4", f"{d}/take.mp4"
        vis = ",".join(f"{a}-{b}" for a, b in tk["visible"])
        if not os.path.exists(motion):
            cmd = [MOTION_PY, "scripts/motion/animate.py", key, tk["still"], motion, "--ad", f"{d}/ad.json",
                   "--voice", f"{d}/voice.wav", "--seconds", str(tk["seconds"]), "--overlay", f"{d}/acting.json"]
            if vis:
                cmd += ["--visible", vis]
            s = run(cmd, f"{d}/animate.log")
            print(f"{ep} {name}: acted {tk['seconds']:.1f}s in {s / 60:.1f} min", flush=True)
        if not os.path.exists(lips):
            if tk["lipsync"]:
                wins = ",".join(f"{a}-{b}" for a, b in tk["lipsync"])
                s = run(["python3", "scripts/santa/lipsync_windows.py", key, motion, f"{d}/voice.wav", lips,
                         "--windows", wins, "--work", "720"], f"{d}/lipsync.log")
                print(f"{ep} {name}: lip-synced {wins} in {s / 60:.1f} min", flush=True)
            else:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", motion, "-i", f"{d}/voice.wav", "-map", "0:v",
                                "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", lips], check=True)
        if not os.path.exists(final):
            rl = tk.get("relight")
            if rl:
                s = run([MOTION_PY, "scripts/santa/relight.py", lips, final, "--mode", rl["mode"], "--start",
                         str(rl["start"]), "--ramp", str(rl.get("ramp", 0))], f"{d}/relight.log")
                print(f"{ep} {name}: relit ({rl['mode']}) in {s:.0f}s", flush=True)
            else:
                shutil.copy(lips, final)
        print(f"{ep} {name}: done -> {final}", flush=True)
print("TAKES-DONE", " ".join(eps), flush=True)
