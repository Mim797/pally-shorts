import json, os, sys, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'andalus'))
import build as B
import script_data as SD

HERE = Path(__file__).resolve().parent

DURS = {
    'A1': 1.55, 'A2': 5.37, 'A3': 5.70, 'A4': 4.46, 'P1': 8.73,
    'B1': 5.85, 'B2': 7.68, 'B3': 10.52, 'B4': 11.27, 'B5': 10.24,
    'C1': 5.01, 'C2': 5.20, 'C3': 6.25, 'C4': 11.31, 'C5': 7.47,
    'C6': 10.24, 'C7': 7.04, 'P2': 11.23, 'D1': 3.31, 'D2': 8.62,
    'D3': 9.57, 'D4': 9.00, 'D5': 6.29, 'P3': 8.86, 'E1': 4.99,
    'E2': 13.67, 'E3': 3.88, 'P4': 7.26,
}

SPANS = {}
sp = HERE / 'line_spans.json'
if sp.exists():
    SPANS = json.loads(sp.read_text(encoding='utf-8'))

HAR = set(range(0x064B, 0x0660)) | {0x0670}
PUNCT_END = "،.!؟:؛"


def syllables(w):
    h = sum(1 for c in w if ord(c) in HAR and ord(c) not in (0x0651, 0x0652, 0x0670))
    sh = 1 if 'ّ' in w else 0
    return max(1, int(round(h + 0.5 * sh)))


def split_phrases(text):
    toks = text.split()
    ph = []
    cur = []
    for t in toks:
        cur.append(t)
        if t[-1] in PUNCT_END:
            ph.append(cur)
            cur = []
    if cur:
        ph.append(cur)
    return ph


def align_phrased(text, dur, spans):
    ph = split_phrases(text)
    words = []
    for pi, p in enumerate(ph):
        if pi < len(spans):
            a, b = spans[pi][0], spans[pi][1]
        else:
            a, b = 0.0, dur
        a = max(0.0, min(a, dur))
        b = max(a + 0.05, min(b, dur))
        syl = [syllables(t) for t in p]
        S = sum(syl) or 1
        cur = a
        for ti, tok in enumerate(p):
            d = (b - a) * syl[ti] / S
            t0 = cur
            t1 = min(b, t0 + d)
            words.append({'w': tok, 't0': round(t0, 3), 't1': round(max(t1, t0 + 0.06), 3)})
            cur = t1
    return words


clips = {k: {'path': Path('x'), 'dur': v, 'raw_dur': v} for k, v in DURS.items()}
tl, total = B.build_timeline(clips)
shots = B.plan_shots(tl, total)

segments = []
for it in tl:
    e = {'type': it['type'], 'start': round(it['start'], 3), 'end': round(it['end'], 3)}
    if it['type'] == 'say':
        e['id'] = it['id']
        e['words'] = align_phrased(it['text'], it['dur'], SPANS.get(it['id'], []))
    elif it['type'] == 'poem':
        e['id'] = it['id']
        e['lines'] = it['lines']
        e['card'] = it.get('card')
        spn = SPANS.get(it['id'])
        if spn:
            e['lineTimes'] = [round(x[0], 3) for x in spn]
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

EXTRA = {
    'painting_rendicion': 'La_Rendición_de_Granada_-_Pradilla.jpg',
    'painting_suspiro': 'El_suspiro_del_moro,_por_Francisco_Pradilla.jpg',
    'painting_moriscos': 'Embarco_moriscos_en_el_Grao_de_valencia.jpg',
    'painting_guadalete': 'El_rey_Don_Rodrigo_arengando_a_sus_tropas_en_la_batalla_de_Guadalete_(Museo_del_Prado).jpg',
}

OVR = {
    'A2': ['painting_rendicion'],
    'B2': ['painting_guadalete'],
    'D5': ['painting_suspiro', 'painting_rendicion'],
    'E2': ['painting_moriscos'],
}
MOTS = ['in', 'out', 'pan_r', 'pan_l', 'up', 'down']
for it in tl:
    if it['type'] == 'say' and it.get('id') in OVR:
        keys = OVR[it['id']]
        k = 0
        for s in out_shots:
            if it['start'] - 0.01 <= s['start'] < it['end'] - 0.01:
                s['img'] = keys[k % len(keys)]
                s['contain'] = False
                s['motion'] = MOTS[k % len(MOTS)]
                k += 1

out = {
    'total': round(total, 3),
    'segments': segments,
    'shots': out_shots,
    'title': SD.TITLE, 'subtitle': SD.SUBTITLE, 'stamp': SD.HOOK_STAMP,
    'chapters': SD.CHAPTERS,
}
(HERE / 'src' / 'timeline.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

images = {}
for s in out_shots:
    k = s['img']
    if k in images:
        continue
    if k in EXTRA:
        images[k] = ('https://commons.wikimedia.org/wiki/Special:FilePath/'
                     + urllib.parse.quote(EXTRA[k]) + '?width=1920')
        continue
    fn = SD.IMAGES[k]['files'][0]
    images[k] = ('https://commons.wikimedia.org/wiki/Special:FilePath/'
                 + urllib.parse.quote(fn) + '?width=1920')
(HERE / 'images.json').write_text(json.dumps(images, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('total', out['total'], 'shots', len(out_shots), 'segs', len(segments), 'imgs', len(images))
