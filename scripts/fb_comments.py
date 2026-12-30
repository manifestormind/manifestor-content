"""Facebook page comments via our own Meta app (owner 12/17/2026; Zernio no longer has the FB page).
1) keyword comments (guide / journal / free / letter) -> short public reply with the free printable letter address
2) every other new comment -> state/comments-queue.json (platform "facebook_direct") for the Community agent
3) items in state/replies-out.json with platform "facebook_direct" -> posted as page replies, then removed
Never prints secrets. Stores only comment ids and text (public)."""
import os, re, json, urllib.request, urllib.parse, urllib.error
T = os.environ.get("FB_PAGE_TOKEN"); P = os.environ.get("FB_PAGE_ID") or "1388556527676541"
G = "https://graph.facebook.com/v26.0"
KW = re.compile(r"\b(guide|journal|free|freebie|gift|link|letters?|leter|lettr|lettre)\b|^\W*manifest\W*$", re.I)   # MANIFEST alone: older posts still ask for it (12/30/2026)
REPLY = "Thank you 🤍 Here's a free printable letter from your future self: type open.manifestormind.com/free into your browser."
JREPLY = "Here you go 🤍 The free 7-day gratitude journal is at open.manifestormind.com/journal (type it into your browser)."
LET = re.compile(r"\b(letters?|leter|lettr|lettre)\b", re.I)   # everything else gets the journal (12/29/2026)
def api(path, data=None, method="GET"):
    q = {"access_token": T}
    if method == "GET" and data: q.update(data)
    u = G + path + "?" + urllib.parse.urlencode(q)
    r = urllib.request.Request(u, method=method, data=urllib.parse.urlencode(data).encode() if (data and method == "POST") else None)
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e:
        try: m = json.loads(e.read().decode()).get("error", {}).get("message", "")
        except Exception: m = ""
        return {"_error": e.code, "_msg": m[:160]}
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
def save(f, o): json.dump(o, open(f, "w"), indent=1, ensure_ascii=False)
if not T: print("no token"); raise SystemExit
seen = load("state/comments-seen.json", {}); queue = load("state/comments-queue.json", [])
posts = api(f"/{P}/published_posts", {"fields": "id,comments.limit(50){id,message,from,created_time}", "limit": "40"})
if "_error" in posts: print("fb comments error", posts["_error"], posts["_msg"]); raise SystemExit
pub = q = 0
for p in posts.get("data", []):
    for c in (p.get("comments") or {}).get("data", []):
        cid = c["id"]; key = "fb:" + cid; text = (c.get("message") or "").strip()
        if key in seen: continue
        if (c.get("from") or {}).get("id") == P: seen[key] = "own"; continue
        if KW.search(text) and len(re.findall(r"[A-Za-z']+", text)) <= 3 and not re.search(r"(free will|set free|be free|break free|feel free)", text, re.I):   # "I feel so free today" is a real comment, not a request
            r = api(f"/{cid}/comments", {"message": REPLY if LET.search(text) else JREPLY}, "POST")
            seen[key] = "keyword-public" if "_error" not in r else "keyword-fail"; pub += "_error" not in r
            if "_error" in r: print("reply fail", r["_error"], r["_msg"])
        else:
            queue.append({"postId": p["id"], "accountId": "fb-page", "commentId": cid, "platform": "facebook_direct", "text": text[:400]}); seen[key] = "queued"; q += 1
out = load("state/replies-out.json", []); left = []
for x in out:
    if x.get("platform") != "facebook_direct" or x.get("sent"): left.append(x); continue
    r = api(f"/{x['commentId']}/comments", {"message": x["message"][:600]}, "POST")
    if "_error" in r: left.append(x); print("reply fail", r["_error"], r["_msg"])
    else: pub += 1
save("state/replies-out.json", left); save("state/comments-seen.json", seen); save("state/comments-queue.json", queue[-200:])
open("state/comments-status-fb.txt", "w").write("ok, %d posts read, %d public replies, %d queued\n" % (len(posts.get("data", [])), pub, q))
print(f"fb: public replies {pub}, queued {q}")
