#!/usr/bin/env python3
"""Assemble the V3 delivery folder (and zip it).
usage: package_v3.py [DEST]        default DEST = /home/user/zorev-ad-studio-v3-final
Raw Mixkit media (stock clips, music, SFX files) and render intermediates are left out on purpose: the licence manifest lists
every Mixkit item with its page, and bin/mk_get.py re-downloads them; bin/build_v3.py then rebuilds the per-shot clips."""
import glob, json, os, shutil, subprocess, sys

ROOT = '/home/user/v3'
RP = '/tmp/rp3'
DEST = sys.argv[1] if len(sys.argv) > 1 else '/home/user/zorev-ad-studio-v3-final'
ADS = ['hearth', 'nova', 'nimbus', 'medusa']


def cp(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def cptree(src, dst, skip_ext=()):
    for path in glob.glob(f'{src}/**/*', recursive=True):
        if os.path.isfile(path) and not path.endswith(skip_ext):
            cp(path, f'{dst}/{os.path.relpath(path, src)}')


def flac(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-c:a', 'flac', '-sample_fmt', 's32', '-compression_level', '8', dst], check=True)


shutil.rmtree(DEST, ignore_errors=True)
os.makedirs(DEST)
cp(f'{ROOT}/docs/package-README.md', f'{DEST}/README.md')

for ad in ADS:
    A = ad.upper()
    cp(f'{ROOT}/out/ZOREV-{A}-V3-FINAL.mp4', f'{DEST}/videos/ZOREV-{A}-V3-FINAL.mp4')
    cp(f'{ROOT}/out/ZOREV-{A}-V3-THUMB.png', f'{DEST}/thumbnails/ZOREV-{A}-V3-THUMB.png')
    cp(f'{ROOT}/build/{ad}/ZOREV-{A}-V3.srt', f'{DEST}/captions/ZOREV-{A}-V3.srt')
    cp(f'{ROOT}/build/qa_{ad}.jpg', f'{DEST}/qa/qa_{ad}_frames.jpg')
    cp(f'{ROOT}/build/qa_results_{ad}.json', f'{DEST}/qa/qa_results_{ad}.json')
    # editable build outputs per ad: props, timeline, loudness, SRT, mix + master + six stems as FLAC
    B = f'{DEST}/project/builds/{ad}'
    for f in ('remotion_props.json', 'timeline_manifest.json', 'loudness.json', f'ZOREV-{A}-V3.srt'):
        cp(f'{ROOT}/build/{ad}/{f}', f'{B}/{f}')
    flac(f'{ROOT}/build/{ad}/mix.wav', f'{B}/mix_premaster.flac')
    flac(f'{ROOT}/build/{ad}/master.wav', f'{B}/master.flac')
    for st in sorted(glob.glob(f'{ROOT}/build/{ad}/stems/*.wav')):
        flac(st, f'{B}/stems/{os.path.basename(st)[:-4]}.flac')

for f in ('ad-copy.md', 'ai-disclosure.md'):
    cp(f'{ROOT}/docs/{f}', f'{DEST}/docs/{f}')
cp(f'{ROOT}/RESUME.md', f'{DEST}/docs/RESUME.md')
subprocess.run(['python3', f'{ROOT}/bin/manifest_v3.py', f'{DEST}/docs'], check=True)
subprocess.run(['python3', f'{ROOT}/bin/qa_report.py', f'{DEST}/docs/qa-report.md', f'{ROOT}/docs/qa-review-notes.md'], check=True)

# lifestyle images: the seven Canva AI scenes (no people) and the product composites built from real store photos
cptree(f'{ROOT}/src/canva', f'{DEST}/lifestyle-images/canva-ai-scenes')
for f in sorted(glob.glob(f'{ROOT}/build/comp/*_flat.jpg')):
    cp(f, f'{DEST}/lifestyle-images/product-composites/{os.path.basename(f).replace("_flat", "")}')

# editable project
P = f'{DEST}/project'
for f in ('package.json', 'remotion.config.ts', 'tsconfig.json'):
    cp(f'{ROOT}/remotion-project/{f}' if os.path.exists(f'{ROOT}/remotion-project/{f}') else f'{RP}/{f}', f'{P}/remotion/{f}')
cptree(f'{ROOT}/remotion/src', f'{P}/remotion/src')
cptree(f'{RP}/public/fonts', f'{P}/remotion/public/fonts')
cptree(f'{RP}/public/v3/fx', f'{P}/remotion/public/v3/fx')
cptree(f'{RP}/public/v3/thumbs', f'{P}/remotion/public/v3/thumbs')
for d in ('bin', 'specs', 'thumbs', 'voice'):
    cptree(f'{ROOT}/{d}', f'{P}/{d}', skip_ext=('.pyc',))
cptree(f'{ROOT}/src/cut', f'{P}/src/cut')
cptree(f'{ROOT}/src/store', f'{P}/src/store')
cp(f'{ROOT}/src/mixkit/licenses.json', f'{P}/src/mixkit/licenses.json')
for f in sorted(glob.glob(f'{ROOT}/build/comp/*')):
    if not f.endswith('_flat.jpg'):
        cp(f, f'{P}/comp/{os.path.basename(f)}')
cp(f'{ROOT}/docs/qa-review-notes.md', f'{P}/docs/qa-review-notes.md')
cp(f'{ROOT}/docs/package-README.md', f'{P}/docs/package-README.md')

# inventory + zip
listing = []
for path in sorted(glob.glob(f'{DEST}/**/*', recursive=True)):
    if os.path.isfile(path):
        listing.append(f'{os.path.getsize(path):>11,d}  {os.path.relpath(path, DEST)}')
open(f'{DEST}/FILES.txt', 'w').write('\n'.join(listing) + '\n')
zip_path = f'{os.path.dirname(DEST)}/{os.path.basename(DEST)}.zip'
if os.path.exists(zip_path):
    os.remove(zip_path)
subprocess.run(['zip', '-qr', '-9', zip_path, os.path.basename(DEST)], cwd=os.path.dirname(DEST), check=True)
print(DEST, len(listing), 'files;', zip_path, round(os.path.getsize(zip_path) / 1e6, 1), 'MB')
