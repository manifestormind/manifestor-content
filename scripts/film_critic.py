"""Second critic that watches AND hears every finished film (Gemini API, free tier, owner's yes 12/30/2026). Runs in GitHub Actions, no computer needed.
Needs the secret GEMINI_API_KEY (the owner pastes it; never printed). Without the key it does nothing and the autopilot works as before.
For every video in plan-ready without state/film-critic/<id>.json: sends the small YouTube copy, keeps the answer as JSON.
Gemini looks at only 1 frame a second unless told otherwise (12/30/2026: it called a dancing woman "static images"), so we ask for FPS frames a second.
Every film is watched twice; the autopilot holds it only when BOTH passes report a serious defect at the same place (NEAR seconds). The score is advice.
python3 scripts/film_critic.py [--test | --calibrate]   --calibrate = feeds films broken on purpose and says which defects the critic finds (state/film-critic-calibration.json)"""
import array, base64, glob, hashlib, json, math, os, re, subprocess, sys, time, urllib.error, urllib.request
KEY = os.environ.get("GEMINI_API_KEY", "").strip(); B = "https://generativelanguage.googleapis.com/v1beta/"; OUT = "state/film-critic/"; FPS = 12; NEAR = 2.0
ASK = """You are a strict film critic for vertical social video. Watch AND listen to this finished short film (AI-made, for US women about 25-45 who wait for love, a text, money or the right time). Do not flatter.
Check: every spoken word (natural, clipped, mispronounced), music level against the voice, sudden jumps in sound, motion that looks fake (hands, pen, face, hair, objects that appear or vanish), captions against the voice and spelling, the first 2 seconds, the second where most viewers would leave.
The film is openly labelled as AI, so being AI-made is not a defect; a visible fault is. Report only what you can point to at an exact second.
A defect is "serious" only if an ordinary viewer on a phone would notice it at normal speed and think something is broken (frozen picture, wrong or doubled caption, word cut off, sound that jumps, extra fingers, object that appears from nowhere). Matters of taste, pace and mood go to "small". If there is no voice, "heard" is an empty list. Score 9 = a professional studio would publish it.
Answer with JSON only: {"heard":["each spoken sentence"],"music":"one sentence","score":0-10,"serious":[{"at":"seconds","what":"","fix":""}],"small":[{"at":"seconds","what":""}],"leave_at":"seconds and why","first_2s":"one sentence"}"""
def call(path, body=None):
    r = urllib.request.Request(B + path, data=json.dumps(body).encode() if body else None, headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=240))
def pick(names):
    """newest general Flash models first; never image, audio-only, live, lite or paid Pro models"""
    ok = [n for n in names if "flash" in n and not re.search(r"lite|image|tts|live|audio|native|veo|robot|embedding|computer", n)]
    ver = lambda n: [int(x) for x in (re.search(r"gemini-(\d+)(?:\.(\d+))?", n) or re.match(r"(x)?(y)?", "")).groups() if x and x.isdigit()] or [0]
    return sorted(ok, key=lambda n: (ver(n), "preview" not in n), reverse=True)[:4]
def parse(t):
    m = re.search(r"\{.*\}", t, re.S); d = json.loads(m.group(0)); assert isinstance(d.get("score"), (int, float)) and isinstance(d.get("serious"), list); return d
def sec(x):
    m = re.search(r"(?:(\d+):)?(\d+(?:\.\d+)?)", str(x)); return int(m.group(1) or 0) * 60 + float(m.group(2)) if m else None
def both(a, b):
    """serious defects of pass a that pass b also reports near the same second"""
    return [x for x in a["serious"] if any(None not in (sec(x.get("at")), sec(y.get("at"))) and abs(sec(x["at"]) - sec(y["at"])) <= NEAR for y in b["serious"])]
def test():
    assert pick(["models/gemini-3.6-flash", "models/gemini-3.8-flash", "models/gemini-3.8-flash-lite", "models/gemini-4-pro", "models/gemini-3.8-flash-image"])[0].endswith("3.8-flash")
    assert parse('```json\n{"heard":[],"score":8.5,"serious":[]}\n```')["score"] == 8.5 and sec("00:07") == 7 and sec("1:02.5") == 62.5 and sec("3.5s") == 3.5 and sec("end") is None
    p = lambda *t: {"serious": [{"at": x} for x in t]}
    assert len(both(p("0:05"), p("6.5"))) == 1 and not both(p("0:05"), p("0:09")) and not both(p("0:05"), p()); print("test ok")
