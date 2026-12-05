#!/usr/bin/env python3
"""Free daily feed of NEW items from the owner's watchlist (no paid credits).
YouTube @handle/channel -> official RSS feed. GitHub repo -> releases atom feed.
Instagram has no free reliable feed -> listed as 'needs link'.
Writes state/feed-new.md (items not seen before) and state/feed-seen.txt."""
import os, re, sys, urllib.request, urllib.parse, datetime, xml.etree.ElementTree as ET

UA = "ManifestorMind-watch/1.0 (+https://manifestormind.com)"
MAX_AGE_DAYS = 10
MAX_PER_SOURCE = 5

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "replace")

def yt_channel_id(url):
    m = re.search(r"youtube\.com/channel/(UC[\w-]{20,})", url)
    if m: return m.group(1)
    html = get(url.split("?")[0])
    # exact owner id first: RSS alternate link / canonical link of the page itself
    for pat in (r'rel="alternate"[^>]*videos\.xml\?channel_id=(UC[\w-]{20,})',
                r'rel="canonical"[^>]*youtube\.com/channel/(UC[\w-]{20,})',
                r'<meta itemprop="(?:identifier|channelId)" content="(UC[\w-]{20,})"',
                r'"externalId":"(UC[\w-]{20,})"'):
        m = re.search(pat, html)
        if m: return m.group(1)
    return None

def feed_items(xml, ns_entry="{http://www.w3.org/2005/Atom}"):
    root = ET.fromstring(xml)
    for e in root.iter(ns_entry + "entry"):
        title = (e.findtext(ns_entry + "title") or "").strip()
        link = e.find(ns_entry + "link")
        href = link.get("href") if link is not None else ""
        pub = e.findtext(ns_entry + "published") or e.findtext(ns_entry + "updated") or ""
        yield title, href, pub

def main():
    os.makedirs("state", exist_ok=True)
    wl = [x.strip() for x in open("state/watchlist.txt").read().split("\n") if x.strip()] if os.path.exists("state/watchlist.txt") else []
    seen = set(open("state/feed-seen.txt").read().split("\n")) if os.path.exists("state/feed-seen.txt") else set()
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=MAX_AGE_DAYS)
    new, manual, errors = [], [], []
    for src in wl:
        try:
            if "instagram.com" in src:
                if "/reel/" not in src and "/p/" not in src:
                    manual.append(src.split("?")[0])
                continue
            if "youtube.com" in src or "youtu.be" in src:
                if "watch?v=" in src or "youtu.be/" in src:
                    continue  # single video belongs to inbox-links
                cid = yt_channel_id(src)
                if not cid: errors.append(f"{src}: channel id not found"); continue
                xml = get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}")
                label = "YouTube"
            elif "github.com" in src:
                m = re.search(r"github\.com/([\w.-]+)/([\w.-]+)", src)
                if not m: continue
                xml = get(f"https://github.com/{m.group(1)}/{m.group(2)}/releases.atom")
                label = "GitHub release"
            else:
                continue
            n = 0
            for title, href, pub in feed_items(xml):
                if not href or href in seen: continue
                try:
                    d = datetime.datetime.fromisoformat(pub.replace("Z", "+00:00"))
                    if d < cutoff: seen.add(href); continue
                except Exception: pass
                new.append((label, src.split("?")[0], title, href, pub[:10]))
                seen.add(href); n += 1
                if n >= MAX_PER_SOURCE: break
        except Exception as ex:
            errors.append(f"{src.split('?')[0]}: {type(ex).__name__}")
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    out = [f"# Watchlist feed ({now})", ""]
    if new:
        out.append("## NEW items (not processed yet)")
        out += [f"- [{l}] {t} | {h} | {d} | source: {s}" for l, s, t, h, d in new]
    else:
        out.append("## No new items")
    if manual:
        out += ["", "## Instagram profiles (no free feed – owner sends concrete reel links)"] + [f"- {x}" for x in manual]
    if errors:
        out += ["", "## Fetch errors"] + [f"- {x}" for x in errors]
    open("state/feed-new.md", "w").write("\n".join(out) + "\n")
    open("state/feed-seen.txt", "w").write("\n".join(sorted(x for x in seen if x)) + "\n")
    print("\n".join(out))

if __name__ == "__main__":
    main()
