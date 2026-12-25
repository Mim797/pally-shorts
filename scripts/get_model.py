import os
import urllib.request

OUT = 'public/model.glb'
os.makedirs('public', exist_ok=True)
URLS = [
    'https://mint.gg/free-3d-models/download/red-blood-cell.glb',
    'https://grab3d.com/dl/blood-cells/blood-cells.glb',
]


def good(path):
    try:
        if os.path.getsize(path) < 300000:
            return False
        with open(path, 'rb') as f:
            return f.read(4) == b'glTF'
    except Exception:
        return False


for u in URLS:
    try:
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=120) as r, open(OUT, 'wb') as f:
            while True:
                b = r.read(1 << 16)
                if not b:
                    break
                f.write(b)
        if good(OUT):
            print('MODEL OK from', u, os.path.getsize(OUT))
            break
        print('bad file from', u)
    except Exception as e:
        print('fail', u, e)
else:
    if os.path.exists(OUT):
        os.remove(OUT)
    print('NO MODEL — page will use the procedural cell')
