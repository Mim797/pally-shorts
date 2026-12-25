# -*- coding: utf-8 -*-
"""بناء فيلم «قصة الأندلس» v2 عمودياً 1080×1920 — صوت XTTS + ترجمة مشكولة صحيحة + مونتاج متعدد الصور."""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import script_data as SD  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"
IMG_DIR = BUILD / "img"
TTS_DIR = BUILD / "tts"
TRIM_DIR = BUILD / "tts_trim"
PREP_DIR = BUILD / "prep"
SHOT_DIR = BUILD / "shots"
FRAME_DIR = BUILD / "frames"
FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = os.environ.get("FFPROBE") or shutil.which("ffprobe") or "ffprobe"

W, H, FPS = 1080, 1920, 30
SR = 44100
UA = "PallyShortsBot/1.0 (https://github.com/Mim797/pally-shorts; educational video)"
HARAKAT = set(range(0x064B, 0x0660)) | {0x0670, 0x0651, 0x0652}
PUNCT = "!؟،.:؛…\"'()[]-–—«»"
XFADE = 0.45

# الترجمة: سطر واحد لكل 3 كلمات كحد أقصى، تظليل الكلمة الحالية بالكامل (بلا تقسيم حروف)
CAP_FAMILY = os.environ.get("CAP_FAMILY", "Amiri")
TARGET_CAP_H = float(os.environ.get("TARGET_CAP_H", "100"))
MAX_CAP_W = 950.0
MAX_LINE_WORDS = 3
CAP_Y = 1490


def log(*a):
    print(*a, flush=True)


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        log("CMD FAILED:", " ".join(str(c) for c in cmd)[:800])
        log(r.stderr[-2000:])
        raise SystemExit(1)
    return r.stdout


# ---------------------------------------------------------------- fonts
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


class FontMetrics:
    """يقيس كيف يرسم libass الخطّ فعلياً (نسبة البكسل لكل حجم) مع تشكيل RTL صحيح."""

    def __init__(self, family, bold=True, sample="سَقَطَتْ غَرْنَاطَةُ"):
        self.family = family
        self.path = find_font_file(family, bold)
        self.kx = None
        self.ky = None
        self.font100 = None
        self._wcache = {}
        if not self.path:
            log(f"[font] '{family}' not found")
            return
        try:
            try:
                self.font100 = ImageFont.truetype(str(self.path), 100, layout_engine=ImageFont.Layout.RAQM)
            except Exception:  # noqa: BLE001
                self.font100 = ImageFont.truetype(str(self.path), 100)
            self._calibrate(sample)
        except Exception as e:  # noqa: BLE001
            log(f"[font] calibration failed for {family}: {e}")

    @property
    def ok(self):
        return self.kx is not None and self.ky is not None

    def width100(self, text):
        if text not in self._wcache:
            try:
                w = float(self.font100.getlength(text, direction="rtl", language="ar"))
            except Exception:  # noqa: BLE001
                w = float(self.font100.getlength(text))
            self._wcache[text] = max(1.0, w)
        return self._wcache[text]

    def height100(self, text):
        b = self.font100.getbbox(text)
        return max(1.0, float(b[3] - b[1]))

    def width_rendered(self, text, fs):
        kx = self.kx if self.ok else 0.55
        return self.width100(text) * kx * fs / 100.0

    def height_rendered(self, text, fs):
        ky = self.ky if self.ok else 0.55
        return self.height100(text) * ky * fs / 100.0

    def _calibrate(self, sample):
        pw, ph = self.width100(sample), self.height100(sample)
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


# ---------------------------------------------------------------- images
def download_images():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    got = {}
    needed = set()
    for it in SD.TIMELINE:
        for k in it.get("imgs") or []:
            needed.add(k)
    for key, spec in SD.IMAGES.items():
        if key not in needed:
            continue
        dst = IMG_DIR / f"{key}.img"
        if dst.exists() and dst.stat().st_size > 20000:
            try:
                im = Image.open(dst)
                im.load()
                got[key] = (dst, "cached", im.size)
                continue
            except Exception:  # noqa: BLE001
                dst.unlink(missing_ok=True)
        ok = False
        for fn in spec["files"]:
            url = ("https://commons.wikimedia.org/wiki/Special:FilePath/"
                   + urllib.parse.quote(fn) + "?width=1920")
            for attempt in range(3):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": UA})
                    with urllib.request.urlopen(req, timeout=90) as resp:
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
            log(f"[img] FAILED {key}")
    missing = sorted(k for k in needed if k not in got)
    if missing:
        log(f"[img] missing keys: {missing}")
    if "alhambra_view" not in got and not got:
        raise SystemExit("no images downloaded")
    return got


