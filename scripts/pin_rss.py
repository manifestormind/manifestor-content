#!/usr/bin/env python3
"""Free Pinterest publishing via Pinterest's own RSS auto-publish (no Make, no paid app).

Reads plan/YYYY-MM-DD-{am,pm}.json, takes every pinterest post whose slot time has passed
(from the start slot in state/pin-rss-start.txt), and writes one RSS 2.0 feed per board to
pins/<board-slug>.xml (served by GitHub Pages). Pinterest reads each feed daily and creates
the new pins on the board connected to that feed (oldest first, max 200/day).
Pin link = product URL on the claimed domain manifestormind.com (required by Pinterest).
"""
import glob, json, os, re, html
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
BASE = "https://manifestormind.github.io/manifestor-content"
BOARDS = {
    "232005886993362333": ("manifestation-journal-prompts", "Manifestation Journal Prompts"),
    "232005886993362335": ("law-of-assumption-scripting", "Law of Assumption & Scripting"),
    "232005886993362337": ("gratitude-journal-prompts", "Gratitude Journal Prompts"),
    "232005886993362339": ("self-love-affirmations-self-worth", "Self-Love Affirmations & Self-Worth"),
    "232005886993362340": ("money-mindset-abundance", "Money Mindset & Abundance"),
    "232005886993362346": ("vision-board-visualization", "Vision Board & Visualization"),
    "232005886993362350": ("morning-routine-habit-printables", "Morning Routine & Habit Printables"),
    "232005886993362354": ("human-design-manifestor-type", "Human Design & Manifestor Type"),
}
SLOT = {"am": (11, 30), "pm": (19, 0)}  # New York time = Make's old 17:30 / 01:00 CET runs
KEEP = 60  # newest items per feed (Pinterest only adds items it has not pinned yet)


def slot_time(name):
    m = re.match(r"(\d{4}-\d{2}-\d{2})-(am|pm)$", name)
    if not m:
        return None
    d = datetime.strptime(m.group(1), "%Y-%m-%d")
    h, mi = SLOT[m.group(2)]
    return d.replace(hour=h, minute=mi, tzinfo=NY)


PER_DAY, CAP_FROM = 5, "2026-12-28"
DEMAND = ("vision board", "word of the year", "2027", "new year", "january", "369", "anxious attachment", "journal prompts", "law of assumption", "human design", "letter to")


def day_choice():
    days = {}
    for f in sorted(glob.glob("plan/20*.json")):
        name = os.path.basename(f)[:-5]
        t = slot_time(name)
        if not t or name[:10] < CAP_FROM:
            continue
        for p in json.load(open(f)).get("posts", []):
            if p.get("channel") == "pinterest" and str(p.get("board_id") or "") in BOARDS and p.get("media_url") and (p.get("link") or "").startswith("https://manifestormind.com/"):
                days.setdefault(name[:10], []).append(p)
    keep = set()
    for d, ps in days.items():
        rank = lambda p: ("-nl-" not in p["id"], -sum(w in (p.get("title") or "").lower() for w in DEMAND), p["id"])
        links, boards, got = set(), set(), []
        for strict in (2, 1, 0):
            for p in sorted(ps, key=rank):
                l, b = p["link"].split("?")[0], p["board_id"]
                if len(got) >= PER_DAY or p["id"] in got or (strict >= 1 and l in links) or (strict == 2 and b in boards):
                    continue
                got.append(p["id"]); links.add(l); boards.add(b)
        keep |= set(got)
    return keep


def main(now=None):
    now = now or datetime.now(timezone.utc)
    start = open("state/pin-rss-start.txt").read().strip() if os.path.exists("state/pin-rss-start.txt") else "2026-12-15-pm"
    start_t = slot_time(start)
    feeds = {b: [] for b in BOARDS}
    upcoming = {}  # board -> earliest future pin (so a new/empty feed is never empty; Pinterest rejects empty feeds)
    skipped = []
    for f in sorted(glob.glob("plan/20*.json")):
        name = os.path.basename(f)[:-5]
        t = slot_time(name)
        if not t or t < start_t:
            continue
        future = t > now
        for i, p in enumerate(json.load(open(f)).get("posts", [])):
            if p.get("channel") != "pinterest":
                continue
            b, link = str(p.get("board_id") or ""), p.get("link") or ""
            if b not in BOARDS or not link.startswith("https://manifestormind.com/") or not p.get("media_url"):
                skipped.append(p.get("id")); continue
            if future:
                upcoming.setdefault(b, (t + timedelta(minutes=i), p))
            else:
                feeds[b].append((t + timedelta(minutes=i), p))
    # owner approved 12/27/2026: at most PER_DAY pins a New York day from CAP_FROM on (about 20 a day gave 96 impressions in 30 days).
    # Fixed choice over the whole day's plan: search-demand titles first, every pin another product page, boards spread.
    keep_ids = day_choice()
    for b in BOARDS:
        feeds[b] = [x for x in feeds[b] if x[0].astimezone(NY).strftime("%Y-%m-%d") < CAP_FROM or x[1]["id"] in keep_ids]
        if b in upcoming and upcoming[b][0].astimezone(NY).strftime("%Y-%m-%d") >= CAP_FROM and upcoming[b][1]["id"] not in keep_ids:
            del upcoming[b]
    # keep each board's first-ever item stable: once a board got its early item, it stays (state/pin-rss-early.json)
    early = json.load(open("state/pin-rss-early.json")) if os.path.exists("state/pin-rss-early.json") else {}
    for b in BOARDS:
        ids = {p["id"] for _, p in feeds[b]}
        if b in early:
            if early[b]["id"] not in ids:
                feeds[b].append((datetime.fromisoformat(early[b]["t"]), early[b]["p"]))
        elif not feeds[b] and b in upcoming:
            t, p = upcoming[b]
            early[b] = {"id": p["id"], "t": t.isoformat(), "p": p}
            feeds[b].append((t, p))
    json.dump(early, open("state/pin-rss-early.json", "w"), indent=1)
    os.makedirs("pins", exist_ok=True)
    total = 0
    for b, items in feeds.items():
        slug, title = BOARDS[b]
        seen = set(); items = [x for x in sorted(items, key=lambda x: x[0]) if not (x[1]["id"] in seen or seen.add(x[1]["id"]))][-KEEP:]
        total += len(items)
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">', "<channel>",
               f"<title>MANIFESTOR MIND – {html.escape(title)}</title>",
               "<link>https://manifestormind.com/</link>",
               f"<description>{html.escape(title)} – printable journals and workbooks by MANIFESTOR MIND.</description>",
               "<language>en-us</language>"]
        for t, p in reversed(items):
            img = p["media_url"]
            out += ["<item>",
                    f"<title>{html.escape((p.get('title') or '')[:100])}</title>",
                    f"<link>{html.escape(p['link'])}</link>",
                    f"<guid isPermaLink=\"false\">{html.escape(p['id'])}</guid>",
                    f"<pubDate>{format_datetime(t.astimezone(timezone.utc))}</pubDate>",
                    f"<description>{html.escape((p.get('caption') or '')[:500])}</description>",
                    f'<enclosure url="{html.escape(img)}" type="image/jpeg" length="0"/>',
                    f'<media:content url="{html.escape(img)}" medium="image" type="image/jpeg"/>',
                    "</item>"]
        out += ["</channel>", "</rss>"]
        open(f"pins/{slug}.xml", "w").write("\n".join(out) + "\n")
    print(f"feeds written: {len(BOARDS)}, items: {total}, skipped: {skipped}")


if __name__ == "__main__":
    main()
