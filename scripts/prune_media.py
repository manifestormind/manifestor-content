#!/usr/bin/env python3
"""Remove media files from the GitHub Pages site 30+ days after their post date.
Only files referenced by plan files dated older than the cutoff and by no newer plan are removed.
The posts on Instagram, Facebook, YouTube and Pinterest are NOT affected (they keep their own copy)."""
import datetime, glob, json, os
cut = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
old, keep = set(), set()
for f in glob.glob("plan/*.json") + glob.glob("plan-done/*.json") + glob.glob("plan-zernio/*.json"):
    day = os.path.basename(f)[:10]
    try:
        posts = json.load(open(f)).get("posts", [])
    except Exception:
        continue
    for p in posts:
        for u in [p.get("media_url") or "", p.get("cover_url") or "", *(p.get("media_urls") or [])]:
            if "/manifestor-content/media/" in u:
                path = "media/" + u.split("/manifestor-content/media/")[1]
                (old if day < cut else keep).add(path)
n = 0
for path in sorted(old - keep):
    if os.path.exists(path):
        os.remove(path); n += 1; print("removed", path)
print(n, "files removed, cutoff", cut)
