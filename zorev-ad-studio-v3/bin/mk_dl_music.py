import json, os, subprocess, sys, time
LIC='/home/user/v3/src/mixkit/licenses.json'
db=json.load(open(LIC)) if os.path.exists(LIC) else {}
os.makedirs('/home/user/v3/src/mixkit/music',exist_ok=True)
for arg in sys.argv[1:]:
    i,name=arg.split(':',1)
    out=f'/home/user/v3/src/mixkit/music/{i}.mp3'
    r=subprocess.run(['curl','-sSLf','-m','120','-o',out,'-w','%{http_code}',f'https://assets.mixkit.co/music/{i}/{i}.mp3'],capture_output=True,text=True)
    ok=r.stdout.strip()=='200'
    db[f'music:{i}']={'id':i,'kind':'music','title':name,'license_attr':'musicFree (JSON-LD copyrightNotice: Mixkit Stock Music Free License)','page':'https://mixkit.co/free-stock-music/ (genre listing JSON-LD)','file':out if ok else None,'status':'OK' if ok else 'DOWNLOAD_FAILED','checked':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
    print(i,name,'OK' if ok else 'FAIL')
json.dump(db,open(LIC,'w'),indent=1)
