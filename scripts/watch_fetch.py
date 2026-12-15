#!/usr/bin/env python3
"""Free daily feed of NEW items from the owner's watchlist (no paid credits).
YouTube @handle/channel -> official RSS feed. GitHub repo -> releases atom feed.
Instagram has no free reliable feed -> listed as 'needs link'.
Writes state/feed-new.md (items not seen before) and state/feed-seen.txt."""
import os, re, sys, json, urllib.request, urllib.parse, datetime, xml.etree.ElementTree as ET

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


GH_TOKEN = os.environ.get("GITHUB_TOKEN", "")
KEYWORDS = re.compile(r"github|repo|skill|mcp|plugin|claude|agent|open.?source|automation|workflow|n8n|make\.com", re.I)
GH_RE = re.compile(r"https?://github\.com/([\w.-]+)/([\w.-]+)", re.I)
SKIP_OWNERS = {"sponsors", "topics", "orgs", "features", "marketplace", "settings", "login", "about", "pricing", "collections", "trending", "apps"}

def resolve_seeds():
    """channel-seeds.txt (video or channel URLs) -> channel URLs appended to watchlist.txt; names kept in yt-channels.json"""
    if not os.path.exists("state/channel-seeds.txt"): return
    names = json.load(open("state/yt-channels.json")) if os.path.exists("state/yt-channels.json") else {}
    wl = open("state/watchlist.txt").read().split("\n") if os.path.exists("state/watchlist.txt") else []
    have = " ".join(wl)
    remain = []
    for url in [x.strip() for x in open("state/channel-seeds.txt") if x.strip()]:
        try:
            if "watch?v=" in url or "youtu.be/" in url:
                o = json.loads(get("https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(url, safe="")))
                author, ch_url = o.get("author_name", ""), o.get("author_url", "")
            else:
                author, ch_url = "", url
            cid = yt_channel_id(ch_url)
            if not cid: raise ValueError("no channel id")
            if cid not in have:
                wl.append(f"https://www.youtube.com/channel/{cid}"); have += cid
            names[cid] = author or names.get(cid, "")
        except Exception as ex:
            remain.append(url); print("seed failed", url, type(ex).__name__)
    open("state/watchlist.txt", "w").write("\n".join(x for x in wl if x.strip()) + "\n")
    json.dump(names, open("state/yt-channels.json", "w"), indent=1, ensure_ascii=False)
    open("state/channel-seeds.txt", "w").write("\n".join(remain) + ("\n" if remain else ""))

def gh_info(owner, repo):
    req = urllib.request.Request(f"https://api.github.com/repos/{owner}/{repo}",
        headers={"User-Agent": UA, "Accept": "application/vnd.github+json", **({"Authorization": "Bearer " + GH_TOKEN} if GH_TOKEN else {})})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=20).read())
        return {"repo": d["full_name"], "stars": d["stargazers_count"], "license": (d.get("license") or {}).get("spdx_id") or "none",
                "pushed": d["pushed_at"][:10], "archived": d.get("archived", False), "desc": (d.get("description") or "")[:140]}
    except Exception:
        return None

def feed_descriptions(xml):
    ns = {"a": "http://www.w3.org/2005/Atom", "m": "http://search.yahoo.com/mrss/"}
    out = {}
    for e in ET.fromstring(xml).iter("{http://www.w3.org/2005/Atom}entry"):
        link = e.find("a:link", ns); d = e.find(".//m:description", ns)
        if link is not None: out[link.get("href")] = (d.text or "") if d is not None else ""
    return out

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
    resolve_seeds()
    gh_links = {}  # (owner/repo) -> set(source video)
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
            descs = feed_descriptions(xml)
            for h, dtext in descs.items():
                for o, r in GH_RE.findall(dtext):
                    if o.lower() not in SKIP_OWNERS:
                        gh_links.setdefault(f"{o}/{r.rstrip('.')}", set()).add(h)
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

    build_tools(gh_links)

def build_tools(gh_links):
    if os.path.exists("state/yt-api-links.json"):  # full-catalogue descriptions from the free YouTube Data API
        for repo, urls in json.load(open("state/yt-api-links.json")).items():
            gh_links.setdefault(repo, set()).update(urls)
    known = json.load(open("state/tools-known.json")) if os.path.exists("state/tools-known.json") else {}
    for repo in list(gh_links)[:150]:
        if repo in known and known[repo].get("stars") is not None and known[repo].get("checked") == datetime.date.today().isoformat():
            continue
        o, r = repo.split("/")
        info = gh_info(o, r)
        if info:
            info["checked"] = datetime.date.today().isoformat()
            info["videos"] = sorted(gh_links[repo])[:3]
            known[repo] = info
    json.dump(known, open("state/tools-known.json", "w"), indent=1, ensure_ascii=False)
    rows = sorted(known.values(), key=lambda x: -x["stars"])
    out = ["# Tools found in video descriptions (GitHub-verified, free)", "",
           "Columns: stars | licence | last push | repo | what | first video. Verified via GitHub API by the watch-fetch Action. Link Scout decides ADOPT/APPROVAL/SKIP.", ""]
    for x in rows[:80]:
        flag = " ARCHIVED" if x["archived"] else ""
        out.append(f"- {x['stars']}★ | {x['license']} | {x['pushed']}{flag} | https://github.com/{x['repo']} | {x['desc']} | {x['videos'][0] if x.get('videos') else ''}")
    open("state/tools-found.md", "w").write("\n".join(out) + "\n")

if __name__ == "__main__":
    main()
