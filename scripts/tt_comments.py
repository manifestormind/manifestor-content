"""TikTok comment funnel (owner 12/18/2026: "a comment with a call to action under every post, keyword -> automatic reply").
Our account is connected through TikTok's Business API lane (scope comment.list.manage), so Zernio can do this although DMs are closed in the EEA.
1) keeps ONE account-wide automation alive: comment contains the word LETTER -> public reply with the free-letter address
2) under every own TikTok post of the last 7 days: posts our first comment ("Comment LETTER ...") once and pins it
State: state/tt-first-comment.json. Never prints secrets."""
import os, json, urllib.request, urllib.error, urllib.parse
K = os.environ["ZERNIO_API_KEY"]
def call(m, path, body=None, params=None):
    u = "https://zernio.com/api/v1" + path + ("?" + urllib.parse.urlencode(params) if params else "")
    r = urllib.request.Request(u, method=m, data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + K, "Content-Type": "application/json", "User-Agent": "manifestor"})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: return {"_error": e.code, "_body": e.read().decode()[:300]}
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
accs = call("GET", "/accounts").get("accounts", [])
tt = next((a for a in accs if a.get("platform") == "tiktok"), None)
if not tt: print("no tiktok account"); raise SystemExit
aid = tt.get("_id"); prof = tt.get("profileId"); prof = prof if isinstance(prof, str) else (prof or {}).get("_id")
NAME = "TikTok LETTER -> free letter (public reply)"
REPLY = ["Here you go 🤍 Type open.manifestormind.com/free into your browser. The letter is free and ready to print.",
         "Yours 🤍 It's at open.manifestormind.com/free (type it into your browser). Free, printable, takes one evening.",
         "Sent with love 🤍 Free printable letter: open.manifestormind.com/free – type it into your browser.",
         "Here it is 🤍 open.manifestormind.com/free – type it into your browser for the free letter from your future self."]
# ---- 1) automation ----
# owner 12/22/2026: LETTER and FREE must both work. No typoTolerance: "better" is one letter away from "letter" and would trigger it.
KEYS = ["letter", "letters", "leter", "lettr", "lettre", "free", "freebie", "gift", "link"]
EXCL = ["comment letter", "feel free", "feel so free", "feels free", "set free", "set me free", "sets you free", "set you free", "be free", "being free", "free from", "i am free", "i'm free", "im free", "free myself", "break free", "free will"]
def sync(a, want):
    """bring an existing automation to the wanted settings"""
    diff = {k: v for k, v in want.items() if (sorted(a.get(k) or []) != sorted(v) if isinstance(v, list) else a.get(k) != v)}
    if not diff: return "ok"
    r = call("PATCH", "/comment-automations/%s" % (a.get("id") or a.get("_id")), diff)
    return "updated " + ",".join(diff) if "_error" not in r else "update FAIL %s %s" % (r["_error"], r["_body"][:200])
lst = call("GET", "/comment-automations", params={"profileId": prof})
autos = lst.get("automations") or lst.get("data") or (lst if isinstance(lst, list) else [])
if "_error" in lst: print("list automations", lst["_error"], lst["_body"][:120]); autos = []
mine = [a for a in autos if a.get("platform") == "tiktok"]
for a in mine:
    if a.get("name") != NAME:
        d = call("DELETE", "/comment-automations/%s" % (a.get("id") or a.get("_id"))); print("removed old automation", a.get("name"), d.get("_error", "ok"))
if not any(a.get("name") == NAME for a in mine):
    r = call("POST", "/comment-automations", {"profileId": prof, "accountId": aid, "name": NAME, "keywords": KEYS + ["guide", "journal"], "matchMode": "word",
        "typoTolerance": False, "excludeKeywords": EXCL, "commentReply": REPLY[0], "commentReplyVariations": REPLY[1:], "isActive": True})
    print("automation created" if "_error" not in r else "automation FAIL %s %s" % (r["_error"], r["_body"][:200]))