def prep_image(key, got):
    PREP_DIR.mkdir(parents=True, exist_ok=True)
    dst = PREP_DIR / f"{key}.jpg"
    spec = SD.IMAGES[key]
    if key not in got:
        key = "alhambra_view" if "alhambra_view" in got else next(iter(got))
        spec = SD.IMAGES[key]
    src = got[key][0]
    im = Image.open(src).convert("RGB")
    w, h = im.size
    if spec.get("mode") == "contain":
        canvas = Image.new("RGB", (W, H), (10, 10, 14))
        scale = max(W / w, H / h)
        bg = im.resize((max(W, int(w * scale) + 1), max(H, int(h * scale) + 1)), Image.LANCZOS)
        bx = (bg.width - W) // 2
        by = (bg.height - H) // 2
        bg = bg.crop((bx, by, bx + W, by + H)).filter(ImageFilter.GaussianBlur(30))
        bg = ImageEnhance.Brightness(bg).enhance(0.36)
        canvas.paste(bg, (0, 0))
        maxw, maxh = W - 90, int(H * 0.66)
        sc = min(maxw / w, maxh / h)
        fg = im.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.LANCZOS)
        x = (W - fg.width) // 2
        y = int(H * 0.44 - fg.height / 2)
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
    out = crop.resize((1620, 2880), Image.LANCZOS)
    out = ImageEnhance.Contrast(out).enhance(1.04)
    out.save(dst, quality=93)
    return dst, out.size, False


def make_parallax_fg(prep_path, out_png):
    """بطاقة صورة حادة بحواف ناعمة فوق خلفية ضبابية متحركة (parallax)."""
    cw, ch = 860, 1160
    im = Image.open(prep_path).convert("RGB")
    w, h = im.size
    ar = cw / ch
    if w / h > ar:
        cw2 = int(h * ar)
        im = im.crop(((w - cw2) // 2, 0, (w - cw2) // 2 + cw2, h))
    else:
        ch2 = int(w / ar)
        im = im.crop((0, (h - ch2) // 2, w, (h - ch2) // 2 + ch2))
    im = im.resize((cw, ch), Image.LANCZOS)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x = (W - cw) // 2
    y = 300
    sh = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(sh).rounded_rectangle((0, 0, cw - 1, ch - 1), radius=44, fill=170)
    sh = sh.filter(ImageFilter.GaussianBlur(24))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 255), (x - 8, y + 16), sh)
    canvas.alpha_composite(shadow)
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw - 1, ch - 1), radius=44, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.0))
    fg = im.convert("RGBA")
    fg.putalpha(mask)
    canvas.alpha_composite(fg, (x, y))
    canvas.save(out_png)
    return out_png


