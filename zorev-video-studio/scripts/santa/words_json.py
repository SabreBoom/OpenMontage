"""The episode's exact words as a whisper-style JSON for Ghost Editor (transcribe.py --raw).

  python3 scripts/santa/words_json.py ep1 <out.json>

The plate's dialogue is our own script, aligned word by word to the voices
(prepare_episode.py, whisper.cpp + letter alignment), so the captions show
exactly what each character says.
"""
import json
import sys

E = json.load(open(f"public/santa/{sys.argv[1]}/episode.json"))
segs = []
for ln in E["lines"]:
    segs.append({"start": ln["start"], "end": ln["end"], "text": " " + ln["text"],
                 "words": [{"word": " " + w["text"], "start": w["start"], "end": w["end"], "probability": 1.0}
                           for w in ln["words"]]})
json.dump({"text": " ".join(ln["text"] for ln in E["lines"]), "language": "en", "segments": segs},
          open(sys.argv[2], "w"), indent=1)
print(f"{len(segs)} lines, {sum(len(s['words']) for s in segs)} words -> {sys.argv[2]}")
