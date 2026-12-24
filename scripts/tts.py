import asyncio
import json
import os
import subprocess

DUR = 47.15
S = [0, 9.70, 20.03, 26.70, 32.72, 37.61, 43.57, 47.15]
CAP = [
    'في كل ثانية، داخل جسمك، مصنع لا يتوقف: نخاع العظم ينتج أكثر من مليوني كرية حمراء جديدة.',
    'كل كرية تعيش نحو 120 يوماً، وتقطع رحلة طويلة داخل عروقك، تحمل الأكسجين إلى كل خلية في جسمك.',
    'شكلها مثل قرص مجوّف، يساعدها على الانثناء والمرور في أضيق الشعيرات.',
    'وعندما تشيخ، يلتقطها الطحال والكبد، ويعيدان تدوير حديدها.',
    'وهكذا يتجدّد دمك كله تقريباً كل أربعة أشهر.',
    'سبعة آلاف لتر من الدم يضخها قلبك كل يوم، بلا توقف.',
    'جسمك، في كل ثانية، يصنع الحياة.',
]
VOICES = ['ar-DZ-IsmaelNeural', 'ar-EG-ShakirNeural', 'ar-SA-HamedNeural']
OUT = 'public'
os.makedirs(OUT, exist_ok=True)


def dur_of(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', p], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


async def synth(text, voice, path):
    import edge_tts
    com = edge_tts.Communicate(text, voice, rate='+0%')
    await com.save(path)


async def try_voice(voice):
    parts = []
    for i, cap in enumerate(CAP):
        p = f'{OUT}/tts_{i}.mp3'
        ok = False
        for attempt in range(3):
            try:
                await synth(cap, voice, p)
                if dur_of(p) > 0.4:
                    ok = True
                    break
            except Exception as e:
                print(f'  attempt {attempt + 1} failed for sentence {i}: {e}', flush=True)
                await asyncio.sleep(2)
        if not ok:
            return None
        parts.append(p)
        print(f'  sentence {i} ok: {dur_of(p):.2f}s', flush=True)
    return parts


def silent():
    subprocess.run(['ffmpeg', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', str(DUR), '-c:a', 'libmp3lame', '-b:a', '128k', f'{OUT}/voice.mp3'], check=False, capture_output=True)
    with open(f'{OUT}/voice_ok', 'w') as f:
        f.write('0')
    with open(f'{OUT}/timings.json', 'w') as f:
        json.dump({'voice': None, 'sentences': []}, f)


async def main():
    parts = None
    used = None
    for voice in VOICES:
        print('trying voice', voice, flush=True)
        parts = await try_voice(voice)
        if parts:
            used = voice
            break
    if not parts:
        print('TTS FAILED on all voices — silent track', flush=True)
        silent()
        return

    inputs = []
    filters = []
    timings = []
    for i, p in enumerate(parts):
        d = dur_of(p)
        start = S[i] + 0.15
        avail = (S[i + 1] - S[i]) - 0.30
        speed = max(1.0, min(d / avail, 1.6))
        delay = int(start * 1000)
        inputs += ['-i', p]
        filters.append(f'[{i}:a]atempo={speed:.4f},adelay={delay}|{delay}[a{i}]')
        timings.append({'i': i, 'start': round(start, 2), 'dur': round(d, 2), 'speed': round(speed, 3), 'text': CAP[i]})
    mix = ''.join(f'[a{i}]' for i in range(7)) + f'amix=inputs=7:duration=longest:normalize=0,apad,atrim=0:{DUR}[out]'
    filters.append(mix)
    cmd = ['ffmpeg', '-y'] + inputs + ['-filter_complex', ';'.join(filters), '-map', '[out]', '-c:a', 'libmp3lame', '-b:a', '160k', f'{OUT}/voice.mp3']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print('ffmpeg mix failed:', r.stderr[-1500:], flush=True)
        silent()
        return
    total = dur_of(f'{OUT}/voice.mp3')
    print(f'voice.mp3 built with {used}, {total:.2f}s', flush=True)
    with open(f'{OUT}/voice_ok', 'w') as f:
        f.write('1')
    with open(f'{OUT}/timings.json', 'w') as f:
        json.dump({'voice': used, 'total': total, 'sentences': timings}, f, ensure_ascii=False, indent=1)


asyncio.run(main())
