#!/usr/bin/env bash
# Renders the four ads (Remotion, silent picture) then finishes each one (scripts/finish_ad.py).
#   bash scripts/render_all.sh [hearth nova nimbus medusa]
set -euo pipefail
cd "$(dirname "$0")/../remotion-project"
ids=${@:-hearth nova nimbus medusa}
for id in $ids; do
  echo "== render $id $(date +%T)"
  npx remotion render src/index.ts ZorevAd "../previews/${id}_picture.mp4" --props="props/${id}.json" \
    --concurrency=4 --codec=h264 --crf=14 --muted --pixel-format=yuv420p --log=error
  echo "== finish $id $(date +%T)"
  python3 ../scripts/finish_ad.py "$id"
done
echo RENDER-ALL-DONE
