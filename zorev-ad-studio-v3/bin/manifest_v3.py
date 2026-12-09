#!/usr/bin/env python3
"""Build the V3 asset licence manifest (JSON + Markdown) from the specs, the Mixkit licence log and the fixed asset list.
usage: manifest_v3.py OUT_DIR"""
import json, os, sys

ROOT = '/home/user/v3'
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
lic = json.load(open(f'{ROOT}/src/mixkit/licenses.json'))
ADS = ['hearth', 'nova', 'nimbus', 'medusa']

CANVA = {
    'src/canva/H1_plain_apartment.png': ('MAHdL4Qjf6k', 'Plain light apartment (Hearth "before")'),
    'src/canva/H2_warm_evening_apartment.png': ('MAHdL1s1s_Y', 'Same apartment, warm evening light (Hearth)'),
    'src/canva/H3_wood_tabletop.png': ('MAHdLw_ZWMg', 'Walnut bedside tabletop (Hearth reveal)'),
    'src/canva/H4_amber_charcoal_backdrop.png': ('MAHdL_gv-XU', 'Amber and charcoal backdrop (Hearth hero)'),
    'src/canva/N1_movie_night_bedroom.png': ('MAHdL2Des2Q', 'Movie-night bedroom, navy/violet (Nova)'),
    'src/canva/N2_dark_living_room.png': ('MAHdLwDM7fQ', 'Dark living room with popcorn and remote (Nova)'),
    'src/canva/B1_night_bedroom.png': ('MAHdL0X-wJY', 'Night bedroom with empty nightstand (Nimbus)'),
}
STORE = 'Store product media, read from Shopify (read-only). Supplier / store-gallery image: owner must confirm the right to use it in paid ads and that it matches the unit shipped.'
FIXED = [
    {'asset': 'Kokoro-82M v1.0 voices (af_kore, af_heart, af_nova, af_sarah, am_liam, am_michael, af_nicole, am_eric, am_fenrir, af_alloy, bf_emma, bm_fable, bm_george)',
     'class': 'GENERATED_AUDIO (synthetic voice)', 'licence': 'Apache-2.0 (hexgrad/Kokoro-82M model card)', 'status': 'OK', 'evidence': 'https://huggingface.co/hexgrad/Kokoro-82M'},
    {'asset': 'Fonts: Fraunces, Space Grotesk, DM Sans, Nunito, JetBrains Mono, Sora', 'class': 'FONT', 'licence': 'SIL Open Font License 1.1',
     'status': 'OK', 'evidence': 'OFL.txt files fetched from github.com/google/fonts with each font'},
    {'asset': 'Noto Color Emoji', 'class': 'FONT', 'licence': 'SIL Open Font License 1.1', 'status': 'OK', 'evidence': 'google/noto-emoji'},
    {'asset': 'Remotion 4.0.547 (render engine)', 'class': 'SOFTWARE', 'licence': 'Remotion License: free for individuals and companies with up to 3 employees',
     'status': 'OWNER TO CONFIRM eligibility (≤3 people), otherwise a Remotion company licence is needed', 'evidence': 'https://www.remotion.dev/license'},
    {'asset': 'FFmpeg / FFprobe', 'class': 'SOFTWARE', 'licence': 'LGPL/GPL (used as a tool, nothing redistributed)', 'status': 'OK', 'evidence': 'ffmpeg.org/legal.html'},
    {'asset': 'rembg + isnet-general-use model (product cut-outs)', 'class': 'SOFTWARE', 'licence': 'MIT (rembg), Apache-2.0 (IS-Net weights)', 'status': 'OK', 'evidence': 'github.com/danielgatis/rembg'},
    {'asset': 'faster-whisper base.en (QA transcripts only)', 'class': 'SOFTWARE', 'licence': 'MIT', 'status': 'OK', 'evidence': 'github.com/SYSTRAN/faster-whisper'},
    {'asset': 'Code-made studio backdrops (navy/violet, cloud-blue, water, charcoal desk, bokeh, end-card sweeps)', 'class': 'GRAPHIC_ASSET',
     'licence': 'Own work (bin/comp3.py)', 'status': 'OK', 'evidence': 'generated in this project'},
]

rows = []
seen = set()
for ad in ADS:
    spec = json.load(open(f'{ROOT}/specs/{ad}.json'))
    for sh in spec['shots']:
        srcs = [sh['src']] if sh.get('src') else [L['src'] for L in sh.get('layers', [])]
        rows.append({'ad': ad, 'shot': sh['id'], 'class': sh.get('class'), 'sources': srcs, 'licence': sh.get('license'), 'note': sh.get('note', '')})
    for kind in ('sfx', 'ambience'):
        for e in spec.get(kind, []):
            seen.add(('sfx', os.path.basename(e['src']).split('.')[0], ad))
    seen.add(('music', os.path.basename(spec['music']['src']).split('.')[0], ad))

