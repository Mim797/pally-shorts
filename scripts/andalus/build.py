# -*- coding: utf-8 -*-
"""بناء فيلم «قصة الأندلس» عمودياً 1080×1920 — صوت + ترجمة كاريوكي + مونتاج."""
import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import script_data as SD  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"
IMG_DIR = BUILD / "img"
TTS_DIR = BUILD / "tts"
PREP_DIR = BUILD / "prep"
SHOT_DIR = BUILD / "shots"
STILL_DIR = BUILD / "stills"
FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = os.environ.get("FFPROBE") or shutil.which("ffprobe") or "ffprobe"

W, H, FPS = 1080, 1920, 30
SR = 44100
UA = "PallyShortsBot/1.0 (https://github.com/Mim797/pally-shorts; educational video)"
HARAKAT = set(range(0x064B, 0x0660)) | {0x0670, 0x0651, 0x0652}
PUNCT = "!؟،.:؛…\"'()[]-–—«»"
XFADE = 0.6
CUT_LEAD = 0.25

# ترجمة الكلمات: تُقاس تلقائياً من الخطّ المرسوم فعلاً (libass) باش ما تكونش صغيرة ولا تقصّ
CAP_FAMILY = os.environ.get("CAP_FAMILY", "Amiri")
TARGET_CAP_H = float(os.environ.get("TARGET_CAP_H", "126"))
MAX_CAP_W = 900.0
CAP_MIN_FS = 48
CAP_MAX_FS = 260
CAP_VERT = 500  # آخر سطر للترجمة (أسفل) في 1080×1920


def log(*a):
    print(*a, flush=True)


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        log("CMD FAILED:", " ".join(str(c) for c in cmd)[:500])
        log(r.stderr[-1500:])
        raise SystemExit(1)
    return r.stdout


# ---------------------------------------------------------------- fonts / caption sizing
def find_font_file(family, bold=True):
    queries = [f"{family}:bold" if bold else family, family]
    for q in queries:
        try:
            r = subprocess.run(["fc-match", "-f", "%{family}|%{file}", q],
                               capture_output=True, text=True, timeout=20)
            line = (r.stdout or "").strip().splitlines()
            if not line or "|" not in line[0]:
                continue
            fams, fp = line[0].split("|", 1)
            if family.lower().split()[0] not in fams.lower():
                log(f"[font] fc-match {q} gave '{fams}', not {family}")
                continue
            p = Path(fp)
            if p.exists():
                low = p.name.lower()
                if bold and "bold" not in low:
                    cand = p.with_name(re.sub(r"(?i)regular", "Bold", p.name))
                    if cand.exists():
                        return cand
                return p
        except Exception as e:  # noqa: BLE001
            log(f"[font] fc-match {q}: {e}")
    for base in ("/usr/share/fonts", "/usr/local/share/fonts", str(Path.home() / ".fonts")):
        b = Path(base)
        if not b.exists():
            continue
        for pat in ("*Amiri-Bold.ttf", "*Amiri*.ttf", "*NotoNaskhArabic*Bold*.ttf", "*NotoNaskhArabic*.ttf"):
            hits = sorted(b.rglob(pat))
            if hits:
                return hits[0]
    return None


def _pil_bbox(path, word, fs=100):
    f = ImageFont.truetype(str(path), fs)
    b = f.getbbox(word)
    return max(1.0, float(b[2] - b[0])), max(1.0, float(b[3] - b[1]))


