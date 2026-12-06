# The Behavior File + The Dream File — daily run

Two faceless TikTok carousel pages (English, US audience). Owner: Ido. Six styles approved by Ido 29-30.11.2026 (see `render.py` docstring) — do not change the look.
- `behavior` → TikTok @the.behavior.file (Buffer channel name `the.behavior.file`)
- `dream` → TikTok @thedreamfile (Buffer channel name `thedreamfile`)

## Style per slot (fixed, so views can be compared per style)
| Slot (Israel) | behavior style | dream style |
|---|---|---|
| 16:00 / 16:20 | `painting` | `landscape` |
| 21:00 / 21:20 | `statue` | `color` |

## Current experiment (Ido, 06.12.2026)
Read the "Experiment" section at the top of `CONTENT.md` first. It overrides the Engagement rules where they conflict. Reason: report of 06.12 (behavior views fell from ~490 to ~120-150 per post after 02.12; 88-93% of viewers are in Israel).

## Every run (4 carousels: 2 per page)
1. `git pull`. Read `STATE.md` (counters, used topics), `CONTENT.md` (rules, incl. Engagement) and `HOOKS.md` (hook bank).
2. For each page write 2 new specs `posts/<page>/NNN-slug.json` (format: see `render.py` docstring and the 001 examples). 6 slides: hook (`"big": true`), 4 numbered slides, closing slide (`"big": true`). Set `"style"` by slot (table below). Do not set `bg` — the renderer picks unused artworks from that style's library.
3. `python3 render.py posts/<page>/NNN-slug.json` → `out/<page>/NNN-slug/1..6.jpg`. Open at least slide 1 and one inner slide of each and check the text fits and is readable.
4. For each carousel write a job `queue/<page>-NNN-slug.json`:
   `{"channel": "<buffer channel name>", "spec": "posts/<page>/NNN-slug.json", "images": ["out/<page>/NNN-slug/1.jpg", ... 6], "due": "<ISO with +02:00/+03:00 Israel offset>"}`
   Slots (Israel time): 16:00 and 21:00 today. Offset dream by +20 minutes (16:20, 21:20). The 02:00 slot (engraving / figure) is stopped from 07.12.2026.
5. Update `STATE.md` (counters, used topics, one log line), commit everything, `git push origin main`.
6. Wait ~2 minutes, `git pull`, read the new lines of `queue/log.txt`. `exit=0` = scheduled in Buffer. On failure: write the error in STATE.md log, leave the job in `queue/` (it is retried on the next push). Never put a Buffer key in the repo; posting happens only through the GitHub Action (`.github/workflows/files-post.yml`).

Limits: Buffer free = max 10 scheduled posts per channel; never schedule more than 2 days ahead (2 a day keeps at most 2 pending per channel).
Do not touch `wood/` (old, stopped) or anything of the "maklida" series in this repo.
