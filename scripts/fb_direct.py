"""MANIFESTOR MIND – Facebook Page publishing straight through Meta's Graph API (free; owner 12/16/2026, option A:
Facebook leaves Zernio so the free Zernio slot goes to TikTok). Never prints secrets.
Reads the same plan-zernio/<day>-am|pm.json "facebook" posts and schedules today + tomorrow natively on the Page
(scheduled_publish_time) at the same ET slots as zernio_auto.py. Idempotent through state/zernio-done.json (key = post id,
value {"fb": <id>, "at": ...}). Needs secrets FB_PAGE_ID and FB_PAGE_TOKEN (a non-expiring Page token); idle without them.
Types: image -> /photos, carousel -> unpublished photos + /feed attached_media, reel -> /video_reels (start, hosted file_url, finish SCHEDULED)."""
import os, sys, json, time, datetime, urllib.request, urllib.parse, urllib.error
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
PAGE, TOKEN = os.environ.get("FB_PAGE_ID") or "1388556527676541", os.environ.get("FB_PAGE_TOKEN")
V = "v26.0"; G = f"https://graph.facebook.com/{V}"; ET = ZoneInfo("America/New_York")
SLOTS = ["07:30", "09:30", "11:30", "14:00", "16:00", "18:30", "20:30", "22:00"]
SLOTS4 = ["07:30", "11:30", "16:00", "20:30"]   # Producer 12/23: days with up to 4 posts are spread over the whole day


def api(path, data=None, method="POST", base=G, headers=None):
    body = (b"" if headers else urllib.parse.urlencode({**(data or {}), "access_token": TOKEN}).encode()) if method == "POST" else None
    url = base + path + ("" if method == "POST" else "?" + urllib.parse.urlencode({**(data or {}), "access_token": TOKEN}))
    r = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try: return json.load(urllib.request.urlopen(r, timeout=180))
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:400].replace(TOKEN or "-", "***")
        return {"_error": e.code, "_body": t}


def load(f, d):
    try: return json.load(open(f))
    except Exception: return d


def save(f, o):
    os.makedirs(os.path.dirname(f) or ".", exist_ok=True); json.dump(o, open(f, "w"), indent=1, ensure_ascii=False)


def tg(text):
    try:
        import tg as T; T.send(text)
    except Exception as e: print("tg failed", type(e).__name__)


FB_CTA = "Want a free printable letter from your future self? Comment LETTER and we'll reply with it."
HOME_LINK = ("https://manifestormind.com/?", "https://manifestormind.com?")
def free_letter_link(link):
    """One free offer everywhere (owner 12/21): a plain shop-homepage link goes to the free letter page, same UTM. Product links stay.
    Fix 12/24: this lived only in zernio_auto.py, which skips Facebook, so it never reached the Page."""
    if link.startswith(HOME_LINK):
        return "Free printable letter: https://open.manifestormind.com/free/?" + link.split("?", 1)[1]
    return link


def text(p):
    c = p["caption"]
    if p.get("type") == "carousel" and not (p.get("funnel") or "Comment GUIDE" in c or "Comment LETTER" in c):   # 12/26/2026: only carousels ask (Facebook demotes comment requests); others carry the plain link
        # before 12/26: on every post (owner 12/18)
        L = c.rstrip().split("\n"); i = len(L)
        while i > 0 and L[i - 1].strip().startswith("#"): i -= 1
        c = "\n".join(L[:i]).rstrip() + "\n\n" + FB_CTA + ("\n\n" + "\n".join(L[i:]) if L[i:] else "")
    link = p.get("link")
    return c + ("\n\n" + free_letter_link(link) if link and link not in c else "")


