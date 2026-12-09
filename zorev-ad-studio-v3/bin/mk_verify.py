#!/usr/bin/env python3
"""Re-check the Mixkit licence of already-downloaded stock clips and record it in licenses.json.
usage: mk_verify.py id [id ...]
Any slug ending in -<id> redirects to the item's canonical page; the page carries exactly one data-license attribute,
in the item's own download box ("...under the Mixkit Stock Video Free License")."""
import json, os, re, subprocess, sys, time

ROOT = '/home/user/v3/src/mixkit'
LIC = f'{ROOT}/licenses.json'
for vid in sys.argv[1:]:
    r = subprocess.run(['curl', '-sSL', '-m', '25', '-A', 'Mozilla/5.0', '-w', '\n%{url_effective}',
                        f'https://mixkit.co/free-stock-video/x-{vid}/'], capture_output=True, text=True)
    html, _, url = r.stdout.rpartition('\n')
    if 'Just a moment' in html:
        print(vid, 'BLOCKED by bot check; try again later'); break
    lic = re.findall(r'data-license="([A-Za-z]+)"', html)
    title = re.search(r'<title>(.*?)</title>', html, re.S)
    rec = {'id': vid, 'kind': 'video', 'page': url, 'title': title.group(1).strip() if title else '',
           'license_attr': lic[0] if len(lic) == 1 else (lic or None), 'checked': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
           'file': f'{ROOT}/video/{vid}.mp4' if os.path.exists(f'{ROOT}/video/{vid}.mp4') else None, 'method': 'mk_verify.py (re-check)'}
    ok = len(lic) == 1 and 'Free' in lic[0] and 'Restricted' not in lic[0] and url.rstrip('/').endswith(f'-{vid}')
    rec['status'] = 'OK' if ok else 'CHECK'
    db = json.load(open(LIC)) if os.path.exists(LIC) else {}   # re-read each time so parallel writers cannot erase records
    db[f'video:{vid}'] = rec
    json.dump(db, open(LIC, 'w'), indent=1)
    print(vid, rec['status'], rec['license_attr'], rec['title'][:70], url, flush=True)
    time.sleep(3)
