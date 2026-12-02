"""Word-level Whisper transcript (whisper.cpp, small.en) for a voiceover take.

  python3 whisper_words.py <audio> <out.json>

Writes [{"w": word, "a": start_s, "b": end_s, "p": prob}] - the captions and the
edit read these times, so every caption lands on the word as it is actually spoken.
"""
import json
import os
import subprocess
import sys
import tempfile

WC = os.environ.get("WHISPER_CPP") or "/home/user/OpenMontage/zorev-video-studio/.tools/whisper.cpp"
src, out = sys.argv[1], sys.argv[2]
with tempfile.TemporaryDirectory() as td:
    wav = os.path.join(td, "a.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ar", "16000", "-ac", "1", wav], check=True)
    subprocess.run([f"{WC}/build/bin/whisper-cli", "-m", f"{WC}/ggml-small.en.bin", "-f", wav, "-l", "en", "-ml", "1",
                    "-sow", "-ojf", "-of", os.path.join(td, "r"), "-np", "-t", "4"], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.load(open(os.path.join(td, "r.json")))
words = []
for seg in r["transcription"]:
    t = seg["text"].strip()
    if not t:
        continue
    toks = [k for k in seg.get("tokens", []) if not k["text"].startswith("[_")]
    p = min((k.get("p", 1.0) for k in toks), default=1.0)
    a, b = seg["offsets"]["from"] / 1000, seg["offsets"]["to"] / 1000
    if words and not t[0].isalnum() and t[0] not in "$\"'(":
        words[-1]["w"] += t  # punctuation split off as its own segment
        words[-1]["b"] = b
        continue
    words.append({"w": t, "a": round(a, 3), "b": round(b, 3), "p": round(p, 3)})
json.dump(words, open(out, "w"), indent=0)
print(os.path.basename(src), " ".join(w["w"] for w in words))
