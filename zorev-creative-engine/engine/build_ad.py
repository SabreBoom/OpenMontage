#!/usr/bin/env python3
"""ZOREV creative engine — build one ad from its spec: 2.5D shots -> soundtrack -> Remotion edit -> master -> MP4.

usage: python3 build_ad.py specs/hearth.json [--render preview|final] [--only-shots] [--name ZOREV-HEARTH-ORIGINAL]
All paths in a spec are relative to /home/user/ce. Pre-rendered shots live in build/shots/, images in build/img/,
voices in build/voice/, sound in build/sfx and build/music. Output: out/<name>.mp4 (+ build/<id>/ props, stems, SRT).
"""
import hashlib, json, os, shutil, subprocess, sys, time

CE = '/home/user/ce'
sys.path.insert(0, os.path.join(CE, 'engine'))
import parallax  # noqa: E402
import mix as mixer  # noqa: E402

EDIT = os.environ.get('CE_EDIT', '/tmp/edit')   # separate dirs let several renders run side by side


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        raise SystemExit(f"FAILED: {' '.join(cmd[:4])}...\n{r.stdout[-2500:]}\n{r.stderr[-2500:]}")
    return r


def shots(spec):
    """Render every shot that carries a 'parallax' block (skips unchanged ones)."""
    os.makedirs(f'{CE}/build/shots', exist_ok=True)
    for s in spec['shots']:
        if s.get('water') is not None:            # procedural macro water (engine/water2d.py), cached by its parameters
            import water2d
            w = dict(s['water'])
            out = os.path.join(CE, 'build/shots', w.pop('name', f"{spec['id']}_{s['id']}") + '.mp4')
            key = hashlib.md5(json.dumps(w, sort_keys=True).encode()).hexdigest()
            if not (os.path.exists(out) and os.path.exists(out + '.key') and open(out + '.key').read() == key):
                t0 = time.time(); water2d.render(out, w, int(os.environ.get('CE_WORKERS', '4'))); open(out + '.key', 'w').write(key)
                print('  water', s['id'], f'{time.time() - t0:.0f}s', flush=True)
            s['kind'] = 'video'; s['src'] = os.path.relpath(out, CE)
            continue
        p = s.get('parallax')
        if not p:
            continue
        p = dict(p)
        p.setdefault('dur', round(s['to'] - s['from'] + s.get('pad', 0.15), 3))
        for k in ('image', 'depth'):
            p[k] = os.path.join(CE, p[k])
        out = os.path.join(CE, 'build/shots', f"{spec['id']}_{s['id']}.mp4")
        key = hashlib.md5((json.dumps(p, sort_keys=True) + str([round(os.path.getmtime(p[k])) for k in ('image', 'depth')])).encode()).hexdigest()
        p['out'] = out
        if not (os.path.exists(out) and os.path.exists(out + '.key') and open(out + '.key').read() == key):
            t0 = time.time(); parallax.render(p); open(out + '.key', 'w').write(key)
            print('  parallax', s['id'], f'{time.time() - t0:.0f}s', flush=True)
        s['kind'] = 'video'; s['src'] = os.path.relpath(out, CE)


def captions(spec, lines):
    caps = list(spec.get('captions', []))
    for L in spec.get('lines', []):
        if not L.get('cap', True):
            continue
        d = next(x['dur'] for x in lines if x['id'] == L['id'])
        extra = {**({'y': L['capy']} if 'capy' in L else {}), **({'size': L['capsize']} if 'capsize' in L else {}), **({'bg': True} if L.get('capbg') else {})}
        if L.get('split'):   # one caption per phrase: [{"text", "t"}], t = seconds into the take (before any rate change)
            r = L.get('rate', 1.0); parts = L['split']
            for i, ph in enumerate(parts):
                t0 = L['at'] + ph['t'] / r - 0.05
                t1 = L['at'] + parts[i + 1]['t'] / r - 0.12 if i + 1 < len(parts) else L['at'] + d + L.get('hold', 0.25)
                caps.append({'from': round(t0, 3), 'to': round(t1, 3), 'text': ph['text'], 'who': L.get('who'),
                             'hi': [h for h in L.get('hi', []) if h.lower() in ph['text'].lower()], **extra})
            continue
        caps.append({'from': round(L['at'] - 0.05, 3), 'to': round(L['at'] + d + L.get('hold', 0.25), 3), 'text': L.get('captext', L.get('text', '')),
                     'who': L.get('who'), 'hi': L.get('hi', []), **extra})
    return sorted(caps, key=lambda c: c['from'])