class FontMetrics:
    """يقيس كيف يرسم libass الخطّ فعلياً (نسبة البكسل لكل حجم) باش الأحجام تكون مضبوطة."""

    def __init__(self, family, bold=True, sample="سَقَطَتْ غَرْنَاطَةُ"):
        self.family = family
        self.path = find_font_file(family, bold)
        self.kx = None
        self.ky = None
        self._cache = {}
        if self.path:
            try:
                self._calibrate(sample)
            except Exception as e:  # noqa: BLE001
                log(f"[font] calibration failed for {family}: {e}")

    @property
    def ok(self):
        return self.kx is not None and self.ky is not None

    def pil(self, text):
        if text not in self._cache:
            self._cache[text] = _pil_bbox(self.path, text, 100) if self.path else (1.0, 1.0)
        return self._cache[text]

    def _calibrate(self, sample):
        pw, ph = _pil_bbox(self.path, sample, 100)
        BUILD.mkdir(parents=True, exist_ok=True)
        ass = BUILD / "cal.ass"
        ass.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cal,{self.family},100,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:01.00,Cal,,0,0,0,,{{\\an5\\pos({W // 2},{H // 2})}}{sample}
""", encoding="utf-8")
        png = BUILD / "cal.png"
        run([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}",
             "-vf", f"ass={ass.name}:fontsdir={self.path.parent}", "-frames:v", "1", str(png)],
            cwd=BUILD)
        arr = np.asarray(Image.open(png).convert("L"), dtype=np.float32)
        ys, xs = np.where(arr > 70)
        if xs.size == 0:
            raise RuntimeError("calibration frame has no text")
        rw = float(xs.max() - xs.min() + 1)
        rh = float(ys.max() - ys.min() + 1)
        self.kx = rw / pw
        self.ky = rh / ph
        if not (0.08 < self.kx < 3.0 and 0.08 < self.ky < 3.0):
            self.kx = self.ky = None
            raise RuntimeError(f"implausible metrics kx={self.kx} ky={self.ky}")
        log(f"[font] {self.family}: file={self.path.name} kx={self.kx:.3f} ky={self.ky:.3f} "
            f"(pil100 {pw:.0f}x{ph:.0f} -> render {rw:.0f}x{rh:.0f})")

    def px100(self, text):
        pw, ph = self.pil(text)
        kx = self.kx if self.ok else 0.5
        ky = self.ky if self.ok else 0.5
        return pw * kx, ph * ky

    def height_at(self, fs, text):
        return self.px100(text)[1] * fs / 100.0

    def fit(self, text, max_w, max_h=None, max_fs=420, min_fs=18):
        w100, h100 = self.px100(text)
        fs = 100.0 * max_w / max(1.0, w100)
        if max_h:
            fs = min(fs, 100.0 * max_h / max(1.0, h100))
        return int(max(min_fs, min(max_fs, fs)))


class CapSizer:
    """حجم كل كلمة في الترجمة: حجم ثابت للكلمات العادية، وتصغير فقط للطويلة باش ما تقصّش."""

    def __init__(self, family=CAP_FAMILY, bold=True):
        self.fm = FontMetrics(family, bold)
        self.family = family
        self.kx = self.fm.kx
        self.ky = self.fm.ky
        self.base_fs = 180.0
        self._cache = {}
        if self.fm.ok:
            sample = "سَقَطَتْ"
            _, h100 = self.fm.px100(sample)
            self.base_fs = 100.0 * TARGET_CAP_H / max(1.0, h100)
            log(f"[cap] family={family} base_fs={self.base_fs:.0f}")

    @property
    def ok(self):
        return self.fm.ok

    def fs_for(self, word):
        n = len(norm_word(word))
        if not self.ok:
            return 210 if n <= 9 else (180 if n <= 12 else 150)
        w100, h100 = self.fm.px100(word)
        fs = self.base_fs
        w = w100 * fs / 100.0
        if w > MAX_CAP_W:
            fs *= MAX_CAP_W / w
        h = h100 * fs / 100.0
        if h > TARGET_CAP_H * 1.5:
            fs *= (TARGET_CAP_H * 1.5) / h
        return int(max(CAP_MIN_FS, min(CAP_MAX_FS, round(fs))))


# ---------------------------------------------------------------- download
def download_images():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    got = {}
    for key, spec in SD.IMAGES.items():
        if not any(it.get("img") == key for it in SD.TIMELINE):
            continue
        ok = False
        for fn in spec["files"]:
            url = ("https://commons.wikimedia.org/wiki/Special:FilePath/"
                   + urllib.parse.quote(fn) + "?width=1920")
            for attempt in range(3):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": UA})
                    with urllib.request.urlopen(req, timeout=60) as resp:
                        data = resp.read()
                    if len(data) < 20000:
                        raise RuntimeError(f"too small: {len(data)}")
                    path = IMG_DIR / f"{key}.img"
                    path.write_bytes(data)
                    im = Image.open(path)
                    im.load()
                    got[key] = (path, fn, im.size)
                    log(f"[img] {key}: {fn} {im.size} {len(data)}b")
                    ok = True
                    break
                except Exception as e:  # noqa: BLE001
                    log(f"[img] retry {key} {fn}: {e}")
                    time.sleep(2 + attempt * 2)
            if ok:
                break
        if not ok:
            log(f"[img] FAILED {key} — will use alhambra_view")
    if "alhambra_view" not in got and not got:
        raise SystemExit("no images downloaded")
    return got


# ---------------------------------------------------------------- tts
async def synth(text, voice, out_path, rate, pitch, retries=4):
    import edge_tts
    last = None
    for att in range(retries):
        try:
            import inspect
            kw = {}
            try:
                if "boundary" in inspect.signature(edge_tts.Communicate.__init__).parameters:
                    kw["boundary"] = "WordBoundary"
            except Exception:  # noqa: BLE001
                pass
            comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, **kw)
            events = []
            with open(out_path, "wb") as f:
                async for ch in comm.stream():
                    if ch["type"] == "audio":
                        f.write(ch["data"])
                    elif ch["type"] in ("WordBoundary", "SentenceBoundary"):
                        events.append({"t": ch["offset"] / 1e7,
                                       "d": ch["duration"] / 1e7,
                                       "text": ch["text"]})
            if os.path.getsize(out_path) < 3000:
                raise RuntimeError("empty audio")
            return events
        except Exception as e:  # noqa: BLE001
            last = e
            log(f"[tts] retry {att + 1} {voice}: {e}")
            await asyncio.sleep(2 + 2 * att)
    raise RuntimeError(f"tts failed: {last}")


def decode_audio(path, sr=SR, mono=True):
    cmd = [FFMPEG, "-v", "error", "-i", str(path), "-ar", str(sr), "-f", "f32le"]
    cmd += ["-ac", "1" if mono else "2", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[-500:])
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def mean_f0(path):
    """تقدير متوسط التردد الأساسي (أخفض = أعمق)."""
    y = decode_audio(path, sr=16000)
    if len(y) < 8000:
        return None
    frame, hop = 640, 320  # 40ms / 20ms @16k
    lo, hi = 16000 // 300, 16000 // 45
    f0s = []
    for s in range(0, len(y) - frame, hop):
        fr = y[s:s + frame].astype(np.float64)
        e = float(np.sqrt(np.mean(fr * fr)))
        if e < 0.01:
            continue
        fr = fr - fr.mean()
        ac = np.correlate(fr, fr, mode="full")[frame - 1:]
        ac /= (ac[0] + 1e-9)
        seg = ac[lo:min(hi, len(ac))]
        if len(seg) < 10:
            continue
        k = int(np.argmax(seg))
        if seg[k] > 0.3:
            f0s.append(16000.0 / (k + lo))
    if not f0s:
        return None
    return float(np.median(f0s))


async def pick_voices():
    test_dir = TTS_DIR / "test"
    test_dir.mkdir(parents=True, exist_ok=True)

    async def try_one(voice, tag):
        p = test_dir / f"{tag}_{voice}.mp3"
        try:
            await synth(SD.VOICE_TEST_TEXT, voice, p, "+0%", "+0Hz", retries=2)
            f0 = mean_f0(p)
            return {"voice": voice, "f0": f0, "ok": True}
        except Exception as e:  # noqa: BLE001
            log(f"[voice] {voice} failed: {e}")
            return {"voice": voice, "f0": None, "ok": False}

    nres = await asyncio.gather(*[try_one(v, "n") for v in SD.NARRATOR_VOICES])
    good_n = [r for r in nres if r["ok"] and r["f0"]]
    good_n.sort(key=lambda r: r["f0"])
    log("[voice] narrator candidates:", [(r["voice"], round(r["f0"], 1)) for r in good_n])
    if not good_n:
        raise SystemExit("no narrator voice worked")
    narrator = good_n[0]["voice"]

    pres = await asyncio.gather(*[try_one(v, "p") for v in SD.POEM_VOICES])
    good_p = [r for r in pres if r["ok"] and r["f0"] and r["voice"] != narrator]
    good_p.sort(key=lambda r: r["f0"])
    log("[voice] poem candidates:", [(r["voice"], round(r["f0"], 1)) for r in good_p])
    poem = good_p[0]["voice"] if good_p else narrator
    return narrator, poem, {"narrator": narrator, "poem": poem,
                            "narrator_f0": good_n[0]["f0"] if good_n else None,
                            "poem_f0": good_p[0]["f0"] if good_p else None}


# ---------------------------------------------------------------- alignment
def norm_word(w):
    w = "".join(c for c in w if ord(c) not in HARAKAT and c != "\u0640")
    w = "".join(c for c in w if c not in PUNCT)
    w = (w.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
         .replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي"))
    return w


def align_words(text, events, beat_dur):
    tokens = text.split()
    n = len(tokens)
    if n == 0:
        return []
    if not events:
        step = beat_dur / n
        return [{"w": t, "t0": i * step, "t1": (i + 1) * step} for i, t in enumerate(tokens)]
    tim = [None] * n
    ei = 0
    for i, tok in enumerate(tokens):
        nt = norm_word(tok)
        for j in range(ei, min(ei + 6, len(events))):
            if norm_word(events[j]["text"]) == nt:
                tim[i] = (events[j]["t"], events[j]["t"] + events[j]["d"])
                ei = j + 1
                break
    # fill gaps proportionally
    i = 0
    while i < n:
        if tim[i] is None:
            j = i
            while j < n and tim[j] is None:
                j += 1
            a = tim[i - 1][1] if i > 0 else 0.0
            b = tim[j][0] if j < n else beat_dur
            if b <= a:
                b = a + 0.15 * (j - i)
            weights = [max(1, len(tokens[k])) for k in range(i, j)]
            tot = sum(weights)
            cur = a
            for k in range(i, j):
                d = (b - a) * weights[k - i] / tot
                tim[k] = (cur, cur + d)
                cur += d
            i = j
        else:
            i += 1
    out = []
    for i, tok in enumerate(tokens):
        t0, t1 = tim[i]
        t0 = max(0.0, min(t0, beat_dur))
        t1 = max(t0 + 0.06, min(t1, beat_dur))
        out.append({"w": tok, "t0": round(t0, 3), "t1": round(t1, 3)})
    for i in range(n - 1):
        if out[i]["t1"] > out[i + 1]["t0"]:
            out[i]["t1"] = max(out[i]["t0"] + 0.05, out[i + 1]["t0"])
    return out


# ---------------------------------------------------------------- timeline
async def build_timeline(narrator, poem_voice, say_rate=None, poem_rate=None):
    say_rate = say_rate or SD.NARRATOR_RATE
    poem_rate = poem_rate or SD.POEM_RATE
    TTS_DIR.mkdir(parents=True, exist_ok=True)
    say_items = [it for it in SD.TIMELINE if it["type"] == "say"]
    poem_items = [it for it in SD.TIMELINE if it["type"] == "poem"]

    sem = asyncio.Semaphore(4)

    async def do_say(it):
        async with sem:
            p = TTS_DIR / f"{it['id']}.mp3"
            ev = await synth(it["text"], narrator, p, it.get("rate", say_rate), SD.NARRATOR_PITCH)
            return it["id"], p, ev

    async def do_poem(it):
        async with sem:
            p = TTS_DIR / f"{it['id']}.mp3"
            txt = "، ".join(it["lines"])
            ev = await synth(txt, poem_voice, p, poem_rate, SD.POEM_PITCH)
            return it["id"], p, ev

    rs = await asyncio.gather(*[do_say(it) for it in say_items],
                              *[do_poem(it) for it in poem_items])
    beats = {}
    for bid, p, ev in rs:
        dur = len(decode_audio(p)) / SR
        beats[bid] = {"path": p, "dur": dur, "events": ev}
        log(f"[tts] {bid}: {dur:.2f}s words={len(ev)}")

    timeline = []
    cursor = 0.0
    for it in SD.TIMELINE:
        gap = it.get("gap_before", 0.0)
        cursor += gap
        start = cursor
        if it["type"] in ("say", "poem"):
            b = beats[it["id"]]
            end = start + b["dur"]
            entry = {"type": it["type"], "id": it["id"], "img": it["img"],
                     "start": round(start, 3), "end": round(end, 3),
                     "path": b["path"], "dur": b["dur"]}
            if it["type"] == "say":
                entry["words"] = align_words(it["text"], b["events"], b["dur"])
            else:
                entry["lines"] = it["lines"]
                entry["card"] = it.get("card")
            timeline.append(entry)
            cursor = end + it.get("gap_after", 0.0)
        else:  # pause / card
            end = start + it["dur"]
            timeline.append({"type": "pause", "img": it["img"], "start": round(start, 3),
                             "end": round(end, 3), "card": it.get("card")})
            cursor = end
    return timeline, cursor


# ---------------------------------------------------------------- audio mix
def build_audio(timeline, total_dur):
    n = int(math.ceil((total_dur + 1.0) * SR))
    narr = np.zeros(n, dtype=np.float32)
    poem = np.zeros(n, dtype=np.float32)
    for it in timeline:
        if it["type"] == "pause":
            continue
        y = decode_audio(it["path"])
        s = int(it["start"] * SR)
        e = min(n, s + len(y))
        if it["type"] == "say":
            narr[s:e] += y[: e - s]
        else:
            poem[s:e] += y[: e - s]

    # إنشاد خلفي: صدى خفيف + تدفئة
    def echo(x):
        out = x.copy()
        for d_ms, g in ((110, 0.22), (230, 0.11), (410, 0.05)):
            d = int(d_ms * SR / 1000)
            out[d:] += x[:-d] * g
        k = np.ones(3, dtype=np.float32) / 3.0
        return np.convolve(out, k, mode="same").astype(np.float32)

    if poem.any():
        poem = echo(poem)
    pk_n = float(np.max(np.abs(narr))) or 1.0
    pk_p = float(np.max(np.abs(poem))) or 1.0
    mix = narr / pk_n * 0.92 + poem / pk_p * SD.POEM_GAIN
    pk = float(np.max(np.abs(mix))) or 1.0
    if pk > 0.98:
        mix *= 0.98 / pk
    mix = np.clip(mix, -1, 1)
    BUILD.mkdir(exist_ok=True)
    wav_path = BUILD / "mix.wav"
    stereo = np.repeat(mix[:, None], 2, axis=1)
    pcm = (stereo * 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    log(f"[audio] mix.wav {len(mix) / SR:.2f}s")
    return wav_path


# ---------------------------------------------------------------- images
def prep_image(key, got):
    PREP_DIR.mkdir(parents=True, exist_ok=True)
    dst = PREP_DIR / f"{key}.jpg"
    spec = SD.IMAGES[key]
    src = got[key][0] if key in got else got["alhambra_view"][0]
    im = Image.open(src).convert("RGB")
    w, h = im.size
    if spec.get("mode") == "contain":
        canvas = Image.new("RGB", (W, H), (10, 10, 14))
        scale = max(W / w, H / h)
        bg = im.resize((max(W, int(w * scale) + 1), max(H, int(h * scale) + 1)), Image.LANCZOS)
        bx = (bg.width - W) // 2
        by = (bg.height - H) // 2
        bg = bg.crop((bx, by, bx + W, by + H)).filter(ImageFilter.GaussianBlur(30))
        bg = ImageEnhance.Brightness(bg).enhance(0.38)
        canvas.paste(bg, (0, 0))
        maxw, maxh = W - 110, int(H * 0.66)
        sc = min(maxw / w, maxh / h)
        fg = im.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.LANCZOS)
        x = (W - fg.width) // 2
        y = int(H * 0.45 - fg.height / 2)
        canvas.paste(fg, (x, y))
        canvas.save(dst, quality=93)
        return dst, (W, H), True
    ar = W / H
    fx, fy = spec.get("focal", (0.5, 0.5))
    if w / h > ar:
        cw = int(h * ar)
        x0 = int(min(max(fx * w - cw / 2, 0), w - cw))
        crop = im.crop((x0, 0, x0 + cw, h))
    else:
        ch = int(w / ar)
        y0 = int(min(max(fy * h - ch / 2, 0), h - ch))
        crop = im.crop((0, y0, w, y0 + ch))
    if crop.width >= 1300:
        out = crop.resize((1620, 2880), Image.LANCZOS)
    else:
        out = crop.resize((W, H), Image.LANCZOS)
    out = ImageEnhance.Contrast(out).enhance(1.03)
    out.save(dst, quality=93)
    return dst, out.size, False


# ---------------------------------------------------------------- ass
def ass_color(r, g, b):
    return f"&H00{b:02X}{g:02X}{r:02X}"


GOLD = ass_color(255, 205, 60)
WHITE = ass_color(255, 255, 255)
CREAM = ass_color(244, 231, 198)
BLACK = "&H00000000"


def ass_time(t):
    t = max(0.0, t)
    cs = int(round(t * 100))
    h = cs // 360000
    m = (cs // 6000) % 60
    s = (cs // 100) % 60
    c = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def clusters(word):
    """تقسيم الكلمة إلى حروف متصلة بحركاتها (base + harakat) مع فصل الترقيم،
    باش الكاريوكي يمشي حرفاً حرفاً (والترتيب المنطقي RTL يولّي من اليمين)."""
    out = []
    cur = ""
    for ch in word:
        o = ord(ch)
        if o in HARAKAT or 0x064B <= o <= 0x065F:
            if cur:
                cur += ch
            else:
                cur = ch
        elif ch in PUNCT:
            if cur:
                out.append((cur, 0.22 if all(c in PUNCT for c in cur) else 1.0))
                cur = ""
            out.append((ch, 0.22))
        else:
            if cur:
                out.append((cur, 0.22 if all(c in PUNCT for c in cur) else 1.0))
            cur = ch
    if cur:
        out.append((cur, 0.22 if all(c in PUNCT for c in cur) else 1.0))
    if not out:
        out = [(word, 1.0)]
    return out


def ass_escape(s):
    return s.replace("\\", "\\\\").replace("{", "｛").replace("}", "｝")


def band(y0, h, start, end, layer=0, alpha="&H68&"):
    return (f"Dialogue: {layer},{ass_time(start)},{ass_time(end)},Bg,,0,0,0,,"
            f"{{\\an7\\pos(0,{y0})\\p1\\bord0\\shad0\\1c&H000000&\\1a{alpha}\\fad(280,320)}}"
            f"m 0 0 l {W} 0 l {W} {h} l 0 {h}{{\\p0}}")


def grad_scrim(y0, y1, start, end, steps=9, top_a=0xF6, bot_a=0xA6, layer=0, fade=(350, 300)):
    """ستارة متدرّجة (من شفّاف لفوق إلى غامق لتحت) خلف الترجمة."""
    out = []
    hh = (y1 - y0) / float(steps)
    for i in range(steps):
        a = int(round(top_a + (bot_a - top_a) * (i / float(max(1, steps - 1)))))
        a = max(0, min(255, a))
        ya = int(round(y0 + i * hh))
        h = int(math.ceil(hh)) + 1
        out.append(f"Dialogue: {layer},{ass_time(start)},{ass_time(end)},Bg,,0,0,0,,"
                   f"{{\\an7\\pos(0,{ya})\\p1\\bord0\\shad0\\1c&H000000&\\1a&H{a:02X}&"
                   f"\\fad({fade[0]},{fade[1]})}}m 0 0 l {W} 0 l {W} {h} l 0 {h}{{\\p0}}")
    return out


def make_ass(timeline, out_path, total_dur, cap=None):
    cap = cap or CapSizer()
    am = FontMetrics("Amiri", bold=True)
    fb_big, fb_mid, fb_poem, fb_small = 330, 210, 122, 58

    def afit(text, max_w, max_h=None, max_fs=420, fallback=fb_mid):
        return am.fit(text, max_w, max_h, max_fs) if am.ok else fallback

    title_fs = afit(SD.TITLE, 900, 175, 380, fb_big)
    sub_fs = afit(SD.SUBTITLE, 900, 105, 260, 190)
    poem_all = [ln for it in timeline if it["type"] == "poem" for ln in it["lines"]]
    poem_fs = min(afit(ln, 880, 96, 190, fb_poem) for ln in poem_all) if poem_all else fb_poem
    chaps = list(SD.CHAPTERS.values())
    chaps_fs = min(afit(a[0], 820, 84, 200, 130) for a in chaps)
    chapb_fs = min(afit(b[1], 900, 200, 400, fb_big) for b in chaps)
    credits_lines = SD.CREDITS.split("\n")
    small_fs = min(afit(cl, 900, 52, 110, fb_small) for cl in credits_lines)
    stamp_fs = afit(getattr(SD, "HOOK_STAMP", "١٤٩٢"), 620, 165, 300, 240)
    log(f"[ass] sizes title={title_fs} sub={sub_fs} poem={poem_fs} chapS={chaps_fs} "
        f"chapB={chapb_fs} small={small_fs} stamp={stamp_fs} cap_base={cap.base_fs:.0f}")

    lines = []
    lines.append(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{cap.family},180,{GOLD},{WHITE},{BLACK},&H90000000,-1,0,0,0,100,100,0,0,1,7,3,2,30,30,430,1
Style: Poem,Amiri,{poem_fs},{CREAM},{WHITE},{BLACK},&HA0000000,0,0,0,0,100,100,0,0,1,4,2,5,40,40,0,1
Style: Title,Amiri,{title_fs},{WHITE},{WHITE},{BLACK},&HA0000000,-1,0,0,0,100,100,2,0,1,5,3,5,20,20,0,1
Style: Sub,Amiri,{sub_fs},{GOLD},{GOLD},{BLACK},&HA0000000,-1,0,0,0,100,100,1,0,1,4,2,5,20,20,0,1
Style: ChapS,Amiri,{chaps_fs},{GOLD},{GOLD},{BLACK},&HA0000000,-1,0,0,0,100,100,2,0,1,4,2,5,20,20,0,1
Style: ChapB,Amiri,{chapb_fs},{GOLD},{GOLD},{BLACK},&HA0000000,-1,0,0,0,100,100,2,0,1,5,3,5,20,20,0,1
Style: Small,Amiri,{small_fs},{CREAM},{CREAM},{BLACK},&HA0000000,0,0,0,0,100,100,0,0,1,3,1,5,20,20,0,1
Style: Stamp,Amiri,{stamp_fs},{GOLD},{GOLD},{BLACK},&H60000000,-1,0,0,0,100,100,4,0,1,7,4,5,20,20,0,1
Style: Bg,Amiri,20,{WHITE},{WHITE},{BLACK},&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""")

    ev = []

    # ستارة متدرّجة دائمة أسفل الفريم خلف الترجمة
    ev += grad_scrim(1120, H, 0.0, total_dur, steps=10, top_a=0xF8, bot_a=0xA4, layer=0)

    # الهوك: وميض أبيض خفيف + ختم السنة ١٤٩٢
    ev.append(f"Dialogue: 6,{ass_time(0.0)},{ass_time(0.40)},Bg,,0,0,0,,"
              f"{{\\an7\\pos(0,0)\\p1\\bord0\\shad0\\1c&HFFFFFF&\\1a&H58&\\fad(0,340)}}"
              f"m 0 0 l {W} 0 l {W} {H} l 0 {H}{{\\p0}}")
    if getattr(SD, "HOOK_STAMP", ""):
        ev.append(f"Dialogue: 5,{ass_time(0.05)},{ass_time(2.05)},Stamp,,0,0,0,,"
                  f"{{\\an5\\pos(540,440)\\fad(90,380)\\fscx124\\fscy124"
                  f"\\t(0,240,\\fscx100\\fscy100)}}{SD.HOOK_STAMP}")

    # كلمات الراوي — كاريوكي حرفاً حرفاً
    for it in timeline:
        if it["type"] != "say":
            continue
        words = it["words"]
        for i, wd in enumerate(words):
            w = wd["w"]
            nxt = words[i + 1]["t0"] if i + 1 < len(words) else it["end"] + 0.35
            st = max(0.0, wd["t0"] - 0.04 + it["start"])
            en = min(wd["t1"] + 0.12 + it["start"], nxt + it["start"] + 0.02, it["end"] + 0.45)
            if en - st < 0.12:
                en = st + 0.12
            cs_tot = max(4, int(round((en - st) * 100)))
            cl = clusters(w)
            wsum = sum(c[1] for c in cl)
            parts = []
            used = 0
            for ci, (c, wt) in enumerate(cl):
                if ci == len(cl) - 1:
                    d = cs_tot - used
                else:
                    d = max(1, int(round(cs_tot * wt / wsum)))
                    if ci == len(cl) - 2:
                        d = min(d, max(1, cs_tot - used - 1))
                used += d
                parts.append(f"{{\\kf{d}}}{ass_escape(c)}")
            fs = cap.fs_for(w)
            tags = (f"{{\\an2\\pos(540,1500)\\fs{fs}\\fad(25,0)\\fscx107\\fscy107"
                    f"\\t(0,80,\\fscx100\\fscy100)}}")
            ev.append(f"Dialogue: 2,{ass_time(st)},{ass_time(en)},Cap,,0,0,0,,{tags}{''.join(parts)}")

    # الإنشاد + البطاقات
    for it in timeline:
        if it["type"] == "poem":
            st, en = it["start"] - 0.05, it["end"] + 0.45
            card = it.get("card")
            poem_text = "\\N".join(ass_escape(x) for x in it["lines"])
            if card == "title":
                ev += grad_scrim(430, 1830, st, en, steps=10, top_a=0xF4, bot_a=0x86, layer=1)
                ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},Title,,0,0,0,,"
                          f"{{\\pos(540,700)\\fad(450,500)}}{SD.TITLE}")
                ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},Sub,,0,0,0,,"
                          f"{{\\pos(540,900)\\fad(550,500)}}{SD.SUBTITLE}")
                pst, pen = it["start"] + 0.4, en
                ev.append(f"Dialogue: 2,{ass_time(pst)},{ass_time(pen)},Poem,,0,0,0,,"
                          f"{{\\pos(540,1460)\\fad(500,500)}}{poem_text}")
            elif card == "end":
                ev += grad_scrim(410, 1860, st, en, steps=10, top_a=0xF2, bot_a=0x84, layer=1)
                ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},Title,,0,0,0,,"
                          f"{{\\pos(540,610)\\fad(450,600)}}{SD.TITLE}")
                ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},Sub,,0,0,0,,"
                          f"{{\\pos(540,800)\\fad(550,600)}}{SD.SUBTITLE}")
                ev.append(f"Dialogue: 2,{ass_time(st)},{ass_time(en)},Small,,0,0,0,,"
                          f"{{\\pos(540,985)\\fad(650,600)}}" + "\\N".join(ass_escape(x) for x in credits_lines))
                ev.append(f"Dialogue: 2,{ass_time(it['start'] + 0.4)},{ass_time(en)},Poem,,0,0,0,,"
                          f"{{\\pos(540,1430)\\fad(500,600)}}{poem_text}")
            else:
                ev += grad_scrim(660, 1300, st, en, steps=8, top_a=0xF6, bot_a=0x78, layer=1)
                ev.append(f"Dialogue: 2,{ass_time(st)},{ass_time(en)},Poem,,0,0,0,,"
                          f"{{\\pos(540,985)\\fad(450,450)}}{poem_text}")
        elif it["type"] == "pause" and it.get("card"):
            st, en = it["start"] + 0.05, it["end"] - 0.05
            small, big = SD.CHAPTERS[it["card"]]
            ev += grad_scrim(620, 1320, st, en, steps=8, top_a=0xF4, bot_a=0x70, layer=1,
                             fade=(300, 300))
            ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},ChapS,,0,0,0,,"
                      f"{{\\pos(540,800)\\fad(300,300)}}{small}")
            ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},ChapB,,0,0,0,,"
                      f"{{\\pos(540,1010)\\fad(380,300)}}{big}")

    out_path.write_text("\n".join(lines + ev) + "\n", encoding="utf-8")
    log(f"[ass] {out_path} events={len(ev)}")


