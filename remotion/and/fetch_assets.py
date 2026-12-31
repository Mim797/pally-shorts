import json, os, sys, urllib.request

UA = "AndalusRemotionBot/1.0 (https://github.com/Mim797/pally-shorts; educational)"
os.makedirs("public/img", exist_ok=True)
os.makedirs("public/fonts", exist_ok=True)

imgs = json.load(open("images.json", encoding="utf-8"))
for key, url in imgs.items():
    dst = f"public/img/{key}.jpg"
    if os.path.exists(dst) and os.path.getsize(dst) > 20000:
        continue
    ok = False
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            if len(data) < 20000:
                raise RuntimeError("too small")
            open(dst, "wb").write(data)
            print("ok", key, len(data))
            ok = True
            break
        except Exception as e:
            print("retry", key, e)
    if not ok:
        print("FAILED", key)

fonts = {
    "Amiri-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Bold.ttf",
    "Amiri-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Regular.ttf",
}
for name, url in fonts.items():
    dst = f"public/fonts/{name}"
    if os.path.exists(dst) and os.path.getsize(dst) > 50000:
        continue
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        open(dst, "wb").write(r.read())
    print("font", name)
print("done")