# ---------------------------------------------------------------- tts clips
def decode_audio(path, sr=SR):
    cmd = [FFMPEG, "-v", "error", "-i", str(path), "-ar", str(sr), "-ac", "1", "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[-500:])
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def write_wav(path, y, sr=SR):
    pcm = (np.clip(y, -1, 1) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def trim_silence(y, sr=SR, pad=0.07):
    if len(y) == 0:
        return y
    win = int(sr * 0.02)
    rms = np.sqrt(np.convolve(y * y, np.ones(win, dtype=np.float32) / win, mode="same") + 1e-12)
    peak = float(np.max(rms)) or 1.0
    idx = np.where(rms > max(0.0035, peak * 0.02))[0]
    if idx.size == 0:
        return y
    a = max(0, int(idx[0]) - int(pad * sr))
    b = min(len(y), int(idx[-1]) + int(pad * sr))
    return y[a:b]


def load_clips():
    TRIM_DIR.mkdir(parents=True, exist_ok=True)
    clips = {}
    for it in SD.TIMELINE:
        if it["type"] not in ("say", "poem"):
            continue
        iid = it["id"]
        src = None
        for ext in ("wav", "mp3"):
            p = TTS_DIR / f"{iid}.{ext}"
            if p.exists() and p.stat().st_size > 2000:
                src = p
                break
        if src is None:
            raise SystemExit(f"missing TTS clip for {iid} in {TTS_DIR}")
        y = decode_audio(src)
        yt = trim_silence(y)
        dst = TRIM_DIR / f"{iid}.wav"
        write_wav(dst, yt)
        clips[iid] = {"path": dst, "dur": len(yt) / SR, "raw_dur": len(y) / SR}
        log(f"[tts] {iid}: raw {len(y) / SR:.2f}s -> trimmed {len(yt) / SR:.2f}s")
    return clips


# ---------------------------------------------------------------- alignment
def norm_word(w):
    w = "".join(c for c in w if ord(c) not in HARAKAT and c != "\u0640")
    w = "".join(c for c in w if c not in PUNCT)
    return (w.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
            .replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي"))


def word_weight(w):
    base = sum(1 for c in w if ord(c) not in HARAKAT and c != "\u0640" and c not in PUNCT)
    har = sum(1 for c in w if ord(c) in HARAKAT)
    wgt = base + 0.45 * har
    if "ّ" in w:
        wgt += 0.6
    return max(0.4, wgt)


def align_words(text, dur):
    tokens = text.split()
    n = len(tokens)
    if n == 0:
        return []
    weights = [word_weight(t) for t in tokens]
    pause_after = [0.0] * n
    for i, t in enumerate(tokens):
        tail = t[-1] if t else ""
        if tail in ".،!؟:؛":
            pause_after[i] = 0.16 if tail in ".!؟" else 0.11
    if n > 1:
        pause_after[-1] = 0.0
    total_p = sum(pause_after)
    avail = max(0.4, dur - total_p)
    total_w = sum(weights) or 1.0
    out = []
    cur = 0.02
    for i, tok in enumerate(tokens):
        d = avail * weights[i] / total_w
        t0 = cur
        t1 = min(dur, t0 + d)
        out.append({"w": tok, "t0": round(t0, 3), "t1": round(max(t1, t0 + 0.05), 3)})
        cur = t1 + pause_after[i]
    return out


# ---------------------------------------------------------------- timeline
def build_timeline(clips):
    timeline = []
    cursor = 0.0
    for it in SD.TIMELINE:
        cursor += it.get("gap_before", 0.0)
        start = cursor
        if it["type"] in ("say", "poem"):
            c = clips[it["id"]]
            end = start + c["dur"]
            entry = {"type": it["type"], "id": it["id"], "imgs": list(it.get("imgs") or ["alhambra_view"]),
                     "start": round(start, 3), "end": round(end, 3), "path": c["path"], "dur": c["dur"]}
            if it["type"] == "say":
                entry["words"] = align_words(it["text"], c["dur"])
                entry["text"] = it["text"]
            else:
                entry["lines"] = it["lines"]
                entry["card"] = it.get("card")
            timeline.append(entry)
            cursor = end + it.get("gap_after", 0.0)
        else:
            end = start + it["dur"]
            timeline.append({"type": "pause", "imgs": list(it.get("imgs") or ["alhambra_view"]),
                             "start": round(start, 3), "end": round(end, 3), "card": it.get("card")})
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
        if e <= s:
            continue
        if it["type"] == "say":
            narr[s:e] += y[: e - s]
        else:
            poem[s:e] += y[: e - s]

    def echo(x):
        out = x.copy()
        for d_ms, g in ((110, 0.16), (230, 0.07), (410, 0.03)):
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


# ---------------------------------------------------------------- captions / ass
def ass_color(r, g, b):
    return f"&H00{b:02X}{g:02X}{r:02X}"


GOLD = ass_color(255, 205, 60)
WHITE = ass_color(255, 255, 255)
CREAM = ass_color(244, 231, 198)
SOFT = ass_color(236, 229, 214)
BLACK = "&H00000000"


def ass_time(t):
    t = max(0.0, t)
    cs = int(round(t * 100))
    h = cs // 360000
    m = (cs // 6000) % 60
    s = (cs // 100) % 60
    c = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def ass_escape(s):
    return s.replace("\\", "\\\\").replace("{", "｛").replace("}", "｝")


class CapSizer:
    def __init__(self, family=CAP_FAMILY, bold=True):
        self.fm = FontMetrics(family, bold)
        self.family = family
        self.base_fs = 120.0
        if self.fm.ok:
            sample = "سَقَطَتْ"
            h100 = self.fm.height100(sample)
            self.base_fs = 100.0 * TARGET_CAP_H / max(1.0, h100 * self.fm.ky)
            log(f"[cap] family={family} path={self.fm.path.name if self.fm.path else None} "
                f"base_fs={self.base_fs:.1f} TARGET_H={TARGET_CAP_H}")
        else:
            log("[cap] WARNING font metrics unavailable; using fallback sizes")

    def fit_lines(self, words):
        """تقسيم الكلمات لأسطر (≤3 كلمات) وحساب حجم خط يناسب كل الأسطر."""
        lines = []
        cur = []
        for w in words:
            trial = cur + [w]
            if cur and (len(trial) > MAX_LINE_WORDS or self.width(trial) > MAX_CAP_W):
                lines.append(cur)
                cur = [w]
            else:
                cur = trial
        if cur:
            lines.append(cur)
        fs = self.base_fs
        if self.fm.ok:
            for ln in lines:
                w100 = self.fm.width100(" ".join(ln))
                fs_w = 100.0 * MAX_CAP_W / max(1.0, w100 * self.fm.kx)
                fs = min(fs, fs_w)
        fs = max(54.0, min(150.0, fs))
        return lines, int(round(fs))

    def width(self, words):
        if not self.fm.ok:
            return len(" ".join(words)) * 30.0
        w100 = self.fm.width100(" ".join(words))
        return w100 * self.fm.kx * self.base_fs / 100.0


def color_run(txt, color, alpha=None):
    tags = f"\\c{color}"
    if alpha is not None:
        tags += f"\\alpha&H{alpha:02X}&"
    return "{" + tags + "}" + ass_escape(txt)


def band(y0, h, start, end, layer=0, alpha="&H68&"):
    return (f"Dialogue: {layer},{ass_time(start)},{ass_time(end)},Bg,,0,0,0,,"
            f"{{\\an7\\pos(0,{y0})\\p1\\bord0\\shad0\\1c&H000000&\\1a{alpha}\\fad(280,320)}}"
            f"m 0 0 l {W} 0 l {W} {h} l 0 {h}{{\\p0}}")


def grad_scrim(y0, y1, start, end, steps=9, top_a=0xF6, bot_a=0xA6, layer=0, fade=(350, 300), ease=0.8):
    out = []
    hh = (y1 - y0) / float(steps)
    for i in range(steps):
        t = (i + 0.5) / float(max(1, steps))
        a = int(round(top_a + (bot_a - top_a) * (t ** ease)))
        a = max(0, min(255, a))
        ya = int(round(y0 + i * hh))
        h = int(math.ceil(hh)) + 1
        out.append(f"Dialogue: {layer},{ass_time(start)},{ass_time(end)},Bg,,0,0,0,,"
                   f"{{\\an7\\pos(0,{ya})\\p1\\bord0\\shad0\\1c&H000000&\\1a&H{a:02X}&"
                   f"\\fad({fade[0]},{fade[1]})}}m 0 0 l {W} 0 l {W} {h} l 0 {h}{{\\p0}}")
    return out


def make_ass(timeline, out_path, total_dur, cap):
    am = cap.fm
    fb_big, fb_mid, fb_poem, fb_small = 330, 210, 122, 58

    def afit(text, max_w, max_h=None, max_fs=420, fallback=fb_mid):
        if not am.ok:
            return fallback
        w100 = am.width100(text)
        fs = 100.0 * max_w / max(1.0, w100 * am.kx)
        if max_h:
            fs = min(fs, 100.0 * max_h / max(1.0, am.height100(text) * am.ky))
        return int(max(20, min(max_fs, fs)))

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
Style: Cap,{cap.family},{int(round(cap.base_fs))},{GOLD},{WHITE},{BLACK},&H90000000,-1,0,0,0,100,100,0,0,1,7,3,2,30,30,430,1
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
    ev += grad_scrim(980, H, 0.0, total_dur, steps=42, top_a=0xFF, bot_a=0x84, layer=0,
                     fade=(300, 300), ease=0.7)

    # الهوك
    ev.append(f"Dialogue: 6,{ass_time(0.0)},{ass_time(0.40)},Bg,,0,0,0,,"
              f"{{\\an7\\pos(0,0)\\p1\\bord0\\shad0\\1c&HFFFFFF&\\1a&H58&\\fad(0,340)}}"
              f"m 0 0 l {W} 0 l {W} {H} l 0 {H}{{\\p0}}")
    if getattr(SD, "HOOK_STAMP", ""):
        ev.append(f"Dialogue: 5,{ass_time(0.05)},{ass_time(2.05)},Stamp,,0,0,0,,"
                  f"{{\\an5\\pos(540,440)\\fad(90,380)\\fscx124\\fscy124"
                  f"\\t(0,240,\\fscx100\\fscy100)}}{SD.HOOK_STAMP}")

    # ترجمة الراوي: تظليل الكلمة كاملةً (التشكيل يتّم على السطر كله عبر libass/HarfBuzz)
    cap_events = 0
    for it in timeline:
        if it["type"] != "say":
            continue
        words = it["words"]
        wtexts = [w["w"] for w in words]
        groups, fs = cap.fit_lines(wtexts)
        wi = 0
        line_spans = []
        for g in groups:
            line_spans.append((wi, wi + len(g)))
            wi += len(g)
        prev_end = it["start"]
        for li, (a, b) in enumerate(line_spans):
            lwords = words[a:b]
            g0 = it["start"] + lwords[0]["t0"] - 0.10
            lstart = max(it["start"], g0)
            if li > 0:
                lstart = max(lstart, prev_end - 0.01)
            if li + 1 < len(line_spans):
                na = line_spans[li + 1][0]
                nxt = it["start"] + words[na]["t0"] - 0.10
                lend = max(lstart + 0.25, nxt)
            else:
                lend = it["end"] + 0.40
            prev_end = lend
            for i, wd in enumerate(lwords):
                if i == 0:
                    ev_st = lstart
                else:
                    ev_st = max(lstart, it["start"] + lwords[i]["t0"])
                if i + 1 < len(lwords):
                    ev_en = max(ev_st + 0.04, it["start"] + lwords[i + 1]["t0"])
                else:
                    ev_en = lend
                ev_en = min(ev_en, lend)
                if ev_en - ev_st < 0.05:
                    ev_en = ev_st + 0.05
                parts = []
                for j, wj in enumerate(lwords):
                    if j == i:
                        parts.append(color_run(wj["w"], GOLD, 0x00))
                    elif j < i:
                        parts.append(color_run(wj["w"], WHITE, 0x00))
                    else:
                        parts.append(color_run(wj["w"], SOFT, 0x70))
                txt = " ".join(parts)
                if len(lwords) == 1:
                    fade = "\\fad(80,130)"
                    pop = "\\fscx105\\fscy105\\t(0,80,\\fscx100\\fscy100)"
                elif i == 0:
                    fade = "\\fad(80,0)"
                    pop = "\\fscx105\\fscy105\\t(0,80,\\fscx100\\fscy100)"
                elif i == len(lwords) - 1:
                    fade = "\\fad(0,130)"
                    pop = ""
                else:
                    fade = ""
                    pop = ""
                tags = f"{{\\an2\\pos(540,{CAP_Y})\\fs{fs}{fade}{pop}}}"
                ev.append(f"Dialogue: 2,{ass_time(ev_st)},{ass_time(ev_en)},Cap,,0,0,0,,{tags}{txt}")
                cap_events += 1
    log(f"[ass] caption events={cap_events}")

    # الإنشاد + البطاقات
    for it in timeline:
        if it["type"] == "poem":
            st, en = it["start"] - 0.05, it["end"] + 0.45
            card = it.get("card")
            poem_text = "\\N".join(ass_escape(x) for x in it["lines"])
            if card == "title":
                ev += grad_scrim(430, 1830, st, en, steps=24, top_a=0xF4, bot_a=0x86, layer=1)
                ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},Title,,0,0,0,,"
                          f"{{\\pos(540,700)\\fad(450,500)}}{SD.TITLE}")
                ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},Sub,,0,0,0,,"
                          f"{{\\pos(540,900)\\fad(550,500)}}{SD.SUBTITLE}")
                pst, pen = it["start"] + 0.4, en
                ev.append(f"Dialogue: 2,{ass_time(pst)},{ass_time(pen)},Poem,,0,0,0,,"
                          f"{{\\pos(540,1460)\\fad(500,500)}}{poem_text}")
            elif card == "end":
                ev += grad_scrim(410, 1860, st, en, steps=24, top_a=0xF2, bot_a=0x84, layer=1)
                ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},Title,,0,0,0,,"
                          f"{{\\pos(540,610)\\fad(450,600)}}{SD.TITLE}")
                ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},Sub,,0,0,0,,"
                          f"{{\\pos(540,800)\\fad(550,600)}}{SD.SUBTITLE}")
                ev.append(f"Dialogue: 2,{ass_time(st)},{ass_time(en)},Small,,0,0,0,,"
                          f"{{\\pos(540,985)\\fad(650,600)}}" + "\\N".join(ass_escape(x) for x in credits_lines))
                ev.append(f"Dialogue: 2,{ass_time(it['start'] + 0.4)},{ass_time(en)},Poem,,0,0,0,,"
                          f"{{\\pos(540,1430)\\fad(500,600)}}{poem_text}")
            else:
                ev += grad_scrim(660, 1300, st, en, steps=18, top_a=0xF6, bot_a=0x78, layer=1)
                ev.append(f"Dialogue: 2,{ass_time(st)},{ass_time(en)},Poem,,0,0,0,,"
                          f"{{\\pos(540,985)\\fad(450,450)}}{poem_text}")
        elif it["type"] == "pause" and it.get("card"):
            st, en = it["start"] + 0.05, it["end"] - 0.05
            small, big = SD.CHAPTERS[it["card"]]
            ev += grad_scrim(620, 1320, st, en, steps=18, top_a=0xF4, bot_a=0x70, layer=1,
                             fade=(300, 300))
            ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},ChapS,,0,0,0,,"
                      f"{{\\pos(540,800)\\fad(300,300)}}{small}")
            ev.append(f"Dialogue: 3,{ass_time(st)},{ass_time(en)},ChapB,,0,0,0,,"
                      f"{{\\pos(540,1010)\\fad(380,300)}}{big}")

    out_path.write_text("\n".join(lines + ev) + "\n", encoding="utf-8")
    log(f"[ass] {out_path} events={len(ev)}")


