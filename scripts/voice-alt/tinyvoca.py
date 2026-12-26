import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("CATT_THREADS", "2")

import numpy as np
import soundfile as sf

OUT = Path("out/voice-tinyvoca")
OUT.mkdir(parents=True, exist_ok=True)

sample = Path("scripts/voice-alt/sample.txt").read_text(encoding="utf-8")
text = " ".join(ln.strip() for ln in sample.splitlines() if ln.strip())

from huggingface_hub import snapshot_download

space_dir = snapshot_download(repo_id="oddadmix/tiny-voca-arabic", repo_type="space", local_dir="tmp/tv_space")
space_dir = str(Path(space_dir).resolve())
sys.path.insert(0, space_dir)
print("space dir:", space_dir, flush=True)

import onnxruntime as ort
from tiny_voca_ar.numbers import expand_numbers
from tiny_voca_ar.text import NothingToPronounce, phonemize
from tiny_voca_ar import arabic_frontend

meta = json.load(open(os.path.join(space_dir, "model.json")))
RATE, MAX_TOKENS = meta["sample_rate"], meta["max_tokens"] - 12
options = ort.SessionOptions()
options.intra_op_num_threads = 2
session = ort.InferenceSession(os.path.join(space_dir, "model.onnx"), options, providers=["CPUExecutionProvider"])
arabic_frontend.diacritize(["مرحبا"])
print("models loaded", flush=True)

SENTENCE_END = re.compile(r"(?<=[.!?؟…])\s+(?=\S)")
CLAUSE_END = re.compile(r"(?<=[،,;؛:])\s+")


def _run(phones, speed=1.0, pitch_shift=0.0, pitch_range=1.0):
    one = lambda v: np.array([v], dtype=np.float32)
    audio, _ = session.run(None, {
        "tokens": np.array([phones.ids], dtype=np.int64),
        "stress": np.array([phones.stress], dtype=np.int64),
        "voice": np.array([0], dtype=np.int64),
        "speed": one(speed),
        "pitch_shift": one(pitch_shift),
        "pitch_range": one(pitch_range),
    })
    return audio[0]


def _pieces(text_part):
    parts = [p for p in CLAUSE_END.split(text_part) if p.strip()]
    if len(parts) > 1:
        return parts
    words = text_part.split()
    if len(words) < 2:
        return []
    half = len(words) // 2
    return [" ".join(words[:half]), " ".join(words[half:])]


t0 = time.time()
waves = []
gap = np.zeros(int(0.12 * RATE), dtype=np.float32)


def read(piece, speed=1.0, pitch_shift=0.0, pitch_range=1.0):
    try:
        phones = phonemize(piece)
    except NothingToPronounce:
        return
    if len(phones) <= MAX_TOKENS:
        waves.extend([_run(phones, speed, pitch_shift, pitch_range), gap])
        return
    for part in _pieces(piece):
        read(part, speed, pitch_shift, pitch_range)


for sentence in SENTENCE_END.split(expand_numbers(text)):
    read(sentence)

if not waves:
    raise RuntimeError("tiny-voca produced no audio")

audio = np.concatenate(waves[:-1])
peak = float(np.abs(audio).max())
if peak > 0.99:
    audio = audio * (0.99 / peak)

wav_path = OUT / "voice_tinyvoca.wav"
mp3_path = OUT / "voice_tinyvoca.mp3"
sf.write(wav_path, audio, RATE)
subprocess.run(["ffmpeg", "-y", "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", "128k", str(mp3_path)], check=True)

duration = len(audio) / float(RATE)
info = {
    "model": "tiny-voca-arabic (4.5M)",
    "duration_sec": round(duration, 2),
    "sample_rate": RATE,
    "wav_bytes": wav_path.stat().st_size,
    "mp3_bytes": mp3_path.stat().st_size,
    "synthesis_sec": round(time.time() - t0, 2),
}
(OUT / "info.txt").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(info, ensure_ascii=False), flush=True)
