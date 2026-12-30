"""Did the posts really go out? (12/26/2026: Instagram stopped on 12/23 while the workflow stayed green, because "accepted by Zernio" was counted as "published".)
Reads every Zernio post of the last 5 days whose time has passed, writes state/publish-health.json + .md (status and error text only, no secrets)."""
import os, sys, json, time, datetime, urllib.request, urllib.error, collections
from zoneinfo import ZoneInfo
def plan(rows, mem, now, paused=()):
    """12/30/2026, owner: a missing post must never go unnoticed. Returns (ids to retry now, rows to report now).
    Retry only a post Zernio itself calls failed, at most twice, at most 5 h after its time (later the evening slot is gone). Report every failed post once, in the same run."""
    age = lambda r: (now - datetime.datetime.fromisoformat(r["at"][:19])).total_seconds() / 3600
    bad = [r for r in rows if r["status"] == "failed" and age(r) <= 48]
    retry = [r["id"] for r in bad if age(r) <= 5 and mem.get(r["id"], {}).get("tries", 0) < 2 and r["channel"] not in paused and "already" not in r["error"].lower()]   # "may already be live": a repeat could post it twice
    return retry, [r for r in bad if not mem.get(r["id"], {}).get("told")]
def test():
    n = datetime.datetime(2026, 12, 31, 21, 10); R = lambda i, at, st="failed", ch="instagram": {"id": i, "at": at, "status": st, "channel": ch, "error": ""}
    rows = [R("a", "2026-12-31T20:30:00"), R("b", "2026-12-31T20:30:00", "published"), R("c", "2026-12-30T20:30:00"), R("d", "2026-12-25T20:30:00"), R("e", "2026-12-31T20:30:00", "publishing")]
    assert plan(rows, {}, n)[0] == ["a"] and [r["id"] for r in plan(rows, {}, n)[1]] == ["a", "c"]
    assert plan(rows, {"a": {"tries": 2, "told": 1}, "c": {"told": 1}}, n) == ([], [])
    assert plan(rows, {}, n, ("instagram", "ig-story"))[0] == []; print("test ok")
if "--test" in sys.argv: test(); sys.exit()
KEY = os.environ["ZERNIO_API_KEY"]; now = datetime.datetime.now(ZoneInfo("America/New_York")).replace(tzinfo=None)
def get(p, method="GET"):
    r = urllib.request.Request("https://zernio.com/api/v1" + p, method=method, headers={"Authorization": "Bearer " + KEY, "User-Agent": "ManifestorMind/1.0"})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: return {"_error": f"HTTP {e.code}"}
    except Exception as e: return {"_error": type(e).__name__}
done = json.load(open("state/zernio-done.json")); rows = []
for k, v in done.items():
    if not v.get("zernio") or not v.get("at"): continue
    at = datetime.datetime.fromisoformat(v["at"][:19])
    if not datetime.timedelta(minutes=30) < now - at < datetime.timedelta(days=5): continue
    r = get("/posts/" + v["zernio"]); p = r.get("post") or r
    ch = "tiktok" if "-tt" in k else "ig-story" if k.endswith("-story") else "instagram"
    err = r.get("_error") or " ".join(str(x.get("errorMessage") or x.get("error") or "")[:900] for x in p.get("platforms", []))
    url = next((x.get("platformPostUrl") for x in p.get("platforms", []) if x.get("platformPostUrl")), None)
    rows.append({"id": k, "channel": ch, "at": v["at"], "status": str(p.get("status", "?")), "error": err.strip(), "url": url})
MF = "state/publish-retry.json"
try: mem = json.load(open(MF))
except Exception: mem = {}
paused = ("instagram", "ig-story") if os.path.exists("state/ig-paused.txt") else ()
retry, tell = plan(rows, mem, now, paused)
for i in retry:
    res = get("/posts/" + done[i]["zernio"] + "/retry", "POST"); m = mem.setdefault(i, {}); m["tries"] = m.get("tries", 0) + 1; print("retry", i, res.get("_error", "sent"))
if retry:
    time.sleep(90)
    for r in rows:
        if r["id"] in retry: q = get("/posts/" + done[r["id"]]["zernio"]); r["status"] = str((q.get("post") or q).get("status", r["status"]))
HL = get("/accounts/health"); print("health", HL.get("_error", "read"), [(a.get("platform"), a.get("status"), a.get("canPost"), a.get("needsReconnect")) for a in (HL.get("accounts") or HL.get("data") or [])])
for a in (HL.get("accounts") or HL.get("data") or []):   # reasons only: no names, ids or tokens (public log)
    if a.get("canPost") is False or a.get("needsReconnect"): print("why", a.get("platform"), json.dumps({k: v for k, v in a.items() if k in ("status", "issues", "tokenValid", "tokenExpiresAt", "missingRequired", "missingOptional", "permissions", "error", "errorCode")}, default=str)[:1500])
sick = [a for a in (HL.get("accounts") or HL.get("data") or []) if a.get("tokenValid") is False]   # NOT canPost/status: since 12/26 that panel says "missing instagram_business_content_publish" while posts do go out (last proof 12/29); it sent one false alarm on 12/30
names = sorted({str(a.get("platform")) for a in sick}); lines = [f"{r['channel']} {r['at'][5:16].replace('T', ' ')} ET: " + ("po opakovaní vyšlo" if r["status"] == "published" else "opakovanie beží" if r["status"] in ("publishing", "scheduled", "pending") else "NEVYŠLO, " + (r["error"][:140] or "bez dôvodu")) for r in tell]
if names and mem.get("_sick") != names: lines.append("spojenie hlási chybu ešte pred zverejnením: " + ", ".join(names))
mem["_sick"] = names
if lines and os.environ.get("TELEGRAM_BOT_TOKEN"):
    try:
        sys.path.insert(0, "scripts"); import tg; tg.send("📮 Zverejňovanie\n" + "\n".join("• " + x for x in lines))
        for r in tell: mem.setdefault(r["id"], {})["told"] = 1
    except Exception as e: print("telegram", type(e).__name__)
json.dump(mem, open(MF, "w"), indent=1)
acc = [{"platform": a.get("platform"), "active": a.get("isActive", a.get("active")), "status": a.get("status"), "error": str(a.get("error") or a.get("lastError") or "")[:200]} for a in get("/accounts").get("accounts", [])]
s = {}
for ch in ("instagram", "ig-story", "tiktok"):
    x = [r for r in rows if r["channel"] == ch]; ok = [r for r in x if r["status"] == "published"]; last2 = [r for r in x if now - datetime.datetime.fromisoformat(r["at"][:19]) < datetime.timedelta(hours=48)]
    s[ch] = {"due_5d": len(x), "published_5d": len(ok), "last_published": max([r["at"] for r in ok], default=None), "alarm": bool(last2) and not any(r["status"] == "published" for r in last2)}
json.dump({"checked": datetime.datetime.utcnow().isoformat()[:16], "summary": s, "accounts": acc, "posts": sorted(rows, key=lambda r: r["at"])}, open("state/publish-health.json", "w"), indent=1)
bad = collections.Counter((r["channel"], r["status"], r["error"][:160]) for r in rows if r["status"] != "published")
open("state/publish-health.md", "w").write("# Really published? (last 5 days)\n\n" + "\n".join(f"- {'ALARM' if v['alarm'] else 'ok'} {k}: {v['published_5d']} of {v['due_5d']}, last {v['last_published']}" for k, v in s.items()) + "\n\n" + "\n".join(f"- {n}x {c} {st}: {e}" for (c, st, e), n in bad.most_common()) + "\n")
print(open("state/publish-health.md").read()); print(acc)
