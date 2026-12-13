#!/usr/bin/env python3
"""Chat-story renderer: episode JSON -> vertical 1080x1920 mp4.

Usage: python3 render.py episodes/s01e01.json out/s01e01.mp4 [--preview N,N,N]
Each visual state is drawn once as a still (headless Chrome), then all stills are
encoded in one ffmpeg pass; audio (message pops + low pad) is synthesized here.
"""
import json, sys, os, html, math, subprocess, wave, struct, shutil
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

WIDE = "--wide" in sys.argv   # 16:9 version for regular (non-Shorts) YouTube videos
W, H, FPS = (1920, 1080, 30) if WIDE else (1080, 1920, 30)
META = {}
STEP = 2 / FPS  # one typing step = 2 frames
ROOT = Path(__file__).parent
FONT = ROOT / "fonts"

import base64
def _b64(name):
    return base64.b64encode((FONT / name).read_bytes()).decode()
_FACES = "".join(
    "@font-face{font-family:%s;font-weight:%d;src:url(data:font/woff2;base64,%s) format('woff2')}" % (fam, w, _b64("heebo-%s-%d-normal.woff2" % (sub, w)))
    for fam, sub in (("HeeboHe", "hebrew"), ("HeeboLa", "latin")) for w in (400, 500, 700))
