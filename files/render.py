#!/usr/bin/env python3
"""Clean carousel renderer for the two pages (style approved by Ido 29.11.2026):
full-bleed public-domain painting, darkened, centered serif text, small brand on top, small foot line.

  python3 render.py posts/behavior/001-unnoticed.json     -> out/behavior/001-unnoticed/1.jpg ...

Spec: {"page": "behavior"|"dream", "id": "...", "title": "...", "caption": "...",
       "bg": [optional list of bg ids, one per slide],
       "slides": [{"num": "1", "head": "...", "body": "...", "foot": "...", "big": false}]}
Backgrounds are picked from bg/<page>/ (least recently used first, tracked in bg/<page>/used.json)."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
PAGES = {
    "behavior": dict(brand="THE BEHAVIOR FILE", accent=(214, 178, 110), text=(242, 234, 216), dark=0.60, ybias=0.0, yoff=170),
    "dream": dict(brand="THE DREAM FILE", accent=(246, 214, 140), text=(240, 236, 252), dark=0.58, ybias=0.3, yoff=-40),
}


def serif(s, b=True):
    return ImageFont.truetype(os.path.join(HERE, "fonts", "DejaVuSerif-Bold.ttf" if b else "DejaVuSerif.ttf"), s)


def wrap(d, t, f, mw):
    o, c = [], ""
    for w in t.split():
        s = (c + " " + w).strip()
        if d.textlength(s, font=f) <= mw:
            c = s
        else:
            o.append(c)
            c = w
    if c:
        o.append(c)
    return o


def block(d, t, f, y, fill, mw=900, gap=1.28):
    for l in wrap(d, t, f, mw):
        d.text((W / 2, y), l, font=f, fill=fill, anchor="mt", stroke_width=5, stroke_fill=(0, 0, 0))
        y += int(f.size * gap)
    return y


def hh(d, t, f, mw=900, gap=1.28):
    return len(wrap(d, t, f, mw)) * int(f.size * gap) if t else 0


def cover(src, dark, ybias):
    r = max(W / src.width, H / src.height)
    s = src.resize((int(src.width * r) + 1, int(src.height * r) + 1), Image.LANCZOS)
    x = (s.width - W) // 2
    y = max(0, int((s.height - H) * ybias))
    s = s.crop((x, y, x + W, y + H))
    s = ImageEnhance.Brightness(s).enhance(dark)
    v = Image.new("L", (W, H), 0)
    ImageDraw.Draw(v).ellipse([-500, -400, W + 500, H + 400], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(300))
    return Image.composite(s, Image.new("RGB", (W, H), (0, 0, 0)), v)


def frame(im, cfg, sl, out):
    d = ImageDraw.Draw(im)
    num, head, body, foot = str(sl.get("num", "") or ""), sl["head"], sl.get("body", ""), sl.get("foot", "")
    d.text((W / 2, 170), cfg["brand"], font=serif(30, False), fill=cfg["accent"], anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    hs, bs = (84, 48) if sl.get("big") else (70, 46)
    while True:
        fh, fb = serif(hs), serif(bs, False)
        h = (165 if num else 0) + hh(d, head, fh) + (44 if body else 0) + hh(d, body, fb)
        if h <= 1000 or hs <= 52:
            break
        hs -= 4
        bs -= 2
    y = (H - h) // 2 + cfg["yoff"]
    y = max(260, min(y, H - 400 - h))
    if num:
        d.text((W / 2, y), num, font=serif(116), fill=cfg["accent"], anchor="mt", stroke_width=5, stroke_fill=(0, 0, 0))
        y += 165
    y = block(d, head, fh, y, cfg["text"])
    if body:
        block(d, body, fb, y + 44, cfg["text"])
    if foot:
        d.text((W / 2, H - 330), foot, font=serif(34, False), fill=(215, 208, 194), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    im.save(out, quality=90)


def pick_bg(page, n):
    d = os.path.join(HERE, "bg", page)
    ids = [x["id"] for x in json.load(open(os.path.join(d, "index.json")))]
    up = os.path.join(d, "used.json")
    used = json.load(open(up)) if os.path.exists(up) else []
    fresh = [i for i in ids if i not in used]
    order = fresh + [i for i in used if i in ids]      # never-used first, then oldest-used
    chosen = order[:n]
    used = [i for i in used if i not in chosen] + chosen
    json.dump(used, open(up, "w"))
    return chosen


def render(spec_path):
    spec = json.load(open(spec_path))
    page = spec["page"]
    cfg = PAGES[page]
    n = len(spec["slides"])
    bgs = spec.get("bg") or pick_bg(page, n)
    spec["bg"] = bgs
    json.dump(spec, open(spec_path, "w"), ensure_ascii=False, indent=1)
    outdir = os.path.join(HERE, "out", page, spec["id"])
    os.makedirs(outdir, exist_ok=True)
    files = []
    for i, sl in enumerate(spec["slides"]):
        src = Image.open(os.path.join(HERE, "bg", page, f"{bgs[i % len(bgs)]}.jpg")).convert("RGB")
        out = os.path.join(outdir, f"{i + 1}.jpg")
        frame(cover(src, cfg["dark"], cfg["ybias"]), cfg, sl, out)
        files.append(os.path.relpath(out, HERE))
    print(json.dumps(files))
    return files


if __name__ == "__main__":
    render(sys.argv[1])
