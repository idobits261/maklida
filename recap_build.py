#!/usr/bin/env python3
"""Recap experiments (drafts, not part of the daily run).

  python3 recap_build.py voice    videos/recap01_voice.mp4     narration over the chat
  python3 recap_build.py notes    videos/recap01_notes.mp4     Noa's note to herself
  python3 recap_build.py carousel videos/recap01_carousel      5 still frames (png)

Reuses render.py for the chat screen and the sound bed. The narration voice comes from
edge-tts (he-IL); it is a draft voice, replace with a recording before publishing if wanted.
"""
import sys, ssl, asyncio, subprocess, shutil, wave, html
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
import render

FPS, W, H = render.FPS, 1080, 1920
SERIES = "נשלח בטעות"
OMER = dict(chat="עומר ❤️", avatar="ע", color="#5b7a99")
SHIRAN = dict(chat="שירן", avatar="ש", color="#a8617a")


def shots(pages, work, size=(W, H), ext="jpg"):
    work.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
        pg = br.new_page(viewport={"width": size[0], "height": size[1]})
        for i, h in enumerate(pages):
            pg.set_content(h)
            pg.evaluate("document.fonts.ready")
            if ext == "jpg":
                pg.screenshot(path=str(work / f"{i:04d}.jpg"), type="jpeg", quality=92)
            else:
                pg.screenshot(path=str(work / f"{i:02d}.png"), type="png")
        br.close()


def encode(states, out, voice=None, bed=1.0):
    """states: [(html, seconds, sound)]. voice: [(start_seconds, wav_path)] mixed over the bed."""
    work = out.parent / (out.stem + "_work")
    shutil.rmtree(work, ignore_errors=True)
    shots([s[0] for s in states], work)
    q = [(None, max(1, round(d * FPS)) / FPS, x) for _, d, x in states]
    lines = []
    for i, (_, d, _) in enumerate(q):
        lines += [f"file '{i:04d}.jpg'", f"duration {d:.5f}"]
    lines.append(f"file '{len(q) - 1:04d}.jpg'")
    (work / "list.txt").write_text("\n".join(lines))
    wav = work / "a.wav"
    total = render.synth_audio(q, wav)
    if voice:
        with wave.open(str(wav)) as w:
            sr = w.getframerate()
            a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32767 * bed
        for at, path in voice:
            with wave.open(str(path)) as w:
                v = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32767
            i = int(at * sr)
            v = v[: max(0, len(a) - i)]
            a[i:i + len(v)] += v * 0.9
        a = np.tanh(a)
        with wave.open(str(wav), "w") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
            w.writeframes((a * 32767 * 0.95).astype("<i2").tobytes())
    tmp = out.with_name(out.stem + ".tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"), "-i", str(wav),
                    "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                    "-c:a", "aac", "-b:a", "128k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(tmp)], check=True)
    tmp.rename(out)
    print("ok", out, "sec", round(total, 1))


def card(title):
    return render.page_html({"kind": "card", "title": title, "sub": SERIES})


