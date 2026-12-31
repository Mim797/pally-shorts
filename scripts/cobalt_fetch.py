import os, sys, json, subprocess, urllib.request

OUT = os.environ.get('OUT_DIR', 'out')
os.makedirs(OUT, exist_ok=True)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
APIS = [
 'https://bergung-api.hoffnungfuerdiezukunft.net',
 'https://cobalt-omega.canine.tools',
 'https://download.cloudwaddie.com',
 'https://yuuri-c.meowing.de',
 'https://eulogy-c.meowing.de',
 'https://cobalt-alpha.canine.tools',
 'https://cobalt-api.wbreiler.com',
 'https://capi.3kh0.net',
 'https://nuko-c.meowing.de',
 'https://api.cobalt.rpkiinval.id',
 'https://grapefruit.clxxped.lol',
 'https://lime.clxxped.lol',
 'https://melon.clxxped.lol',
 'https://api.cobalt.hackclub.com',
 'https://fox.kittycat.boo',
 'https://cobalt-api.lamps-dev.dev',
 'https://cobaltapi.squair.xyz',
 'https://cobaltapi.kittycat.boo',
 'https://api.qwkuns.me',
 'https://dog.kittycat.boo',
 'https://kitty.tame.gg',
 'https://rue-cobalt.xenon.zone',
 'https://cobaltapi.cjs.nz',
]
TITLES = {'AWtoaCMXUhc': 'صديق الفصول الأربعة', 'SUNe4tC_i6k': 'كيف تكون موثوقا'}

def run(cmd, timeout=600):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout[-2000:], p.stderr[-2000:]
    except Exception as e:
        return 1, '', str(e)

def post_json(url, obj, timeout=30):
    data = json.dumps(obj).encode()
    r = urllib.request.Request(url + '/', data=data, headers={'User-Agent': UA, 'Accept': 'application/json', 'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read().decode('utf-8', 'replace'))

def save(url, path, timeout=300):
    r = urllib.request.Request(url, headers={'User-Agent': UA})
    n = 0
    with urllib.request.urlopen(r, timeout=timeout) as resp, open(path, 'wb') as f:
        while True:
            c = resp.read(524288)
            if not c: break
            f.write(c); n += len(c)
    return n

def fetch_video(url, i):
    out = os.path.join(OUT, 'video%d.mp4' % i)
    errs = []
    for api in APIS:
        try:
            j = post_json(api, {'url': url, 'videoQuality': '1080', 'filenameStyle': 'basic', 'downloadMode': 'auto'}, 30)
            st = j.get('status')
            print(api, st, str(j)[:200], flush=True)
            if st in ('tunnel', 'redirect') and j.get('url'):
                link = j['url']
                n = save(link, out, 300)
                if n > 200000:
                    rc, so, se = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size', '-of', 'default=nw=1', out], 60)
                    if rc == 0 and os.path.getsize(out) > 200000:
                        return True, {'route': 'cobalt:' + api, 'cobalt_status': st, 'link': link}
                try: os.remove(out)
                except Exception: pass
                errs.append(api + ': download failed')
            elif st == 'picker':
                items = [x for x in (j.get('picker') or []) if x.get('type') == 'video'] or (j.get('picker') or [])
                if items and items[0].get('url'):
                    n = save(items[0]['url'], out, 300)
                    if n > 200000:
                        return True, {'route': 'cobalt-picker:' + api, 'link': items[0]['url']}
                errs.append(api + ': picker no file')
            else:
                errs.append(api + ': ' + str(j.get('error') or st)[:120])
        except Exception as e:
            errs.append(api + ': ' + str(e)[:120])
    return False, {'error': 'cobalt failed: ' + ' | '.join(errs[-5:])}

def whisper(i):
    v = os.path.join(OUT, 'video%d.mp4' % i)
    if not os.path.exists(v):
        return {}
    wav = os.path.join(OUT, 'audio%d.wav' % i)
    run(['ffmpeg', '-y', '-loglevel', 'error', '-i', v, '-vn', '-ac', '1', '-ar', '16000', wav], 600)
    from faster_whisper import WhisperModel
    model = WhisperModel(os.environ.get('WHISPER_MODEL', 'small'), device='cpu', compute_type='int8', cpu_threads=4)
    segs, info = model.transcribe(wav, language='ar', vad_filter=False, beam_size=5)
    out = [{'start': round(s.start, 2), 'end': round(s.end, 2), 'text': s.text.strip()} for s in segs]
    json.dump(out, open(os.path.join(OUT, 'transcript%d.json' % i), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, 'transcript%d.txt' % i), 'w', encoding='utf-8') as fh:
        for x in out:
            fh.write('[%02d:%02d] %s' % (int(x['start'] // 60), int(x['start'] % 60), x['text']) + chr(10))
    try: os.remove(wav)
    except Exception: pass
    return {'segments': len(out)}

urls = [u.strip() for u in os.environ.get('URLS', '').split(',') if u.strip()]
summary = []
for i, u in enumerate(urls, 1):
    vid = u.split('/')[-1].split('?')[0].replace('watch?v=', '')
    rec = {'index': i, 'url': u, 'id': vid, 'title': TITLES.get(vid, vid), 'ok': False}
    ok, meta = fetch_video(u, i)
    rec.update(meta)
    if ok:
        rec['ok'] = True
        rc, so, se = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', os.path.join(OUT, 'video%d.mp4' % i)], 60)
        try: rec['duration'] = round(float(so.strip()), 1)
        except Exception: pass
        rec['size'] = os.path.getsize(os.path.join(OUT, 'video%d.mp4' % i))
        try:
            rec.update(whisper(i))
        except Exception as e:
            rec['transcript_error'] = str(e)
    json.dump(rec, open(os.path.join(OUT, 'meta%d.json' % i), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    summary.append(rec)
json.dump(summary, open(os.path.join(OUT, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('DONE', [(s['index'], s['ok'], s.get('route')) for s in summary])