# ---------------------------------------------------------------- video
MOTIONS = ["in", "pan_r", "out", "pan_l", "in", "up"]


def motion_exprs(kind, F, contain):
    p = f"(on/{max(F - 1, 1)})"
    if contain:
        z0, z1 = 1.0, 1.055
        z = f"{z0}+{z1 - z0}*{p}"
        return z, "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
    cx = "(iw-iw/zoom)/2"
    cy = "(ih-ih/zoom)/2"
    if kind == "in":
        z = f"1.02+0.11*{p}"
        return z, cx, f"(ih-ih/zoom)*0.45"
    if kind == "out":
        z = f"1.13-0.13*{p}"
        return z, cx, f"(ih-ih/zoom)*0.45"
    if kind == "pan_r":
        return "1.11", f"(iw-iw/zoom)*(1-{p})", "(ih-ih/zoom)*0.5"
    if kind == "pan_l":
        return "1.11", f"(iw-iw/zoom)*({p})", "(ih-ih/zoom)*0.5"
    if kind == "up":
        return "1.11", cx, f"(ih-ih/zoom)*(1-{p})"
    return f"1.02+0.10*{p}", cx, cy


def build_shots(timeline, total_dur, got):
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    groups = []
    for it in timeline:
        if groups and groups[-1]["img"] == it["img"]:
            groups[-1]["end"] = it["end"]
            groups[-1]["items"].append(it)
        else:
            groups.append({"img": it["img"], "start": it["start"], "end": it["end"],
                           "items": [it]})
    total_f = int(round(total_dur * FPS))
    bf = [0] + [max(0, int(round(max(0.0, g["start"] - CUT_LEAD) * FPS))) for g in groups[1:]] + [total_f]
    xf = int(round(XFADE * FPS))
    shots = []
    for i, g in enumerate(groups):
        s_f = 0 if i == 0 else max(0, bf[i] - xf // 2)
        e_f = total_f if i == len(groups) - 1 else bf[i + 1] + xf // 2
        f_i = max(2, e_f - s_f)
        shots.append({"img": g["img"], "start": s_f / FPS, "frames": f_i,
                      "dur": f_i / FPS, "cut_at": bf[i] / FPS,
                      "offset": (s_f / FPS) if i > 0 else 0.0})
    preps = {}
    for sh in shots:
        k = sh["img"]
        if k not in preps:
            try:
                preps[k] = prep_image(k, got)
            except Exception as e:  # noqa: BLE001
                log(f"[prep] {k} failed {e}; using alhambra_view")
                preps[k] = prep_image("alhambra_view", got)
    for i, sh in enumerate(shots):
        path, size, contain = preps[sh["img"]]
        F = sh["frames"]
        kind = MOTIONS[i % len(MOTIONS)]
        z, x, y = motion_exprs(kind, F, contain)
        sh["path"] = SHOT_DIR / f"shot_{i:02d}.mp4"
        vf = (f"zoompan=z='{z}':x='{x}':y='{y}':d={F}:s={W}x{H}:fps={FPS},"
              f"format=yuv420p")
        cmd = [FFMPEG, "-y", "-v", "error", "-i", str(path), "-vf", vf,
               "-frames:v", str(F), "-r", str(FPS),
               "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", str(sh["path"])]
        run(cmd)
        log(f"[shot] {i:02d} {sh['img']} {kind} {sh['dur']:.2f}s")
    return shots


def render_master(shots, wav_path, total_dur, ass_path):
    """نسخة الماستر: كل الفلاتر (دمج + لون + ترجمة) بجودة عالية."""
    inputs = []
    for sh in shots:
        inputs += ["-i", str(sh["path"])]
    audio_idx = len(shots)
    inputs += ["-i", str(wav_path)]
    fc = []
    prev = "[0:v]"
    for i in range(1, len(shots)):
        off = shots[i]["offset"]
        out = f"[v{i}]"
        fc.append(f"{prev}[{i}:v]xfade=transition=fade:duration={XFADE}:offset={off:.3f}{out}")
        prev = out
    fc.append(f"{prev}eq=contrast=1.06:saturation=1.10:gamma=0.97,"
              f"vignette=angle=PI/4.3,"
              f"ass=filename={ass_path.name}:fontsdir=/usr/share/fonts[vout]")
    out_mp4 = BUILD / "andalus-master.mp4"
    cmd = [FFMPEG, "-y", "-v", "error"] + inputs + [
        "-filter_complex", ";".join(fc),
        "-map", "[vout]", "-map", f"{audio_idx}:a",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
        "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
        "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-t", f"{total_dur:.3f}",
        str(out_mp4)]
    run(cmd)
    log(f"[video] master {out_mp4} {out_mp4.stat().st_size / 1e6:.1f} MB")
    return out_mp4


def probe_duration(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:  # noqa: BLE001
        return 0.0


def encode_delivery(master, target_mb=46.0):
    """نسخة خفيفة (تحت حدّ تيليغرام) بترميز من مرحلتين."""
    dur = probe_duration(master) or 1.0
    total_bps = target_mb * 8 * 1e6 / dur
    v_kbps = int(max(600, (total_bps - 192000) / 1000))
    out = BUILD / "andalus.mp4"
    plog = BUILD / "x264pass"
    base = [FFMPEG, "-y", "-v", "error", "-i", str(master),
            "-c:v", "libx264", "-preset", "medium", "-b:v", f"{v_kbps}k",
            "-passlogfile", str(plog), "-profile:v", "high", "-pix_fmt", "yuv420p"]
    run(base + ["-pass", "1", "-an", "-f", "null", os.devnull])
    run(base + ["-pass", "2", "-c:a", "copy", "-movflags", "+faststart",
                "-t", f"{dur:.3f}", str(out)])
    log(f"[video] delivery {out} {out.stat().st_size / 1e6:.1f} MB @ {v_kbps} kbps video")
    return out


def make_stills(out_mp4, timeline):
    STILL_DIR.mkdir(parents=True, exist_ok=True)
    picks = []
    for it in timeline:
        if it.get("id") == "A1":
            picks.append((0.55, "hook"))
        if it.get("id") == "C6":
            picks.append(((it["start"] + it["end"]) / 2, "cordoba"))
        if it.get("id") == "D5":
            picks.append(((it["start"] + it["end"]) / 2, "granada"))
        if it.get("card") == "title":
            picks.append(((it["start"] + it["end"]) / 2, "title"))
        if it.get("card") == "end":
            picks.append(((it["start"] + it["end"]) / 2, "end"))
    seen = set()
    out = []
    for t, name in picks:
        if name in seen:
            continue
        seen.add(name)
        p = STILL_DIR / f"{name}.jpg"
        run([FFMPEG, "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(out_mp4),
             "-frames:v", "1", "-q:v", "2", str(p)])
        out.append(p)
    return out


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    log("== download images ==")
    got = download_images()
    log("== pick voices ==")
    narrator, poem_voice, vinfo = asyncio.run(pick_voices())
    log(f"[voice] narrator={narrator} poem={poem_voice}")
    log("== tts timeline ==")
    timeline, total_dur = asyncio.run(build_timeline(narrator, poem_voice))
    log(f"[timeline] total {total_dur:.2f}s items={len(timeline)}")
    if total_dur > 234.0:
        for fast in ("+6%", "+10%", "+15%", "+20%"):
            log(f"[timeline] {total_dur:.1f}s > 234s → إعادة تسجيل أسرع قليلاً ({fast})")
            timeline, total_dur = asyncio.run(build_timeline(narrator, poem_voice,
                                                             say_rate=fast, poem_rate="-6%"))
            log(f"[timeline] re-voiced total {total_dur:.2f}s")
            if total_dur <= 234.0:
                break
    log("== audio mix ==")
    wav = build_audio(timeline, total_dur)
    log("== ass ==")
    ass_path = BUILD / "andalus.ass"
    cap = CapSizer()
    make_ass(timeline, ass_path, total_dur, cap)
    log("== shots ==")
    shots = build_shots(timeline, total_dur, got)
    log("== master render ==")
    old = os.getcwd()
    os.chdir(BUILD)
    try:
        master = render_master(shots, wav, total_dur, ass_path)
    finally:
        os.chdir(old)
    log("== delivery encode ==")
    out_mp4 = encode_delivery(master, target_mb=46.0)
    stills = make_stills(out_mp4, timeline)
    info = {
        "duration": round(probe_duration(out_mp4) or total_dur, 2),
        "size_mb": round(out_mp4.stat().st_size / 1e6, 2),
        "master_mb": round(master.stat().st_size / 1e6, 2),
        "voices": vinfo,
        "caption_font": {"family": cap.family, "file": str(cap.fm.path) if cap.fm.path else None,
                         "base_fs": round(cap.base_fs, 1), "kx": cap.kx, "ky": cap.ky},
        "shots": [{"img": s["img"], "dur": round(s["dur"], 2)} for s in shots],
        "images": {k: {"file": v[1], "ok": True} for k, v in got.items()},
        "stills": [str(p.relative_to(BUILD)) for p in stills],
        "poetry": [{"id": it["id"], "lines": it["lines"]} for it in timeline if it["type"] == "poem"],
    }
    (BUILD / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        pr = subprocess.run([FFPROBE, "-v", "error", "-show_entries",
                             "format=duration,size,bit_rate:stream=codec_name,width,height,r_frame_rate,channels",
                             "-of", "default=nw=1", str(out_mp4)], capture_output=True, text=True)
        (BUILD / "info.txt").write_text(pr.stdout, encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        log("ffprobe failed", e)
    log("DONE", json.dumps({"dur": round(total_dur, 2),
                            "size_mb": round(out_mp4.stat().st_size / 1e6, 2),
                            "master_mb": round(master.stat().st_size / 1e6, 2)}))


if __name__ == "__main__":
    main()