# ---------------------------------------------------------------- shots
MOTION_CYCLE = ["in", "pan_r", "out", "pan_l", "up", "parallax", "out", "pan_l", "in", "down",
                "parallax", "pan_r"]


def n_shots_for(duration, n_imgs):
    if duration < 2.4:
        return 1
    target = max(1, int(round(duration / 3.0)))
    hi = max(1, int(duration / 2.0))
    n = max(1, min(target, hi))
    while duration / n > 4.3 and n < hi and n < 8:
        n += 1
    return n


def plan_shots(timeline, total_dur):
    seq = []
    for it in timeline:
        imgs = it.get("imgs") or ["alhambra_view"]
        D = max(0.5, it["end"] - it["start"])
        n = n_shots_for(D, len(imgs))
        for k in range(n):
            seq.append({"img": imgs[k % len(imgs)], "start": it["start"] + D * k / n})
    if seq:
        seq[0]["start"] = 0.0
    for i, s in enumerate(seq):
        s["end"] = seq[i + 1]["start"] if i + 1 < len(seq) else total_dur
        s["dur"] = max(0.4, s["end"] - s["start"])
    return seq


def motion_exprs(kind, F, contain, flip=False):
    p = f"(on/{max(F - 1, 1)})"
    if contain:
        if kind == "out":
            z = f"1.06-0.06*{p}"
        else:
            z = f"1.0+0.06*{p}"
        return z, "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
    cx = "(iw-iw/zoom)/2"
    cy = "(ih-ih/zoom)/2"
    yoff = 0.42 if not flip else 0.55
    if kind in ("in", "parallax"):
        z = f"1.02+0.12*{p}"
        return z, cx, f"(ih-ih/zoom)*{yoff}"
    if kind == "out":
        z = f"1.15-0.13*{p}"
        return z, cx, f"(ih-ih/zoom)*{yoff}"
    if kind == "pan_r":
        return "1.12", f"(iw-iw/zoom)*(1-{p})", "(ih-ih/zoom)*0.5"
    if kind == "pan_l":
        return "1.12", f"(iw-iw/zoom)*{p}", "(ih-ih/zoom)*0.5"
    if kind == "up":
        return "1.12", cx, f"(ih-ih/zoom)*(1-{p})"
    if kind == "down":
        return "1.12", cx, f"(ih-ih/zoom)*{p}"
    return f"1.02+0.10*{p}", cx, cy