def publish(p, ts):
    t = p.get("type")
    if t == "image":
        r = api(f"/{PAGE}/photos", {"url": p["media_url"], "caption": text(p), "published": "false", "scheduled_publish_time": ts})
        return r.get("post_id") or r.get("id"), r
    if t == "carousel":
        ids = []
        us = (p.get("media_urls") or [p["media_url"]])[:10]
        if "Comment LETTER" in text(p) and len(us) < 10: us = us + ["https://manifestormind.github.io/manifestor-content/media/img/cta-letter.jpg"]
        for u in us:
            r = api(f"/{PAGE}/photos", {"url": u, "published": "false", "temporary": "true"})
            if "id" not in r: return None, r
            ids.append(r["id"])
        d = {"message": text(p), "published": "false", "scheduled_publish_time": ts}
        for i, x in enumerate(ids): d[f"attached_media[{i}]"] = json.dumps({"media_fbid": x})
        r = api(f"/{PAGE}/feed", d); return r.get("id"), r
    if t == "reel":
        s = api(f"/{PAGE}/video_reels", {"upload_phase": "start"})
        vid = s.get("video_id")
        if not vid: return None, s
        u = api(f"/{vid}", {}, base=f"https://rupload.facebook.com/video-upload/{V}",
                headers={"Authorization": "OAuth " + TOKEN, "file_url": p["media_url"]})
        if not u.get("success"): return None, u
        r = api(f"/{PAGE}/video_reels", {"upload_phase": "finish", "video_id": vid, "video_state": "SCHEDULED",
                                          "scheduled_publish_time": ts, "description": text(p), "title": (p.get("title") or "")[:90],
                                          **({"is_ai_generated": "true"} if p.get("ai") else {})})
        return (vid if r.get("success") else None), r
    return None, {"_error": "type", "_body": t}


def key(m):
    return " ".join((m or "").split())[:80]


def existing():
    """message starts of the Page's scheduled posts and posts published in the last 3 days (guards against double posting)"""
    ks = set()
    for edge in ("scheduled_posts", "published_posts"):
        x = api(f"/{PAGE}/{edge}", {"fields": "message,created_time", "limit": "60"}, method="GET")
        for q in x.get("data", []): ks.add(key(q.get("message")))
    return ks


def dedupe():
    """delete duplicate SCHEDULED (not yet public) posts: same text + same time -> keep the one recorded in state, else the first"""
    known = {str(v.get("fb")) for v in load("state/zernio-done.json", {}).values() if v.get("fb")}
    x = api(f"/{PAGE}/scheduled_posts", {"fields": "message,scheduled_publish_time", "limit": "100"}, method="GET")
    groups = {}
    for q in x.get("data", []): groups.setdefault((key(q.get("message")), q.get("scheduled_publish_time")), []).append(q["id"])
    for g, ids in groups.items():
        if len(ids) < 2: continue
        keep = next((i for i in ids if i in known or any(i.endswith("_" + k.split("_")[-1]) for k in known)), ids[0])
        for i in ids:
            if i == keep: continue
            r = api(f"/{i}", {}, method="DELETE")
            print("deleted dup", i, "keep", keep, g[0][:40], r.get("_error", ""), str(r.get("_body", ""))[:100])


def dedupe_published():
    """owner approved 12/17: delete duplicate PUBLISHED posts from the last 2 days; keep the copy with most reactions+comments"""
    x = api(f"/{PAGE}/published_posts", {"fields": "message,created_time,reactions.summary(true),comments.summary(true)", "limit": "30"}, method="GET")
    if "_error" in x:
        print("reactions not readable, retry without:", str(x.get("_body"))[:150])
        x = api(f"/{PAGE}/published_posts", {"fields": "message,created_time", "limit": "30"}, method="GET")
    print("published posts read:", len(x.get("data", [])), x.get("_error", ""))
    since = (datetime.datetime.utcnow() - datetime.timedelta(days=2)).strftime("%Y-%m-%dT%H")
    groups = {}
    for q in x.get("data", []):
        if q.get("created_time", "") < since: continue
        groups.setdefault(key(q.get("message")), []).append(q)
    for g, qs in groups.items():
        if len(qs) < 2: continue
        sc = lambda q: q.get("reactions", {}).get("summary", {}).get("total_count", 0) + q.get("comments", {}).get("summary", {}).get("total_count", 0)
        qs.sort(key=sc, reverse=True)
        for q in qs[1:]:
            r = api(f"/{q['id']}", {}, method="DELETE")
            print("deleted published dup", q["id"], "score", sc(q), "kept", qs[0]["id"], "score", sc(qs[0]), g[:40], r.get("_error", ""), str(r.get("_body", ""))[:100])


