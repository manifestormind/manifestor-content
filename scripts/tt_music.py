"""Trending TikTok Commercial Music Library (CML) tracks for our account -> state/tt-cml.json. Never prints secrets.
CML tracks are licensed by TikTok for business use; Zernio attaches them via tiktokSettings.musicSoundInfo (docs.zernio.com/platforms/tiktok/locations-music)."""
import os, json, urllib.request, urllib.parse, urllib.error
KEY = os.environ["ZERNIO_API_KEY"]; BASE = "https://zernio.com/api/v1"
def call(path, params=None):
    u = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    r = urllib.request.Request(u, headers={"Authorization": "Bearer " + KEY, "User-Agent": "ManifestorMind/1.0"})
    try: return json.load(urllib.request.urlopen(r, timeout=90))
    except urllib.error.HTTPError as e: return {"_error": e.code, "_body": e.read().decode()[:400]}
acc = next((a.get("_id") for a in call("/accounts").get("accounts", []) if a.get("platform") == "tiktok"), None)
r = call(f"/accounts/{acc}/tiktok/commercial-music", {"countryCode": "US"})
if "_error" in r: print("cml error", r["_error"], r["_body"]); json.dump({"error": r}, open("state/tt-cml.json", "w"), indent=1); raise SystemExit
tr = r.get("tracks") or r.get("data") or []
print("tracks", len(tr)); print(json.dumps(tr[:2])[:1500])
json.dump({"fetched": __import__("datetime").date.today().isoformat(), "tracks": tr}, open("state/tt-cml.json", "w"), indent=1, ensure_ascii=False)