def srt(caps, path):
    t = lambda s: f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d},{int(round((s % 1) * 1000)):03d}"
    with open(path, 'w') as fh:
        for i, c in enumerate(caps, 1):
            who = f"{c['who']}: " if c.get('who') else ''
            fh.write(f"{i}\n{t(max(0, c['from']))} --> {t(c['to'])}\n{who}{c['text']}\n\n")


def stage(spec, props, mode):
    """Copy every referenced file into /tmp/edit/public/<id>/ so the renderer reads local disk."""
    pub = os.path.join(EDIT, 'public', spec['id'])
    shutil.rmtree(pub, ignore_errors=True); os.makedirs(pub)

    def put(rel):
        if not rel:
            return rel
        src = os.path.join(CE, rel)
        name = rel.replace('/', '__')
        dst = os.path.join(pub, name)
        if mode == 'preview' and rel.endswith('.png') and os.path.getsize(src) > 1_500_000:
            sh(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', 'scale=540:-2', dst])
        else:
            shutil.copy2(src, dst)
        return f"{spec['id']}/{name}"
    for s in props['shots']:
        s['src'] = put(s['src'])
    e = props['end']
    e['product'] = put(e['product']); e['bg'] = put(e.get('bg'))
    if props.get('thumb'):
        props['thumb']['src'] = put(props['thumb']['src'])
    props['audio'] = put(props.get('audio'))
    return props


def render(spec, props, mode):
    pj = os.path.join(CE, 'build', spec['id'], f'props_{mode}.json')
    json.dump(props, open(pj, 'w'), indent=1)
    raw = os.path.join(CE, 'renders', f"{spec['id']}_{mode}_raw.mp4"); os.makedirs(os.path.dirname(raw), exist_ok=True)
    conc = os.environ.get('CE_CONCURRENCY', str(max(1, min(4, len(os.sched_getaffinity(0)), int(subprocess.run(['nproc'], capture_output=True, text=True).stdout or 1)))))
    cmd = ['npx', 'remotion', 'render', 'src/index.ts', 'ZorevOriginal', raw, f'--props={pj}', '--codec=h264', '--audio-codec=aac',
           '--pixel-format=yuv420p', f'--concurrency={conc}', '--timeout=240000', '--log=error']
    cmd += ['--scale=0.5', '--crf=24'] if mode == 'preview' else ['--crf=12']
    t0 = time.time(); sh(cmd, cwd=EDIT)
    print('  render', mode, f'{time.time() - t0:.0f}s', raw, flush=True)
    return raw


def thumb(spec, props, name):
    """Cover image (first-frame quality) from the spec's 'thumb' block: out/<name>-THUMB.png"""
    if not props.get('thumb'):
        return None
    pj = os.path.join(CE, 'build', spec['id'], 'props_thumb.json'); json.dump(props, open(pj, 'w'))
    out = os.path.join(CE, 'out', f'{name}-THUMB.png'); os.makedirs(os.path.dirname(out), exist_ok=True)
    sh(['npx', 'remotion', 'still', 'src/index.ts', 'ZorevThumb', out, f'--props={pj}', '--frame=20', '--log=error'], cwd=EDIT)
    print('  thumb', out, flush=True)
    return out


def finalize(spec, raw, master, name):
    out = os.path.join(CE, 'out', f'{name}.mp4'); os.makedirs(os.path.dirname(out), exist_ok=True)
    sh(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-i', master, '-map', '0:v:0', '-map', '1:a:0',
        '-c:v', 'libx264', '-profile:v', 'high', '-level:v', '4.1', '-preset', 'slow', '-crf', '18', '-maxrate', '16M', '-bufsize', '32M',
        '-pix_fmt', 'yuv420p', '-r', '30', '-fps_mode', 'cfr', '-g', '60', '-bf', '2', '-color_primaries', 'bt709', '-color_trc', 'bt709',
        '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-ac', '2', '-shortest', '-movflags', '+faststart', out])
    I, tp, lra = mixer.loudness(out)
    print('  final', out, {'I': I, 'TP': tp, 'LRA': lra}, flush=True)
    return out


