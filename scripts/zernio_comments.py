"""Comments on our IG + FB posts via Zernio Comments API. Never prints secrets.
1) keyword comments (MANIFEST / GUIDE / FREE / JOURNAL / YES PLEASE) -> private reply (DM) with the free guide + short public reply
2) every other new comment -> state/comments-queue.json for the Community agent (Claude) to answer with a real, human reply
3) replies the agent wrote to state/replies-out.json -> posted, then marked sent
State: state/comments-seen.json. Only commenter text and ids are stored (public data), no other personal data."""
import os, json, re, urllib.request, urllib.parse, urllib.error, uuid
KEY = os.environ["ZERNIO_API_KEY"]; BASE = "https://zernio.com/api/v1"
GUIDE = "https://open.manifestormind.com/journal/?utm_source=instagram&utm_medium=dm&utm_campaign=leadmagnet_7day"
# Director 12/14/2026: only the explicit CTA words, so ordinary comments ("I'm manifesting this") get a human reply, not a DM
KW = re.compile(r"\b(guide|journal|letters?|leter|lettr|lettre|free|freebie|gift|link)\b|^\W*manifest\W*$", re.I)
MAN = re.compile(r"^\W*manifest\W*$", re.I)   # 12/30/2026: older posts ask "Comment MANIFEST"; only the word alone counts, the instant automations do not know it, so this script answers
LET = re.compile(r"\b(letters?|leter|lettr|lettre)\b", re.I)   # same words as KEYS in tt_comments.py
LETTER = "https://open.manifestormind.com/free/?utm_source=instagram&utm_medium=dm&utm_campaign=letter_comment"
def call(method, path, body=None, params=None):
    u = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    r = urllib.request.Request(u, method=method, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "ManifestorMind/1.0",
                 "Idempotency-Key": uuid.uuid4().hex})
    try: return json.load(urllib.request.urlopen(r, timeout=90))
    except urllib.error.HTTPError as e: return {"_error": e.code, "_body": e.read().decode()[:400]}
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
def save(f, o): json.dump(o, open(f, "w"), indent=1, ensure_ascii=False)
accs = call("GET", "/accounts").get("accounts", [])
ours = {a.get("_id") for a in accs}
pr = next((a.get("profileId") for a in accs if a.get("profileId")), None)
profile = pr.get("_id") if isinstance(pr, dict) else pr
native = load("state/guide-native.json", {}); letter_native = load("state/letter-native.json", {}).get("instagram"); journal_native = load("state/letter-native.json", {}).get("ig_journal")
seen = load("state/comments-seen.json", {}); queue = load("state/comments-queue.json", [])
# Operator 12/21/2026: our own pinned TikTok CTA comments (tt_comments.py) came back as "new" comments; skip them by id and exact text
own_ids = {str(v.get("comment")) for v in [*load("state/tt-first-comment.json", {}).values(), *load("state/first-comments.json", {}).values()] if isinstance(v, dict) and v.get("comment")}
OWN_TEXT = {p.get("first_comment") for f in __import__("glob").glob("plan-zernio/*.json") for p in load(f, {}).get("posts", []) if p.get("first_comment")} | {"Want the free printable letter from your future self? Comment LETTER and we'll reply with it 🤍",
            "Free printable letter from your future self 🤍 Comment LETTER and we'll reply with where to get it.",
            "Comment LETTER for the free printable letter from your future self 🤍"}
r = call("GET", "/inbox/comments", params={"profileId": profile, "limit": 50})
if "_error" in r:
    print("comments list error", r["_error"], r["_body"]); open("state/comments-status.txt", "w").write(f"error {r['_error']}: {r['_body'][:200]}\n"); raise SystemExit
