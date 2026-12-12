"""Lists Instagram's live trending music (Zernio, no q) -> state/trending-audio.md. Titles only, no audio files. Never prints secrets."""
import os, json, urllib.request, urllib.parse, datetime
KEY = os.environ["ZERNIO_API_KEY"]; BASE = "https://zernio.com/api/v1"
def zget(path, params=None):
    u = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Bearer " + KEY, "User-Agent": "ManifestorMind/1.0"}), timeout=40))
acc = next(a for a in zget("/accounts").get("accounts", []) if a.get("platform") == "instagram")
aid = acc.get("_id") or acc.get("id")
r = zget(f"/accounts/{aid}/instagram/audio", {"audioType": "music"})
lst = r.get("audio") or r.get("assets") or r.get("data") or []
lines = [f"# Instagram trending music ({datetime.datetime.utcnow():%m/%d/%Y %H:%M} UTC, live list via Zernio)", ""]
lines += [f"{i+1}. {x.get('title')} – {x.get('displayArtist') or x.get('igUsername') or '?'}" for i, x in enumerate(lst)]
open("state/trending-audio.md", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
