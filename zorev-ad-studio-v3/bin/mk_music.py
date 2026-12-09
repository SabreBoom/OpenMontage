import re, sys, subprocess, time, json
V2 = set('766 640 135 127 588 749 443 475 22 27 614 738 970 876 400'.split())
def get(u): return subprocess.run(['curl','-sSL','-m','20','-A','Mozilla/5.0',u],capture_output=True,text=True).stdout
if sys.argv[1]=='--genres':
    h=get('https://mixkit.co/free-stock-music/chillout/')
    print(sorted(set(re.findall(r'href="/free-stock-music/([a-z0-9-]+)/"',h)))); sys.exit()
for g in sys.argv[1:]:
    h=get(f'https://mixkit.co/free-stock-music/{g}/')
    if 'Just a moment' in h: print('## BLOCKED',g); break
    items=[]
    for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>',h,re.S):
        try: d=json.loads(blk)
        except Exception: continue
        for node in d.get('@graph',[d]):
            if node.get('@type')=='ItemList':
                for it in node.get('itemListElement',[]):
                    m=re.search(r'/music/(\d+)/',it.get('url',''))
                    if m: items.append((m.group(1),it.get('name'),it.get('byArtist'),it.get('duration'),it.get('license','').split('#')[-1]))
    print(f'## {g} ({len(items)})')
    for i in items[:30]:
        print('  ',i[0],'(V2)' if i[0] in V2 else '',i[1],'|',i[2],i[3],i[4])
    time.sleep(2.5)
