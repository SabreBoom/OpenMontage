#!/usr/bin/env python3
"""Assemble the deliverable folder + zip from a finished build.  usage: python3 package.py [NAME]
Layout: videos/ thumbnails/ captions/ voice/{final,audition} images/ animations/ audio/{music,sfx} docs/ engine/ (code snapshot)"""
import glob, json, os, shutil, subprocess, sys
from PIL import Image

CE = '/home/user/ce'
name = sys.argv[1] if len(sys.argv) > 1 else 'ZOREV-ORIGINALS'
root = os.path.join(CE, 'package', name)
shutil.rmtree(root, ignore_errors=True)
def d(*p):
    path = os.path.join(root, *p); os.makedirs(path, exist_ok=True); return path
def cp(src, dst_dir, rename=None):
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(dst_dir, rename or os.path.basename(src)))

for f in sorted(glob.glob(f'{CE}/out/ZOREV-*.mp4')):
    cp(f, d('videos'))
for f in sorted(glob.glob(f'{CE}/out/*-THUMB.png')):
    Image.open(f).convert('RGB').save(os.path.join(d('thumbnails'), os.path.basename(f)[:-4] + '.jpg'), quality=92)
for f in sorted(glob.glob(f'{CE}/build/*/*.srt')):   # name captions after their video: hearth -> ZOREV-HEARTH-ORIGINAL, hearth_hookA -> ZOREV-HEARTH-HOOK-A
    sid = os.path.basename(f)[:-4]; ad, _, var = sid.partition('_')
    vname = f"ZOREV-{ad.upper()}-{'HOOK-' + var[-1].upper() if var else 'ORIGINAL'}"
    if os.path.exists(f'{CE}/out/{vname}.mp4'):
        cp(f, d('captions'), vname + '.srt')
for f in sorted(glob.glob(f'{CE}/build/voice/final/*')):
    cp(f, d('voice', 'final'))
for f in sorted(glob.glob(f'{CE}/build/voice/audition/*.wav')) + sorted(glob.glob(f'{CE}/build/voice/audition/conversations/*.wav')):
    cp(f, d('voice', 'audition', *(['conversations'] if '/conversations/' in f else [])))
for f in [f'{CE}/build/voice/audition_scores.json', f'{CE}/build/voice/scores_run1.json']:
    cp(f, d('voice'))
skip = ('_raw.png', '_depth.png', '_x4.png')
for f in sorted(glob.glob(f'{CE}/build/img/*.png')) + sorted(glob.glob(f'{CE}/build/comp/*_flat.png')):
    if f.endswith(skip) or 'bench' in f:
        continue
    Image.open(f).convert('RGB').save(os.path.join(d('images'), os.path.basename(f)[:-4] + '.jpg'), quality=90)
for f in sorted(glob.glob(f'{CE}/build/shots/*.mp4')):
    cp(f, d('animations'))
for f in sorted(glob.glob(f'{CE}/build/music/*.wav')):
    cp(f, d('audio', 'music'))
for f in sorted(glob.glob(f'{CE}/build/sfx/*.wav')):
    cp(f, d('audio', 'sfx'))
for f in sorted(glob.glob(f'{CE}/docs/*.md')) + [f'{CE}/README.md'] + sorted(glob.glob(f'{CE}/build/qa_*.json')) + sorted(glob.glob(f'{CE}/analysis/*.md')):
    cp(f, d('docs'))
# engine code snapshot (no build outputs, no models)
code = d('engine')
for f in open(f'{CE}/FILES').read().split():
    if os.path.exists(os.path.join(CE, f)):
        os.makedirs(os.path.join(code, os.path.dirname(f)), exist_ok=True); shutil.copy2(os.path.join(CE, f), os.path.join(code, f))
zip_path = os.path.join(CE, 'package', f'{name}.zip')
if os.path.exists(zip_path):
    os.remove(zip_path)
subprocess.run(['zip', '-qr', zip_path, name], cwd=os.path.join(CE, 'package'), check=True)
size = sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(root) for f in fs)
print(json.dumps({'folder': root, 'zip': zip_path, 'zip_mb': round(os.path.getsize(zip_path) / 1e6, 1), 'folder_mb': round(size / 1e6, 1),
                  'videos': len(glob.glob(f'{root}/videos/*.mp4'))}, indent=1))