def main():
    if not (PAGE and TOKEN): print("fb_direct idle (no FB_PAGE_ID/FB_PAGE_TOKEN)"); return
    if os.path.exists("state/fb-direct-off.txt"): print("fb_direct off"); return
    import tg as T
    now = T.ny_now().replace(tzinfo=None); today = now.strftime("%Y-%m-%d")
    tomorrow = (now + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    done = load("state/zernio-done.json", {}); log = []
    seen = existing()
    for day in (today, tomorrow):
        if day == tomorrow and not os.path.exists(f"state/critic/{day}.ok") and now.hour < 20: continue
        posts = []
        for slot in ("am", "pm"): posts += load(f"plan-zernio/{day}-{slot}.json", {"posts": []})["posts"]
        mine = [p for p in posts if p.get("channel") == "facebook"]
        if os.path.exists("state/social-paused.txt"): mine = [p for p in mine if p.get("owner_ok")]   # owner 12/28/2026: only posts he approved
        mine = [p for p in mine if not (p.get("film") and not p.get("ai"))]   # a film without the AI label never goes out
        late = 0
        for i, p in enumerate(mine):
            if p["id"] in done: continue
            if key(text(p)) in seen:
                done[p["id"]] = {"fb": "dup-skip", "at": day}; save("state/zernio-done.json", done); print("skip, already on page:", p["id"]); continue
            t = datetime.datetime.strptime(f"{day} {p.get('time') or (SLOTS4 if len(mine) <= 4 else SLOTS)[min(i, len(SLOTS) - 1)]}", "%Y-%m-%d %H:%M")
            if t < now + datetime.timedelta(minutes=15): t = now + datetime.timedelta(minutes=20 + 20 * late); late += 1
            ts = int(t.replace(tzinfo=ET).timestamp())
            pid, r = publish(p, ts)
            if not pid:
                print("fb fail", p["id"], r.get("_error"), str(r.get("_body", r))[:200])
                if r.get("_error") in (400, 403) and "OAuth" in str(r.get("_body", "")): tg("⚠️ Facebook token prestal platiť – treba ho obnoviť (napíš Claudovi)."); return
                tg(f"⚠️ Facebook {p['id']} sa nepodarilo naplánovať (skúsim pri ďalšom behu)."); continue
            done[p["id"]] = {"fb": pid, "at": t.strftime("%Y-%m-%dT%H:%M:00")}; save("state/zernio-done.json", done)
            log.append(f"{t:%H:%M} FB {p.get('type')}")
            time.sleep(2)
    if log: tg("🗓 Facebook naplánovaný priamo (čas USA ET):\n" + "\n".join(log[:20]))
    print("\n".join(log) or "fb: nothing new")


def check():
    """read-only test of the secrets: Page name + permissions; prints nothing secret"""
    if not (PAGE and TOKEN): print("missing FB_PAGE_ID/FB_PAGE_TOKEN"); sys.exit(1)
    r = api(f"/{PAGE}", {"fields": "name,id"}, method="GET")
    d = api("/debug_token", {"input_token": TOKEN}, method="GET").get("data", {})
    print("page:", r.get("name"), r.get("_error", ""), "| token type:", d.get("type"), "| expires:", d.get("expires_at"),
          "| scopes:", ",".join(d.get("scopes", [])))
    if "_error" in r: sys.exit(1)
    for edge in ("published_posts", "scheduled_posts"):
        x = api(f"/{PAGE}/{edge}", {"fields": "created_time,scheduled_publish_time,message", "limit": "25"}, method="GET")
        print("==", edge, x.get("_error", ""), str(x.get("_body", ""))[:150])
        for q in x.get("data", []):
            print(" ", q.get("created_time", ""), q.get("scheduled_publish_time", ""), (q.get("message") or "")[:50].replace("\n", " "))
    x = api(f"/{PAGE}/video_reels", {"fields": "created_time,status,description", "limit": "10"}, method="GET")
    print("== reels", x.get("_error", ""))
    for q in x.get("data", []): print(" ", q.get("created_time", ""), (q.get("status") or {}).get("video_status", ""), (q.get("description") or "")[:40].replace("\n", " "))


if __name__ == "__main__":
    {"check": check, "dedupe": dedupe, "dedupe_published": dedupe_published}.get((sys.argv[1:] or [""])[0], main)()
