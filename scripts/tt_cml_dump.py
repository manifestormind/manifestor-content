"""Full dump of TikTok Commercial Music Library trending lists (all countries we can read) -> state/tt-cml-all.json. Read-only. Never prints secrets."""
import os, json, urllib.request, urllib.parse
KEY = os.environ["ZERNIO_API_KEY"]; BASE = "https://zernio.com/api/v1"
def call(p, q=None):
    r = urllib.request.Request(BASE + p + ("?" + urllib.parse.urlencode(q) if q else ""), headers={"Authorization": "Bearer " + KEY, "User-Agent": "ManifestorMind/1.0"})
    try: return json.load(urllib.request.urlopen(r, timeout=90))
    except urllib.error.HTTPError as e: return {"_error": e.code, "_body": e.read().decode()[:300]}
    except Exception as e: return {"_error": str(e)[:200]}
acc = next(a["_id"] for a in call("/accounts")["accounts"] if a.get("platform") == "tiktok")
seen = {}; log = []
CC = "US GB CA AU IE NZ DE FR IT ES PT NL BE SE NO DK FI PL CZ SK HU RO GR AT CH TR IL AE SA EG ZA NG KE BR MX AR CL CO PE JP KR TW HK SG MY TH VN PH ID IN PK".split()
for c in CC:
    r = call(f"/accounts/{acc}/tiktok/commercial-music", {"countryCode": c}); tr = r.get("tracks") or []
    log.append([c, len(tr), str(r.get("_error", ""))])
    for t in tr:
        x = seen.setdefault(t["id"], {"id": t["id"], "clip": (t.get("clip") or {}).get("id"), "name": t["name"], "artist": t["artist"], "genres": t.get("genres"), "sec": t.get("durationSec"), "c": [], "rank": 999})
        x["c"].append(c); x["rank"] = min(x["rank"], t.get("rank") or 999)
# extra query params the upstream list supports (genre / period); kept only if the API accepts them
extra = {}
for q in ({"countryCode": "US", "genre": "POP"}, {"countryCode": "US", "period": "30"}, {"countryCode": "US", "dateRange": "30"}, {"countryCode": "US", "limit": "500"}, {"countryCode": "US", "query": "Hans Zimmer"}, {"countryCode": "US", "q": "Enya"}):
    r = call(f"/accounts/{acc}/tiktok/commercial-music", q); tr = r.get("tracks") or []
    new = [t for t in tr if t["id"] not in seen]; extra[json.dumps(q)] = [len(tr), len(new), str(r.get("_error", "")), [t["name"] + " | " + t["artist"] for t in tr[:5]]]
    for t in new: seen[t["id"]] = {"id": t["id"], "clip": (t.get("clip") or {}).get("id"), "name": t["name"], "artist": t["artist"], "genres": t.get("genres"), "sec": t.get("durationSec"), "c": ["x"], "rank": t.get("rank") or 999}
json.dump({"countries": log, "extra": extra, "tracks": sorted(seen.values(), key=lambda x: (-len(x["c"]), x["rank"]))}, open("state/tt-cml-all.json", "w"), indent=0, ensure_ascii=False)
print(len(seen), log, extra)
