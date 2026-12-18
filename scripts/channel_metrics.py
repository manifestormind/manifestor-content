"""Daily channel numbers for the DATA ROOM (owner 12/17/2026: decide from our own real data).
Reads public / own-account numbers only and appends them to state/metrics/daily.csv
(long format: date,channel,metric,value). Per-post tables: state/metrics/youtube-videos.csv,
state/metrics/facebook-posts.csv. Every source is independent: one failing never blocks the others.
Never prints secrets."""
import os, re, json, csv, datetime, urllib.request, urllib.parse, urllib.error
TODAY = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
OUT = "state/metrics"; os.makedirs(OUT, exist_ok=True)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
rows, notes = [], []
def http(u, headers=None):
    r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9", **(headers or {})})
    return urllib.request.urlopen(r, timeout=60).read().decode("utf-8", "replace")
def add(ch, metric, val):
    if val is None: return
    rows.append([TODAY, ch, metric, val])
def table(name, header, data):
    with open(f"{OUT}/{name}", "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)

# ---- YouTube (Data API, public statistics) ----
try:
    K = os.environ.get("YT_API_KEY", ""); CH = os.environ.get("YT_CHANNEL_ID", "UCIRJaBfMVejAxZ9pgGp91nA")
    if not K: raise RuntimeError("no key")
    j = json.loads(http("https://www.googleapis.com/youtube/v3/channels?part=statistics,contentDetails&id=%s&key=%s" % (CH, K)))
    it = j["items"][0]; s = it["statistics"]
    add("youtube", "subscribers", s.get("subscriberCount")); add("youtube", "views_total", s.get("viewCount")); add("youtube", "videos", s.get("videoCount"))
    up = it["contentDetails"]["relatedPlaylists"]["uploads"]
    pl = json.loads(http("https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails&maxResults=50&playlistId=%s&key=%s" % (up, K)))
    ids = [x["contentDetails"]["videoId"] for x in pl.get("items", [])]
    vs = []
    if ids:
        v = json.loads(http("https://www.googleapis.com/youtube/v3/videos?part=statistics,snippet&id=%s&key=%s" % (",".join(ids), K)))
        for x in v.get("items", []):
            st = x["statistics"]
            vs.append([x["snippet"]["publishedAt"][:10], "https://youtu.be/" + x["id"], x["snippet"]["title"][:90].replace(",", " "),
                       st.get("viewCount", 0), st.get("likeCount", 0), st.get("commentCount", 0)])
    table("youtube-videos.csv", ["published", "url", "title", "views", "likes", "comments"], sorted(vs, reverse=True))
    wk = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    add("youtube", "views_last50_videos", sum(int(x[3]) for x in vs)); add("youtube", "videos_7d", sum(1 for x in vs if x[0] >= wk))
except Exception as e: notes.append("youtube: %s" % type(e).__name__)

# ---- TikTok (public profile page, no login) ----
try:
    h = http("https://www.tiktok.com/@manifestor_mind")
    m = re.search(r'"stats":\{"followerCount":(\d+),"followingCount":(\d+),"heart":(\d+),"heartCount":(\d+),"videoCount":(\d+)', h) \
        or re.search(r'"followerCount":(\d+),"followingCount":(\d+),"heart":(\d+),"heartCount":(\d+),"videoCount":(\d+)', h)
    if not m: raise RuntimeError("no stats in page")
    add("tiktok", "followers", m.group(1)); add("tiktok", "following", m.group(2)); add("tiktok", "likes_total", m.group(4)); add("tiktok", "videos", m.group(5))
except Exception as e: notes.append("tiktok: %s" % (str(e)[:60] or type(e).__name__))

# ---- Facebook page (own page token; fields that the current permissions allow) ----
try:
    T = os.environ.get("FB_PAGE_TOKEN", ""); P = os.environ.get("FB_PAGE_ID") or "1388556527676541"
    if not (T and P): raise RuntimeError("no token")
    G = "https://graph.facebook.com/v26.0"
    def g(path, **q):
        q["access_token"] = T
        try: return json.loads(http(G + path + "?" + urllib.parse.urlencode(q)))
        except urllib.error.HTTPError as e:
            try: msg = json.loads(e.read().decode()).get("error", {}).get("message", "")
            except Exception: msg = ""
            return {"_error": e.code, "_msg": msg}
    p = g("/" + P, fields="followers_count,fan_count")
    if "_error" in p: notes.append("facebook page fields: http %s" % p["_error"])
    else: add("facebook", "followers", p.get("followers_count")); add("facebook", "page_likes", p.get("fan_count"))
    x = g("/%s/published_posts" % P, fields="created_time,message,permalink_url,reactions.summary(true),comments.summary(true),shares", limit="50")
    if "_error" in x: x = g("/%s/published_posts" % P, fields="created_time,message,permalink_url", limit="50"); notes.append("facebook: reactions not readable (permission)")
    fp = []
    for d in x.get("data", []):
        fp.append([d.get("created_time", "")[:10], d.get("permalink_url", ""), (d.get("message") or "").split("\n")[0][:90].replace(",", " "),
                   (d.get("reactions", {}).get("summary", {}) or {}).get("total_count", ""), (d.get("comments", {}).get("summary", {}) or {}).get("total_count", ""),
                   (d.get("shares") or {}).get("count", "")])
    table("facebook-posts.csv", ["published", "url", "text", "reactions", "comments", "shares"], fp)
    wk = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    add("facebook", "posts_7d", sum(1 for r in fp if r[0] >= wk))
    if fp and fp[0][3] != "": add("facebook", "reactions_7d", sum(int(r[3] or 0) for r in fp if r[0] >= wk))
    # page metrics change often at Meta: try each one alone, keep what works, log what does not
    for met in ("page_impressions_unique", "page_media_view", "page_post_engagements", "page_views_total", "page_follows", "page_daily_follows_unique"):
        ins = g("/%s/insights" % P, metric=met, period="week")
        if "_error" in ins: notes.append("facebook insight %s: http %s %s" % (met, ins["_error"], ins.get("_msg", "")[:90])); continue
        for d in ins.get("data", []):
            v = (d.get("values") or [{}])[-1].get("value")
            if isinstance(v, (int, float)): add("facebook", d.get("name") + "_week", v)
except Exception as e: notes.append("facebook: %s" % type(e).__name__)

# ---- Pinterest (public profile page) ----
try:
    U = os.environ.get("PIN_USER") or "manifestormind"   # account name from ops catalog/pinterest-boards.md
    if not U: raise RuntimeError("no user")
    h = http("https://www.pinterest.com/%s/" % U)
    m = re.search(r'"follower_count":(\d+)', h); add("pinterest", "followers", m.group(1) if m else None)
    m = re.search(r'"profile_views":(\d+)', h) or re.search(r'"monthly_views":(\d+)', h); add("pinterest", "monthly_views", m.group(1) if m else None)
    m = re.search(r'"pin_count":(\d+)', h); add("pinterest", "pins", m.group(1) if m else None)
    if not any(r[1] == "pinterest" for r in rows): notes.append("pinterest: page has no numbers signed-out")
except Exception as e: notes.append("pinterest: %s" % (str(e)[:40] or type(e).__name__))

# ---- Instagram (from the Zernio table that ig-metrics already keeps) ----
try:
    wk = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    r = [x for x in csv.DictReader(open("state/ig-metrics.csv")) if x["published"] >= wk]
    add("instagram", "posts_7d", len(r)); add("instagram", "views_7d", sum(int(float(x["views"] or 0)) for x in r))
    add("instagram", "interactions_7d", sum(int(float(x[k] or 0)) for x in r for k in ("likes", "comments", "shares", "saves")))
except Exception as e: notes.append("instagram: %s" % type(e).__name__)
try:
    r = list(csv.DictReader(open("state/tiktok-metrics.csv")))
    add("tiktok", "views_posts_total", sum(int(float(x.get("views") or 0)) for x in r)); add("tiktok", "posts_tracked", len(r))
except Exception: pass

f = f"{OUT}/daily.csv"
old = [x for x in csv.reader(open(f))][1:] if os.path.exists(f) else []
old = [x for x in old if x and x[0] != TODAY]
with open(f, "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["date", "channel", "metric", "value"]); w.writerows(old + rows)
open(f"{OUT}/last-run.md", "w").write("channel-metrics %s\nrows today: %d\n%s\n" % (TODAY, len(rows), "\n".join("- " + n for n in notes) or "- all sources ok"))
print("rows", len(rows)); print("\n".join(notes))