else: print("automation", sync(next(a for a in mine if a.get("name") == NAME), {"keywords": KEYS + ["guide", "journal"], "excludeKeywords": EXCL, "typoTolerance": False}))
# ---- 1b) Instagram: account-wide LETTER automation = instant DM with a button (owner 12/18: replies must not wait for the 3-hourly poll) ----
ig = next((a for a in accs if a.get("platform") == "instagram"), None)
if ig:
    iaid = ig.get("_id"); ipr = ig.get("profileId"); ipr = ipr if isinstance(ipr, str) else (ipr or {}).get("_id")
    INAME = "IG LETTER -> free letter DM (instant)"
    LURL = "https://open.manifestormind.com/free/?utm_source=instagram&utm_medium=dm&utm_campaign=letter_comment"
    il = call("GET", "/comment-automations", params={"profileId": ipr})
    ia = il.get("automations") or il.get("data") or (il if isinstance(il, list) else [])
    have = [a for a in ia if a.get("platform") == "instagram" and a.get("name") == INAME]
    ok = bool(have)
    if not have and "_error" not in il:
        r = call("POST", "/comment-automations", {"profileId": ipr, "accountId": iaid, "name": INAME, "keywords": KEYS, "excludeKeywords": EXCL, "matchMode": "word", "typoTolerance": False, "alsoMatchInDms": True,
            "dmMessage": "Hi {{first_name}}! This is an automatic reply to your comment. Here's your free printable letter from your future self.\n\nWrite it tonight, seal it, open it when you need it. 🤍 – MANIFESTOR MIND",
            "buttons": [{"type": "url", "title": "Get the free letter", "url": LURL}], "linkTracking": False,
            "commentReply": "Sent it to your DMs, {{first_name}} 🤍", "commentReplyVariations": ["Just sent it to your DMs 🤍", "It's in your DMs, {{first_name}} 🤍", "Check your DMs 🤍"], "isActive": True})
        ok = "_error" not in r; print("ig automation created" if ok else "ig automation FAIL %s %s" % (r["_error"], r["_body"][:220]))
    elif have:
        print("ig automation", sync(have[0], {"keywords": KEYS, "excludeKeywords": EXCL, "typoTolerance": False, "alsoMatchInDms": True}))
        # Director 12/21/2026: the free form sits low on the sales page -> DM button must jump straight to it (#sample)
        cur = [b.get("url") for a in have for b in (a.get("buttons") or [])]
        if LURL not in cur:
            hid = have[0].get("_id") or have[0].get("id")
            r = call("PATCH", f"/comment-automations/{hid}", {"buttons": [{"type": "url", "title": "Get the free letter", "url": LURL}]})
            print("ig automation link updated" if "_error" not in r else "ig automation link update FAIL %s %s" % (r["_error"], r["_body"][:200]))
        else: print("ig automation ok")
    else: print("ig automation list error")
    json.dump({"instagram": ok}, open("state/letter-native.json", "w"))
# ---- 2) first comment + pin ----
FIRST = ["Want the free printable letter from your future self? Comment LETTER and we'll reply with it 🤍",
         "Free printable letter from your future self 🤍 Comment LETTER and we'll reply with where to get it.",
         "Comment LETTER for the free printable letter from your future self 🤍"]
seen = load("state/tt-first-comment.json", {})
posts = call("GET", "/inbox/comments", params={"accountId": aid, "platform": "tiktok", "limit": 30})
rows = posts.get("data") or posts.get("posts") or []
if "_error" in posts: print("list posts", posts["_error"], posts["_body"][:120])
new = quiet = 0
for i, p in enumerate(rows):
    vid = str(p.get("id") or p.get("postId") or "")
    if not vid or vid in seen: continue
    if "comment letter" not in json.dumps(p, ensure_ascii=False).lower(): quiet += 1; continue   # owner 12/26/2026: own pinned comment only under posts that ask for LETTER
    if new >= 6: break                       # never a burst
    r = call("POST", "/inbox/comments/" + vid, {"accountId": aid, "message": FIRST[(len(seen)) % len(FIRST)]})
    if "_error" in r: print("comment FAIL", vid, r["_error"], r["_body"][:200]); continue
    cid = str(r.get("commentId") or (r.get("comment") or {}).get("id") or (r.get("data") or {}).get("commentId") or (r.get("data") or {}).get("id") or "")
    pin = call("POST", "/inbox/comments/%s/%s/pin" % (vid, cid), {"accountId": aid}) if cid else {"_error": "no id", "_body": json.dumps(r)[:200]}
    seen[vid] = {"comment": cid, "pinned": "_error" not in pin}; new += 1
    print("comment ok", vid, "pin", "ok" if "_error" not in pin else "FAIL %s %s" % (pin["_error"], pin["_body"][:160]))
    json.dump(seen, open("state/tt-first-comment.json", "w"), indent=1)
# pin retry: TikTok needs a moment before a fresh comment can be pinned
for vid, v in list(seen.items()):
    if v.get("pinned") or not v.get("comment") or v.get("pin_tries", 0) >= 6: continue
    c = call("GET", "/inbox/comments/" + vid, params={"accountId": aid})
    ours = [x for x in (c.get("comments") or []) if str(x.get("id") or x.get("commentId")) == str(v["comment"])]
    pin = call("POST", "/inbox/comments/%s/%s/pin" % (vid, v["comment"]), {"accountId": aid})
    v["pin_tries"] = v.get("pin_tries", 0) + 1; v["pinned"] = "_error" not in pin; v["visible"] = bool(ours)
    print("pin retry", vid, "visible" if ours else "not listed (%d comments)" % len(c.get("comments") or []), "ok" if v["pinned"] else "FAIL " + pin["_body"][:260])
json.dump(seen, open("state/tt-first-comment.json", "w"), indent=1)
open("state/comments-status-tt.txt", "w").write("ok, %d posts seen, %d first comments total, %d new, %d without request\n" % (len(rows), len(seen), new, quiet))
print("tt: posts", len(rows), "new first comments", new)