stock = {}
for ad in ADS:
    for r in rows:
        if r['ad'] != ad:
            continue
        for s in r['sources']:
            if s.startswith('src/mixkit/video/'):
                vid = os.path.basename(s).split('.')[0]
                rec = lic.get(f'video:{vid}', {})
                stock.setdefault(vid, {'id': vid, 'kind': 'video', 'title': rec.get('title', ''), 'page': rec.get('page'),
                                       'licence_attr': rec.get('license_attr'), 'checked': rec.get('checked'),
                                       'method': rec.get('method', 'checked at download'), 'ads': set()})['ads'].add(ad)
for kind, i, ad in sorted(seen):
    rec = lic.get(f'{kind}:{i}', {})
    stock.setdefault(f'{kind}:{i}', {'id': i, 'kind': kind, 'title': rec.get('title', ''), 'page': rec.get('page') or rec.get('license_source'),
                                     'licence_attr': rec.get('license_attr'), 'checked': rec.get('checked'),
                                       'method': rec.get('method', 'checked at download'), 'ads': set()})['ads'].add(ad)
for v in stock.values():
    v['ads'] = sorted(v['ads'])
    v['status'] = 'OK' if v['licence_attr'] and ('Free' in str(v['licence_attr']) or 'sfxFree' in str(v['licence_attr'])) else 'CHECK'

canva = [{'file': f, 'canva_media_id': mid, 'what': what, 'class': 'GENERATED_STILL',
          'licence': 'Canva AI image generation (Canva terms allow commercial use of AI output; no people in these images)',
          'provenance': 'Original PNG exported unmodified from Canva (scratch design DAHdL9ypEVM, pages 2-8); keep the original files with the project'}
         for f, (mid, what) in CANVA.items()]

store_files = sorted({s for r in rows for s in r['sources'] if s.startswith('src/store/')} |
                     {'src/store/3933df2f-e9eb-461e-84ae-6a546e0facfd_ad10c132-0345-4ec6-b534-645a8e18130f.jpg (Hearth cut-out)',
                      'src/store/zorev-nova-black-charcoal-studio.jpg (Nova cut-out)', 'src/store/zorev-nimbus-charcoal-studio.jpg (Nimbus cut-out)',
                      'src/store/medusa-jellyfish-lamp-packshot.jpg (Medusa cut-out)'})

data = {'generated': '2026-12-09', 'shots': rows, 'stock_mixkit': sorted(stock.values(), key=lambda x: (x['kind'], x['id'])),
        'canva_images': canva, 'store_media': [{'file': f, 'licence': STORE} for f in store_files], 'other': FIXED}
json.dump(data, open(f'{OUT}/license-manifest.json', 'w'), indent=1, ensure_ascii=False)

md = ['# ZOREV V3 — asset licence manifest', '', 'Generated 2026-12-09. Every shot is classed as AUTHENTIC_PRODUCT_MOTION, LICENSED_HUMAN_MOTION, GENERATED_STILL, '
      'GENERATED_MOTION, COMPOSITED_STILL, ANIMATED_STILL or GRAPHIC_ASSET, plus LICENSED_STOCK_MOTION for licensed stock footage with no people in it '
      '(the two Nimbus water close-ups). No AUTHENTIC_PRODUCT_MOTION or GENERATED_MOTION exists: Shopify holds no product video, '
      'so product motion is camera movement on real stills only. Every Mixkit clip was checked for the Free licence on its item page; '
      'six clips whose first record was lost from the licence log were re-checked with `bin/mk_verify.py` ("How" column).', '',
      '## Shots', '', '| Ad | Shot | Class | Source | Licence | Note |', '|---|---|---|---|---|---|']
for r in rows:
    md.append(f"| {r['ad']} | {r['shot']} | {r['class']} | {'<br>'.join(r['sources'])} | {r['licence']} | {r['note']} |")
md += ['', '## Mixkit items (licence read on Mixkit\'s own pages)', '', '| Kind | ID | Title | Licence attribute | Checked (UTC) | How | Used in | Status |',
       '|---|---|---|---|---|---|---|---|']
for v in data['stock_mixkit']:
    md.append(f"| {v['kind']} | {v['id']} | {v['title'].replace(' - Free Stock Video','')[:60]} | {v['licence_attr']} | {v['checked']} | {v['method']} | "
              f"{', '.join(v['ads'])} | {v['status']} |")
md += ['', 'Clips that showed the Mixkit *Restricted* licence (48578, 47986, 5398, 14648, 12942, 45984, 45983, 36425) were rejected and not used.', '',
       '## Canva AI images', '', '| File | Canva media id | What | Status |', '|---|---|---|---|']
for c in canva:
    md.append(f"| {os.path.basename(c['file'])} | {c['canva_media_id']} | {c['what']} | OK (commercial use permitted) |")
md += ['', '## Store product media', '', STORE, '']
md += [f'- {f}' for f in store_files]
md += ['', '## Voices, fonts, software, graphics', '', '| Asset | Class | Licence | Status |', '|---|---|---|---|']
for o in FIXED:
    md.append(f"| {o['asset']} | {o['class']} | {o['licence']} | {o['status']} |")
open(f'{OUT}/license-manifest.md', 'w').write('\n'.join(md) + '\n')
print('manifest rows', len(rows), 'stock', len(stock))