CSS = _FACES + """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;background:#000;font-family:HeeboHe,HeeboLa,'Noto Color Emoji',sans-serif;color:#e7ecef;overflow:hidden}
.phone{position:absolute;left:50px;top:250px;width:1080px;height:1671px;transform-origin:top left;transform:scale(.778);border-radius:44px;overflow:hidden;background:#0c1317;display:flex;flex-direction:column;direction:rtl}
.status{height:74px;display:flex;align-items:center;justify-content:space-between;padding:0 44px;font-size:32px;font-weight:500;color:#dfe5e8;direction:ltr}
.status .r{display:flex;gap:14px;align-items:center}
.bars{display:flex;gap:4px;align-items:flex-end;height:26px}.bars i{width:7px;background:#dfe5e8;border-radius:2px}
.batt{width:52px;height:26px;border:3px solid #dfe5e8;border-radius:7px;padding:2px}.batt i{display:block;height:100%%;width:62%%;background:#dfe5e8;border-radius:3px}
.head{height:150px;background:#1b262d;display:flex;align-items:center;gap:26px;padding:0 34px}
.back{font-size:58px;color:#9fb0b9;line-height:1;margin-top:-6px}
.av{width:96px;height:96px;border-radius:50%%;display:flex;align-items:center;justify-content:center;font-size:48px;font-weight:700;color:#fff}
.who{flex:1}.who b{display:block;font-size:44px;font-weight:500}.who span{font-size:30px;color:#8fa3ad}.who span.t{color:#3fd0a3}
.msgs{flex:1;display:flex;flex-direction:column;justify-content:flex-end;gap:14px;padding:26px 30px 24px;overflow:hidden;
 background:#0c1317}
.b{max-width:80%%;padding:18px 26px 14px;border-radius:26px;font-size:46px;line-height:1.32;position:relative}
.b.them{align-self:flex-start;background:#212e36;border-start-start-radius:6px}
.b.me{align-self:flex-end;background:#0f5a4a;border-start-end-radius:6px}
.b .m{display:block;font-size:25px;color:#9db0b8;margin-top:4px;direction:ltr;text-align:left}
.b.me .m{color:#a9d6c9}.b.me .m:after{content:' ✓✓';color:#63c7f2;font-size:24px}
.b.del{font-style:italic;color:#8fa3ad}.b.del .x{font-style:normal;margin-inline-end:10px;opacity:.8}
.gap{height:26px}
.bar{min-height:126px;display:flex;align-items:flex-end;gap:20px;padding:8px 26px 22px}
.inp{flex:1;min-height:92px;border-radius:46px;background:#1f2b32;padding:19px 36px;font-size:40px;line-height:1.35;color:#7f929c}
.inp.on{color:#e7ecef}.cur{display:inline-block;width:4px;height:44px;background:#14a37f;vertical-align:-8px;margin-inline-start:4px}
.mic{width:92px;height:92px;border-radius:50%%;background:#14a37f;display:flex;align-items:center;justify-content:center}
.mic i{width:0;height:0;border-top:17px solid transparent;border-bottom:17px solid transparent;border-right:28px solid #fff;margin-right:6px}
.card{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:34px;background:#000;direction:rtl;text-align:center}
.card h1{font-size:120px;font-weight:700;letter-spacing:-1px}.card p{font-size:52px;color:#9fb0b9}.card .ln{width:120px;height:6px;background:#14a37f;border-radius:3px}
""".replace("%%","%")
CSS += """
/* Cover-safe layout (Ido, 6.12.2026): every frame works as a thumbnail. Profile grids crop ~240px off the top,
   so the header starts below that; the episode number is a big pill; the phone's bottom edge stays where it was. */
.hl{position:absolute;left:45px;top:262px;width:821px;height:200px;display:flex;flex-direction:column;justify-content:center;align-items:flex-start;gap:12px;direction:rtl;text-align:right;padding:0 10px}
.hl small{font-size:40px;font-weight:700;color:#06231c;background:#3fd0a3;border-radius:14px;padding:2px 20px 4px}
.hl b{font-size:48px;font-weight:700;line-height:1.16;color:#fff;text-wrap:balance}
body.f2 .phone{left:45px;top:474px;height:1447px;transform:scale(.76)}
.card.c2{align-items:flex-start;justify-content:center;text-align:right;padding:0 230px 0 70px;gap:30px}
.card.c2 small{font-size:64px;font-weight:700;color:#06231c;background:#3fd0a3;border-radius:20px;padding:2px 30px 8px}
.card.c2 h1{font-size:84px;line-height:1.15;letter-spacing:0;text-wrap:balance}
.card.c2 p{font-size:44px;color:#9fb0b9}
"""
CSS += """
/* Openings test (Ido, 8.12.2026): "end" = strongest line alone, clock runs back, then the chat. Screenshot bubbles ("shot"). */
.solo{position:absolute;left:0;top:0;width:1080px;height:1920px;background:#000;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:48px;direction:rtl;padding-bottom:120px}
.solo .fr{font-size:44px;color:#8fa3ad}
.solo .bb{width:960px;background:#212e36;border-radius:52px;border-start-start-radius:10px;padding:52px 56px;font-size:108px;font-weight:700;line-height:1.2;text-align:right}
.rew{position:absolute;left:0;top:0;width:1080px;height:1920px;background:#000;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;direction:rtl;padding-bottom:120px}
.rew h1{font-size:112px;font-weight:700}.rew p{font-size:190px;font-weight:500;color:#3fd0a3;direction:ltr;letter-spacing:-2px}
.b.shot{padding:12px 12px 10px;width:74%}
/* Lock-screen opening (Ido, 8.12.2026): full screen, no tag or hook; vibrate, notification drops in, tap, chat opens */
.lks{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 18%,#2a3d48 0%,#0d161b 55%,#05090b 100%);direction:rtl;display:flex;flex-direction:column;align-items:center}
.lks .st{width:100%;height:92px;display:flex;align-items:flex-end;justify-content:flex-end;padding:0 56px 14px;gap:14px;direction:ltr}
.lks .big{font-size:250px;font-weight:400;margin-top:170px;letter-spacing:-4px;direction:ltr;line-height:1;color:#e9edef}
.lks .lk{font-size:50px;margin-top:150px}
.lks .hint{position:absolute;bottom:60px;width:380px;height:10px;border-radius:5px;background:#e9edef;opacity:.8}
.lks .rnd{position:absolute;bottom:130px;width:120px;height:120px;border-radius:50%;background:rgba(255,255,255,.12)}
.lks .nt{position:absolute;top:780px;left:40px;width:1000px;background:rgba(48,62,70,.96);border-radius:44px;padding:32px 40px 36px;text-align:right;box-shadow:0 20px 60px rgba(0,0,0,.5);color:#e9edef}
.lks .nt .a{display:flex;justify-content:space-between;font-size:34px;color:#aebac1;margin-bottom:14px}
.lks .nt .a span:first-child{color:#25d366;font-weight:500}
.lks .nt b{display:block;font-size:48px;margin-bottom:8px}.lks .nt p{font-size:54px;line-height:1.28}
.lks .dot{position:absolute;left:465px;top:880px;width:150px;height:150px;border-radius:50%;background:rgba(255,255,255,.28);border:5px solid rgba(255,255,255,.6)}
.sh{border-radius:18px;overflow:hidden;background:#0a1014;border:2px solid #2c3a43}
.sh .hd{display:flex;align-items:center;gap:16px;padding:14px 18px;background:#1b262d;font-size:34px;font-weight:500}
.sh .hd i{width:56px;height:56px;border-radius:50%;background:#5b7a99;display:flex;align-items:center;justify-content:center;font-style:normal;font-size:30px;font-weight:700}
.sh .bd{padding:70px 16px 22px;display:flex;flex-direction:column}
.sh .bd span{align-self:flex-start;max-width:92%;background:#212e36;border-radius:20px;border-start-start-radius:5px;padding:12px 18px 8px;font-size:38px;line-height:1.3}
.sh .bd small{display:block;font-size:22px;color:#9db0b8;direction:ltr;text-align:left;margin-top:2px}
.sh.tr{background:#f4f6f8;color:#16212b;border-color:#f4f6f8;padding:26px 28px 24px;text-align:center}
.sh.tr .ok{width:70px;height:70px;border-radius:50%;background:#1f9d6b;color:#fff;font-size:44px;line-height:70px;margin:0 auto 10px}
.sh.tr b{display:block;font-size:36px}.sh.tr .am{font-size:66px;font-weight:700;margin:6px 0 12px;direction:ltr}
.sh.tr .rw{display:flex;justify-content:space-between;font-size:32px;padding:10px 0;border-top:2px solid #dde3e8}.sh.tr .rw span:first-child{color:#6b7a86}
"""
if WIDE:
    CSS += """
html,body{width:1920px;height:1080px;background:radial-gradient(ellipse at 50% 40%,#12211f 0%,#060a0c 60%,#000 100%)}
.hl{display:none}
body.f2 .phone,.phone{left:50%;top:0;height:1500px;border-radius:0;transform-origin:top center;transform:translateX(-50%) scale(.72) !important;box-shadow:0 0 120px rgba(0,0,0,.8)}
.card{background:#000}
.side{position:absolute;top:0;height:1080px;width:571px;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:22px;direction:rtl;text-align:center}
.side.r{right:0}.side.l{left:0}
.side h2{font-size:64px;font-weight:700}.side p{font-size:36px;color:#9fb0b9}.side .ln{width:80px;height:5px;background:#14a37f;border-radius:3px}
.side .brand{font-size:44px;font-weight:500;color:#3fd0a3}
"""


