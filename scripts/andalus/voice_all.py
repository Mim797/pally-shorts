# -*- coding: utf-8 -*-
"""توليد صوت الفيلم بصوت XTTS-v2 (المتحدث الافتراضي) — كل مقطع wav + مدته."""
import json
import os
import sys
import time
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import script_data as SD  # noqa: E402

OUT = Path(os.environ.get("TTS_OUT", "build/tts"))
OUT.mkdir(parents=True, exist_ok=True)
DUR = OUT / "durations.json"

MODEL = "tts_models/multilingual/multi-dataset/xtts_v2"
LANG = "ar"


def wav_dur(p):
    with wave.open(str(p), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def items():
    for it in SD.TIMELINE:
        if it["type"] == "say":
            yield it["id"], it["text"]
        elif it["type"] == "poem":
            yield it["id"], "، ".join(it["lines"])


def main():
    prev = {}
    if DUR.exists():
        try:
            prev = json.loads(DUR.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            prev = {}
    todo = []
    for iid, text in items():
        p = OUT / f"{iid}.wav"
        if p.exists() and p.stat().st_size > 4000 and iid in prev:
            print(f"[skip] {iid} {prev[iid]['dur']:.2f}s", flush=True)
            continue
        todo.append((iid, text))
    if not todo:
        print("all clips present", len(prev), flush=True)
        return

    from TTS.api import TTS
    t0 = time.time()
    print("loading XTTS-v2 (cpu)…", flush=True)
    t = TTS(MODEL).to("cpu")
    spk = t.speakers[0] if t.speakers else None
    print("model ready in %.1fs speaker=%s todo=%d" % (time.time() - t0, spk, len(todo)), flush=True)
    for n, (iid, text) in enumerate(todo, 1):
        p = OUT / f"{iid}.wav"
        tmp = OUT / f"{iid}.part.wav"
        ts = time.time()
        t.tts_to_file(text=text, language=LANG, speaker=spk, file_path=str(tmp))
        os.replace(tmp, p)
        d = wav_dur(p)
        prev[iid] = {"file": p.name, "dur": round(d, 3), "chars": len(text)}
        DUR.write_text(json.dumps(prev, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[voice] {n}/{len(todo)} {iid}: {d:.2f}s audio in {time.time() - ts:.0f}s (chars={len(text)})",
              flush=True)
    total = sum(v["dur"] for v in prev.values())
    print("DONE total audio %.1fs clips=%d" % (total, len(prev)), flush=True)


if __name__ == "__main__":
    main()
