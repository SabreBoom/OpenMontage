#!/bin/bash
# Pull the engine code at a commit into the sandbox work dir (build outputs are left alone).
# usage: bash sync.sh <commit-sha> [dest=/home/user/ce]
set -euo pipefail
SHA=$1; DEST=${2:-/home/user/ce}
BASE=https://raw.githubusercontent.com/SabreBoom/openmontage/$SHA/zorev-creative-engine
curl -fsSL "$BASE/FILES" -o /tmp/ce_files
export BASE DEST
xargs -P 8 -I{} bash -c 'mkdir -p "$DEST/$(dirname {})" && curl -fsSL "$BASE/{}" -o "$DEST/{}.part" && mv "$DEST/{}.part" "$DEST/{}"' < /tmp/ce_files
echo "synced $(wc -l < /tmp/ce_files) files at ${SHA:0:7}"