# ---------------------------------------------------------------- voice
def tts(text, path, voice="he-IL-HilaNeural", rate="+6%"):
    import edge_tts, edge_tts.communicate as c
    c.SSL_CTX = ssl.create_default_context(cafile="/root/.ccr/ca-bundle.crt") if Path("/root/.ccr/ca-bundle.crt").exists() else c.SSL_CTX
    mp3 = path.with_suffix(".mp3")
    asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(mp3)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", "44100",
                    "-af", "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
                    str(path)], check=True)
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def build_voice(out):
    render.META.update(series=SERIES, episode="תקציר", format=2, hook="", label="הסיפור עד עכשיו")

    def chat(who, clock, msgs):
        return render.page_html(dict(who, kind="chat", clock=clock, typing=False, draft=None, hook=None,
                                     msgs=[dict(m, t=clock) for m in msgs]))
    T, M = "them", "me"
    oops = {"from": T, "text": "אני כבר מתגעגע. אותו חדר כמו בפעם שעברה?"}
    # (narration, [(share of the line, screen, sound)])
    beats = [
        ("נועה קיבלה הודעה מבעלה. היא לא נועדה לה.",
         [(1.0, chat(OMER, "22:31", [oops]), "in")],
         (chat(OMER, "22:31", [dict(oops, deleted=True)]), 1.0)),
        ("היא לא אמרה לו שראתה. היא התחילה לאסוף הוכחות.",
         [(1.0, chat(SHIRAN, "22:36", [{"from": M, "text": "הוא חושב שלא ראיתי. שימשיך לחשוב"}]), "out")], None),
        ("החברה הכי טובה שלה ראתה אותו במלון, ושתקה שבועיים.",
         [(1.0, chat(SHIRAN, "22:44", [{"from": T, "text": "הוא החזיק מפתח של חדר, נועה"}]), "in")], None),
        ("הוא עוקב אחרי המיקום שלה, ומשקר לה שהוא בבית.",
         [(0.45, chat(OMER, "22:30", [{"from": M, "text": "אתה בבית?"}]), "out"),
          (0.55, chat(OMER, "22:30", [{"from": M, "text": "אתה בבית?"}, {"from": T, "text": "ברור. על הספה, מחכה לך"}]), "in")], None),
        ("ועכשיו, הוא עומד מחוץ לדלת של החברה שלה.",
         [(0.5, chat(SHIRAN, "22:41", [{"from": T, "text": "נועה. מישהו דופק לי בדלת"}]), "in"),
          (0.5, chat(SHIRAN, "22:41", [{"from": T, "text": "נועה. מישהו דופק לי בדלת"}, {"from": T, "text": "זה עומר"}]), "in")], None),
    ]
    work = out.parent / (out.stem + "_voice"); work.mkdir(parents=True, exist_ok=True)
    states, voice, at = [], [], 0.3
    states.append((beats[0][1][0][1], 0.3, None))
    for i, (text, screens, after) in enumerate(beats):
        L = tts(text, work / f"{i}.wav")
        voice.append((at, work / f"{i}.wav"))
        for share, h, snd in screens:
            states.append((h, L * share, snd))
        gap = 0.45
        if after:
            states.append((after[0], after[1], None)); gap = after[1]
        else:
            states[-1] = (states[-1][0], states[-1][1] + gap, states[-1][2])
        at += L + gap
    last = [{"from": "them", "text": "נועה. מישהו דופק לי בדלת"}, {"from": "them", "text": "זה עומר"}, {"from": "them", "text": "נועה. הדלת נפתחת"}]
    states.append((chat(SHIRAN, "22:41", last), 3.2, "sting"))
    states.append((card("פרק חדש כל יום"), 1.0, None))
    encode(states, out, voice=voice, bed=0.5)
    (out.with_suffix(".txt")).write_text("\n".join(b[0] for b in beats), encoding="utf-8")


# ---------------------------------------------------------------- notes
NOTE_CSS = render._FACES + """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;background:#000;font-family:HeeboHe,HeeboLa,sans-serif;color:#f2f2f2;overflow:hidden}
.hl{position:absolute;left:45px;top:266px;width:821px;direction:rtl;text-align:right;padding:0 10px}
.hl span{display:inline-block;font-size:40px;font-weight:700;color:#06231c;background:#3fd0a3;border-radius:14px;padding:2px 20px 4px}
.end{position:absolute;inset:0;background:#000;direction:rtl;display:flex;flex-direction:column;justify-content:center;align-items:flex-start;gap:30px;padding:0 230px 0 70px}
.end span{font-size:60px;font-weight:700;color:#06231c;background:#3fd0a3;border-radius:20px;padding:2px 30px 8px}
.end h1{font-size:88px;line-height:1.15;margin:0;text-wrap:balance}
.end p{font-size:44px;color:#9fb0b9;margin:0}
.note{position:absolute;left:45px;top:350px;width:821px;height:1150px;background:#1c1c1e;border-radius:34px;direction:rtl;overflow:hidden}
.top{height:92px;display:flex;align-items:center;justify-content:space-between;padding:0 30px;color:#e5b93c;font-size:32px;font-weight:500}
.top .st{direction:ltr;color:#dfe5e8;font-size:26px}
.in{padding:6px 38px}
.d{font-size:24px;color:#8a8a8e;text-align:center;margin-bottom:18px}
h1{font-size:58px;font-weight:700;margin-bottom:22px}
p{font-size:39px;line-height:1.3;margin-bottom:19px;color:#ececec}
p.q{color:#e5b93c}
p.last{font-weight:700;color:#fff}
.cur{display:inline-block;width:4px;height:40px;background:#e5b93c;vertical-align:-7px;margin-inline-start:3px}
"""
NOTE_LINES = [
    ("בעלי שלח לי הודעה בטעות. ומחק.", "", 2.5),
    ("\"אותו חדר כמו בפעם שעברה?\"", "q", 3.0),
    ("לא אמרתי לו שראיתי.", "", 2.5),
    ("החברה הכי טובה שלי ראתה אותו במלון.", "", 2.7),
    ("היא שתקה שבועיים.", "", 2.5),
    ("הוא עוקב אחרי המיקום שלי.", "", 2.5),
    ("כתב לי שהוא בבית. הבית היה חשוך.", "", 2.9),
    ("עכשיו הוא מחוץ לדלת שלה.", "", 2.7),
    ("והמפתח שלה נעלם מהמגירה שלי.", "last", 3.6),
]