def esc(s):
    return html.escape(s)


def shot_html(sh):
    if sh.get("kind") == "transfer":
        return (f'<div class="sh tr"><div class="ok">✓</div><b>ההעברה בוצעה</b><div class="am">{esc(sh["amount"])}</div>'
                f'<div class="rw"><span>לחשבון</span><span style="direction:ltr">····{esc(sh["account"])}</span></div>'
                f'<div class="rw"><span>שם המוטב</span><span>{esc(sh["name"])}</span></div></div>')
    return (f'<div class="sh"><div class="hd"><i>{esc(sh["name"][0])}</i>{esc(sh["name"])}</div>'
            f'<div class="bd"><span>{esc(sh["text"])}<small>{esc(sh["time"])}</small></span></div></div>')


def page_html(st):
    if st["kind"] == "card" and META.get("format") == 2 and not WIDE:   # end card doubles as the cover: episode number + hook
        big = META.get("question") or META.get("hook") or ""   # from episode 13: the debate question closes the episode (Ido, 7.12.2026)
        body = f'<div class="card c2"><small>פרק {META["episode"]}</small><h1>{esc(big)}</h1><p>{esc(st["title"])} · {esc(st["sub"])}</p></div>'
    elif st["kind"] == "lock":
        sh = st.get("shake", 0)
        nt = ""
        if st.get("note") is not None:
            nt = (f'<div class="nt" style="transform:translateY({st["note"]}px) scale({0.96 if st.get("tap") else 1});opacity:{1 if st["note"] == 0 else 0.6}">'
                  f'<div class="a"><span>הודעה חדשה</span><span>עכשיו</span></div><b>{esc(st["who"])}</b><p>{esc(st["text"])}</p></div>')
        dot = '<div class="dot"></div>' if st.get("tap") else ""
        body = (f'<div class="lks" style="transform:translateX({sh}px)"><div class="st"><span class="bars"><i style="height:9px"></i><i style="height:14px"></i><i style="height:20px"></i><i style="height:26px"></i></span><span class="batt"><i></i></span></div>'
                f'<div class="big">{esc(st["clock"])}</div><div class="lk">🔒</div>{nt}'
                f'<div class="rnd" style="left:70px"></div><div class="rnd" style="right:70px"></div><div class="hint"></div>{dot}</div>')
    elif st["kind"] in ("solo", "rew"):
        hl = ""   # clean opening: nothing but the line (Ido, 8.12.2026); tag and hook come back with the chat
        if st["kind"] == "solo":
            body = hl + f'<div class="solo"><div class="fr">{esc(st["who"])}</div><div class="bb" style="transform:scale({st["scale"]})">{esc(st["text"])}</div></div>'
        else:
            body = hl + f'<div class="rew"><h1>{esc(st["label"])}</h1><p>{esc(st["clock"])}</p></div>'
    elif st["kind"] == "card":
        body = f'<div class="card"><h1>{esc(st["title"])}</h1><div class="ln"></div><p>{esc(st["sub"])}</p></div>'
    else:
        rows = []
        for m in st["msgs"]:
            if m.get("gap"):
                rows.append('<div class="gap"></div>')
                continue
            if m.get("deleted"):
                rows.append(f'<div class="b {m["from"]} del"><span class="x">⊘</span>הודעה זו נמחקה<span class="m">{m["t"]}</span></div>')
            elif m.get("shot"):
                rows.append(f'<div class="b {m["from"]} shot">{shot_html(m["shot"])}<span class="m">{m["t"]}</span></div>')
            else:
                rows.append(f'<div class="b {m["from"]}">{esc(m["text"])}<span class="m">{m["t"]}</span></div>')
        sub = '<span class="t">מקליד/ה…</span>' if st["typing"] else '<span>מחובר/ת</span>'
        draft = st.get("draft")
        inp = f'<div class="inp on">{esc(draft)}<span class="cur"></span></div>' if draft else '<div class="inp">הודעה</div>'
        side = ""
        if WIDE:
            side = (f'<div class="side r"><h2>{esc(META["series"])}</h2><div class="ln"></div><p>פרק {META["episode"]}</p></div>'
                    f'<div class="side l"><div class="brand">מקליד/ה…</div><p>פרק חדש כל יום</p></div>')
        if META.get("format") == 2 and not WIDE:
            hk = META.get("hook") or ""
            if st.get("hookn") is not None:   # first-person opening: the hook appears word by word (openings test, 10.12.2026)
                ws = hk.split(" ")
                hk_html = " ".join(esc(w) if k < st["hookn"] else f'<span style="visibility:hidden">{esc(w)}</span>' for k, w in enumerate(ws))
            else:
                hk_html = esc(hk)
            side = f'<div class="hl"><small>פרק {META["episode"]}</small><b>{hk_html}</b></div>'
        body = side + f'''<div class="phone">
<div class="status"><span>{st["clock"]}</span><span class="r"><span class="bars"><i style="height:9px"></i><i style="height:14px"></i><i style="height:20px"></i><i style="height:26px"></i></span><span class="batt"><i></i></span></span></div>
<div class="head"><span class="back">›</span><div class="av" style="background:{st["color"]}">{esc(st["avatar"])}</div><div class="who"><b>{esc(st["chat"])}</b>{sub}</div></div>
<div class="msgs">{"".join(rows)}</div>
<div class="bar">{inp}<div class="mic"><i></i></div></div></div>'''
    return f'<!doctype html><html lang="he"><head><meta charset="utf-8"><style>{CSS}</style></head><body class="{'f2' if META.get('format') == 2 else ''}">{body}</body></html>'


