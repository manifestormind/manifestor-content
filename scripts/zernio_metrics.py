"""Daily Instagram metrics via Zernio GET /v1/analytics (all posts, also ones published by Make).
Writes state/ig-metrics.csv (one row per post, latest numbers) and state/ig-metrics-summary.md
(top/bottom reels, results per music track and per hook). Never prints secrets."""
import os, json, csv, urllib.request, urllib.parse, urllib.error, datetime
KEY = os.environ["ZERNIO_API_KEY"]; BASE = "https://zernio.com/api/v1"
def get(path, params):
    u = BASE + path + "?" + urllib.parse.urlencode(params)
    r = urllib.request.Request(u, headers={"Authorization": "Bearer " + KEY, "User-Agent": "ManifestorMind/1.0"})
    try: return json.load(urllib.request.urlopen(r, timeout=90))
    except urllib.error.HTTPError as e: return {"_error": e.code, "_body": e.read().decode()[:300]}
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
accs = get("/accounts", {}).get("accounts", [])
ig = next((a for a in accs if a.get("platform") == "instagram"), None)
rows, page = [], 1
while page <= 10:
    r = get("/analytics", {"platform": "instagram", **({"accountId": ig.get("_id")} if ig else {}), "source": "all",
                           "limit": 100, "page": page, "fromDate": (datetime.date.today() - datetime.timedelta(days=120)).isoformat()})
    if "_error" in r: print("analytics error", r["_error"], r["_body"]); break
    posts = r.get("posts", [])
    for p in posts:
        a = p.get("analytics") or {}
        rows.append({"published": (p.get("publishedAt") or p.get("createdAt") or "")[:10], "url": p.get("platformPostUrl", ""),
            "zernio_id": p.get("latePostId") or p.get("_id"), "type": p.get("mediaType") or p.get("type") or "",
            "caption": (p.get("content") or "").split("\n")[0][:90].replace(",", " "),
            **{k: a.get(k, 0) for k in ("views", "reach", "impressions", "likes", "comments", "shares", "saves", "engagementRate")}})
    if len(posts) < 100: break
    page += 1
done = load("state/zernio-done.json", {}); used = load("state/used-audio.json", {})
by_zid = {v.get("zernio"): (k, v.get("audio")) for k, v in done.items()}
for x in rows:
    pid, aid = by_zid.get(x["zernio_id"], ("", ""))
    x["plan_id"] = pid; x["track"] = used.get(aid, {}).get("title", "") if aid else ""
if rows:
    with open("state/ig-metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
score = lambda x: (x["views"] or x["reach"]) + 10 * (x["saves"] + x["shares"]) + 3 * x["comments"]
rs = sorted(rows, key=score, reverse=True)
L = [f"# Instagram metrics {datetime.date.today().isoformat()} ({len(rows)} posts, last 120 days)", "",
     "score = views + 10*(saves+shares) + 3*comments", "", "## Top 5"]
L += [f"- {x['published']} | {x['views']} views, {x['saves']} saves, {x['shares']} shares | {x['caption']} | {x['track']}" for x in rs[:5]]
L += ["", "## Bottom 5"] + [f"- {x['published']} | {x['views']} views | {x['caption']}" for x in rs[-5:]]
# last 14 days, without posts younger than 2 days (they have no views yet)
import statistics
t = datetime.date.today(); lo, hi = (t - datetime.timedelta(days=16)).isoformat(), (t - datetime.timedelta(days=2)).isoformat()
L += ["", f"## Last 14 days ({lo} to {hi}, posts at least 2 days old)"]
for ty in ("video", "image", "carousel"):
    rec = [x for x in rows if lo <= x["published"] <= hi and x["type"] == ty]
    if rec:
        best = max(rec, key=score)
        L.append(f"- {ty}: {len(rec)} posts, median {statistics.median([x['views'] for x in rec]):g} views, saves+shares {sum(x['saves'] + x['shares'] for x in rec)}, best {best['views']} | {best['caption']}")
tr = {}
for x in rows:
    if x["track"]: tr.setdefault(x["track"], []).append(score(x))
if tr:
    L += ["", "## By music track (avg score)"] + [f"- {t}: {sum(v)/len(v):.0f} ({len(v)} reels)" for t, v in sorted(tr.items(), key=lambda kv: -sum(kv[1])/len(kv[1]))]
try:  # Scout 12/15/2026: outliers (>= 3x median) + sends per reach; never break the daily summary
    import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ig_outliers import section; L += section(rows)
except Exception as e:
    L += ["", f"(outlier section skipped: {type(e).__name__})"]
open("state/ig-metrics-summary.md", "w").write("\n".join(L) + "\n")
print("rows", len(rows))

# TikTok (owner 12/17/2026): same analytics for the TikTok account -> state/tiktok-metrics.csv + state/tiktok-metrics-summary.md. Never breaks the IG part.
try:
    tt = next((a for a in accs if a.get("platform") == "tiktok"), None)
    if tt:
        r = get("/analytics", {"platform": "tiktok", "accountId": tt.get("_id"), "source": "all", "limit": 100, "page": 1,
                               "fromDate": (datetime.date.today() - datetime.timedelta(days=60)).isoformat()})
        if "_error" in r: print("tiktok analytics error", r["_error"], r["_body"])
        trows = []
        for p in r.get("posts", []):
            a = p.get("analytics") or {}
            trows.append({"published": (p.get("publishedAt") or p.get("createdAt") or "")[:16], "url": p.get("platformPostUrl", ""),
                "caption": (p.get("content") or "").split("\n")[0][:90].replace(",", " "),
                **{k: a.get(k, 0) for k in ("views", "likes", "comments", "shares", "saves")}})
        if trows:
            with open("state/tiktok-metrics.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(trows[0].keys())); w.writeheader(); w.writerows(trows)
            ts = sorted(trows, key=lambda x: x["views"], reverse=True); v = [x["views"] for x in trows]
            T = [f"# TikTok metrics {datetime.date.today().isoformat()} ({len(trows)} posts)", "",
                 f"total views {sum(v)}, median {statistics.median(v):g}, likes {sum(x['likes'] for x in trows)}, saves {sum(x['saves'] for x in trows)}, shares {sum(x['shares'] for x in trows)}", "", "## Top 5 (make more like these)"]
            T += [f"- {x['published']} | {x['views']} views, {x['likes']} likes, {x['saves']} saves | {x['caption']}" for x in ts[:5]]
            T += ["", "## Bottom 5"] + [f"- {x['published']} | {x['views']} views | {x['caption']}" for x in ts[-5:]]
            by = {}
            for x in trows: by.setdefault(x["published"][11:13], []).append(x["views"])
            T += ["", "## By posting hour (UTC, avg views)"] + [f"- {h}: {sum(q)/len(q):.0f} ({len(q)})" for h, q in sorted(by.items())]
            try:  # Scout 12/22: save/share/like rates against reference targets; the summary must never break
                from tt_scorecard import section as scorecard; T += scorecard(trows)
            except Exception as e:
                T += ["", f"(scorecard skipped: {type(e).__name__})"]
            open("state/tiktok-metrics-summary.md", "w").write("\n".join(T) + "\n")
        print("tiktok posts:", len(trows))
except Exception as e:
    print("tiktok metrics skipped:", type(e).__name__)
