"""Did the posts really go out? (12/26/2026: Instagram stopped on 12/23 while the workflow stayed green, because "accepted by Zernio" was counted as "published".)
Reads every Zernio post of the last 5 days whose time has passed, writes state/publish-health.json + .md (status and error text only, no secrets)."""
import os, json, datetime, urllib.request, urllib.error, collections
from zoneinfo import ZoneInfo
KEY = os.environ["ZERNIO_API_KEY"]; now = datetime.datetime.now(ZoneInfo("America/New_York")).replace(tzinfo=None)
def get(p):
    r = urllib.request.Request("https://zernio.com/api/v1" + p, headers={"Authorization": "Bearer " + KEY, "User-Agent": "ManifestorMind/1.0"})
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
    err = r.get("_error") or " ".join(str(x.get("errorMessage") or x.get("error") or "")[:220] for x in p.get("platforms", []))
    url = next((x.get("platformPostUrl") for x in p.get("platforms", []) if x.get("platformPostUrl")), None)
    rows.append({"id": k, "channel": ch, "at": v["at"], "status": str(p.get("status", "?")), "error": err.strip(), "url": url})
acc = [{"platform": a.get("platform"), "active": a.get("isActive", a.get("active")), "status": a.get("status"), "error": str(a.get("error") or a.get("lastError") or "")[:200]} for a in get("/accounts").get("accounts", [])]
s = {}
for ch in ("instagram", "ig-story", "tiktok"):
    x = [r for r in rows if r["channel"] == ch]; ok = [r for r in x if r["status"] == "published"]; last2 = [r for r in x if now - datetime.datetime.fromisoformat(r["at"][:19]) < datetime.timedelta(hours=48)]
    s[ch] = {"due_5d": len(x), "published_5d": len(ok), "last_published": max([r["at"] for r in ok], default=None), "alarm": bool(last2) and not any(r["status"] == "published" for r in last2)}
json.dump({"checked": datetime.datetime.utcnow().isoformat()[:16], "summary": s, "accounts": acc, "posts": sorted(rows, key=lambda r: r["at"])}, open("state/publish-health.json", "w"), indent=1)
bad = collections.Counter((r["channel"], r["status"], r["error"][:160]) for r in rows if r["status"] != "published")
open("state/publish-health.md", "w").write("# Really published? (last 5 days)\n\n" + "\n".join(f"- {'ALARM' if v['alarm'] else 'ok'} {k}: {v['published_5d']} of {v['due_5d']}, last {v['last_published']}" for k, v in s.items()) + "\n\n" + "\n".join(f"- {n}x {c} {st}: {e}" for (c, st, e), n in bad.most_common()) + "\n")
print(open("state/publish-health.md").read()); print(acc)
