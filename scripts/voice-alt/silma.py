import importlib.util
import json
import subprocess
import time
from importlib.resources import files
from pathlib import Path

import numpy as np
import soundfile as sf

OUT = Path("out/voice-silma")
OUT.mkdir(parents=True, exist_ok=True)

sample = Path("scripts/voice-alt/sample.txt").read_text(encoding="utf-8")
lines = [ln.strip() for ln in sample.splitlines() if ln.strip()]

REF_TEXT = "ويدقق النظر في القرآن الكريم وسائر الكتب السماوية ويتبع مسالك الرسل العظام عليهم الصلاة والسلام."

from silma_tts.api import SilmaTTS

ref = Path(str(files("silma_tts").joinpath("infer/ref_audio_samples/ar.ref.24k.wav")))
if not ref.exists():
    ref = Path("ref_ar.wav").resolve()
print("ref audio:", ref, "exists:", ref.exists(), flush=True)

has_nemo = (
    importlib.util.find_spec("nemo_text_processing") is not None
    and importlib.util.find_spec("pynini") is not None
)
use_normalizer = has_nemo
use_tashkeel = True

t0 = time.time()
try:
    tts = SilmaTTS(enable_normalizer=use_normalizer, force_tashkeel=use_tashkeel)
except Exception as exc:
    print("SilmaTTS init failed, retrying without normalizer:", repr(exc), flush=True)
    use_normalizer = False
    try:
        tts = SilmaTTS(enable_normalizer=False, force_tashkeel=True)
    except Exception as exc2:
        print("SilmaTTS init failed again, retrying without tashkeel:", repr(exc2), flush=True)
        use_tashkeel = False
        tts = SilmaTTS(enable_normalizer=False, force_tashkeel=False)
print("model loaded in %.1fs normalizer=%s tashkeel=%s" % (time.time() - t0, use_normalizer, use_tashkeel), flush=True)

clips = []
sr_out = None
for i, line in enumerate(lines, 1):
    t1 = time.time()
    wav, sr, spec = tts.infer(
        ref_file=str(ref),
        ref_text=REF_TEXT,
        gen_text=line,
        normalize_numbers=use_normalizer,
        force_tashkeel=use_tashkeel,
        speed=1.0,
        nfe_step=16,
        seed=1234,
    )
    print(f"line {i} done in {time.time() - t1:.1f}s", flush=True)
    sr_out = int(sr)
    clips.append(np.asarray(wav, dtype=np.float32))
    clips.append(np.zeros(int(0.18 * sr_out), dtype=np.float32))

wav_all = np.concatenate(clips[:-1]) if len(clips) > 1 else clips[0]
peak = float(np.abs(wav_all).max()) if wav_all.size else 0.0
if peak > 0.99:
    wav_all = wav_all * (0.99 / peak)

wav_path = OUT / "voice_silma.wav"
mp3_path = OUT / "voice_silma.mp3"
sf.write(wav_path, wav_all, sr_out)
subprocess.run(["ffmpeg", "-y", "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", "128k", str(mp3_path)], check=True)

duration = len(wav_all) / float(sr_out)
info = {
    "model": "SILMA TTS (150M)",
    "duration_sec": round(duration, 2),
    "sample_rate": sr_out,
    "wav_bytes": wav_path.stat().st_size,
    "mp3_bytes": mp3_path.stat().st_size,
    "normalizer": use_normalizer,
    "tashkeel": use_tashkeel,
}
(OUT / "info.txt").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(info, ensure_ascii=False), flush=True)
