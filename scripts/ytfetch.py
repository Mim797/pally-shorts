import os, re, json, subprocess, urllib.request, shutil
OUT = os.environ.get('OUT_DIR', 'out')
os.makedirs(OUT, exist_ok=True)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
def run(cmd, timeout=1500):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout[-3000:], p.stderr[-3000:]
    except Exception as e:
        return 1, '', str(e)
def get(url, timeout=60):
    r = urllib.request.Request(url, headers={'User-Agent': UA})
    return urllib.request.urlopen(r, timeout=timeout).read()
def save(url, path, timeout=600):
    r = urllib.request.Request(url, headers={'User-Agent': UA})
    n = 0
    with urllib.request.urlopen(r, timeout=timeout) as resp, open(path, 'wb') as f:
        while True:
            c = resp.read(524288)
            if not c: break
            f.write(c); n += len(c)
    return n
def dur_of(p):
    rc, so, se = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', p], 60)
    try: return round(float(so.strip()), 1)
    except Exception: return None
def vid_of(u):
    m = re.search('(?:v=|youtu[.]be/|shorts/|live/|embed/)([A-Za-z0-9_-]{11})', u)
    return m.group(1) if m else u.strip()
def chapters_from(desc):
    out = []
    if not desc: return out
    for line in desc.splitlines():
        s = line.strip()
        m = re.match('[(]?([0-9]{1,2}:[0-9]{2}(?::[0-9]{2})?)[)]?[ ]*[-:|\\u2022]?[ ]*(.+)', s)
        if m:
            p = [int(x) for x in m.group(1).split(':')]
            t = p[-1] + p[-2]*60 + (p[-3]*3600 if len(p) > 2 else 0)
            out.append({'time': t, 'title': m.group(2).strip()[:150]})
    return out if len(out) >= 3 else []
def mux(v, a, out):
    rc, so, se = run(['ffmpeg', '-y', '-loglevel', 'error', '-i', v, '-i', a, '-c', 'copy', '-movflags', '+faststart', out], 600)
    return rc == 0 and os.path.exists(out) and os.path.getsize(out) > 100000
def via_ytdlp(url, base):
    fmt = 'bv*[ext=mp4][vcodec^=avc1][height<=1080]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080]/b'
    for c in ['android', 'ios', 'tv', 'web_safari', 'mweb', 'web']:
        info = base + '.info.json'
        if os.path.exists(info): os.remove(info)
        cmd = ['yt-dlp', '--no-playlist', '--no-warnings', '--force-ipv4', '--user-agent', UA,
               '--retries', '3', '--fragment-retries', '3', '--socket-timeout', '30',
               '--extractor-args', 'youtube:player_client=' + c, '-f', fmt, '--merge-output-format', 'mp4',
               '--write-info-json', '-o', base + '.mp4', url]
        rc, so, se = run(cmd)
        if rc == 0 and os.path.exists(base + '.mp4') and os.path.getsize(base + '.mp4') > 200000:
            m = {}
            if os.path.exists(info):
                try: m = json.load(open(info, encoding='utf-8'))
                except Exception: pass
            return True, {'route': 'yt-dlp:' + c, 'title': m.get('title'), 'description': m.get('description'), 'duration': m.get('duration'), 'chapters': m.get('chapters')}
        print('yt-dlp', c, 'fail:', (se or so)[-300:].replace(chr(10), ' '))
        try: os.remove(base + '.mp4')
        except Exception: pass
    return False, {'error': 'yt-dlp failed'}
INV = ['https://inv.nadeko.net', 'https://invidious.nerdvpn.de', 'https://yewtu.be', 'https://iv.melmac.space',
       'https://invidious.f5.si', 'https://inv.tux.pizza', 'https://invidious.privacyredirect.com',
       'https://inv.us.projectsegfau.lt', 'https://invidious.jing.rocks', 'https://invidious.drgns.space']
