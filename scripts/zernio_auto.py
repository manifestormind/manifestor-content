"""Automatic Instagram reels via Zernio with Meta-library music. Never prints secrets.
  sweep   : move instagram reel entries from plan/*.json (today and later) to plan-zernio/ so Make no longer publishes them
  publish : publish today's (ET) slot entries from plan-zernio/ with an auto-chosen, never-repeated track
Music rule: heavy/988/sad captions -> calm instrumental only; others -> trending (top of Meta charts) mixed with calm handpan/ambient."""
import os, sys, json, glob, random, shutil, datetime, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, os.path.dirname(__file__))
KEY = os.environ["ZERNIO_API_KEY"]; BASE = "https://zernio.com/api/v1"
def call(method, path, body=None, params=None):
    u = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    r = urllib.request.Request(u, method=method, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "ManifestorMind/1.0"})
    try: return json.load(urllib.request.urlopen(r, timeout=120))
    except urllib.error.HTTPError as e: return {"_error": e.code, "_body": e.read().decode()[:500]}
    except (urllib.error.URLError, TimeoutError) as e: return {"_error": 599, "_body": type(e).__name__}
def tg(text):
    try:
        import tg as T; T.send(text)
    except Exception as e: print("tg failed", type(e).__name__)
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
def save(f, o): os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(o, open(f, "w"), indent=1, ensure_ascii=False)
def today_et():
    import tg as T; return T.ny_now().strftime("%Y-%m-%d")
def sweep():
    n = 0; t = today_et()
    for f in sorted(glob.glob("plan/20*-*.json")):
        b = os.path.basename(f)
        if b[:10] < t: continue
        d = json.load(open(f)); keep, move = [], []
        for p in d["posts"]: (move if p.get("channel") in ("instagram", "facebook") else keep).append(p)
        if not move: continue
        z = load("plan-zernio/" + b, {"posts": []}); ids = {p["id"] for p in z["posts"]}
        z["posts"] += [p for p in move if p["id"] not in ids]; save("plan-zernio/" + b, z)
        d["posts"] = keep; save(f, d); n += len(move)
    print("swept", n)
HEAVY = ("988", "suicide", "grief", "therapy", "sad", "pain", "trigger", "shadow", "anxiety", "lonely")
CALM = ["handpan", "meditation", "calm piano", "ambient", "soft piano", "healing", "gratitude"]
def pick(acc, caption, used):
    heavy = any(w in caption.lower() for w in HEAVY)
    cands = []
    qs = [random.choice(CALM)] if heavy else ([""] if random.random() < 0.6 else [random.choice(CALM)])
    for q in qs + [random.choice(CALM)]:
        r = call("GET", f"/accounts/{acc}/instagram/audio", params={"audioType": "music", **({"q": q} if q else {})})
        lst = r.get("audio") or r.get("assets") or r.get("data") or []
        top = [x for x in lst if str(x.get("audioId") or x.get("audio_id") or x.get("id")) not in used][:8]
        random.shuffle(top); cands += top
    return cands, heavy
def accounts():
    a = {x.get("platform"): (x.get("_id") or x.get("id")) for x in call("GET", "/accounts").get("accounts", [])}
    return a
def post_fb(acc, p):
    psd = {"contentType": "reel", "title": (p.get("title") or "")[:90]} if p.get("type") == "reel" else {}
    body = {"content": p["caption"] + ("\n\n" + p["link"] if p.get("link") and p["link"] not in p["caption"] else ""),
            "mediaItems": ([{"type": "video", "url": p["media_url"]}] if p.get("type") == "reel" else [{"type": "image", "url": u} for u in (p.get("media_urls") or [p["media_url"]])][:10]),
            "platforms": [{"platform": "facebook", "accountId": acc, **({"platformSpecificData": psd} if psd else {})}], "publishNow": True}
    return call("POST", "/posts", body)
