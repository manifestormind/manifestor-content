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


# mode=orig (owner 12/15/2026): Meta Audio API type original_sound = audio of existing Reels (where viral songs live); no q = TRENDING.
if os.environ.get("PROBE_MODE") == "orig" and ig:
    def rows(r):
        return (r.get("audio") or r.get("assets") or r.get("data") or []) if "_error" not in r else []
    for at in ("original_sound", "music"):
        r = call(f"/accounts/{ig}/instagram/audio", {"audioType": at})
        print(f"## TRENDING {at}: ", r if "_error" in r else f"count {len(rows(r))}")
        for t in rows(r)[:30]:
            print("  -", t.get("title"), "|", t.get("displayArtist") or t.get("display_artist") or t.get("igUsername") or t.get("ig_username"), "|", t.get("audioId") or t.get("audio_id"), "|", t.get("durationMs") or t.get("duration_in_ms"))
    for q in ("Cornfield Chase", "Hans Zimmer", "Fix You", "Nuvole Bianche", "Atlantis Seafret", "Experience Einaudi", "Time Hans Zimmer", "Holocene"):
        r = call(f"/accounts/{ig}/instagram/audio", {"audioType": "original_sound", "q": q})
        print(f"## original_sound q={q}: ", r if "_error" in r else f"count {len(rows(r))}")
        for t in rows(r)[:6]:
            print("  -", t.get("title"), "|", t.get("displayArtist") or t.get("display_artist") or t.get("igUsername") or t.get("ig_username"), "|", t.get("audioId") or t.get("audio_id"))
    raise SystemExit

# mode=hits (owner 12/15/2026): which known songs from state/hits.json does the Instagram library offer to OUR account?
if os.environ.get("PROBE_MODE") == "hits" and ig:
    import unicodedata
    norm = lambda s: "".join(c for c in unicodedata.normalize("NFKD", str(s).lower()) if c.isalnum())
    hits = json.load(open("state/hits.json")); avail, miss = {}, []
    def rows(r):
        return (r.get("audio") or r.get("assets") or r.get("data") or []) if "_error" not in r else []
    for mood, lst in hits.items():
        if mood.startswith("_"): continue
        for h in lst:
            title, artist = h.split("|", 1)
            nt, na = norm(title), norm(artist)
            found = None
            # 1) licensed music; 2) original_sound = audio of existing Reels (where the viral versions live, owner 12/15/2026)
            for at in ("music", "original_sound"):
                r = call(f"/accounts/{ig}/instagram/audio", {"audioType": at, "q": f"{title} {artist}"})
                for t in rows(r):
                    tt = t.get("title") or ""
                    aa = t.get("displayArtist") or t.get("display_artist") or t.get("igUsername") or t.get("ig_username") or ""
                    ok_title = norm(tt).startswith(nt[:12]) if at == "music" else (nt[:10] in norm(tt))
                    ok_artist = na[:5] in norm(tt + " " + aa) if at == "original_sound" else na[:6] in norm(aa)
                    if ok_title and (ok_artist or (at == "original_sound" and len(nt) >= 12)):
                        found = {"id": str(t.get("audioId") or t.get("audio_id") or t.get("id")), "title": tt, "artist": aa, "type": at}; break
                if found: break
            if found: avail.setdefault(mood, []).append(found)
            else: miss.append(f"{mood}: {h}")
    json.dump(avail, open("state/hits-available.json", "w"), indent=1, ensure_ascii=False)
    print("hits available:", {m: len(v) for m, v in avail.items()}, "| missing:", len(miss))
    print("missing:", "; ".join(miss)[:1500])
    print("found:", "; ".join(f"{m}: {x['title']} ({x['type']})" for m,l in avail.items() for x in l)[:3000])
