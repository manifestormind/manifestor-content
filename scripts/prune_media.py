#!/usr/bin/env python3
"""Remove media files from the GitHub Pages site KEEP days after their post date (default 30).
KEEP comes from state/media-keep-days.txt; change it only with the owner's yes. "--dry" only lists and sums.
Held posts (plan-held/) and pictures still named in the Pinterest feeds (pins/*.xml) are always kept.
Only files referenced by plan files dated older than the cutoff and by no newer plan are removed.
The posts on Instagram, Facebook, YouTube and Pinterest are NOT affected (they keep their own copy)."""
import datetime, glob, json, os, re, sys
DRY = "--dry" in sys.argv
try: KEEP = max(7, int(open("state/media-keep-days.txt").read().split()[0]))
except (OSError, ValueError, IndexError): KEEP = 30
for a in sys.argv[1:]:
    if DRY and a.isdigit(): KEEP = int(a)   # what-if, only together with --dry
cut = (datetime.date.today() - datetime.timedelta(days=KEEP)).isoformat()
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
for f in glob.glob("plan-held/**/*", recursive=True) + glob.glob("pins/*.xml"):
    if os.path.isfile(f):
        keep.update("media/" + m for m in re.findall(r"/manifestor-content/media/([^\"\s<>?]+)", open(f, encoding="utf-8", errors="ignore").read()))
# Orphans (12/29/2026): files dated before the cutoff that no plan, feed, page or state file names any more (posts taken out of the plan).
ref = ""
for f in [*glob.glob("plan*/**/*", recursive=True), *glob.glob("pins/*"), *glob.glob("**/*.html", recursive=True), *glob.glob("state/*"), *glob.glob("scripts/*"), *glob.glob("*.xml"), *glob.glob("*.json")]:
    if os.path.isfile(f) and os.path.basename(f) not in ("zernio-done.json",): ref += open(f, encoding="utf-8", errors="ignore").read()
for f in glob.glob("media/*/*"):
    m = re.match(r"(20\d\d-\d\d-\d\d)", os.path.basename(f))
    if os.path.isfile(f) and m and m.group(1) < cut and os.path.basename(f) not in ref and os.path.splitext(os.path.basename(f))[0] not in ref: old.add(f)
n = size = 0
for path in sorted(old - keep):
    if os.path.exists(path):
        size += os.path.getsize(path); n += 1
        if not DRY: os.remove(path); print("removed", path)
print(n, "files", "would be removed" if DRY else "removed", round(size / 1e6), "MB, cutoff", cut)