SLOT_OPENS = {"am": 7, "pm": 17}  # earliest New York hour a slot may go out
def due_files():
    """Today's slots that are already open, in New York time. GitHub starts cron jobs 1-2 h late, so the slot is
    never guessed from the UTC hour; whatever was missed earlier today is caught up by the next run."""
    import tg as T; now = T.ny_now(); day = now.strftime("%Y-%m-%d")
    return [f for s, h in SLOT_OPENS.items() if now.hour >= h and os.path.exists(f := f"plan-zernio/{day}-{s}.json")]
def unsure(done, p, res):
    """5xx or timeout: the post may be live already. Never retry it (double post); ig-metrics shows if it is missing."""
    if res.get("_error", 0) < 500: return False
    done[p["id"]] = {"zernio": None, "unsure": res["_error"]}; save("state/zernio-done.json", done)
    print("unsure, not retried:", p["id"], res["_error"]); return True
def publish():
    if glob.glob("plan-paused/20*.json"): print("paused"); return
    done = load("state/zernio-done.json", {}); used = load("state/used-audio.json", {}); acc = accounts()
    sent = set()  # one post per channel and run, so posts are spread over the 6 daily runs
    for f in due_files():
        for p in json.load(open(f))["posts"]:
            if p["id"] in done or p.get("channel") in sent: continue
            sent.add(p.get("channel"))
            if p.get("channel") == "facebook":
                if not acc.get("facebook"): print("no facebook account"); continue
                res = post_fb(acc["facebook"], p)
                if unsure(done, p, res): continue
                if "_error" in res: print("fb fail", res["_error"], res["_body"][:200]); tg(f"⚠️ FB {p['id']} sa nepodarilo zverejniť (skúsim pri ďalšom behu)."); continue
                done[p["id"]] = {"zernio": (res.get("post") or res).get("_id")}; save("state/zernio-done.json", done); continue
            if p.get("type") != "reel":
                res = call("POST", "/posts", {"content": p["caption"],  # no raw link: not clickable on Instagram
                    "mediaItems": [{"type": "image", "url": u} for u in (p.get("media_urls") or [p["media_url"]])][:10],
                    "platforms": [{"platform": "instagram", "accountId": acc["instagram"]}], "publishNow": True})
                if unsure(done, p, res): continue
                if "_error" in res: print("ig img fail", res["_error"], res["_body"][:200]); tg(f"⚠️ IG obrázok {p['id']} sa nepodarilo zverejniť (skúsim pri ďalšom behu)."); continue
                done[p["id"]] = {"zernio": (res.get("post") or res).get("_id")}; save("state/zernio-done.json", done); continue
            cands, heavy = pick(acc["instagram"], p["caption"], used); ok = False
            for c in cands[:6]:
                aid = str(c.get("audioId") or c.get("audio_id") or c.get("id")); title = f'{c.get("title")} - {c.get("displayArtist") or c.get("display_artist")}'
                res = call("POST", "/posts", {"content": p["caption"],  # no raw link: not clickable on Instagram
                    "mediaItems": [{"type": "video", "url": p["media_url"]}],
                    "platforms": [{"platform": "instagram", "accountId": acc["instagram"], "platformSpecificData":
                        {"shareToFeed": True, "audioConfiguration": {"audioId": aid, "audioVolume": 85 if not heavy else 70, "videoVolume": 0}}}],
                    "publishNow": True})
                if unsure(done, p, res): ok = True; break
                if "_error" in res: print("try next:", res["_error"], res["_body"][:150]); continue
                used[aid] = {"title": title, "date": today_et(), "post": p["id"], "mode": "calm" if heavy else "mix"}
                done[p["id"]] = {"zernio": (res.get("post") or res).get("_id"), "audio": aid}
                save("state/used-audio.json", used); save("state/zernio-done.json", done)
                tg(f"🎵 IG reel zverejnený: {p['id']}\nSkladba: {title}"); ok = True; break
            if not ok: tg(f"⚠️ IG reel {p['id']} sa nepodarilo zverejniť cez Zernio (skúsim pri ďalšom behu).")
if __name__ == "__main__": {"sweep": sweep, "publish": publish}[sys.argv[1]]()
