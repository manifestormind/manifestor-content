#!/usr/bin/env python3
"""Back catalogue of watched YouTube channels: list older videos with yt-dlp (free), keep titles about GitHub/skills/MCP/agents,
read their descriptions, pull GitHub links, verify on GitHub (stars/licence) -> state/tools-found.md.
Processes at most MAX_VIDEOS new videos per run so it finishes in minutes. Best effort: if YouTube blocks the runner, it logs and exits 0."""
import os, re, sys, json, subprocess, datetime
sys.path.insert(0, os.path.dirname(__file__))
import watch_fetch as wf

MAX_VIDEOS = 40
PER_CHANNEL_LIST = 60

def run(cmd, timeout=120):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

def main():
    wl = [x.strip() for x in open("state/watchlist.txt") if x.strip()]
    chans = [x for x in wl if "youtube.com/channel/" in x]
    done = set(open("state/backlog-done.txt").read().split()) if os.path.exists("state/backlog-done.txt") else set()
    gh_links, processed, blocked = {}, 0, 0
    for ch in chans:
        if processed >= MAX_VIDEOS: break
        r = run(["yt-dlp", "--flat-playlist", "--playlist-end", str(PER_CHANNEL_LIST), "--print", "%(id)s\t%(title)s", ch.rstrip("/") + "/videos"])
        if r.returncode != 0:
            blocked += 1; print("list failed", ch, r.stderr[-200:].replace("\n", " ")); continue
        for line in r.stdout.splitlines():
            if processed + blocked >= MAX_VIDEOS * 2: break
            try: vid, title = line.split("\t", 1)
            except ValueError: continue
            if vid in done or not wf.KEYWORDS.search(title): continue
            desc = None
            try:
                html = wf.get(f"https://www.youtube.com/watch?v={vid}")
                m = re.search(r'"shortDescription":"((?:[^"\\]|\\.)*)"', html)
                if m: desc = json.loads('"' + m.group(1) + '"')
            except Exception:
                desc = None
            if desc is None:
                blocked += 1; continue
            done.add(vid); processed += 1
            for o, rp in wf.GH_RE.findall(desc):
                if o.lower() not in wf.SKIP_OWNERS:
                    gh_links.setdefault(f"{o}/{rp.rstrip('.')}", set()).add(f"https://www.youtube.com/watch?v={vid}")
    open("state/backlog-done.txt", "w").write("\n".join(sorted(done)) + "\n")
    print(f"backlog: processed={processed} blocked={blocked} repos={len(gh_links)}")
    if gh_links: wf.build_tools(gh_links)

if __name__ == "__main__":
    try: main()
    except Exception as ex: print("backlog_scan error:", type(ex).__name__, ex)
