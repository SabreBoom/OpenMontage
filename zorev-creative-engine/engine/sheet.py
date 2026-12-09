#!/usr/bin/env python3
"""Contact sheet of a video at given times (labelled), for review.  usage: sheet.py VIDEO OUT.jpg W COLS t1 t2 ..."""
import subprocess, sys
from PIL import Image, ImageDraw

v, out, W, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
ts = [float(t) for t in sys.argv[5:]]
tiles = []
for t in ts:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', v, '-frames:v', '1', '-vf', f'scale={W}:-2', '-f', 'image2pipe', '-vcodec', 'png', '-'],
                         capture_output=True).stdout
    import io
    im = Image.open(io.BytesIO(raw)).convert('RGB')
    d = ImageDraw.Draw(im); d.rectangle([0, 0, 56, 18], fill=(0, 0, 0)); d.text((4, 3), f'{t:.2f}s', fill=(255, 255, 0))
    tiles.append(im)
H = tiles[0].height; rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (cols * W, rows * H), (20, 20, 20))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * W, (i // cols) * H))
sheet.save(out, quality=80); print(out, sheet.size)
