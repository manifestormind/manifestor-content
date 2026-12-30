"""MANIFESTOR MIND autopilot: finished, independently reviewed pieces go out by the calendar without a yes for every single one.
Runs only while state/autopilot.txt says "on" (owner's yes in chat 12/29/2026; "off" the moment he says stop). Never prints secrets.
plan-ready/<id>.json = {"id","date":"YYYY-MM-DD","kind":"video|carousel","cta":false,"summary":"slovenský popis","preview":"url",
  "critic":{"score":9,"must_fix":0,"by":"..."},"author":"...","items":[{"file":"plan-zernio/<date>-pm.json","post":{...}}]}
Owner 12/29/2026: the first BATCHES batches are announced on Telegram NOTICE hours ahead ("/stop <id>" holds a piece back), after that everything
that passes the checks goes out without a message. Released posts are written into the plan with owner_ok "auto MM/DD/YYYY".
Anything that fails a check stays in plan-ready and the reason is written to state/autopilot.md."""
import datetime, glob, json, os, re, sys
NOTICE = 20; MIN = 9; BATCHES = 3
BAN = r"manifestator|\bheal(s|ed|ing)?\b|\bcures?\b|\btherapy\b|guarantee|get rich|make money fast|\bmiracle|will come true|100 ?%"
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
def save(f, d): os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(d, open(f, "w"), indent=1, ensure_ascii=False)
def txt(f):
    try: return open(f).read()
    except Exception: return ""
def is_video(p): return p.get("type") in ("reel", "short", "video")
def planned(day):
    return [p for f in glob.glob(f"plan-zernio/{day}-*.json") + glob.glob(f"plan/{day}-*.json") for p in load(f, {"posts": []})["posts"] if p.get("owner_ok")]
def recent(day, days=45):
    """approved videos before `day`, newest last, one entry per film (id without the network suffix)"""
    seen = {}
    for f in sorted(glob.glob("plan-zernio/20*.json") + glob.glob("plan/20*.json"), key=os.path.basename):
        d = os.path.basename(f)[:10]
        if not d < day or (datetime.date.fromisoformat(day) - datetime.date.fromisoformat(d)).days > days: continue
        for p in load(f, {"posts": []})["posts"]:
            if p.get("owner_ok") and is_video(p): seen[re.sub(r"-(ig|fb|tt|yt)$", "", p["id"])] = not p.get("no_cta") and bool(p.get("cta"))
    return list(seen.values())
def problems(q, today):
    c = q.get("critic") or {}; bad = []; items = q.get("items") or []
    if not items: bad.append("no posts")
    if not isinstance(c.get("score"), (int, float)) or c["score"] < MIN: bad.append(f"critic {c.get('score')} < {MIN}")
    if c.get("must_fix") != 0: bad.append("open must-fix")
    if not c.get("by") or c.get("by") == q.get("author"): bad.append("critic must be someone else than the author")
    if q.get("date", "") <= today: bad.append("date is not in the future")
    g = load(f"state/film-critic/{q.get('id')}.json", {})          # second critic that hears the film (film_critic.py); no file = it has not run, the first critic decides
    if g.get("verdict") == "hold" and g.get("passes"): bad.append("second critic, seen twice: " + "; ".join(str(x.get("at")) + " " + str(x.get("what")) for x in g.get("serious", []))[:200])
    if q.get("kind") == "video" and not g.get("passes") and q.get("date", "") > (datetime.date.fromisoformat(today) + datetime.timedelta(days=3)).isoformat(): bad.append("second critic has not looked yet (waits until 3 days before the date)")
    if q.get("cta") and any(recent(q["date"])[-2:]): bad.append("only every third video may ask for something")
    ids = {p["id"] for p in planned(q["date"])}; seen = []
    for it in items:
        p = it["post"]; ch = p.get("channel")
        if not re.fullmatch(r"plan(-zernio)?/" + re.escape(q["date"]) + r"-(am|pm)\.json", it.get("file", "")): bad.append(f"wrong plan file {it.get('file')}")
        if ch not in ("instagram", "facebook", "tiktok", "youtube"): bad.append(f"channel {ch} not allowed")
        if (ch == "youtube") != it.get("file", "").startswith("plan/"): bad.append(f"{ch}: wrong plan folder")
        if p["id"] in ids: bad.append(p["id"] + " is already planned")
        if (p.get("film") or p.get("synthetic") == "true") and p.get("ai") is not True: bad.append(p["id"] + ": AI label missing")
        if ch == "tiktok" and p.get("ai") and not is_video(p): bad.append(p["id"] + ": TikTok takes no AI photos with a label")
        if is_video(p) and not p.get("own_music"): bad.append(p["id"] + ": own cleared music only")
        if ch != "youtube" and not re.fullmatch(r"\d\d:\d\d", p.get("time", "")): bad.append(p["id"] + ": no time")
        if bool(q.get("cta")) == bool(p.get("no_cta")): bad.append(p["id"] + ": CTA flag does not match")
        if q.get("cta") and ch != "youtube" and ("Comment JOURNAL" not in p.get("caption", "") or "JOURNAL" not in p.get("first_comment", "")): bad.append(p["id"] + ": asks, but caption or first comment does not say what to write (Comment JOURNAL)")
        t = " ".join(str(p.get(k, "")) for k in ("title", "caption")); m = re.search(BAN, t, re.I)
        if m: bad.append(f"{p['id']}: forbidden words '{m.group(0)}'")
        for u in p.get("media_urls") or [p.get("media_url", "")]:
            f = u.split("/manifestor-content/")[-1]
            if not os.path.exists(f): bad.append(p["id"] + ": file missing " + f)
            elif ch == "youtube" and os.path.getsize(f) > 5e6: bad.append(p["id"] + ": over 5 MB for YouTube")
        if is_video(p):
            if any(is_video(x) and x.get("channel") == ch for x in planned(q["date"])) or ch in seen: bad.append(f"{ch}: already one video that day")
            seen.append(ch)
    return bad
