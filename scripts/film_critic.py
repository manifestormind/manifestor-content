"""Second critic that watches AND hears every finished film (Gemini API, free tier, owner's yes 12/30/2026). Runs in GitHub Actions, no computer needed.
Needs the secret GEMINI_API_KEY (the owner pastes it; never printed). Without the key it does nothing and the autopilot works as before.
For every video in plan-ready without state/film-critic/<id>.json: sends the small YouTube copy, keeps the answer as JSON.
The autopilot holds a film when this critic scores under 8 or hears/sees a serious defect. python3 scripts/film_critic.py [--test]"""
import base64, glob, hashlib, json, os, re, sys, time, urllib.error, urllib.request
KEY = os.environ.get("GEMINI_API_KEY", "").strip(); B = "https://generativelanguage.googleapis.com/v1beta/"; OUT = "state/film-critic/"
ASK = """You are a strict film critic for vertical social video. Watch AND listen to this finished short film (AI-made, for US women about 25-45 who wait for love, a text, money or the right time). Do not flatter.
Check: every spoken word (natural, clipped, mispronounced), music level against the voice, sudden jumps in sound, motion that looks fake (hands, pen, face, hair, objects that appear or vanish), captions against the voice and spelling, the first 2 seconds, the second where most viewers would leave.
A defect is "serious" only if an ordinary viewer on a phone would notice it at normal speed. If there is no voice, "heard" is an empty list. Score 9 = a professional studio would publish it.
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
def verdict(d): return "hold" if d["score"] < 8 or d["serious"] else "ok"
def test():
    assert pick(["models/gemini-3.6-flash", "models/gemini-3.8-flash", "models/gemini-3.8-flash-lite", "models/gemini-4-pro", "models/gemini-3.8-flash-image"])[0].endswith("3.8-flash")
    d = parse('```json\n{"heard":[],"score":8.5,"serious":[]}\n```'); assert verdict(d) == "ok" and verdict({"score": 9, "serious": [1]}) == "hold" and verdict({"score": 7, "serious": []}) == "hold"; print("test ok")
def main():
    if not KEY: print("GEMINI_API_KEY missing: second critic is off"); return
    os.makedirs(OUT, exist_ok=True); models = None
    for f in sorted(glob.glob("plan-ready/*.json")):
        q = json.load(open(f)); o = OUT + q["id"] + ".json"
        if q.get("kind") != "video": continue
        v = next((i["post"]["media_url"].split("/manifestor-content/")[-1] for i in q["items"] if i["post"]["channel"] == "youtube"), "")
        if not os.path.exists(v): continue
        raw = open(v, "rb").read(); h = hashlib.sha256(raw).hexdigest()[:16]
        if os.path.exists(o) and json.load(open(o)).get("sha") == h: continue
        try: models = models or pick([m["name"] for m in call("models?pageSize=200").get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])])
        except urllib.error.HTTPError as e: print("models", e.code); return
        for m in models:
            try:
                r = call(m + ":generateContent", {"contents": [{"parts": [{"inline_data": {"mime_type": "video/mp4", "data": base64.b64encode(raw).decode()}}, {"text": ASK}]}], "generationConfig": {"responseMimeType": "application/json"}})
                d = parse("".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])); d.update(id=q["id"], sha=h, model=m, verdict=verdict(d)); json.dump(d, open(o, "w"), indent=1, ensure_ascii=False)
                print(q["id"], d["score"], d["verdict"], m); break
            except urllib.error.HTTPError as e: print(q["id"], m, "http", e.code)       # 429 = free limit of this model: try the next one, else wait for the next run
            except Exception as e: print(q["id"], m, type(e).__name__)
        time.sleep(20)
if __name__ == "__main__": test() if "--test" in sys.argv else main()