def render_shot(idx, shot, prep_path, contain, motion, frames, dur, fg_png=None):
    out = SHOT_DIR / f"shot_{idx:02d}.mp4"
    if motion == "parallax" and not contain:
        bgz = f"1.18-0.06*(on/{max(frames - 1, 1)})"
        fc = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"gblur=sigma=16,eq=brightness=-0.09:saturation=0.92,"
              f"zoompan=z='{bgz}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d={frames}:s={W}x{H}:fps={FPS}[bg];"
              f"[1:v]format=rgba[fg];"
              f"[bg][fg]overlay=x='(W-w)/2':y='(H-h)/2 - 26 + 13*t':shortest=1,format=yuv420p[v]")
        cmd = [FFMPEG, "-y", "-v", "error", "-i", str(prep_path),
               "-loop", "1", "-framerate", str(FPS), "-t", f"{dur + 0.2:.2f}", "-i", str(fg_png),
               "-filter_complex", fc, "-map", "[v]", "-frames:v", str(frames), "-r", str(FPS),
               "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", str(out)]
        run(cmd)
        return out
    z, x, y = motion_exprs(motion, frames, contain, flip=(idx % 2 == 1))
    vf = f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={FPS},format=yuv420p"
    cmd = [FFMPEG, "-y", "-v", "error", "-i", str(prep_path), "-vf", vf,
           "-frames:v", str(frames), "-r", str(FPS),
           "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", str(out)]
    run(cmd)
    return out


