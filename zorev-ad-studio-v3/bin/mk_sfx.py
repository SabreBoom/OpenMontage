import re, sys, subprocess, time, json
def get(u): return subprocess.run(['curl','-sSL','-m','20','-A','Mozilla/5.0',u],capture_output=True,text=True).stdout
for g in sys.argv[1:]:
    h=get(f'https://mixkit.co/free-sound-effects/{g}/')
    if 'Just a moment' in h: print('## BLOCKED',g); break
    items=[]
    for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>',h,re.S):
        try: d=json.loads(blk)
        except Exception: continue
        for node in d.get('@graph',[d]):
            if node.get('@type')=='ItemList':
                for it in node.get('itemListElement',[]):
                    m=re.search(r'/sfx/(\d+)/',it.get('url','') or it.get('contentUrl',''))
                    items.append((m.group(1) if m else '?',it.get('name'),it.get('duration'),str(it.get('license','')).split('#')[-1]))
    if not items:
        ids=re.findall(r'active_storage/sfx/(\d+)/',h); names=[t.strip() for t in re.findall(r'item-grid-card__title[^>]*>\s*([^<]+)<',h)]
        items=list(zip(dict.fromkeys(ids),names,['']*99,['']*99))
    print(f'## {g} ({len(items)})')
    for i in items[:24]: print('  ',i[0],i[1],i[2],i[3])
    time.sleep(2.5)
