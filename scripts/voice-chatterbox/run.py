#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate Arabic samples with Chatterbox Multilingual TTS (CPU)."""
import json
import os
import subprocess
import time
from pathlib import Path

OUT_DIR = Path(os.environ.get("OUT_DIR", "out/chatterbox"))
T3_MODEL = os.environ.get("T3_MODEL", "v3")
TEXT_PATH = Path(os.environ.get("TEXT_PATH", "scripts/voice-chatterbox/text.txt"))
REF_WAV = Path(os.environ.get("REF_WAV", "scripts/andalus/voice_sample.wav"))
INCLUDE_DEFAULT = os.environ.get("INCLUDE_DEFAULT", "1") == "1"
CFG_WEIGHT = float(os.environ.get("CFG_WEIGHT", "0.5"))
EXAGS = [float(x) for x in os.environ.get("EXAGS", "0.5,1.0,0.2").split(",")]


def sh(cmd):
    subprocess.run(cmd, check=True)


def main():
    t_all = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    text = TEXT_PATH.read_text(encoding="utf-8").strip()

    import inspect
    import torch
    torch.set_num_threads(os.cpu_count() or 2)
    import torchaudio as ta
    import perth

    if getattr(perth, "PerthImplicitWatermarker", None) is None:
        try:
            from perth.perth_implicit import PerthImplicitWatermarker as _PW  # type: ignore
            perth.PerthImplicitWatermarker = _PW
            print("[warn] perth exposed no class; loaded it from perth.perth_implicit", flush=True)
        except Exception as ex:
            print(f"[warn] perth watermarker unavailable: {type(ex).__name__}: {ex}", flush=True)

            class _NullWatermarker:
                def apply_watermark(self, wav, sample_rate=None, **kw):
                    return wav

                def get_watermark(self, *a, **k):
                    return 0.0

            perth.PerthImplicitWatermarker = _NullWatermarker
            print("[warn] generating without Perth watermark", flush=True)

    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    try:
        import importlib.metadata as md
        cb_ver = md.version("chatterbox-tts")
    except Exception:
        cb_ver = "unknown"
    sig = inspect.signature(ChatterboxMultilingualTTS.from_pretrained)
    print(f"[load] chatterbox-tts {cb_ver} from_pretrained{sig} device=cpu threads={torch.get_num_threads()}", flush=True)
    t0 = time.time()
    if "t3_model" in sig.parameters:
        model = ChatterboxMultilingualTTS.from_pretrained(device="cpu", t3_model=T3_MODEL)
        used_t3 = T3_MODEL
    else:
        model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
        used_t3 = "default (PyPI build ignores t3_model; bundled multilingual checkpoint)"
    load_s = time.time() - t0
    print(f"[load] done in {load_s:.1f}s sr={model.sr} t3={used_t3}", flush=True)

    gen_params = inspect.signature(model.generate).parameters
    print(f"[load] generate{inspect.signature(model.generate)}", flush=True)

    jobs = []
    if REF_WAV.exists():
        for exag in EXAGS:
            jobs.append(("ref", exag, str(REF_WAV)))
    else:
        print(f"[warn] reference wav not found: {REF_WAV}", flush=True)
    if INCLUDE_DEFAULT:
        jobs.append(("default", 0.5, None))

    clips = []
    for voice, exag, prompt in jobs:
        name = f"ar_exag{int(round(exag * 100)):03d}_{voice}"
        wav_path = OUT_DIR / f"{name}.wav"
        mp3_path = OUT_DIR / f"{name}.mp3"
        print(f"[gen] {name} exaggeration={exag} prompt={prompt or 'builtin'}", flush=True)
        t1 = time.time()
        try:
            kwargs = {"language_id": "ar", "exaggeration": exag, "cfg_weight": CFG_WEIGHT}
            if prompt:
                kwargs["audio_prompt_path"] = prompt
            kwargs = {k: v for k, v in kwargs.items() if k in gen_params}
            wav = model.generate(text, **kwargs)
        except Exception as ex:
            print(f"[gen][error] {name}: {type(ex).__name__}: {ex}", flush=True)
            if voice == "default":
                continue
            raise
        gen_s = time.time() - t1
        dur = float(wav.shape[-1]) / float(model.sr)
        ta.save(str(wav_path), wav, model.sr)
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path),
            "-codec:a", "libmp3lame", "-b:a", "192k", str(mp3_path)])
        wav_path.unlink(missing_ok=True)
        clip = {
            "file": mp3_path.name,
            "voice": voice,
            "exaggeration": exag,
            "cfg_weight": CFG_WEIGHT,
            "seconds": round(dur, 2),
            "gen_seconds": round(gen_s, 1),
            "rtf": round(gen_s / max(dur, 0.01), 2),
            "size_kb": round(mp3_path.stat().st_size / 1024, 1),
        }
        clips.append(clip)
        print(f"[gen] {name} ok: {dur:.2f}s audio in {gen_s:.1f}s (RTF {clip['rtf']}) -> {mp3_path.name} ({clip['size_kb']} KB)", flush=True)

    ref_label = str(REF_WAV) if REF_WAV.exists() else "builtin (no prompt)"
    info = {
        "model": f"ResembleAI/chatterbox multilingual (chatterbox-tts {cb_ver}) t3={used_t3}",
        "device": "cpu",
        "sample_rate": model.sr,
        "language_id": "ar",
        "text": text,
        "reference_wav": str(REF_WAV) if REF_WAV.exists() else None,
        "load_seconds": round(load_s, 1),
        "total_seconds": round(time.time() - t_all, 1),
        "clips": clips,
    }
    (OUT_DIR / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        f"model: {info['model']}",
        f"device: cpu, sample_rate: {model.sr}, language: ar",
        "reference: " + ref_label,
        "text: " + text,
        "clips:",
    ]
    for c in clips:
        lines.append("- {}: exaggeration={} voice={} audio={}s gen={}s rtf={} size={}KB".format(
            c["file"], c["exaggeration"], c["voice"], c["seconds"], c["gen_seconds"], c["rtf"], c["size_kb"]))
    (OUT_DIR / "info.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main()