def build_shots(shots, total_dur, got):
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    preps = {}
    fgs = {}
    for sh in shots:
        k = sh["img"]
        if k not in preps:
            try:
                preps[k] = prep_image(k, got)
            except Exception as e:  # noqa: BLE001
                log(f"[prep] {k} failed {e}; using alhambra_view")
                preps[k] = prep_image("alhambra_view", got)
        if k not in fgs:
            fgs[k] = make_parallax_fg(preps[k][0], PREP_DIR / f"{k}_fg.png")
        sh["contain"] = preps[k][2]

    total_f = int(round(total_dur * FPS))
    xf = int(round(XFADE * FPS))
    cut_f = [0]
    for i in range(1, len(shots)):
        cut_f.append(max(1, int(round(shots[i]["start"] * FPS))))
    log(f"[shots] total={len(shots)} total_f={total_f} xf={xf}")
    for i, sh in enumerate(shots):
        s_f = 0 if i == 0 else max(0, cut_f[i] - xf // 2)
        e_f = total_f if i == len(shots) - 1 else cut_f[i + 1] + xf // 2
        F = max(2, e_f - s_f)
        sh["frames"] = F
        sh["offset"] = (s_f / FPS) if i > 0 else 0.0
        motion = MOTION_CYCLE[i % len(MOTION_CYCLE)]
        if sh["contain"] and motion == "parallax":
            motion = "in"
        sh["motion"] = motion
        path, size, contain = preps[sh["img"]]
        sh["path"] = render_shot(i, sh, path, contain, motion, F, F / FPS, fgs.get(sh["img"]))
        log(f"[shot] {i:02d} {sh['img']} {motion} {F / FPS:.2f}s [{sh['start']:.2f}-{sh['end']:.2f}]")
    return shots


# ---------------------------------------------------------------- master
def probe_duration(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:  # noqa: BLE001
        return 0.0


def render_master(shots, wav_path, total_dur, ass_path, chunk_max=24):
    """تركيب المشاهد: xfades داخل مقاطع (≤24 مشهداً) ثم دمج المقاطع + eq/vignette/ass + الصوت."""
    xf = int(round(XFADE * FPS))
    total_f = int(round(total_dur * FPS))
    cut_f = [0] + [max(1, int(round(sh["start"] * FPS))) for sh in shots[1:]] + [total_f]
    chunks = []
    for a in range(0, len(shots), chunk_max):
        b = min(len(shots), a + chunk_max)
        c_start = cut_f[a]
        c_end = cut_f[b]
        inputs = []
        for sh in shots[a:b]:
            inputs += ["-i", str(sh["path"])]
        fc = []
        prev = "[0:v]"
        n = b - a
        for j in range(1, n):
            i = a + j
            s_f = cut_f[i] - xf // 2
            off = (s_f - c_start) / FPS
            out = f"[x{j}]"
            fc.append(f"{prev}[{j}:v]xfade=transition=fade:duration={XFADE}:offset={off:.3f}{out}")
            prev = out
        fc.append(f"{prev}fps={FPS},format=yuv420p[vout]")
        out_chunk = BUILD / f"chunk_{a // chunk_max:02d}.mp4"
        c_dur = (c_end - c_start) / FPS
        cmd = [FFMPEG, "-y", "-v", "error"] + inputs + [
            "-filter_complex", ";".join(fc), "-map", "[vout]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
            "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-frames:v", str(max(2, c_end - c_start)),
            "-t", f"{c_dur:.3f}", str(out_chunk)]
        run(cmd)
        log(f"[chunk] {out_chunk.name} shots {a}-{b - 1} {c_dur:.2f}s")
        chunks.append(out_chunk)

    inputs = []
    for c in chunks:
        inputs += ["-i", str(c)]
    audio_idx = len(chunks)
    inputs += ["-i", str(wav_path)]
    fc = []
    if len(chunks) > 1:
        fc.append("".join(f"[{i}:v]" for i in range(len(chunks))) + f"concat=n={len(chunks)}:v=1:a=0[vc]")
    else:
        fc.append("[0:v]null[vc]")
    fc.append(f"[vc]eq=contrast=1.06:saturation=1.10:gamma=0.97,"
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


def encode_delivery(master, target_mb=44.0):
    dur = probe_duration(master) or 1.0
    total_bps = target_mb * 8 * 1e6 / dur
    v_kbps = int(max(600, (total_bps - 192000) / 1000))
    out = BUILD / "andalus-v2.mp4"
    plog = BUILD / "x264pass"
    base = [FFMPEG, "-y", "-v", "error", "-i", str(master),
            "-c:v", "libx264", "-preset", "medium", "-b:v", f"{v_kbps}k",
            "-passlogfile", str(plog), "-profile:v", "high", "-pix_fmt", "yuv420p"]
    run(base + ["-pass", "1", "-an", "-f", "null", os.devnull])
    run(base + ["-pass", "2", "-c:a", "copy", "-movflags", "+faststart",
                "-t", f"{dur:.3f}", str(out)])
    log(f"[video] delivery {out} {out.stat().st_size / 1e6:.1f} MB @ {v_kbps} kbps")
    return out


def make_frames(out_mp4, timeline):
    FRAME_DIR.mkdir(parents=True, exist_ok=True)
    for p in FRAME_DIR.glob("*.jpg"):
        p.unlink()
    picks = [("A1", "01-hook"), ("B4", "02-cordoba"), ("C6", "03-arches"), ("D5", "04-end")]
    by_id = {it.get("id"): it for it in timeline if it.get("id")}
    out = []
    for iid, name in picks:
        it = by_id.get(iid)
        if not it:
            continue
        words = it.get("words") or []
        if len(words) >= 2:
            wd = words[1]
            t = it["start"] + (wd["t0"] + wd["t1"]) / 2
        else:
            t = (it["start"] + it["end"]) / 2
        p = FRAME_DIR / f"{name}.jpg"
        run([FFMPEG, "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(out_mp4),
             "-frames:v", "1", "-q:v", "2", str(p)])
        out.append(p)
        log(f"[frame] {name} @ {t:.2f}s")
    return out


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    log("== tts clips ==")
    clips = load_clips()
    log("== timeline ==")
    timeline, total_dur = build_timeline(clips)
    log(f"[timeline] total {total_dur:.2f}s items={len(timeline)} "
        f"audio={sum(c['dur'] for c in clips.values()):.2f}s")
    log("== audio mix ==")
    wav = build_audio(timeline, total_dur)
    log("== images ==")
    got = download_images()
    cap = CapSizer()
    log("== ass ==")
    ass_path = BUILD / "andalus.ass"
    make_ass(timeline, ass_path, total_dur, cap)
    log("== shots ==")
    planned = plan_shots(timeline, total_dur)
    shots = build_shots(planned, total_dur, got)
    log("== master render ==")
    old = os.getcwd()
    os.chdir(BUILD)
    try:
        master = render_master(shots, wav, total_dur, ass_path)
    finally:
        os.chdir(old)
    log("== delivery encode ==")
    out_mp4 = encode_delivery(master, target_mb=44.0)
    frames = make_frames(out_mp4, timeline)
    info = {
        "duration": round(probe_duration(out_mp4) or total_dur, 2),
        "size_mb": round(out_mp4.stat().st_size / 1e6, 2),
        "master_mb": round(master.stat().st_size / 1e6, 2),
        "total_audio": round(sum(c["dur"] for c in clips.values()), 2),
        "clips": {k: {"raw_dur": round(v["raw_dur"], 2), "dur": round(v["dur"], 2)}
                  for k, v in clips.items()},
        "caption_font": {"family": cap.family, "file": str(cap.fm.path) if cap.fm.path else None,
                         "base_fs": round(cap.base_fs, 1), "kx": cap.fm.kx, "ky": cap.fm.ky},
        "shots_count": len(shots),
        "shots": [{"img": s["img"], "motion": s["motion"], "start": round(s["start"], 2),
                   "dur": round(s["dur"], 2)} for s in shots],
        "frames": [str(p.relative_to(BUILD)) for p in frames],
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
                            "shots": len(shots)}))


if __name__ == "__main__":
    main()
