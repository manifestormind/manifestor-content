"""Our own first comment under a film that asks for a word (plan field "first_comment", at most every third film; owner 12/30/2026).
Instagram, TikTok (pinned there) through Zernio, Facebook through our page token. One comment per post, never repeated, only on our own posts.
Finds the post by the beginning of its caption. State: state/first-comments.json. Never prints secrets."""
import datetime, glob, json, os, re, urllib.error, urllib.parse, urllib.request, uuid
KEY = os.environ.get("ZERNIO_API_KEY", ""); FT = os.environ.get("FB_PAGE_TOKEN", ""); BASE = "https://zernio.com/api/v1"
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
def norm(t): return re.sub(r"\W+", " ", t or "").strip().lower()
def match(caption, rows):
    """the one post whose own text starts like the caption (first 60 letters), else None"""
    k = norm(caption)[:60]; hit = []
    for r in rows:
        texts = [v for a, v in r.items() if isinstance(v, str) and a in ("caption", "content", "text", "message", "title", "description")]
        if len(k) >= 20 and any(norm(t).startswith(k) for t in texts): hit.append(r)
    return hit[0] if len(hit) == 1 else None
def call(method, path, body=None, params=None):
    u = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    r = urllib.request.Request(u, method=method, data=json.dumps(body).encode() if body else None, headers={"Authorization": "Bearer " + KEY,
        "Content-Type": "application/json", "User-Agent": "ManifestorMind/1.0", "Idempotency-Key": uuid.uuid4().hex})
    try: return json.load(urllib.request.urlopen(r, timeout=90))
    except urllib.error.HTTPError as e: return {"_error": e.code, "_body": e.read().decode()[:200]}
def post_id(pid, ch):
    """the network's own id of a published post, through the Zernio id saved at scheduling (12/30: a fresh TikTok video is missing in the comment list)"""
    z = load("state/zernio-done.json", {}); zid = next((z[k]["zernio"] for k in (pid, pid + "-ttf") if (z.get(k) or {}).get("zernio")), None)
    if not zid: return None
    r = call("GET", "/posts/" + zid); r = r.get("post") or r
    if "_error" in r: print(pid, "zernio post", r["_error"]); return None
    x = next((x for x in r.get("platforms") or [] if x.get("platform") == ch), {})
    i = str(x.get("platformPostId") or ""); u = str(x.get("platformPostUrl") or "")
    v = re.search(r"/video/(\d{15,})", u)
    if ch == "tiktok": i = v.group(1) if v else (i if re.fullmatch(r"\d{15,}", i) else "")
    if not i: print(pid, "no post id yet | status", x.get("status"), "| fields", sorted(x))
    return i if x.get("status") in (None, "published") else None
def wanted(today, days=3):
    lo = (today - datetime.timedelta(days=days)).isoformat(); w = []
    for f in sorted(glob.glob("plan-zernio/*.json")):
        d = os.path.basename(f)[:10]
        if lo <= d <= today.isoformat():
            w += [p for p in load(f, {}).get("posts", []) if p.get("first_comment")]
    return w
def main():
    done = load("state/first-comments.json", {}); todo = [p for p in wanted(datetime.date.today()) if p["id"] not in done]
    if not todo: print("first comments: nothing to do"); return
    accs = call("GET", "/accounts").get("accounts", []); cache = {}
    for p in todo:
        ch = p["channel"]
        if ch == "facebook":
            fb = (load("state/zernio-done.json", {}).get(p["id"]) or {}).get("fb")
            if not fb or not FT: print(p["id"], "waits: no post id"); continue
            q = urllib.parse.urlencode({"access_token": FT, "message": p["first_comment"]}).encode()
            try: r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://graph.facebook.com/v26.0/{fb}/comments", data=q), timeout=60)); done[p["id"]] = {"comment": r.get("id")}; print(p["id"], "comment ok")
            except urllib.error.HTTPError as e: print(p["id"], "facebook not yet", e.code)
            continue
        a = next((x for x in accs if x.get("platform") == ch), None)
        if not a: continue
        aid = a.get("_id")
        if ch not in cache:
            r = call("GET", "/inbox/comments", params={"accountId": aid, "platform": ch, "limit": 30}); rows = r.get("data") or r.get("posts") or []
            if ch == "instagram":     # a fresh post without comments is only in the post list
                r = call("GET", "/external-posts", params={"accountId": aid, "limit": 30}); rows += [x for x in (r.get("posts") or r.get("data") or r.get("items") or [])]
            cache[ch] = rows
        vid = post_id(p["id"], ch)
        if not vid:
            m = match(p["caption"], cache[ch])
            if not m: print(p["id"], "waits: post not found yet"); continue
            vid = str(m.get("platformPostId") or m.get("postId") or m.get("id") or m.get("_id") or "")
        r = call("POST", "/inbox/comments/" + vid, {"accountId": aid, "message": p["first_comment"]})
        if "_error" in r: print(p["id"], "FAIL", r["_error"], r["_body"][:160]); continue
        cid = str(r.get("commentId") or (r.get("comment") or {}).get("id") or (r.get("data") or {}).get("commentId") or (r.get("data") or {}).get("id") or "")
        done[p["id"]] = {"comment": cid, "post": vid}; print(p["id"], "comment ok")
        if ch == "tiktok":            # tt_comments.py pins it (and retries) from this list
            t = load("state/tt-first-comment.json", {}); t[vid] = {"comment": cid, "pinned": False}; json.dump(t, open("state/tt-first-comment.json", "w"), indent=1)
    json.dump(done, open("state/first-comments.json", "w"), indent=1)
if __name__ == "__main__": main()
