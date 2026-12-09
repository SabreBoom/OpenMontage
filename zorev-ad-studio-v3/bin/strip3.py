#!/usr/bin/env python3
"""Frame strip: 6 frames per clip across its duration, labelled with clip id and timestamp.
usage: strip3.py out.jpg clip1.mp4 [clip2.mp4 ...]"""
import subprocess, sys, json, os
from PIL import Image, ImageDraw, ImageFont
out=sys.argv[1]; clips=sys.argv[2:]; N=6; W=200
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
rows=[]
for c in clips:
    d=float(json.loads(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','json',c],capture_output=True,text=True).stdout)['format']['duration'])
    ims=[]
    for k in range(N):
        t=d*(k+0.5)/N
        p=f'/tmp/_f{k}.jpg'
        subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{t:.2f}','-i',c,'-frames:v','1','-vf',f'scale={W}:-2','-q:v','4',p])
        im=Image.open(p).convert('RGB'); dr=ImageDraw.Draw(im)
        dr.text((4,4),f"{os.path.basename(c).split('.')[0]} {t:.1f}s/{d:.0f}",fill=(255,255,0),font=font)
        ims.append(im)
    h=max(i.height for i in ims); row=Image.new('RGB',(W*N,h)); [row.paste(im,(k*W,0)) for k,im in enumerate(ims)]
    rows.append(row)
sheet=Image.new('RGB',(W*N,sum(r.height for r in rows)))
y=0
for r in rows: sheet.paste(r,(0,y)); y+=r.height
sheet.save(out,quality=72); print(out, sheet.size, os.path.getsize(out))
