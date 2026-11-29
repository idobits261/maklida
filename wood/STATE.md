# woodshmood — state

## Baseline (26.11.2026, before automation)
Followers 31 · Likes 119 · ~15 manual carousel posts, best 1,919 views.
Goal: compare followers on 26.12.2026.

## Counters
- Next post number: 015
- Next Mistake #: 5
- Last series used: 1% Know This (014)
- Weekly "5 Projects" post: Sundays, first slot

## Pending (rendered, not yet scheduled)
- (none)

## Used (never repeat)
- Projects: cedar planter box (001), pine serving tray with handles (004), pine storage crate with handholds (007), pine wall cubby shelf (010); weekly list 012: farmhouse coffee table, Adirondack chair, cornhole set, entryway bench, end-grain cutting board
- Mistakes: #1 cutting on the line / kerf (002), #2 no pilot hole → split (005), #3 wiping wet glue squeeze-out → stain blotches (008), #4 rip fence as crosscut length stop → kickback (013)
- Tricks: 3-4-5 rule + diagonals for square (003), raise the grain before water-based finish (006), pencil lines to sand a panel flat (009), cabinetmaker's triangle for part orientation (011), tilted ruler to find center (014)

## Log
- 26.11.2026: pipeline set up. 001-planter rendered (sample approved by Ido). Waiting for BUFFER_WOOD_KEY.
- 25.11.2026 (test run): `buffer_post.py channels` → HTTP 401 UNAUTHENTICATED ("An authentication JWT or Access Token is required"). The api.buffer.com Network secret was not injected by the proxy and BUFFER_WOOD_KEY is unset. 001-planter NOT scheduled — kept in Pending.
- 26.11.2026 (publish-now run): `buffer_post.py channels` → HTTP 401 UNAUTHENTICATED ("An authentication JWT or Access Token is required"), same with a direct curl to api.buffer.com. Network secret still not injected; BUFFER_WOOD_KEY unset. `env | grep -ci proxy` = 26, CLAUDE_CODE_REMOTE_ENVIRONMENT_TYPE = cloud_default. 001-planter NOT published — kept in Pending.
- 26.11.2026 (publish-now run #2): `buffer_post.py channels` → HTTP 401 UNAUTHENTICATED ("An authentication JWT or Access Token is required"); direct curl same. Proxy did not inject the api.buffer.com Network secret; BUFFER_WOOD_KEY unset. `env | grep -ci proxy` = 26, CLAUDE_CODE_REMOTE_ENVIRONMENT_TYPE = cloud_default (scheduled runs use the default environment, which likely lacks the secret). 001-planter NOT published — kept in Pending.
- 26.11.2026 10:39: posting moved to the GitHub Action queue (repo secret). 001-planter sent to Buffer via the Action (exit=0, status sending) → TikTok.
- 26.11.2026 13:20 (daily run): 002-kerf-mistake (Mistake #1) 16:00, 003-345-square (1% Know This) 21:00, 004-serving-tray (Build) 02:00 27.11 — all via GitHub Action, exit=0, Buffer status scheduled → TikTok.
- 27.11.2026 13:20 (daily run): 005-predrill-split (Mistake #2) 16:00, 006-raise-grain (1% Know This) 21:00, 007-pine-crate (Build) 02:00 28.11 — all via GitHub Action, exit=0, Buffer status scheduled → TikTok.
- 28.11.2026 13:20 (daily run): 008-glue-squeeze-out (Mistake #3) 16:00, 009-pencil-flat (1% Know This) 21:00, 010-cubby-shelf (Build) 02:00 29.11 — all via GitHub Action, exit=0, Buffer status scheduled → TikTok. Next run (Sunday): first slot = weekly 5 Projects.
- 28.11.2026 21:12 (manual, Ido asked): carousel TEST. 011-face-triangle (1% Know This, outside rotation) as a 5-image JPG photo carousel (wood/carousels/011-face-triangle/), shareNow via GitHub Action, exit=0, Buffer status sending → TikTok. buffer_post.py/process_queue.py now accept "images" jobs (video jobs unchanged). Daily runs still post videos until Ido decides.
- 28.11.2026 ~21:20: Ido confirmed the 011 carousel published fine (no music). FORMAT SWITCHED: all posts from 012 on are photo carousels (RUNBOOK/CONTENT updated). 010-cubby-shelf stays a video (already scheduled in Buffer for 02:00 29.11).
- 29.11.2026 13:20 (daily run, first carousel day): 012-five-sellers (5 Projects, weekly) 16:00, 013-fence-stop-kickback (Mistake #4) 21:00, 014-ruler-center (1% Know This) 02:00 30.11 — 5-JPG photo carousels via GitHub Action, exit=0, Buffer status scheduled → TikTok.
