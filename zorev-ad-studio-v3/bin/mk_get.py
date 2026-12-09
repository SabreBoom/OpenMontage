#!/usr/bin/env python3
"""V3 Mixkit fetch: verify license on the item page, download only Free-license clips.
usage: mk_get.py kind id:slug [id:slug ...]   kind = video|music|sfx
Writes/merges /home/user/v3/src/mixkit/licenses.json"""
import json, os, re, subprocess, sys, time
ROOT='/home/user/v3/src/mixkit'
LIC=f'{ROOT}/licenses.json'
kind=sys.argv[1]
pages={'video':'free-stock-video','music':'free-stock-music','sfx':'free-sound-effects'}
db=json.load(open(LIC)) if os.path.exists(LIC) else {}
def get(u):
    return subprocess.run(['curl','-sSL','-m','25','-A','Mozilla/5.0',u],capture_output=True,text=True).stdout
def fetch(url,out):
    r=subprocess.run(['curl','-sSLf','-m','300','-o',out,'-w','%{http_code}',url],capture_output=True,text=True)
    return r.stdout.strip()=='200' and os.path.exists(out) and os.path.getsize(out)>10000
for arg in sys.argv[2:]:
    vid,slug=arg.split(':',1)
    key=f'{kind}:{vid}'
    page=f'https://mixkit.co/{pages[kind]}/{slug}-{vid}/' if slug else f'https://mixkit.co/{pages[kind]}/{vid}/'
    h=get(page)
    lic=re.search(r'data-license="([A-Za-z]+)"',h)
    lic=lic.group(1) if lic else None
    title=re.search(r'<title>(.*?)</title>',h,re.S)
    title=title.group(1).strip() if title else ''
    rec={'id':vid,'kind':kind,'page':page,'title':title,'license_attr':lic,'checked':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
    ok_lic = lic in ('videoFree','musicFree','sfxFree','free','soundEffectsFree') or (lic and 'Free' in lic and 'Restricted' not in lic)
    if not ok_lic:
        rec['status']='REJECTED_LICENSE'; db[key]=rec; print(vid,'REJECT',lic,title[:60]); continue
    os.makedirs(f'{ROOT}/{kind}',exist_ok=True)
    if kind=='video':
        out=f'{ROOT}/video/{vid}.mp4'
        got=None
        for res in ('1080','720'):
            if fetch(f'https://assets.mixkit.co/videos/{vid}/{vid}-{res}.mp4',out): got=res;break
        rec['file']=out if got else None; rec['res']=got
    elif kind=='music':
        out=f'{ROOT}/music/{vid}.mp3'; got=fetch(f'https://assets.mixkit.co/music/{vid}/{vid}.mp3',out); rec['file']=out if got else None
    else:
        out=f'{ROOT}/sfx/{vid}.wav'; got=fetch(f'https://assets.mixkit.co/active_storage/sfx/{vid}/{vid}.wav',out); rec['file']=out if got else None
    rec['status']='OK' if rec.get('file') else 'DOWNLOAD_FAILED'
    db[key]=rec; print(vid,rec['status'],lic,rec.get('res',''),title[:60]); sys.stdout.flush()
    json.dump(db,open(LIC,'w'),indent=1)
json.dump(db,open(LIC,'w'),indent=1)
