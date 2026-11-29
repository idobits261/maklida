#!/usr/bin/env python3
"""Runs in GitHub Actions. Posts every files/queue/*.json job to Buffer, then moves it to queue/done/.
Job: {"channel": "the.behavior.file", "spec": "posts/behavior/001-x.json", "images": ["out/behavior/001-x/1.jpg", ...], "due": "now" | ISO with offset}
Results are appended to files/queue/log.txt; the connected channel names are written to files/queue/channels.txt."""
import datetime, glob, json, os, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = "https://raw.githubusercontent.com/idobits261/maklida/main/files/"
os.chdir(HERE)
stamp = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
c = subprocess.run([sys.executable, "buffer_post.py", "channels"], capture_output=True, text=True)
open("queue/channels.txt", "w").write(f"[{stamp}]\n{(c.stdout + c.stderr).strip()[-1500:]}\n")
failed = False
log = open("queue/log.txt", "a")
for path in sorted(glob.glob("queue/*.json")):
    job = json.load(open(path))
    urls = [RAW + x for x in job["images"]]
    for url in urls:
        for _ in range(12):
            try:
                if urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20).status == 200:
                    break
            except Exception:
                pass
            time.sleep(10)
    r = subprocess.run([sys.executable, "buffer_post.py", "post", job["channel"], job["spec"], ",".join(urls), job["due"]],
                       capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()[-1500:]
    log.write(f"[{stamp}] {os.path.basename(path)} -> {job['channel']} due={job['due']} exit={r.returncode}\n{out}\n\n")
    print(out)
    if r.returncode == 0:
        os.rename(path, "queue/done/" + os.path.basename(path))
    else:
        failed = True
log.close()
sys.exit(1 if failed else 0)
