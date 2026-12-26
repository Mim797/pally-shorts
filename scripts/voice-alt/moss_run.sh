#!/usr/bin/env bash
set -euo pipefail
mkdir -p out/voice-moss
if [ ! -d tmp/MOSS-TTS-Nano ]; then
  git clone --depth 1 https://github.com/OpenMOSS/MOSS-TTS-Nano.git tmp/MOSS-TTS-Nano
fi
curl -L --fail -o tmp/ref_ar.wav https://raw.githubusercontent.com/SILMA-AI/silma-tts/main/src/silma_tts/infer/ref_audio_samples/ar.ref.24k.wav || rm -f tmp/ref_ar.wav

cd tmp/MOSS-TTS-Nano
set +e
PYTHONPATH=. python infer_onnx.py \
  --text-file ../../scripts/voice-alt/sample.txt \
  --output-audio-path ../../out/voice-moss/voice_moss.wav \
  --prompt-audio-path ../ref_ar.wav \
  --cpu-threads 4 \
  --max-new-frames 500 \
  --disable-wetext-processing \
  --disable-normalize-tts-text
rc=$?
if [ $rc -ne 0 ] || [ ! -s ../../out/voice-moss/voice_moss.wav ]; then
  echo "MOSS voice-clone run failed (rc=$rc); retrying with built-in voice"
  rm -f ../../out/voice-moss/voice_moss.wav
  PYTHONPATH=. python infer_onnx.py \
    --text-file ../../scripts/voice-alt/sample.txt \
    --output-audio-path ../../out/voice-moss/voice_moss.wav \
    --cpu-threads 4 \
    --max-new-frames 500 \
    --disable-wetext-processing \
    --disable-normalize-tts-text
  rc=$?
fi
set -e
cd ../..
[ $rc -eq 0 ]
[ -s out/voice-moss/voice_moss.wav ]
ffmpeg -y -i out/voice-moss/voice_moss.wav -codec:a libmp3lame -b:a 128k out/voice-moss/voice_moss.mp3
python scripts/voice-alt/moss_info.py
