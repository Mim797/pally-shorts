import json, sys, urllib.request

if len(sys.argv) < 2:
    print('usage: python getaudio.py <video-id>')
    sys.exit(2)
vid = sys.argv[1]
diag = []

def get(u, timeout=30, data=None, headers=None):
    req = urllib.request.Request(u, data=data, headers=headers or {'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=timeout).read()

def save(u, path):
    d = get(u, timeout=120)
    with open(path, 'wb') as f:
        f.write(d)
    return len(d)

ok = False
inst = ['https://inv.nadeko.net', 'https://invidious.nerdvpn.de', 'https://yewtu.be', 'https://iv.melmac.space', 'https://invidious.f5.si', 'https://inv.tux.pizza']
for b in inst:
    if ok: break
    try:
        d = json.loads(get(b + '/api/v1/videos/' + vid, timeout=25))
        af = [a for a in d.get('adaptiveFormats', []) if str(a.get('type', '')).startswith('audio')]
        if not af:
            diag.append('invidious ' + b + ': no audio formats'); continue
        pick = sorted(af, key=lambda a: int(a.get('bitrate') or 0))[-1]
        n = save(pick['url'], 'audio.m4a')
        diag.append('invidious OK ' + b + ' ' + str(n) + ' bytes'); ok = True
    except Exception as e:
        diag.append('invidious fail ' + b + ': ' + str(e))

if not ok:
    for b in ['https://pipedapi.kavin.rocks', 'https://pipedapi.adminforge.de', 'https://pipedapi.leptons.xyz', 'https://api.piped.yt']:
        if ok: break
        try:
            d = json.loads(get(b + '/streams/' + vid, timeout=25))
            au = d.get('audioStreams') or []
            if not au:
                diag.append('piped ' + b + ': no audio'); continue
            au = sorted(au, key=lambda a: int(a.get('bitrate') or 0))
            n = save(au[-1]['url'], 'audio.m4a')
            diag.append('piped OK ' + b + ' ' + str(n) + ' bytes'); ok = True
        except Exception as e:
            diag.append('piped fail ' + b + ': ' + str(e))

if not ok:
    try:
        body = json.dumps({'url': 'https://www.youtube.com/watch?v=' + vid, 'downloadMode': 'audio', 'audioFormat': 'mp3'}).encode()
        r = json.loads(get('https://api.cobalt.tools/', data=body, headers={'Accept': 'application/json', 'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'}))
        diag.append('cobalt: ' + json.dumps(r)[:300])
        if r.get('url'):
            n = save(r['url'], 'audio.mp3'); diag.append('cobalt OK ' + str(n) + ' bytes'); ok = True
    except Exception as e:
        diag.append('cobalt fail: ' + str(e))

with open('diag.txt', 'w') as f:
    f.write('\n'.join(diag))
print('\n'.join(diag))
print('OK' if ok else 'FAILED')
sys.exit(0 if ok else 1)
