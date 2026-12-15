#!/usr/bin/env python3
"""Free full-catalogue scan of the watched YouTube channels via the official YouTube Data API v3 (0 Firecrawl credits).
Quota use: playlistItems 1 unit/50 videos + videos.list 1 unit/50 -> whole catalogue of ~20 channels is a few hundred units once,
then ~2 units/channel/day (default quota 10,000/day). Reads titles, dates, DESCRIPTIONS (repo links, tools named). No transcripts (API cannot).
Outputs: state/yt-api-links.json {owner/repo: [video urls]} (merged into tools-found by watch_fetch.py),
         state/yt-digest.md (videos naming repos or tool keywords, newest first; Link Scout reads this),
         state/yt-api-state.json (per channel: full catalogue done?). Never fails the workflow, never prints the key."""
import os, re, sys, json, urllib.request, urllib.parse, urllib.error
KEY = os.environ.get("YT_API_KEY", "")
GH_RE = re.compile(r"https?://github\.com/([\w.-]+)/([\w.-]+)", re.I)
SKIP = {"sponsors", "topics", "orgs", "features", "marketplace", "settings", "login", "about", "pricing", "collections", "trending", "apps", "enterprise", "readme"}
KW = re.compile(r"github|repos?\b|skills?\b|mcp\b|plugin|open.?source|claude|agent|automation|workflow|n8n|prompt|template|free tool", re.I)
MAX_PAGES_FIRST = 40  # 2,000 newest videos per channel on the first full pass

def api(path, **p):
    p["key"] = KEY
    try:
        return json.load(urllib.request.urlopen("https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(p), timeout=40))
    except urllib.error.HTTPError as e:
        print("api error", path, e.code, e.read().decode()[:160].replace(KEY, "***")); return None

def channel_ids():
    wl = [x.strip() for x in open("state/watchlist.txt") if x.strip()]
    ids = []
    for u in wl:
        m = re.search(r"youtube\.com/channel/(UC[\w-]{20,})", u)
        if m: ids.append(m.group(1)); continue
        m = re.search(r"youtube\.com/(@[\w.-]+)", u)
        if m:
            r = api("channels", part="id", forHandle=m.group(1))
            if r and r.get("items"): ids.append(r["items"][0]["id"])
    return list(dict.fromkeys(ids))

def main():
    if not KEY: print("no YT_API_KEY, skipping"); return
    state = json.load(open("state/yt-api-state.json")) if os.path.exists("state/yt-api-state.json") else {}
    vids = json.load(open("state/yt-api-videos.json")) if os.path.exists("state/yt-api-videos.json") else {}
    names = json.load(open("state/yt-channels.json")) if os.path.exists("state/yt-channels.json") else {}
    for cid in channel_ids():
        full = state.get(cid, {}).get("full")
        token, pages, ok = None, 0, True
        while True:
            r = api("playlistItems", part="contentDetails", playlistId="UU" + cid[2:], maxResults=50, **({"pageToken": token} if token else {}))
            if not r: ok = False; break
            ids = [i["contentDetails"]["videoId"] for i in r.get("items", [])]
            new = [i for i in ids if i not in vids]
            if new:
                d = api("videos", part="snippet", id=",".join(new))
                if not d: ok = False; break
                for it in d.get("items", []):
                    s = it["snippet"]
                    vids[it["id"]] = {"t": s.get("title", "")[:140], "d": s.get("publishedAt", "")[:10], "c": names.get(cid) or s.get("channelTitle", ""),
                                      "gh": sorted({f"{o}/{rp.rstrip('.')}" for o, rp in GH_RE.findall(s.get("description", "")) if o.lower() not in SKIP}),
                                      "kw": bool(KW.search(s.get("title", "") + " " + s.get("description", "")[:1500]))}
            pages += 1; token = r.get("nextPageToken")
            if not token or (full and not new) or pages >= (1 if full else MAX_PAGES_FIRST): break
        if ok: state[cid] = {"full": True}
    json.dump(vids, open("state/yt-api-videos.json", "w"), ensure_ascii=False)
    json.dump(state, open("state/yt-api-state.json", "w"), indent=1)
    links = {}
    for v, x in vids.items():
        for repo in x["gh"]: links.setdefault(repo, []).append(f"https://www.youtube.com/watch?v={v}")
    json.dump(links, open("state/yt-api-links.json", "w"), indent=1)
    rows = sorted(((x["d"], v, x) for v, x in vids.items() if x["gh"] or x["kw"]), reverse=True)
    out = [f"# YouTube digest (free, YouTube Data API): {len(vids)} videos read, {len(rows)} mention repos or tool keywords", "",
           "Format: date | channel | title | repos in description | URL. Link Scout: pick the most promising 3-5 per run for a transcript (1 credit each, within the credit cap); everything else is judged from title + repos for free.", ""]
    for d, v, x in rows[:400]:
        out.append(f"- {d} | {x['c']} | {x['t']} | {', '.join(x['gh'][:4]) or '-'} | https://www.youtube.com/watch?v={v}")
    open("state/yt-digest.md", "w").write("\n".join(out) + "\n")
    print(f"videos {len(vids)}, digest rows {len(rows)}, repos {len(links)}")

if __name__ == "__main__":
    try: main()
    except Exception as ex: print("yt_api_scan error:", type(ex).__name__)