def stock(today):
    """finished films still ahead of us: approved in the plan or waiting in plan-ready with 9+ (one entry per film)"""
    d = {}
    for f in glob.glob("plan-zernio/20*.json") + glob.glob("plan/20*.json"):
        if os.path.basename(f)[:10] > today:
            for p in load(f, {"posts": []})["posts"]:
                if p.get("owner_ok") and p.get("film") and is_video(p): d[re.sub(r"-(ig|fb|tt|yt)$", "", p["id"])] = os.path.basename(f)[:10]
    for f in glob.glob("plan-ready/*.json"):
        q = load(f, {})
        if q.get("kind") == "video" and q.get("date", "") > today and not problems(q, today): d[q["id"]] = q["date"]
    return len(d), max(d.values(), default="")
def run(now=None, tell=None):
    now = now or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None); et = now - datetime.timedelta(hours=5); today = et.strftime("%Y-%m-%d"); on = txt("state/autopilot.txt").strip().lower() == "on"
    st = load("state/autopilot.json", {}); stop = set(txt("state/autopilot-stop.txt").split()); rep = [f"# Autopilot {'ON' if on else 'OFF'} {today}", ""]; new = []
    for f in sorted(glob.glob("plan-ready/*.json")):
        q = load(f, None)
        if not q or not q.get("id"): rep.append(f"- {f}: unreadable"); continue
        i = q["id"]; s = st.get(i, {})
        if s.get("released"): continue
        if i in stop: rep.append(f"- {i}: STOPPED by the owner"); continue
        bad = problems(q, today)
        if bad: st.pop(i, None); rep.append(f"- {i}: WAITS: " + "; ".join(bad)); continue
        if not on: rep.append(f"- {i}: ready for {q['date']}, autopilot is off"); continue
        if not s.get("told") and st.get("_batches", 0) >= BATCHES: s = st[i] = {"told": (now - datetime.timedelta(hours=NOTICE)).isoformat(), "silent": True}
        if not s.get("told"):
            st[i] = {"told": now.isoformat()}; new.append(q); rep.append(f"- {i}: announced for {q['date']}"); continue
        if (now - datetime.datetime.fromisoformat(s["told"])).total_seconds() < NOTICE * 3600: rep.append(f"- {i}: announced, waits {NOTICE} h"); continue
        for it in q["items"]:
            d = load(it["file"], {"date": q["date"], "slot": it["file"][-7:-5], "posts": []})
            d["posts"].append({**it["post"], "owner_ok": "auto " + et.strftime("%m/%d/%Y"), "critic": q["critic"]["score"]}); save(it["file"], d)
        st[i]["released"] = now.isoformat(); rep.append(f"- {i}: RELEASED for {q['date']}")
    if new and tell:
        n = st.get("_batches", 0) + 1; st["_batches"] = n
        try: tell(f"🎬 Pôjde von automaticky (oznam {n} z {BATCHES}, potom už bez oznamov):\n\n" + "\n\n".join(f"{q['date'][5:7]}/{q['date'][8:]} {q.get('summary', q['id'])}\nKritik {q['critic']['score']}/10\n{q.get('preview', '')}\nNechceš? /stop {q['id']}" for q in new))
        except Exception as e:
            print("telegram failed", type(e).__name__)
            st["_batches"] = n - 1
            for q in new: st.pop(q["id"], None)          # nobody was told -> nothing may go out
    n, last = stock(today); rep += ["", f"Zásoba: {n} hotových videí s dátumom po dnešku, posledné {last or 'žiadne'}" + ("" if n >= 4 else " – MÁLO, treba nové zábery")]
    save("state/autopilot.json", st); open("state/autopilot.md", "w").write("\n".join(rep) + "\n"); print("\n".join(rep))
if __name__ == "__main__":
    def tell(t):
        sys.path.insert(0, "scripts"); import tg; tg.send(t)
    run(tell=tell)