def note_html(done, typing=None, cls=""):
    rows = "".join(f'<p class="{c}">{html.escape(t)}</p>' for t, c in done)
    if typing is not None:
        rows += f'<p class="{cls}">{html.escape(typing)}<span class="cur"></span></p>'
    return (f'<!doctype html><html lang="he"><head><meta charset="utf-8"><style>{NOTE_CSS}</style></head><body>'
            f'<div class="hl"><span>תקציר הפרקים הקודמים</span></div>'
            f'<div class="note"><div class="top"><span>‹ פתקים</span><span class="st">22:42</span></div>'
            f'<div class="in"><div class="d">היום, 22:42</div><h1>מה שאני יודעת</h1>{rows}</div></div></body></html>')


def build_notes(out):
    states, done = [], []
    first = NOTE_LINES[0]                      # first line is on screen from frame one
    done.append((first[0], first[1]))
    states.append((note_html(done), 3.0, "in"))
    for text, cls, hold in NOTE_LINES[1:]:
        steps = max(4, min(len(text), 12))
        for k in range(1, steps + 1):
            cut = -(-len(text) * k // steps)
            states.append((note_html(done, text[:cut], cls), 2 / FPS, "key"))
        done.append((text, cls))
        states.append((note_html(done), hold, "sting" if cls == "last" else None))
    end = (f'<!doctype html><html lang="he"><head><meta charset="utf-8"><style>{NOTE_CSS}</style></head><body><div class="end">'
           f'<span>תקציר הפרקים הקודמים</span><h1>מה שנועה יודעת על בעלה</h1><p>פרק חדש כל יום · {SERIES}</p></div></body></html>')
    states.append((end, 1.0, None))
    encode(states, out)


# ---------------------------------------------------------------- carousel
CAR_CSS = render._FACES + """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;background:#0a0f12;font-family:HeeboHe,HeeboLa,'Noto Color Emoji',sans-serif;color:#fff;overflow:hidden;direction:rtl}
.w{position:absolute;left:70px;right:70px;top:330px;bottom:420px;display:flex;flex-direction:column;justify-content:center;gap:54px}
small{font-size:34px;font-weight:500;color:#3fd0a3}
h1{font-size:92px;line-height:1.14;font-weight:700;text-wrap:balance}
.c{display:flex;flex-direction:column;gap:16px;margin-top:10px}
.who{font-size:30px;color:#8fa3ad}
.b{max-width:88%;padding:22px 30px;border-radius:30px;font-size:50px;line-height:1.3}
.b.them{align-self:flex-start;background:#212e36;border-start-start-radius:8px}
.b.me{align-self:flex-end;background:#0f5a4a;border-start-end-radius:8px}
.who.me{align-self:flex-end}
.f{position:absolute;left:70px;right:70px;bottom:330px;display:flex;justify-content:space-between;align-items:center;font-size:32px;color:#8fa3ad}
.dots{display:flex;gap:12px}.dots i{width:14px;height:14px;border-radius:50%;background:#33434c}.dots i.on{background:#3fd0a3}
"""
SLIDES = [
    ("בעלה שלח לה הודעה. היא לא נועדה לה.", [("them", "עומר, בעלה", "אני כבר מתגעגע. אותו חדר כמו בפעם שעברה?")]),
    ("היא לא אמרה לו שראתה.", [("me", "נועה", "הוא חושב שלא ראיתי. שימשיך לחשוב")]),
    ("החברה הכי טובה שלה ראתה אותו במלון. ושתקה.", [("them", "שירן, החברה", "הוא החזיק מפתח של חדר, נועה")]),
    ("הוא כתב שהוא בבית. הבית היה חשוך.", [("me", "נועה", "אתה בבית?"), ("them", "עומר", "ברור. על הספה, מחכה לך")]),
    ("עכשיו הוא מחוץ לדלת של החברה.", [("them", "שירן", "נועה. הדלת נפתחת")]),
]


def build_carousel(outdir):
    pages = []
    for i, (title, msgs) in enumerate(SLIDES):
        rows = "".join(f'<span class="who {f}">{html.escape(w)}</span><div class="b {f}">{html.escape(t)}</div>' for f, w, t in msgs)
        dots = "".join(f'<i class="{"on" if j == i else ""}"></i>' for j in range(len(SLIDES)))
        foot = "פרק חדש כל יום" if i == len(SLIDES) - 1 else "המשך ›"
        pages.append(f'<!doctype html><html lang="he"><head><meta charset="utf-8"><style>{CAR_CSS}</style></head><body>'
                     f'<div class="w"><small>{SERIES} · הסיפור עד עכשיו</small><h1>{html.escape(title)}</h1><div class="c">{rows}</div></div>'
                     f'<div class="f"><span>{foot}</span><span class="dots">{dots}</span></div></body></html>')
    shutil.rmtree(outdir, ignore_errors=True)
    shots(pages, outdir, ext="png")
    print("ok", outdir, len(pages), "slides")


if __name__ == "__main__":
    kind, out = sys.argv[1], Path(sys.argv[2])
    {"voice": build_voice, "notes": build_notes, "carousel": build_carousel}[kind](out)