def sound(path):
    """measured, not judged: Gemini missed a music jump and a cut-out word (calibration 12/30/2026). Gap under -55 dB inside the film, or the 1 s level rises over 14 dB (our good films: 1 to 12 dB, no gaps)"""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True).stdout; a = array.array("h", r[:len(r) // 2 * 2]); n = 800
    l = [20 * math.log10(max(1, math.sqrt(sum(x * x for x in a[i:i + n]) / n)) / 32768) for i in range(0, len(a) - n, n)]; w = [sum(l[i:i + 10]) / 10 for i in range(len(l) - 9)]; out = []
    gap = [i for i in range(10, len(l) - 15) if l[i] < -55]
    if gap: out.append({"at": str(gap[0] / 10), "what": f"sound gap, {len(gap) / 10} s"})
    st = [(w[i + 10] - w[i], i / 10 + 1) for i in range(10, len(w) - 20)]
    if st and max(st)[0] > 14 and not gap: out.append({"at": str(max(st)[1]), "what": f"sound jumps up by {max(st)[0]:.0f} dB"})
    return out
MODELS = []
def watch(raw, name):
    """one independent look at one film; None = no answer now"""
    if not MODELS: MODELS.extend(pick([m["name"] for m in call("models?pageSize=200").get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]))
    for m in MODELS:
        try:
            r = call(m + ":generateContent", {"contents": [{"parts": [{"inline_data": {"mime_type": "video/mp4", "data": base64.b64encode(raw).decode()}, "video_metadata": {"fps": FPS}}, {"text": ASK}]}], "generationConfig": {"responseMimeType": "application/json"}})
            d = parse("".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])); d["model"] = m; time.sleep(8); return d
        except urllib.error.HTTPError as e: print(name, m, "http", e.code, e.read()[:200] if e.code == 400 else "")       # 429 = free limit of this model: next one, else the next run
        except Exception as e: print(name, m, type(e).__name__)
def main():
    if not KEY: print("GEMINI_API_KEY missing: second critic is off"); return
    os.makedirs(OUT, exist_ok=True)
    for f in sorted(glob.glob("plan-ready/*.json")):
        q = json.load(open(f)); o = OUT + q["id"] + ".json"
        if q.get("kind") != "video": continue
        v = next((i["post"]["media_url"].split("/manifestor-content/")[-1] for i in q["items"] if i["post"]["channel"] == "youtube"), "")
        if not os.path.exists(v): continue
        raw = open(v, "rb").read(); h = hashlib.sha256(raw).hexdigest()[:16] + "-v2"
        if os.path.exists(o) and json.load(open(o)).get("sha") == h: continue
        a = watch(raw, q["id"]); b = a and watch(raw, q["id"])
        if not b: print(q["id"], "no answer now, next run"); continue
        c = sound(v) + both(a, b); json.dump({"id": q["id"], "sha": h, "verdict": "hold" if c else "ok", "score": round((a["score"] + b["score"]) / 2, 1), "serious": c, "passes": [a, b]}, open(o, "w"), indent=1, ensure_ascii=False)
        print(q["id"], a["score"], b["score"], "hold" if c else "ok", [x.get("what") for x in c])
def calibrate():
    """the same film untouched and broken on purpose; the critic is worth listening to only where it finds the break and leaves the clean one alone"""
    g, t = "media/video/2027-01-08-nora-green-dress-yt.mp4", "media/video/2027-01-10-nora-truth-369-yt.mp4"; V = "-c:v libx264 -crf 20 -preset veryfast -pix_fmt yuv420p".split()
    font = next(iter(glob.glob("/usr/share/fonts/**/*erif*egular*.ttf", recursive=True) + glob.glob("/usr/share/fonts/**/DejaVuSans.ttf", recursive=True)), "assets/fonts/Lora-Regular.ttf")
    C = {"clean-green": (g, None, None), "clean-truth": (t, None, None),
         "frozen-3-to-6s": (g, ["-vf", "fps=24,select='not(between(t,3,6))',setpts=PTS-STARTPTS+gte(N\\,72)*3/TB,fps=24", *V, "-c:a", "copy"], (3, 6)),
         "music-jump-at-5s": (g, ["-af", "volume='if(lt(t,5),0.15,1)':eval=frame", "-c:v", "copy"], (5, 5)),
         "voice-cut-8-to-9s": (t, ["-af", "volume='if(between(t,8,9),0,1)':eval=frame", "-c:v", "copy"], (8, 9)),
         "misspelled-caption-4-to-7s": (g, ["-vf", f"drawtext=fontfile={font}:text='Tusday wil do':fontsize=70:fontcolor=white:x=(w-tw)/2:y=h*0.62:enable='between(t,4,7)'", *V, "-c:a", "copy"], (4, 7))}
    R = {}
    for n, (src, args, at) in C.items():
        p = src
        if args: p = f"/tmp/{n}.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, *args, p], check=True)
        m = sound(p); print(n, "measured sound:", m)
        if "music" in n or "voice" in n: R[n] = {"ok": bool(m), "by": "measured", "serious": m}; continue
        d = watch(open(p, "rb").read(), n)
        if not d: R[n] = None; print(n, "no answer"); continue
        hit = [x for x in d["serious"] if at and sec(x.get("at")) is not None and at[0] - NEAR <= sec(x["at"]) <= at[1] + NEAR]
        R[n] = {"ok": bool(hit) if at else not d["serious"], "score": d["score"], "serious": d["serious"], "small": d.get("small"), "heard": d.get("heard"), "music": d.get("music"), "model": d["model"]}; print(n, "score", d["score"], "RIGHT" if R[n]["ok"] else "WRONG", [(x.get("at"), x.get("what")) for x in d["serious"]])
    json.dump(R, open("state/film-critic-calibration.json", "w"), indent=1, ensure_ascii=False)
if __name__ == "__main__": test() if "--test" in sys.argv else calibrate() if "--calibrate" in sys.argv else main()
