import re, sys, subprocess
V2 = set('9083 8839 9181 100070 100086 100080 100069 101311 101309 101404 101401 100082 101546 101548 43527 3111 17438 23967 31416 14669 24262'.split())
def get(u): return subprocess.run(['curl','-sSL','-m','20','-A','Mozilla/5.0',u],capture_output=True,text=True).stdout
for q in sys.argv[1:]:
    h = get(f'https://mixkit.co/free-stock-video/discover/{q}/')
    seen = []
    for m in re.finditer(r'href="/free-stock-video/([a-z0-9-]+)-(\d+)/"', h):
        vid, slug = m.group(2), m.group(1)
        if vid in V2 or any(vid == s[0] for s in seen): continue
        seen.append((vid, slug))
    print(f'## {q} ({len(seen)})')
    for vid, slug in seen[:14]: print(f'  {vid} {slug[:70]}')
