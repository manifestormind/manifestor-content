"""Read-only probe: lists connected accounts and trending/music audio from Zernio (Instagram Audio API).
Never prints the API key. Writes state/audio-probe.md."""
import os, json, urllib.request, urllib.parse, datetime
KEY = os.environ["ZERNIO_API_KEY"]
BASE = "https://zernio.com/api/v1"
def call(path, params=None):
    u = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    r = urllib.request.Request(u, headers={"Authorization": "Bearer " + KEY, "User-Agent": "ManifestorMind/1.0"})
    try:
        return json.load(urllib.request.urlopen(r, timeout=40))
    except urllib.error.HTTPError as e:
        return {"_error": e.code, "_body": e.read().decode()[:400]}
out = ["# Audio probe " + datetime.datetime.utcnow().strftime("%m/%d/%Y %H:%M UTC"), ""]
acc = call("/accounts")
out.append("## accounts")
items = acc.get("accounts", acc if isinstance(acc, list) else [])
if isinstance(acc, dict) and "_error" in acc:
    out.append(f"ERROR {acc}")
ig = None
for a in items if isinstance(items, list) else []:
    out.append(f"- {a.get('platform')} | {a.get('username') or a.get('name')} | id {a.get('_id') or a.get('id')}")
    if a.get("platform") == "instagram": ig = a.get("_id") or a.get("id")
if ig:
    for q in (None, "handpan", "meditation", "calm piano", "affirmation"):
        p = {"audioType": "music"}
        if q: p["q"] = q
        r = call(f"/accounts/{ig}/instagram/audio", p)
        out.append(f"\n## music q={q or 'TRENDING'}")
        if "_error" in r: out.append(f"ERROR {r}"); continue
        lst = r.get("audio") or r.get("assets") or r.get("data") or []
        out.append(f"count {len(lst)}")
        for t in lst[:30]:
            out.append(f"- {t.get('title')} | {t.get('displayArtist') or t.get('display_artist')} | id {t.get('audioId') or t.get('audio_id')} | {t.get('durationMs') or t.get('duration_in_ms')} ms | ads_ok {t.get('isAdsEligible', t.get('is_ads_eligible'))}")
open("state/audio-probe.md", "w").write("\n".join(out) + "\n")
print("\n".join(out)[:200])
