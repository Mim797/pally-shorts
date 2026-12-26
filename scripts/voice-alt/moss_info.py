import json
from pathlib import Path

import soundfile as sf

OUT = Path("out/voice-moss")
wav_path = OUT / "voice_moss.wav"
mp3_path = OUT / "voice_moss.mp3"
info_audio = sf.info(str(wav_path))
duration = info_audio.frames / float(info_audio.samplerate)
info = {
    "model": "MOSS-TTS-Nano (100M)",
    "duration_sec": round(duration, 2),
    "sample_rate": info_audio.samplerate,
    "channels": info_audio.channels,
    "wav_bytes": wav_path.stat().st_size,
    "mp3_bytes": mp3_path.stat().st_size,
}
(OUT / "info.txt").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(info, ensure_ascii=False), flush=True)
