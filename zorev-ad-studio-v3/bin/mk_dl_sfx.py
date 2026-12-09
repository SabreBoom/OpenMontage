import re, sys, subprocess, time, json, os
LIC='/home/user/v3/src/mixkit/licenses.json'
db=json.load(open(LIC)) if os.path.exists(LIC) else {}
def get(u): return subprocess.run(['curl','-sSL','-m','20','-A','Mozilla/5.0',u],capture_output=True,text=True).stdout
want=sys.argv[2].split(','); cats=sys.argv[1].split(',')
href={}
for c in cats:
    h=get(f'https://mixkit.co/free-sound-effects/{c}/')
    for slug,i in re.findall(r'href="/free-sound-effects/([a-z0-9-]+)-(\d+)/"',h): href.setdefault(i,slug)
    time.sleep(2)
os.makedirs('/home/user/v3/src/mixkit/sfx',exist_ok=True)
for i in want:
    page=f'https://mixkit.co/free-sound-effects/{href[i]}-{i}/' if i in href else None
    lic=None; title=''
    if page:
        h=get(page); m=re.search(r'data-license="([A-Za-z]+)"',h); lic=m.group(1) if m else None
        t=re.search(r'<title>(.*?)</title>',h,re.S); title=t.group(1).strip() if t else ''
        time.sleep(2.5)
    out=f'/home/user/v3/src/mixkit/sfx/{i}.wav'
    r=subprocess.run(['curl','-sSLf','-m','60','-o',out,'-w','%{http_code}',f'https://assets.mixkit.co/active_storage/sfx/{i}/{i}.wav'],capture_output=True,text=True)
    ok=r.stdout.strip()=='200' and lic and 'Restricted' not in lic
    db[f'sfx:{i}']={'id':i,'kind':'sfx','page':page,'title':title,'license_attr':lic,'file':out if ok else None,'status':'OK' if ok else f'CHECK lic={lic} http={r.stdout}','checked':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
    print(i,lic,r.stdout,title[:60]); sys.stdout.flush()
json.dump(db,open(LIC,'w'),indent=1)