rows = r.get("data") or r.get("posts") or r.get("items") or []
open("state/comments-status.txt", "w").write(f"ok, {len(rows)} posts with comments\n")
dm = pub = q = 0
dbg = {}
for row in rows:
    pid = row.get("postId") or row.get("id") or row.get("_id"); aid = row.get("accountId")
    if isinstance(aid, dict): aid = aid.get("_id")
    plat = row.get("platform", "")
    if not row.get("commentCount"): continue
    c = call("GET", f"/inbox/comments/{pid}", params={"accountId": aid})
    lst0 = c.get("comments") or []
    if lst0 and "comment_keys" not in dbg and isinstance(lst0[0], dict): dbg["comment_keys"] = list(lst0[0].keys())
    for cm in (c.get("comments") or c.get("data") or []):
        cid = cm.get("id") or cm.get("commentId") or cm.get("_id"); text = (cm.get("text") or cm.get("message") or "").strip()
        author = cm.get("from") or cm.get("author") or {}
        if not cid or cid in seen: continue
        if (author.get("id") if isinstance(author, dict) else None) in ours or cm.get("isOwn") or cm.get("fromOwner") \
                or str(cid) in own_ids or text in OWN_TEXT: seen[cid] = "own"; continue
        # 12/20/2026 owner: a real comment that only MENTIONS "letter" (e.g. a brand's comment on IG) must get a human reply, never silence.
        # Native automation is assumed only when the comment is basically just the keyword (max 3 words).
        short_kw = KW.search(text) and len(re.findall(r"[A-Za-z']+", text)) <= 3 and not re.search(r"(free will|set free|be free|break free|feel free)", text, re.I)
        if MAN.match(text) and plat == "tiktok":   # TikTok has no private reply
            x = call("POST", f"/inbox/comments/{pid}", {"accountId": aid, "commentId": cid, "message": "Here you go 🤍 Type open.manifestormind.com/journal into your browser. The 7-day journal is free."})
            if "_error" in x: print("tiktok manifest reply fail", x["_error"]); continue
            pub += 1; seen[cid] = "keyword-public"; continue
        if short_kw and not MAN.match(text) and (row.get("platform") == "tiktok" or (letter_native and LET.search(text)) or (journal_native and plat == "instagram")):
            if plat == "instagram":   # owner 12/20: the DM is invisible to others; always answer publicly too, so nobody sees silence
                x = call("POST", f"/inbox/comments/{pid}", {"accountId": aid, "commentId": cid,
                    "message": "Just sent it to your DMs 🤍 If you don't see it, check your message requests."})
                if "_error" in x: print("ig public reply fail", x["_error"]); continue
                pub += 1
            seen[cid] = "native"; continue  # Zernio account-wide automation answers within seconds (TikTok public reply / Instagram DM)
        if short_kw and (pid in native or str(row.get('platformPostId') or '') in native):
            seen[cid] = "native"; continue  # instant native DM already handles this post
        if short_kw:
            if LET.search(text):
                m = ("Hi! This is an automatic reply to your comment. Here's your free printable letter from your future self: " + LETTER +
                     "\n\nWrite it tonight, seal it, open it when you need it. 🤍 – MANIFESTOR MIND")
            else:
                m = ("Hi! This is an automatic reply to your comment. Here's the free 7-Day Gratitude Journal (print + tablet). Tell us where to send it and it's in your inbox in a minute: " + GUIDE +
                     "\n\nStart tonight with three small thank-yous. 🤍 – MANIFESTOR MIND")
            x = call("POST", f"/inbox/comments/{pid}/{cid}/private-reply", {"accountId": aid, "message": m})
            ok = "_error" not in x; dm += ok
            call("POST", f"/inbox/comments/{pid}", {"accountId": aid, "commentId": cid,
                 "message": "Sent it to your DMs 🤍" if ok else "Our DM didn't go through. Type open.manifestormind.com/journal into your browser for the free journal 🤍"}); pub += 1
            seen[cid] = "keyword-dm" if ok else "keyword-public"
        else:
            queue.append({"postId": pid, "accountId": aid, "commentId": cid, "platform": plat, "text": text[:400]}); seen[cid] = "queued"; q += 1
out = load("state/replies-out.json", []); left = []
for x in out:
    if x.get("platform") in ("facebook_direct", "youtube"): left.append(x); continue   # posted by fb_comments.py / the YouTube Apps Script
    if x.get("sent"): continue
    res = call("POST", f"/inbox/comments/{x['postId']}", {"accountId": x["accountId"], "commentId": x["commentId"], "message": x["message"][:600]})
    if "_error" in res: left.append(x); print("reply fail", res["_error"])
    else: pub += 1
save("state/comments-debug.json", dbg); save("state/replies-out.json", left); save("state/comments-seen.json", seen); save("state/comments-queue.json", queue[-200:])
print(f"dm {dm}, public replies {pub}, queued {q}")