def read_time(text, hold=None):
    if hold:
        return hold
    return max(1.1, min(2.8, 0.75 + 0.055 * len(text)))


def build_states(ep):
    """Flatten the episode into (state, duration, sound) steps."""
    S = []
    f2 = ep.get("format") == 2   # format 2: no opening card, hook message on screen from the first frame
    if not f2:
        S.append(({"kind": "card", "title": ep["series"], "sub": f'פרק {ep["episode"]}'}, 2.0, None))
    co = ep.get("cold_open") if ep.get("opening") == "end" else None
    if co:   # the strongest line alone, then the clock runs back to where the episode starts
        for k, z in enumerate((1.05, 1.03, 1.015, 1.005)):
            S.append(({"kind": "solo", "text": co["text"], "who": co["who"], "scale": z}, STEP, "boom" if k == 0 else None))
        S.append(({"kind": "solo", "text": co["text"], "who": co["who"], "scale": 1}, co.get("hold", 1.6), None))
        h0, m0 = map(int, co["from"].split(":")); h1, m1 = map(int, co["to"].split(":"))
        a, b = h0 * 60 + m0, h1 * 60 + m1
        mins = list(range(a, b - 1, -1)) if a - b <= 6 else [round(a - (a - b) * i / 6) for i in range(7)]
        rw = co.get("rewind")   # short clock (Ido, 9.12.2026): whole rewind in about rw seconds, three ticks
        if rw:
            mins = [a, (a + b) // 2, b] if a - b >= 2 else [a, b]
        for k, mm in enumerate(mins):
            last = k == len(mins) - 1
            d = rw / len(mins) if rw else (0.5 if last else (0.4 if k == 0 else 0.26))
            S.append(({"kind": "rew", "label": co["label"], "clock": f"{mm // 60:02d}:{mm % 60:02d}"}, d, "tick"))
    if ep.get("opening") == "lock":   # lock screen: vibrate, the pre message drops in as a notification, tap, chat opens
        sc0 = ep["scenes"][0]; pre = next(e for e in sc0["events"] if e.get("pre"))
        L = dict(kind="lock", clock=sc0["clock"], who=sc0["chat"], text=pre["text"])
        S.append((dict(L, note=None), 0.3, "lockbuzz"))
        for k, (y, sh) in enumerate(((-260, 6), (-90, -6), (0, 5))):
            S.append((dict(L, note=y, shake=sh), STEP, None))
        S.append((dict(L, note=0, shake=-4), STEP, None))
        S.append((dict(L, note=0), 1.25, None))
        S.append((dict(L, note=0, tap=True), 0.22, "tap"))
    for si, sc in enumerate(ep["scenes"]):
        base = dict(kind="chat", chat=sc["chat"], avatar=sc["avatar"], color=sc["color"])
        clock = sc["clock"]
        msgs = []

        def st(typing=False, draft=None):
            return dict(base, clock=clock, typing=typing, draft=draft, msgs=[dict(m) for m in msgs])

        evs = list(sc["events"])
        while evs and evs[0].get("pre"):          # messages already on screen when the scene opens
            e = evs.pop(0)
            msgs.append({"from": e["from"], "text": e["text"], "t": clock, "id": e.get("id")})
        if msgs:
            lk = ep.get("opening") == "lock" and si == 0
            if ep.get("opening") == "first" and si == 0 and ep.get("hook"):   # hook in Noa's voice, word by word above the chat
                nw = len(ep["hook"].split(" "))
                for k in range(1, nw + 1):
                    S.append((dict(st(), hookn=k), 0.16, "in" if k == 1 else "key"))
                S.append((st(), sc.get("open_hold", 0.7), None))   # reading time after the typed hook (Ido, 13.12.2026)
            else:
                S.append((st(), sc.get("open_hold", 1.5 if ((co or lk) and si == 0) else 2.2), None if lk else ("in" if (f2 and si == 0) else None)))
        else:
            S.append((st(), 0.9, None))
        for ev in evs:
            if "clock" in ev:
                clock = ev["clock"]
                if msgs:
                    msgs.append({"gap": True})
            if "delete" in ev:
                for m in msgs:
                    if m.get("id") == ev["delete"]:
                        m["deleted"] = True
                S.append((st(), ev.get("hold", 1.6), None))
                continue
            if "typing" in ev:
                S.append((st(typing=True), ev["typing"], None))
                continue
            if "from" not in ev:
                S.append((st(), ev.get("pause", 0.8), None))
                continue
            text = ev["text"]
            if ev["from"] == "them":
                if not ev.get("no_typing"):
                    S.append((st(typing=True), 0.9 if ev.get("shot") else max(0.7, min(1.5, 0.45 + 0.028 * len(text))), None))
                msgs.append({"from": "them", "text": text, "t": clock, "id": ev.get("id"), "shot": ev.get("shot")})
                S.append((st(), read_time(text, ev.get("hold")), ev.get("sound", "in")))
            else:
                dur = max(0.6, min(1.9, 0.045 * len(text)))
                steps = max(1, min(len(text), int(dur / STEP)))
                for k in range(1, steps + 1):
                    cut = math.ceil(len(text) * k / steps)
                    S.append((st(draft=text[:cut]), STEP, "key"))
                S.append((st(draft=text), 0.2, None))
                msgs.append({"from": "me", "text": text, "t": clock, "id": ev.get("id")})
                S.append((st(), read_time(text, ev.get("hold")), "out"))
    S.append(({"kind": "card", "title": ep.get("end_card", "הפרק הבא מחר"), "sub": ep["series"]}, (2.4 if ep.get("question") else 1.0) if f2 else 2.6, None))   # 1.0s from episode 8 (Ido, 1.12.2026): end right after the hit
    return S


# Mix levels approved by Ido on 29.11.2026 (relative to the original mix)
FX, KEY, MUS, MUSHI, BEAT = 0.4, 0.35, 1.9, 1.9, 2.6   # message pops, typing clicks, low pad, upper pad layer, heartbeat

def synth_audio(states, path, sr=44100):
    """All sound is synthesized here: message pops, typing clicks, phone buzz, end sting, tension bed."""
    total = sum(d for _, d, _ in states)
    n = int(total * sr) + sr
    t = np.arange(n) / sr
    rng = np.random.default_rng(7)
    a = np.zeros(n)

    def add(at, sig):
        i = int(at * sr)
        if i >= n:
            return
        sig = sig[: n - i]
        a[i:i + len(sig)] += sig

    def tone(f, dur, decay, vol, harm=0.0):
        tt = np.arange(int(dur * sr)) / sr
        s = np.sin(2 * np.pi * f * tt) + harm * np.sin(2 * np.pi * 2 * f * tt)
        return vol * s * np.exp(-tt * decay) * np.minimum(1, tt / 0.004)

    def blip(at, f1, f2, vol):
        L = int(0.16 * sr)
        tt = np.arange(L) / sr
        f = np.linspace(f1, f2, L)
        add(at, vol * np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 26))

    def pop_in(at):
        blip(at, 880, 1320, 0.34 * FX)
        blip(at + 0.09, 1320, 1760, 0.22 * FX)

    def pop_out(at):
        blip(at, 620, 480, 0.2 * FX)

    def click(at, vol):
        L = int(0.012 * sr)
        add(at, vol * rng.standard_normal(L) * np.exp(-np.arange(L) / (0.002 * sr)))

    def buzz(at):     # phone vibrating on a table: two bursts
        for k in (0.0, 0.34):
            tt = np.arange(int(0.24 * sr)) / sr
            body = np.sign(np.sin(2 * np.pi * 155 * tt)) * 0.5 + np.sin(2 * np.pi * 78 * tt)
            rattle = 0.15 * rng.standard_normal(len(tt)) * (np.sin(2 * np.pi * 155 * tt) > 0)
            env = np.minimum(1, tt / 0.015) * np.minimum(1, (0.24 - tt) / 0.03)
            add(at + k, 0.17 * (body + rattle) * env)

    def sting(at):    # riser into a low hit with a dissonant tail
        R = int(1.3 * sr)
        tr = np.arange(R) / sr
        riser = 0.10 * rng.standard_normal(R) * (tr / 1.3) ** 3
        riser = np.convolve(riser, np.ones(24) / 24, mode="same")
        add(max(0, at - 1.3), riser)
        tt = np.arange(int(2.8 * sr)) / sr
        f = 46 + 30 * np.exp(-tt * 9)
        boom = 0.55 * np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 1.6)
        tail = 0.06 * (np.sin(2 * np.pi * 311 * tt) + np.sin(2 * np.pi * 329.6 * tt) + np.sin(2 * np.pi * 466 * tt)) * np.exp(-tt * 1.1)
        add(at, (boom + tail) * np.minimum(1, tt / 0.003))

    # tension bed: low pad + slow heartbeat that gets a little stronger over the episode
    grow = 0.55 + 0.45 * (t / total).clip(0, 1)
    pad = 0.040 * (np.sin(2 * np.pi * 55 * t) + 0.7 * np.sin(2 * np.pi * 82.4 * t + 1.3) + 0.35 * np.sin(2 * np.pi * 110.6 * t)) \
        * (0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t))
    # upper layer so the bed is audible on phone speakers
    hi = 0.040 * (0.55*np.sin(2*np.pi*110*t) + 0.45*np.sin(2*np.pi*164.8*t + 0.7) + 0.30*np.sin(2*np.pi*220*t + 2.1) + 0.16*np.sin(2*np.pi*329.6*t)) * (0.7 + 0.3*np.sin(2*np.pi*0.05*t + 1.0))
    t_open = sum(d for s_, d, _ in states[: next((i for i, x in enumerate(states) if x[0].get("kind") not in ("solo", "rew", "lock")), 0)])
    bed_in = ((t - t_open) / 0.5).clip(0, 1) if t_open else 1.0   # cold open is silent: music and heartbeat start with the chat
    a += (pad * MUS + hi * MUSHI) * grow * bed_in
    beat = t_open
    while beat < total - 1:
        g = 0.5 + 0.5 * beat / total
        for off, v in ((0.0, 0.16 * BEAT), (0.27, 0.11 * BEAT)):
            tt = np.arange(int(0.22 * sr)) / sr
            add(beat + off, v * g * np.sin(2 * np.pi * (58 - 60 * tt) * tt) * np.exp(-tt * 20))
            add(beat + off, v * g * 0.6 * np.sin(2 * np.pi * (124 - 120 * tt) * tt) * np.exp(-tt * 24))
        beat += 1.05

    at = 0.0
    for _, d, snd in states:
        if snd == "key":
            click(at, (0.06 + 0.05 * rng.random()) * KEY)
        elif snd == "out":
            pop_out(at)
        elif snd == "boom":      # cold open hit (openings test, 8.12.2026)
            tt = np.arange(int(1.4 * sr)) / sr      # boom with a ding on top, as in the sample Ido picked (8.12.2026)
            add(at, 0.75 * np.sin(2 * np.pi * (46 + 30 * np.exp(-tt * 9)) * tt) * np.exp(-tt * 3.2))
            add(at + 0.02, tone(880, 0.5, 7, 0.12))
        elif snd == "lockbuzz":  # lock-screen opening: phone vibrates, notification sound
            buzz(at); add(at + 0.04, tone(1175, 0.12, 14, 0.3) * 0.8); add(at + 0.16, tone(1568, 0.4, 9, 0.3) * 0.8)
        elif snd == "tap":
            click(at, 0.25); blip(at + 0.03, 700, 1100, 0.18 * FX)
        elif snd == "tick":      # clock running back
            add(at, tone(1400, 0.07, 60, 0.16)); click(at, 0.12)
        elif snd in ("in", "buzz", "sting"):
            pop_in(at)
            if snd == "sting":
                sting(at)
        at += d
    fade = int(0.5 * sr)
    f_in = int(0.02 * sr) if states and states[0][2] in ("boom", "lockbuzz") else fade   # a cold open starts on the hit
    a[:f_in] *= np.linspace(0, 1, f_in)
    a = a[: int(total * sr)]
    a[-fade:] *= np.linspace(1, 0, fade)
    a = np.tanh(a * 1.15)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((a * 32767 * 0.95).astype("<i2").tobytes())
    return total


