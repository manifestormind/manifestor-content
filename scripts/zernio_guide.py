"""Native instant comment-to-DM ("Comment GUIDE") for each published Instagram post whose caption says "Comment GUIDE".
Idempotent: one automation per post (state/guide-native.json). The 3-hourly comments Action (zernio_comments.py) skips
keyword DMs on posts that have a native automation, so nobody gets two DMs; it stays as fallback for all other posts.
Prints counts and key names only, never ids/tokens. DRY=1 lists what it would do."""
import os, json, re, urllib.request, urllib.parse, urllib.error, uuid
KEY = os.environ["ZERNIO_API_KEY"]; BASE = "https://zernio.com/api/v1"; DRY = os.environ.get("DRY") == "1"
FREE = "https://open.manifestormind.com/journal/?utm_source=instagram&utm_medium=dm&utm_campaign=leadmagnet_7day"
DM = ("Hi {{first_name}}! This is an automatic reply to your comment. Here's the free 7-Day Gratitude Journal "
      "(print + tablet). Tell us where to send it and it's in your inbox in a minute.\n\nStart tonight with three small thank-yous. 🤍 – MANIFESTOR MIND")
def call(method, path, body=None, params=None):
    u = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    r = urllib.request.Request(u, method=method, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "ManifestorMind/1.0", "Idempotency-Key": uuid.uuid4().hex})
    try: return json.load(urllib.request.urlopen(r, timeout=90))
    except urllib.error.HTTPError as e: return {"_error": e.code, "_body": e.read().decode()[:300]}
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
accs = call("GET", "/accounts").get("accounts", [])
ig = next((a for a in accs if a.get("platform") == "instagram"), None)
if not ig: print("no instagram account"); raise SystemExit
aid = ig.get("_id") or ig.get("id"); pr = ig.get("profileId"); pr = pr.get("_id") if isinstance(pr, dict) else pr
r = call("GET", "/external-posts", params={"accountId": aid, "limit": 50})
if "_error" in r: print("external-posts error", r["_error"], r["_body"]); raise SystemExit
if load("state/letter-native.json", {}).get("ig_journal"): print("account-wide JOURNAL automation answers every post, nothing to create"); raise SystemExit
rows = r.get("posts") or r.get("data") or r.get("items") or []
print("external posts:", len(rows), "keys:", sorted(rows[0].keys()) if rows and isinstance(rows[0], dict) else None)
done = load("state/guide-native.json", {})
made = 0
for p in rows:
    cap = p.get("caption") or p.get("content") or p.get("text") or ""
    mid = p.get("platformPostId") or p.get("mediaId") or p.get("id") or p.get("_id")
    w = re.search(r"comment\s+[\"“]?(guide|journal)\b", cap, re.I)
    if not mid or not w or mid in done: continue
    w = w.group(1).upper()
    print(w, "post found:", "dry" if DRY else "creating")
    if DRY: continue
    x = call("POST", "/comment-automations", {"profileId": pr, "accountId": aid, "name": w + " " + str(mid)[-6:], "platformPostId": mid,
        "keywords": [w], "matchMode": "word", "dmMessage": DM,
        "buttons": [{"type": "url", "title": "Get the free journal", "url": FREE}], "commentReply": "Sent it to your DMs, {{first_name}} 🤍"})
    if "_error" in x: print("create error", x["_error"], x["_body"]); continue
    done[mid] = "created"; made += 1
json.dump(done, open("state/guide-native.json", "w"), indent=1)
print("created:", made, "| tracked:", len(done))
