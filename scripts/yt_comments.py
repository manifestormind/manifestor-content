"""YouTube comments on our brand channel (@Manifestor-Mind). Never prints secrets.
1) reads new top-level comments with the public Data API key (YT_API_KEY) -> state/comments-queue.json (platform "youtube")
   for the Community agent to answer like every other comment (LETTER/GUIDE/JOURNAL keyword -> public reply with the free link)
2) items in state/replies-out.json with platform "youtube" -> posted as public replies, ONLY when OAuth secrets exist
   (YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, scope youtube.force-ssl); otherwise they wait and the status says so."""
import os, json, re, urllib.request, urllib.parse, urllib.error
K = os.environ.get("YT_API_KEY", ""); CH = os.environ.get("YT_CHANNEL_ID", "UCIRJaBfMVejAxZ9pgGp91nA")
API = "https://www.googleapis.com/youtube/v3/"
KW = re.compile(r"\b(guide|journal|free|freebie|gift|link|letters?|leter|lettr|lettre)\b|^\W*manifest\W*$", re.I)   # MANIFEST alone: older posts still ask for it (12/30/2026)
YTR = ["Here you go 🤍 The free printable letter is at open.manifestormind.com/free", "Yours 🤍 open.manifestormind.com/free. It's free, printable, and takes one evening.",
       "Of course 🤍 Your free letter from your future self: open.manifestormind.com/free"]
YTJ = ["Here you go 🤍 The free 7-day gratitude journal is at open.manifestormind.com/journal", "Yours 🤍 open.manifestormind.com/journal. It's free and takes two minutes a day.",
       "Of course 🤍 Your free 7-day gratitude journal: open.manifestormind.com/journal"]
LET = re.compile(r"\b(letters?|leter|lettr|lettre)\b", re.I)   # everything else gets the journal (12/29/2026)
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
def save(f, o): json.dump(o, open(f, "w"), indent=1, ensure_ascii=False)
def get(path, **p):
    p["key"] = K
    return json.load(urllib.request.urlopen(API + path + "?" + urllib.parse.urlencode(p), timeout=60))
seen = load("state/comments-seen.json", {}); queue = load("state/comments-queue.json", [])
status = []
if K:
    try:
        r = get("commentThreads", part="snippet,replies", allThreadsRelatedToChannelId=CH, maxResults=50, order="time", textFormat="plainText")
        new = 0
        for t in r.get("items", []):
            top = t["snippet"]["topLevelComment"]; cid = top["id"]; s = top["snippet"]
            if cid in seen or (s.get("authorChannelId") or {}).get("value") == CH: continue
            ours = [x for x in (t.get("replies") or {}).get("comments", []) if (x["snippet"].get("authorChannelId") or {}).get("value") == CH]
            if ours: seen[cid] = "answered"; continue
            txt = s.get("textOriginal", "")
            if KW.search(txt) and len(re.findall(r"[A-Za-z']+", txt)) <= 3 and not re.search(r"(free will|set free|be free|break free|feel free)", txt, re.I):   # LETTER / FREE = answered without waiting for the agent
                o = load("state/replies-out.json", []); o.append({"platform": "youtube", "postId": s.get("videoId"), "commentId": cid, "reply": (YTR if LET.search(txt) else YTJ)[len(seen) % 3]}); save("state/replies-out.json", o)
                seen[cid] = "keyword"; new += 1; continue
            queue.append({"postId": s.get("videoId"), "commentId": cid, "platform": "youtube", "text": s.get("textOriginal", "")[:400],
                          "url": f"https://www.youtube.com/watch?v={s.get('videoId')}&lc={cid}"})
            seen[cid] = "queued"; new += 1
        status.append(f"read ok, {len(r.get('items', []))} threads, {new} new queued")
    except urllib.error.HTTPError as e:
        status.append(f"read error {e.code}")
else:
    status.append("no YT_API_KEY")
# replies
out = load("state/replies-out.json", []); left = []; sent = 0
cid_, sec, rt = (os.environ.get(x, "") for x in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
tok = None
if cid_ and sec and rt:
    try:
        tok = json.load(urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=urllib.parse.urlencode(
            {"client_id": cid_, "client_secret": sec, "refresh_token": rt, "grant_type": "refresh_token"}).encode()), timeout=60))["access_token"]
    except Exception as e:
        status.append("oauth error " + type(e).__name__)
def answered(cid):
    # the Google Apps Script "MANIFESTOR odpovede YouTube" (brand account, every 30 min) posts the replies; here we only confirm them
    try:
        r = get("comments", part="snippet", parentId=cid, maxResults=100)
        return any((i["snippet"].get("authorChannelId") or {}).get("value") == CH for i in r.get("items", []))
    except urllib.error.HTTPError as e: return e.code == 404
for x in out:
    if x.get("platform") != "youtube": left.append(x); continue
    if K and answered(x["commentId"]): seen[x["commentId"]] = "answered"; sent += 1; continue
    if not tok: left.append(x); continue
    body = json.dumps({"snippet": {"parentId": x["commentId"], "textOriginal": x["reply"]}}).encode()
    try:
        urllib.request.urlopen(urllib.request.Request(API + "comments?part=snippet", data=body, method="POST",
            headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"}), timeout=60)
        seen[x["commentId"]] = "answered"; sent += 1
    except urllib.error.HTTPError as e:
        x["error"] = e.code; left.append(x)
waiting = sum(1 for x in left if x.get("platform") == "youtube")
status.append(f"replies sent {sent}, waiting {waiting}" + ("" if tok else " (posted by the Apps Script within 30 min)"))
open("state/comments-status-yt.txt", "w").write("; ".join(status) + "\n"); print("; ".join(status))
save("state/replies-out.json", left); save("state/comments-seen.json", seen); save("state/comments-queue.json", queue[-200:])
