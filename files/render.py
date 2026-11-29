#!/usr/bin/env python3
"""Carousel renderer for the two pages. Six styles, all approved by Ido (29-30.11.2026). Do not change the look.

  python3 render.py posts/behavior/001-unnoticed.json     -> out/behavior/001-unnoticed/1.jpg ...

Spec: {"page": "behavior"|"dream", "style": "<style>", "id": "...", "title": "...", "caption": "...",
       "bg": [optional list of bg ids, one per slide],
       "slides": [{"num": "1", "head": "...", "body": "...", "foot": "...", "big": false}]}

Styles (library folder bg/<lib>/, public-domain works from the Art Institute of Chicago):
  behavior: "painting"  (portrait paintings, full screen)        lib behavior
            "statue"    (marble heads on black, text below)       lib statue
            "engraving" (old etchings on cream paper, dark text)  lib engraving
  dream:    "landscape" (dark landscape paintings, full screen)   lib dream
            "color"     (colourful symbolist / impressionist art) lib color
            "figure"    (classical paintings with one figure)     lib figure
Backgrounds are picked least-recently-used first (bg/<lib>/used.json)."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
PAGES = {
    "behavior": dict(brand="THE BEHAVIOR FILE", accent=(214, 178, 110), text=(242, 234, 216), default="painting"),
    "dream": dict(brand="THE DREAM FILE", accent=(246, 214, 140), text=(240, 236, 252), default="landscape"),
}
STYLES = {
    "painting": dict(lib="behavior", layout="bleed", dark=0.60, ybias=0.0, yoff=170),
    "statue": dict(lib="statue", layout="top"),
    "engraving": dict(lib="engraving", layout="paper"),
    "landscape": dict(lib="dream", layout="bleed", dark=0.58, ybias=0.3, yoff=-40),
    "color": dict(lib="color", layout="bleed", dark=0.60, ybias=0.1, yoff=240),
    "figure": dict(lib="figure", layout="bleed", dark=0.58, ybias=0.0, yoff=240),
}
PAPER, INK, RED, FOOT_INK = (236, 228, 208), (34, 28, 22), (140, 52, 38), (110, 100, 88)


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


def top_bg(src):
    """Sculpture photo across the top, fading into black. Returns (image, first y free for text)."""
    s = src.resize((W, int(src.height * W / src.width)), Image.LANCZOS)
    s = ImageEnhance.Brightness(s).enhance(0.78)
    hh = min(s.height, 1180)
    im = Image.new("RGB", (W, H), (8, 8, 9))
    im.paste(s.crop((0, 0, W, hh)), (0, 0))
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    f0, f1 = hh - 380, hh
    for y in range(H):
        a = 0 if y < f0 else min(255, int((y - f0) / (f1 - f0) * 255))
        if y < 260:
            a = max(a, int((260 - y) / 260 * 150))
        d.line([(0, y), (W, y)], fill=a)
    return Image.composite(Image.new("RGB", (W, H), (8, 8, 9)), im, m), hh - 150


def paper_bg(src):
    """Etching tinted to the paper colour, placed on cream paper. Returns (image, first y free for text)."""
    im = Image.new("RGB", (W, H), PAPER)
    s = ImageOps.colorize(ImageOps.autocontrast(ImageOps.grayscale(src), cutoff=1), (30, 24, 18), PAPER)
    bw, bh = 860, 800
    r = max(bw / s.width, bh / s.height) if s.height / s.width < 1.25 else bw / s.width
    s = s.resize((int(s.width * r) + 1, int(s.height * r) + 1), Image.LANCZOS)
    x = (s.width - bw) // 2
    s = s.crop((x, 0, x + bw, min(s.height, bh)))
    im.paste(s, ((W - bw) // 2, 240))
    ImageDraw.Draw(im).rectangle([(W - bw) // 2, 240, (W + bw) // 2, 240 + s.height], outline=(150, 138, 118), width=2)
    return im, 240 + s.height + 40


def draw_text(im, cfg, sl, top, bottom, center, stroke, col_text, col_acc, col_foot, foot_y, sizes, yoff=0):
    d = ImageDraw.Draw(im)
    num, head, body, foot = str(sl.get("num", "") or ""), sl["head"], sl.get("body", ""), sl.get("foot", "")
    sw = 5 if stroke else 0
    d.text((W / 2, 170), cfg["brand"], font=serif(30, False), fill=col_acc, anchor="mm",
           stroke_width=3 if stroke else 0, stroke_fill=(0, 0, 0))
    hs, bs, ns = sizes[1] if sl.get("big") else sizes[0]
    while True:
        fh, fb = serif(hs), serif(bs, False)
        lh, lb = wrap(d, head, fh, 900), wrap(d, body, fb, 900) if body else []
        gh, gb = int(hs * 1.28), int(bs * 1.3)
        nh = int(ns * 1.4) if num else 0
        h = nh + len(lh) * gh + (36 if body else 0) + len(lb) * gb
        if h <= bottom - top or hs <= 44:
            break
        hs -= 4
        bs -= 2
        ns -= 6
    y = (top + bottom - h) // 2 + yoff if center else top
    y = max(top, min(y, bottom - h))
    if num:
        d.text((W / 2, y), num, font=serif(ns), fill=col_acc, anchor="mt", stroke_width=sw, stroke_fill=(0, 0, 0))
        y += nh
    for l in lh:
        d.text((W / 2, y), l, font=fh, fill=col_text, anchor="mt", stroke_width=sw, stroke_fill=(0, 0, 0))
        y += gh
    y += 36
    for l in lb:
        d.text((W / 2, y), l, font=fb, fill=col_text, anchor="mt", stroke_width=sw, stroke_fill=(0, 0, 0))
        y += gb
    if foot:
        d.text((W / 2, foot_y), foot, font=serif(34, False), fill=col_foot, anchor="mm",
               stroke_width=3 if stroke else 0, stroke_fill=(0, 0, 0))


def frame(src, page, style, sl, out):
    cfg, st = PAGES[page], STYLES[style]
    if st["layout"] == "bleed":
        im = cover(src, st["dark"], st["ybias"])
        draw_text(im, cfg, sl, 260, H - 400, True, True, cfg["text"], cfg["accent"], (215, 208, 194), H - 330,
                  ((70, 46, 116), (84, 48, 116)), st["yoff"])
    elif st["layout"] == "top":
        im, t = top_bg(src)
        draw_text(im, cfg, sl, t, H - 300, True, True, cfg["text"], cfg["accent"], (190, 184, 170), H - 230,
                  ((64, 42, 100), (72, 44, 100)))
    else:
        im, t = paper_bg(src)
        draw_text(im, cfg, sl, t, H - 290, True, False, INK, RED, FOOT_INK, H - 220,
                  ((60, 40, 92), (68, 42, 92)))
    im.save(out, quality=90)


def pick_bg(lib, n):
    d = os.path.join(HERE, "bg", lib)
    ids = [x["id"] for x in json.load(open(os.path.join(d, "index.json")))]
    up = os.path.join(d, "used.json")
    used = json.load(open(up)) if os.path.exists(up) else []
    order = [i for i in ids if i not in used] + [i for i in used if i in ids]   # never-used first, then oldest-used
    chosen = order[:n]
    json.dump([i for i in used if i not in chosen] + chosen, open(up, "w"))
    return chosen


def render(spec_path):
    spec = json.load(open(spec_path))
    page = spec["page"]
    style = spec.get("style") or PAGES[page]["default"]
    lib = STYLES[style]["lib"]
    n = len(spec["slides"])
    bgs = spec.get("bg") or pick_bg(lib, n)
    spec["bg"], spec["style"] = bgs, style
    json.dump(spec, open(spec_path, "w"), ensure_ascii=False, indent=1)
    outdir = os.path.join(HERE, "out", page, spec["id"])
    os.makedirs(outdir, exist_ok=True)
    files = []
    for i, sl in enumerate(spec["slides"]):
        src = Image.open(os.path.join(HERE, "bg", lib, f"{bgs[i % len(bgs)]}.jpg")).convert("RGB")
        out = os.path.join(outdir, f"{i + 1}.jpg")
        frame(src, page, style, sl, out)
        files.append(os.path.relpath(out, HERE))
    print(json.dumps(files))
    return files


if __name__ == "__main__":
    render(sys.argv[1])
