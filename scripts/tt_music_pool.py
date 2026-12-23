"""Finds calm instrumental candidates in the TikTok Commercial Music Library charts of several countries -> state/tt-pool.json.
Measures the audio (never the title alone): share of vocals (demucs), evenness, brightness. The owner approves by ear; nothing here goes live by itself."""
import os, json, re, subprocess, tempfile, urllib.request, urllib.parse
import numpy as np, soundfile as sf
KEY = os.environ["ZERNIO_API_KEY"]; BASE = "https://zernio.com/api/v1"
def call(p, q=None):
    r = urllib.request.Request(BASE + p + ("?" + urllib.parse.urlencode(q) if q else ""), headers={"Authorization": "Bearer " + KEY, "User-Agent": "ManifestorMind/1.0"})
    try: return json.load(urllib.request.urlopen(r, timeout=90))
    except Exception as e: return {"_error": str(e)[:200]}
acc = next(a["_id"] for a in call("/accounts")["accounts"] if a.get("platform") == "tiktok")
seen = {}
for c in "US GB CA AU IE NZ DE FR IT ES NL SE NO DK PL CZ AT CH BR MX JP KR SG ZA IN".split():
    r = call(f"/accounts/{acc}/tiktok/commercial-music", {"countryCode": c}); tr = r.get("tracks") or []
    print(c, len(tr), r.get("_error", ""))
    for t in tr: seen.setdefault(t["id"], {**t, "countries": []})["countries"].append(c)
BAD = re.compile(r"comic|kids|child|funny|puzzle|ukulele|rap|trap|disco|house|techno|edm|jazz|samba|cute|playful|quirky|christmas|birthday|vacuum|game|horror|phonk|remix|dance", re.I)
BG = {"JAZZ", "LATIN", "CHILDHOOD", "HIP_HOP/RAP", "TRAP_RAP", "ALTERNATIVE_HIP_HOP", "TROPICAL_HOUSE", "ROCK", "COUNTRY", "METAL", "REGGAE", "BLUES"}
pool = [t for t in seen.values() if not BAD.search(t["name"]) and not BG & set(t.get("genres") or [])]
print("unique", len(seen), "after filter", len(pool)); tmp = tempfile.mkdtemp(); out = []
def measure(t):
    f = f"{tmp}/{t['id']}"; url = (t.get("clip") or {}).get("previewUrl") or t["previewUrl"]
    urllib.request.urlretrieve(url, f + ".src"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f + ".src", "-t", "40", "-ar", "44100", "-ac", "2", f + ".wav"], check=True)
    y, sr = sf.read(f + ".wav"); y = y.mean(1); rms = np.array([20 * np.log10(np.sqrt(np.mean(y[i:i + sr] ** 2)) + 1e-9) for i in range(0, len(y) - sr, sr)])
    zcr = float(np.mean(np.abs(np.diff(np.sign(y))) > 0) * sr); S = np.array([np.abs(np.fft.rfft(y[i:i + 2048] * np.hanning(2048))) for i in range(0, len(y) - 2048, 512)])
    fl = np.maximum(np.diff(np.log1p(S), axis=0), 0).sum(1); fl = (fl - fl.mean()) / (fl.std() + 1e-9)   # percussive hits per second
    hits = float(((fl[1:-1] > 1.5) & (fl[1:-1] > fl[:-2]) & (fl[1:-1] > fl[2:])).sum() / (len(y) / sr))
    return {"zcr": round(zcr), "spread": round(float(np.percentile(rms, 90) - np.percentile(rms, 15)), 1), "start": round(float(rms[0] - rms.max()), 1), "hits": round(hits, 2)}
for t in pool:
    try: t["m"] = measure(t)
    except Exception as e: print("skip", t["name"], str(e)[:80])
pool = [t for t in pool if t.get("m") and t["m"]["zcr"] < 2200 and t["m"]["hits"] < 3.2 and t["m"]["spread"] < 14 and t["m"]["start"] > -22]
pool.sort(key=lambda t: abs(t["m"]["zcr"] - 900) / 400 + t["m"]["hits"] + t["m"]["spread"] / 6); print("calm", len(pool)); pool = pool[:60]
for t in pool:
    f = f"{tmp}/{t['id']}"
    r = subprocess.run(["python3", "-m", "demucs", "--two-stems", "vocals", "-n", "htdemucs", "-o", tmp + "/d", f + ".wav"], capture_output=True, text=True)
    try:
        v, _ = sf.read(f"{tmp}/d/htdemucs/{t['id']}/vocals.wav"); m, _ = sf.read(f + ".wav"); t["m"]["vocal"] = round(float(np.sqrt((v ** 2).mean()) / np.sqrt((m ** 2).mean())), 3)
    except Exception as e: print("demucs", t["name"], r.stderr[-200:]); t["m"]["vocal"] = None
ok = [t for t in pool if t["m"]["vocal"] is not None and t["m"]["vocal"] < 0.12]
json.dump({"unique": len(seen), "candidates": [{"id": (t.get("clip") or {}).get("id") or t["id"], "title": t["name"], "artist": t["artist"], "genres": t.get("genres"), "countries": len(t["countries"]), **t["m"]} for t in ok],
           "vocal_or_failed": [[t["name"], t["m"]["vocal"]] for t in pool if t not in ok]}, open("state/tt-pool.json", "w"), indent=1, ensure_ascii=False)
print("instrumental", len(ok)); [print(t["name"], "|", t["artist"], t["m"]) for t in ok]