def main():
    args = [a for a in sys.argv[1:] if a != "--wide"]
    src, out = Path(args[0]), Path(args[1])
    preview = None
    if "--preview" in sys.argv:
        preview = [int(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]
    ep = json.loads(src.read_text(encoding="utf-8"))
    META.update(series=ep["series"], episode=ep["episode"], format=ep.get("format"), hook=ep.get("hook"), question=ep.get("question"))
    states = build_states(ep)
    work = out.parent / (out.stem + "_work")
    shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True)
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
        pg = br.new_page(viewport={"width": W, "height": H})
        for i, (st, d, _) in enumerate(states):
            if preview is not None and i not in preview:
                continue
            pg.set_content(page_html(st))
            pg.evaluate("document.fonts.ready")
            pg.screenshot(path=str(work / f"{i:04d}.jpg"), type="jpeg", quality=92)
        br.close()
    if preview is not None:
        print("states:", len(states), "total sec:", round(sum(d for _, d, _ in states), 1))
        return
    lst = work / "list.txt"
    lines = []
    for i, (_, d, _) in enumerate(states):
        frames = max(1, round(d * FPS))
        lines += [f"file '{i:04d}.jpg'", f"duration {frames / FPS:.5f}"]
    lines.append(f"file '{len(states) - 1:04d}.jpg'")
    lst.write_text("\n".join(lines))
    wav = work / "a.wav"
    total = synth_audio([(s, max(1, round(d * FPS)) / FPS, x) for s, d, x in states], wav)
    tmp = out.with_name(out.stem + ".tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(wav),
                    "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                    "-c:a", "aac", "-b:a", "128k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(tmp)], check=True)
    tmp.rename(out)
    print("ok", out, "sec", round(total, 1), "states", len(states))


if __name__ == "__main__":
    main()
