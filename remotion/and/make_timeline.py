import json, os, sys, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'andalus'))
import build as B
import script_data as SD

DURS = {
    'A1': 1.55, 'A2': 5.37, 'A3': 5.70, 'A4': 4.46, 'P1': 8.73,
    'B1': 5.85, 'B2': 7.68, 'B3': 10.52, 'B4': 11.27, 'B5': 10.24,
    'C1': 5.01, 'C2': 5.20, 'C3': 6.25, 'C4': 11.31, 'C5': 7.47,
    'C6': 10.24, 'C7': 7.04, 'P2': 11.23, 'D1': 3.31, 'D2': 8.62,
    'D3': 9.57, 'D4': 9.00, 'D5': 6.29, 'P3': 8.86, 'E1': 4.99,
    'E2': 13.67, 'E3': 3.88, 'P4': 7.26,
}

clips = {k: {'path': Path('x'), 'dur': v, 'raw_dur': v} for k, v in DURS.items()}
tl, total = B.build_timeline(clips)
shots = B.plan_shots(tl, total)

segments = []
for it in tl:
    e = {'type': it['type'], 'start': round(it['start'], 3), 'end': round(it['end'], 3)}
    if it['type'] == 'say':
        e['id'] = it['id']
        e['words'] = it['words']
    elif it['type'] == 'poem':
        e['id'] = it['id']
        e['lines'] = it['lines']
        e['card'] = it.get('card')
    else:
        e['card'] = it.get('card')
    segments.append(e)

out_shots = []
for i, s in enumerate(shots):
    img = s['img']
    contain = SD.IMAGES[img].get('mode') == 'contain'
    m = B.MOTION_CYCLE[i % len(B.MOTION_CYCLE)]
    if contain and m == 'parallax':
        m = 'in'
    out_shots.append({'img': img, 'start': round(s['start'], 3), 'dur': round(s['dur'], 3),
                      'motion': m, 'contain': contain, 'flip': i % 2 == 1})

out = {
    'total': round(total, 3),
    'segments': segments,
    'shots': out_shots,
    'title': SD.TITLE, 'subtitle': SD.SUBTITLE, 'stamp': SD.HOOK_STAMP,
    'chapters': SD.CHAPTERS,
}
here = Path(__file__).resolve().parent
(here / 'src' / 'timeline.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

images = {}
for s in out_shots:
    k = s['img']
    if k in images:
        continue
    fn = SD.IMAGES[k]['files'][0]
    images[k] = ('https://commons.wikimedia.org/wiki/Special:FilePath/'
                 + urllib.parse.quote(fn) + '?width=1920')
(here / 'images.json').write_text(json.dumps(images, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('total', out['total'], 'shots', len(out_shots), 'segs', len(segments), 'imgs', len(images))
