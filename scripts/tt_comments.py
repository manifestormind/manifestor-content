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
JNAME = "TikTok JOURNAL -> free 7-day journal (public reply)"   # 12/29/2026: one free offer = the journal; LETTER keeps its letter
JREPLY = ["Here you go 🤍 Type open.manifestormind.com/journal into your browser. The 7-day journal is free.",
          "Yours 🤍 It's at open.manifestormind.com/journal (type it into your browser). Free, two minutes a day.",
          "Sent with love 🤍 Free 7-day gratitude journal: open.manifestormind.com/journal – type it into your browser."]
JKEYS = ["journal", "journals", "guide", "free", "freebie", "gift", "link"]
NAME = "TikTok LETTER -> free letter (public reply)"
REPLY = ["Here you go 🤍 Type open.manifestormind.com/free into your browser. The letter is free and ready to print.",
         "Yours 🤍 It's at open.manifestormind.com/free (type it into your browser). Free, printable, takes one evening.",
         "Sent with love 🤍 Free printable letter: open.manifestormind.com/free – type it into your browser.",
         "Here it is 🤍 open.manifestormind.com/free – type it into your browser for the free letter from your future self."]
# ---- 1) automation ----
# owner 12/22/2026: LETTER and FREE must both work. No typoTolerance: "better" is one letter away from "letter" and would trigger it.
# 12/30/2026: on Instagram FREE, GIFT and LINK sent the old letter while every other place gave the journal. Now everywhere: LETTER = letter, all the rest = journal.
LKEYS = ["letter", "letters", "leter", "lettr", "lettre"]
EXCL = ["comment letter", "comment journal", "feel free", "feel so free", "feels free", "set free", "set me free", "sets you free", "set you free", "be free", "being free", "free from", "i am free", "i'm free", "im free", "free myself", "break free", "free will"]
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
    if a.get("name") not in (NAME, JNAME):
        d = call("DELETE", "/comment-automations/%s" % (a.get("id") or a.get("_id"))); print("removed old automation", a.get("name"), d.get("_error", "ok"))
if not any(a.get("name") == NAME for a in mine):
    r = call("POST", "/comment-automations", {"profileId": prof, "accountId": aid, "name": NAME, "keywords": LKEYS, "matchMode": "word",
        "typoTolerance": False, "excludeKeywords": EXCL, "commentReply": REPLY[0], "commentReplyVariations": REPLY[1:], "isActive": True})
    print("automation created" if "_error" not in r else "automation FAIL %s %s" % (r["_error"], r["_body"][:200]))
else: print("automation", sync(next(a for a in mine if a.get("name") == NAME), {"keywords": LKEYS, "excludeKeywords": EXCL, "typoTolerance": False}))
if not any(a.get("name") == JNAME for a in mine):
    r = call("POST", "/comment-automations", {"profileId": prof, "accountId": aid, "name": JNAME, "keywords": JKEYS, "matchMode": "word",
        "typoTolerance": False, "excludeKeywords": EXCL + ["my journal", "journal every", "journaling"], "commentReply": JREPLY[0], "commentReplyVariations": JREPLY[1:], "isActive": True})
    print("journal automation created" if "_error" not in r else "journal automation FAIL %s %s" % (r["_error"], r["_body"][:200]))
else: print("journal automation ok")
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
        r = call("POST", "/comment-automations", {"profileId": ipr, "accountId": iaid, "name": INAME, "keywords": LKEYS, "excludeKeywords": EXCL, "matchMode": "word", "typoTolerance": False, "alsoMatchInDms": True,
            "dmMessage": "Hi {{first_name}}! This is an automatic reply to your comment. Here's your free printable letter from your future self.\n\nWrite it tonight, seal it, open it when you need it. 🤍 – MANIFESTOR MIND",
            "buttons": [{"type": "url", "title": "Get the free letter", "url": LURL}], "linkTracking": False,
            "commentReply": "Sent it to your DMs, {{first_name}} 🤍", "commentReplyVariations": ["Just sent it to your DMs 🤍", "It's in your DMs, {{first_name}} 🤍", "Check your DMs 🤍"], "isActive": True})
        ok = "_error" not in r; print("ig automation created" if ok else "ig automation FAIL %s %s" % (r["_error"], r["_body"][:220]))
    elif have:
        print("ig automation", sync(have[0], {"keywords": LKEYS, "excludeKeywords": EXCL, "typoTolerance": False, "alsoMatchInDms": True}))
        # Director 12/21/2026: the free form sits low on the sales page -> DM button must jump straight to it (#sample)
        cur = [b.get("url") for a in have for b in (a.get("buttons") or [])]
        if LURL not in cur:
            hid = have[0].get("_id") or have[0].get("id")
            r = call("PATCH", f"/comment-automations/{hid}", {"buttons": [{"type": "url", "title": "Get the free letter", "url": LURL}]})
            print("ig automation link updated" if "_error" not in r else "ig automation link update FAIL %s %s" % (r["_error"], r["_body"][:200]))
        else: print("ig automation ok")
    else: print("ig automation list error")
    # JOURNAL on any Instagram post = instant DM with the journal button (owner 12/30/2026)
    IJ = "IG JOURNAL -> free 7-day journal DM (instant)"; jok = any(a.get("platform") == "instagram" and a.get("name") == IJ for a in ia)
    if not jok and "_error" not in il:
        r = call("POST", "/comment-automations", {"profileId": ipr, "accountId": iaid, "name": IJ, "keywords": JKEYS, "excludeKeywords": EXCL + ["my journal", "journaling"], "matchMode": "word", "typoTolerance": False, "alsoMatchInDms": True,
            "dmMessage": "Hi {{first_name}}! This is an automatic reply to your comment. Here's your free 7-day gratitude journal: two calm minutes a day.\n\nTap below, tell us where to send it, and it's in your inbox in a minute. 🤍 – MANIFESTOR MIND",
            "buttons": [{"type": "url", "title": "Get the free journal", "url": "https://open.manifestormind.com/journal/?utm_source=instagram&utm_medium=dm&utm_campaign=journal_comment"}], "linkTracking": False,
            "commentReply": "Sent it to your DMs, {{first_name}} 🤍", "commentReplyVariations": ["Just sent it to your DMs 🤍", "It's in your DMs, {{first_name}} 🤍"], "isActive": True})
        jok = "_error" not in r; print("ig journal automation created" if jok else "ig journal automation FAIL %s %s" % (r["_error"], r["_body"][:220]))
    elif jok: print("ig journal automation", sync(next(a for a in ia if a.get("platform") == "instagram" and a.get("name") == IJ), {"keywords": JKEYS, "excludeKeywords": EXCL + ["my journal", "journaling"], "typoTolerance": False, "alsoMatchInDms": True}))
    json.dump({"instagram": ok, "ig_journal": jok}, open("state/letter-native.json", "w"))
# ---- 2) first comment + pin ----
JFIRST = ["Want the free 7-day gratitude journal? Comment JOURNAL and we'll reply with it 🤍",
          "Free 7-day gratitude journal 🤍 Comment JOURNAL and we'll reply with where to get it.",
          "Comment JOURNAL for the free 7-day gratitude journal 🤍"]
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
    low = json.dumps(p, ensure_ascii=False).lower()
    if "comment letter" not in low and "comment journal" not in low: quiet += 1; continue   # owner 12/26/2026: own pinned comment only under posts that ask for LETTER
    if new >= 6: break                       # never a burst
    r = call("POST", "/inbox/comments/" + vid, {"accountId": aid, "message": (JFIRST if "comment journal" in low else FIRST)[len(seen) % 3]})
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
