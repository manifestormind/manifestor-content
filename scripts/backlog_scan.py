#!/usr/bin/env python3
"""Back catalogue of watched YouTube channels: list older videos with yt-dlp (free; titles only, YouTube blocks descriptions
from GitHub runners), keep titles about GitHub/skills/MCP/agents/Claude, write them to state/backlog-queue.txt
(video URL | title | channel). Link Scout reads max 3 per day with one Firecrawl scrape each (description + transcript).
Best effort: never fails the workflow."""
import os, re, sys, json, subprocess
sys.path.insert(0, os.path.dirname(__file__))
import watch_fetch as wf

PER_CHANNEL_LIST = 80
STRONG = re.compile(r"github|repos?\b|skills?\b|mcp|plugin|open.?source|claude code|agent", re.I)

def main():
    names = json.load(open("state/yt-channels.json")) if os.path.exists("state/yt-channels.json") else {}
    wl = [x.strip() for x in open("state/watchlist.txt") if x.strip()]
    chans = [x for x in wl if "youtube.com/channel/" in x]
    seen = set(open("state/feed-seen.txt").read().split()) if os.path.exists("state/feed-seen.txt") else set()
    queue_old = [l for l in open("state/backlog-queue.txt").read().splitlines() if l.strip()] if os.path.exists("state/backlog-queue.txt") else []
    handled = set(open("state/backlog-handled.txt").read().split()) if os.path.exists("state/backlog-handled.txt") else set()
    known = {l.split(" | ")[0] for l in queue_old}
    new = []
    for ch in chans:
        r = subprocess.run(["yt-dlp", "--flat-playlist", "--playlist-end", str(PER_CHANNEL_LIST), "--print", "%(id)s\t%(title)s",
                            ch.rstrip("/") + "/videos"], capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            print("list failed", ch); continue
        cid = ch.rsplit("/", 1)[-1]
        for line in r.stdout.splitlines():
            try: vid, title = line.split("\t", 1)
            except ValueError: continue
            url = f"https://www.youtube.com/watch?v={vid}"
            if url in known or url in seen or vid in handled or not STRONG.search(title): continue
            new.append(f"{url} | {title[:110]} | {names.get(cid, cid)}"); known.add(url)
    open("state/backlog-queue.txt", "w").write("\n".join(queue_old + new) + "\n")
    print(f"backlog queue: +{len(new)} total {len(queue_old) + len(new)}")

if __name__ == "__main__":
    try: main()
    except Exception as ex: print("backlog_scan error:", type(ex).__name__, ex)
