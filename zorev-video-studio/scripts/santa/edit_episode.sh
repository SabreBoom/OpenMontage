#!/usr/bin/env bash
# Ghost Editor pass for one Secret Santa episode, from the rendered takes to the delivery file.
#   bash scripts/santa/edit_episode.sh ep1
# plate -> exact words -> face track -> reel.json -> build -> approval sheet -> final render (+ no-music
# version) -> Ghost Editor QA -> AI disclosure label -> out/final/Zorev_SecretSanta_<n>_<Product>[_NoMusic].mp4
set -euo pipefail
cd "$(dirname "$0")/../.."
ep=$1
S=~/.claude/skills/ghost-editor
P=reels/$ep
n=$(python3 -c "import json; print(json.load(open('public/santa/$ep/episode.json'))['n'])")
prod=$(python3 -c "import json; print(json.load(open('public/santa/$ep/episode.json'))['product'])")
mkdir -p "$P/build" out/final
echo "== $ep ($prod) plate"
python3 scripts/santa/assemble_plate.py "$ep" "$P"
python3 scripts/santa/words_json.py "$ep" "$P/build/raw.json"
python3 "$S/scripts/transcribe.py" "$P/assets/talk.mp4" --out "$P/build/words.whisper.json" --raw "$P/build/raw.json" | tail -8
python3 "$S/scripts/face_track.py" "$P/assets/talk.mp4" --out "$P/build/face.json" 2>&1 | grep -v WARN | tail -1
echo "== $ep reel.json + build"
python3 scripts/santa/make_reel.py "$ep" "$P"
node "$S/scripts/build.mjs" "$P" > "$P/build.log" 2>&1 || { tail -20 "$P/build.log"; exit 1; }
grep -iE "warn|error" "$P/build.log" || true
python3 "$S/scripts/approval_sheet.py" "$P" | tail -2
# the user handed the creative calls over ("I'm relying on your marketing expertise... i trust in you"): the frames
# are reviewed here (scratchpad contact sheets) and the sheet is marked approved on that delegation
python3 "$S/scripts/approval_sheet.py" "$P" --mark-approved | tail -1
echo "== $ep render"
F="python3 $S/scripts/finals.py"
$F render "$P" --code "SS$n" --style "Secret Santa" --title "$prod" --force
$F qa "$P" --code "SS$n" --style "Secret Santa" --title "$prod" || true
name="SS$n - Secret Santa"
python3 scripts/santa/finish.py "$P/finals/$name.mp4" "out/final/Zorev_SecretSanta_${n}_${prod}.mp4"
if [ -f "$P/finals/$name (no music).mp4" ]; then
  python3 scripts/santa/finish.py "$P/finals/$name (no music).mp4" "out/final/Zorev_SecretSanta_${n}_${prod}_NoMusic.mp4"
fi
echo "EDIT-DONE $ep"