def apply_variant(spec, vname):
    """Alternate openings: a variant replaces listed keys; for 'shots' and 'lines' it replaces items by id
    (or adds them) and can drop ids listed in 'drop'."""
    v = spec.get('variants', {}).get(vname)
    if v is None:
        raise SystemExit(f'unknown variant {vname}')
    out = json.loads(json.dumps(spec))
    for k, val in v.items():
        if k in ('shots', 'lines'):
            items = {x['id']: x for x in out[k]}
            for x in val:
                items[x['id']] = x
            out[k] = sorted([x for x in items.values() if x['id'] not in v.get('drop', [])], key=lambda x: (x.get('from', x.get('at', 0))))
        elif k != 'drop':
            out[k] = val
    out['id'] = f"{spec['id']}_{vname}"
    return out


def build(spec_path, mode=None, name=None, only_shots=False, variant=None):
    spec = json.load(open(spec_path))
    if variant:
        spec = apply_variant(spec, variant)
    work = os.path.join(CE, 'build', spec['id']); os.makedirs(work, exist_ok=True)
    t0 = time.time()
    shots(spec)
    if only_shots:
        return
    snd = mixer.mix(spec, work)
    print('  mix', snd['loudness'], snd['voice_vs_music'], flush=True)
    caps = captions(spec, snd['lines'])
    srt(caps, os.path.join(work, f"{spec['id']}.srt"))
    keep = ('id', 'duration', 'theme', 'chips', 'toasts', 'stamps', 'flashes', 'tags', 'hooks', 'end', 'thumb')
    props = {k: json.loads(json.dumps(spec[k])) for k in keep if k in spec}
    props['shots'] = [{k: v for k, v in s.items() if k not in ('parallax', 'water', 'pad', 'note', 'class', 'license')} for s in spec['shots']]
    props['captions'] = caps
    props['audio'] = os.path.relpath(snd['mix'], CE)
    props.setdefault('chips', [])
    manifest = {'id': spec['id'], 'duration': spec['duration'], 'shots': [{k: s.get(k) for k in ('id', 'from', 'to', 'src', 'class', 'license', 'note')}
                for s in spec['shots']], 'lines': snd['lines'], 'captions': caps, 'voice_vs_music': snd['voice_vs_music'],
                'loudness_master': snd['loudness'], 'sfx': spec.get('sfx'), 'music': spec.get('music'), 'ambience': spec.get('ambience')}
    json.dump(manifest, open(os.path.join(work, 'timeline_manifest.json'), 'w'), indent=1)
    if not mode:
        return
    staged = stage(spec, json.loads(json.dumps(props)), mode)
    raw = render(spec, staged, mode)
    if mode == 'final':
        finalize(spec, raw, snd['master'], name or f"ZOREV-{spec['id'].upper()}-ORIGINAL")
        if os.environ.get('CE_THUMB', '1') == '1' and not variant:
            thumb(spec, staged, name or f"ZOREV-{spec['id'].upper()}-ORIGINAL")
    else:
        prev = os.path.join(CE, 'previews', f"{spec['id']}_preview.mp4"); os.makedirs(os.path.dirname(prev), exist_ok=True)
        sh(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-i', snd['master'], '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-shortest', prev])
        print('  preview', prev, flush=True)
    print('done', spec['id'], f'{time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    mode = a[a.index('--render') + 1] if '--render' in a else None
    name = a[a.index('--name') + 1] if '--name' in a else None
    variant = a[a.index('--variant') + 1] if '--variant' in a else None
    if '--thumb' in a:   # cover image only
        spec = json.load(open(a[0]))
        props = {k: spec[k] for k in ('id', 'duration', 'theme', 'end', 'thumb') if k in spec}
        props.update(shots=[], captions=[], chips=[])
        os.makedirs(os.path.join(CE, 'build', spec['id']), exist_ok=True)
        thumb(spec, stage(spec, props, 'final'), name or f"ZOREV-{spec['id'].upper()}-ORIGINAL")
    else:
        build(a[0], mode, name, '--only-shots' in a, variant)
