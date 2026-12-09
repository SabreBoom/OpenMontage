#!/usr/bin/env python3
"""Pick one take per line from objective scores (UTMOS naturalness, transcript recall, fits its slot) and copy it to
build/voice/final/<line>.wav. Scores are a stand-in for ears: a human listening pass still decides.
usage: python3 pick.py scores.json takes_dir out_dir [slots.json]   slots: {"h1": 2.1, ...} max seconds per line"""
import json, os, shutil, sys
sc = json.load(open(sys.argv[1])); takes, out = sys.argv[2], sys.argv[3]
slots = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else {}
os.makedirs(out, exist_ok=True)
by = {}
for stem, r in sc.items():
    if stem.startswith('ref__') or '__' not in stem:
        continue
    by.setdefault(stem.split('__')[0], []).append((stem, r))
picks = {}
for lid, cands in sorted(by.items()):
    def score(c):
        r = c[1]; s = (r['utmos'] or 0) + 2.0 * (r['recall'] - 1)
        if lid in slots and r['dur_s'] > slots[lid]:
            s -= 1.5 + (r['dur_s'] - slots[lid])
        return s
    best = max(cands, key=score)
    picks[lid] = {'take': best[0], **best[1], 'alternatives': [c[0] for c in cands if c[0] != best[0]]}
    shutil.copy2(os.path.join(takes, best[0] + '.wav'), os.path.join(out, lid + '.wav'))
    print(lid, best[0], best[1]['utmos'], best[1]['dur_s'], best[1]['heard'])
json.dump(picks, open(os.path.join(out, 'picks.json'), 'w'), indent=1)