def via_invidious(vid, base):
    errs = []
    for b in INV:
        try:
            d = json.loads(get(b + '/api/v1/videos/' + vid + '?local=true', 30))
            title, desc, dur = d.get('title'), d.get('description'), d.get('lengthSeconds')
            def h(x):
                m = re.search('([0-9]+)p', str(x.get('resolution') or x.get('qualityLabel') or ''))
                return int(m.group(1)) if m else 0
            af = d.get('adaptiveFormats') or []
            vs = [x for x in af if str(x.get('type', '')).startswith('video') and h(x) <= 1080]
            aus = [x for x in af if str(x.get('type', '')).startswith('audio')]
            vs.sort(key=lambda x: (h(x), int(x.get('bitrate') or 0)), reverse=True)
            aus.sort(key=lambda x: int(x.get('bitrate') or 0), reverse=True)
            if vs and aus:
                save(vs[0]['url'], base + '.v.mp4'); save(aus[0]['url'], base + '.a.m4a')
                if mux(base + '.v.mp4', base + '.a.m4a', base + '.mp4'):
                    for p in (base + '.v.mp4', base + '.a.m4a'):
                        try: os.remove(p)
                        except Exception: pass
                    return True, {'route': 'invidious:' + b, 'title': title, 'description': desc, 'duration': dur, 'chapters': chapters_from(desc)}
                errs.append(b + ': mux fail'); continue
            mx = [x for x in (d.get('formatStreams') or []) if 'mp4' in str(x.get('type', '')) or 'mp4' in str(x.get('container', ''))]
            if mx:
                mx.sort(key=lambda x: (h(x), int(x.get('bitrate') or 0)))
                save(mx[-1]['url'], base + '.mp4')
                return True, {'route': 'invidious-mux:' + b, 'title': title, 'description': desc, 'duration': dur, 'chapters': chapters_from(desc)}
            errs.append(b + ': no formats')
        except Exception as e:
            errs.append(b + ': ' + str(e)[:120])
    return False, {'error': 'invidious failed: ' + ' | '.join(errs[-4:])}
def via_itag(vid, base):
    for b in INV:
        for itag in ('22', '18'):
            try:
                n = save(b + '/latest_version?id=' + vid + '&itag=' + itag + '&local=true', base + '.mp4')
                if n > 200000:
                    return True, {'route': 'itag' + itag + ':' + b, 'title': None, 'description': None, 'duration': None, 'chapters': []}
            except Exception as e:
                print('itag', b, itag, str(e)[:100])
    return False, {'error': 'itag failed'}
def process(i, url):
    vid = vid_of(url)
    base = os.path.join(OUT, 'vid%d' % i)
    rec = {'index': i, 'url': url, 'id': vid, 'ok': False, 'errors': []}
    ok = False
    for fn in (via_ytdlp, via_invidious, via_itag):
        try:
            ok, meta = (fn(url, base) if fn is via_ytdlp else fn(vid, base))
        except Exception as e:
            ok, meta = False, {'error': fn.__name__ + ': ' + str(e)}
        rec.update(meta)
        print('[%d] %s %s %s' % (i, fn.__name__, ok, str(meta)[:200]))
        if ok: break
        rec['errors'].append(str(meta)[:300])
    if not ok or not os.path.exists(base + '.mp4'):
        json.dump(rec, open(os.path.join(OUT, 'meta%d.json' % i), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        return rec
    final = os.path.join(OUT, 'video%d.mp4' % i)
    shutil.copyfile(base + '.mp4', final)
    rec['ok'] = True
    rec['file'] = 'video%d.mp4' % i
    rec['size'] = os.path.getsize(final)
    rec['duration'] = rec.get('duration') or dur_of(final)
    if not rec.get('chapters'):
        rec['chapters'] = chapters_from(rec.get('description'))
    try:
        wav = os.path.join(OUT, 'audio%d.wav' % i)
        run(['ffmpeg', '-y', '-loglevel', 'error', '-i', final, '-vn', '-ac', '1', '-ar', '16000', wav], 900)
        from faster_whisper import WhisperModel
        model = WhisperModel(os.environ.get('WHISPER_MODEL', 'small'), device='cpu', compute_type='int8', cpu_threads=4)
        segs, info = model.transcribe(wav, language='ar', vad_filter=False, beam_size=5)
        out = [{'start': round(s.start, 2), 'end': round(s.end, 2), 'text': s.text.strip()} for s in segs]
        json.dump(out, open(os.path.join(OUT, 'transcript%d.json' % i), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        with open(os.path.join(OUT, 'transcript%d.txt' % i), 'w', encoding='utf-8') as fh:
            for x in out:
                fh.write('[%02d:%02d] %s' % (int(x['start'] // 60), int(x['start'] % 60), x['text']) + chr(10))
        rec['segments'] = len(out)
        try: os.remove(wav)
        except Exception: pass
        print('[%d] segments %d' % (i, len(out)))
    except Exception as e:
        rec['transcript_error'] = str(e)
        print('whisper err', e)
    json.dump(rec, open(os.path.join(OUT, 'meta%d.json' % i), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    try: os.remove(base + '.mp4')
    except Exception: pass
    return rec
urls = [u.strip() for u in os.environ.get('URLS', '').split(',') if u.strip()]
print('URLS', urls)
summary = []
for i, u in enumerate(urls, 1):
    try:
        summary.append(process(i, u))
    except Exception as e:
        summary.append({'index': i, 'url': u, 'ok': False, 'error': str(e)})
json.dump(summary, open(os.path.join(OUT, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('DONE', [(s.get('index'), s.get('ok'), s.get('title'), s.get('route')) for s in summary])
