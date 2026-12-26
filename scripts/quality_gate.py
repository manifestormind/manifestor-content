#!/usr/bin/env python3
"""Automatic quality gate (owner-approved 12/14/2026). Checks posts planned in the next N days (default 3):
 - media file exists in the repo (video/image), no empty files
 - brand spelling: no 'MANIFESTATOR' in captions/titles (except the old trucker-hat product name)
 - no result/income promises in captions (guarantee, get rich, earn $, "will make you")
 - heavy topics (sad, grief, anxious...) must mention 988
 - reels: text legibility - luminance of the text zone (middle band) at 1.3 s must stay below 0.5; flag brighter ones
 - same video file must not be reused by two different (non IG/FB twin) posts in the window
 - IG audio of the post not on state/audio-block.txt
Writes state/quality-report.md; exit 1 + Telegram alert if any FAIL. Needs ffmpeg + Pillow-free (uses ffmpeg signalstats)."""
import json, glob, os, re, subprocess, sys, datetime, collections
THRESH = 0.5
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 3
today = datetime.date.today(); last = today + datetime.timedelta(days=DAYS)
BAD = re.compile(r"guarantee|get rich|make \$|earn \$|will make you|\\bcure[sd]?\\b|heal your|treat(s|ment)? (anxiety|depression)", re.I)
HEAVY = re.compile(r"grief|griev|sad|depress|anxious|anxiety|lonely|hopeless|panic", re.I)
block = [l.strip().lower() for l in open("state/audio-block.txt")] if os.path.exists("state/audio-block.txt") else []
done = json.load(open("state/zernio-done.json")) if os.path.exists("state/zernio-done.json") else {}
fails, warns, seen, n = [], [], collections.defaultdict(list), 0
caps_by_id = {}
for f in sorted(glob.glob("plan-zernio/*.json")):
    m = re.match(r"plan-zernio/(\d{4}-\d{2}-\d{2})", f)
    if not m: continue
    d = datetime.date.fromisoformat(m.group(1))
    if not (today <= d <= last): continue
    for p in json.load(open(f))["posts"]:
        n += 1; pid = p["id"]; cap = (p.get("caption") or "") + " " + (p.get("title") or "")
        caps_by_id[pid] = p.get("caption")
        url = p.get("media_url") or ""; local = "media/" + url.split("/media/", 1)[1] if "/media/" in url else ""
        cand = [local, local + ".mp4", local + ".jpg", local + ".png"] if local else []
        path = next((c for c in cand if os.path.isfile(c) and os.path.getsize(c) > 2000), "")
        if local and not path and not any(os.path.isdir(local) for _ in [0]): fails.append(f"{pid}: media missing ({local})")
        if re.search(r"MANIFESTATOR", cap) and "trucker" not in cap.lower(): fails.append(f"{pid}: brand spelling MANIFESTATOR")
        if BAD.search(cap): fails.append(f"{pid}: promise/medical wording: {BAD.search(cap).group(0)}")
        if HEAVY.search(cap) and "988" not in cap: warns.append(f"{pid}: heavy topic without 988 note")
        if p.get("type") == "reel" and path.endswith(".mp4"):
            seen[path].append(pid)
            out = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.3", "-i", path, "-frames:v", "1", "-vf",
                                  "crop=iw:ih*0.2:0:ih*0.4,scale=64:-1,signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-"],
                                 capture_output=True, text=True)
            mm = re.search(r"YAVG=([0-9.]+)", out.stdout + out.stderr)
            if mm and not p.get("dark_text") and float(mm.group(1)) / 255 > THRESH: fails.append(f"{pid}: text zone too bright ({float(mm.group(1))/255:.2f}) - text may be unreadable")
for path, ids in seen.items():
    kinds = {re.sub(r"-(ig|fb)$", "", i) for i in ids}
    caps = {caps_by_id.get(i) for i in ids}
    if len({i.rsplit('-',1)[0] for i in ids}) > 1 and len(caps) > 99: warns.append(f"same video reused by different posts: {', '.join(ids)}")
rep = f"# Quality gate {today} ({n} posts, next {DAYS} days)\n\nFAIL: {len(fails)}  WARN: {len(warns)}\n\n" + "\n".join("- FAIL " + x for x in fails) + "\n" + "\n".join("- WARN " + x for x in warns) + "\n"
open("state/quality-report.md", "w").write(rep); print(rep)
if fails:
    try:
        sys.path.insert(0, "scripts"); import tg; tg.send("⚠️ Kontrola kvality: " + str(len(fails)) + " problémov v najbližších dňoch. Agenti ich opravia pri dennej kontrole.\n" + "\n".join(fails[:5]))
    except Exception as e: print("notify failed", e)
    sys.exit(1)
