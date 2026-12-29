import glob, json
from faster_whisper import WhisperModel

fs = glob.glob('audio.*')
if not fs:
    print('NO AUDIO')
    raise SystemExit(0)

model = WhisperModel('large-v3', device='cpu', compute_type='int8')
segs, info = model.transcribe(fs[0], language='ar', vad_filter=True, beam_size=5, word_timestamps=True)

words = []
segs_out = []
for s in segs:
    segs_out.append({'s': round(s.start * 1000), 'e': round(s.end * 1000), 't': s.text.strip()})
    for w in (s.words or []):
        words.append({'w': w.word.strip(), 's': round(w.start * 1000), 'e': round(w.end * 1000), 'p': round(float(w.probability), 3)})

json.dump({'model': 'large-v3', 'count': len(words), 'words': words, 'segments': segs_out}, open('words.json', 'w', encoding='utf-8'), ensure_ascii=False)
with open('words.txt', 'w', encoding='utf-8') as f:
    for x in words:
        f.write('%d\t%d\t%s\n' % (x['s'], x['e'], x['w']))
print('words', len(words))
