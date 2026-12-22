"""Our original music on the official public ACE-Step Space (XL 4B model, MIT licence, free, no account).
Usage: python scripts/music_space.py <recipe,recipe,...> [candidates per recipe]   -> best candidate per recipe in music/v2/<name>-xl.mp3 (status pending)
Owner 12/22: one instrument = "average"; wants the layered, singing, peaceful sound of his favourite. No reference audio is ever uploaded: only our own words."""
import sys, json, os, subprocess, time, glob
import numpy as np, soundfile as sf
from gradio_client import Client
names = sys.argv[1].split(","); N = int(sys.argv[2]) if len(sys.argv) > 2 else 2
P = {x["name"]: x for x in json.load(open("music/prompts.json"))}; os.makedirs("music/v2", exist_ok=True)
CHAIN = ("highpass=f=30,lowpass=f=17000,acompressor=threshold=-18dB:ratio=1.6:attack=30:release=350:makeup=1.5,"
         "afade=t=in:d=0.05,areverse,afade=t=in:d=3.5,areverse,loudnorm=I=-14:TP=-1.0:LRA=14")
def score(path):
    y, sr = sf.read(path, always_2d=True); st = y; y = y.mean(1); sec = [y[i:i + sr] for i in range(0, len(y) - sr, sr)]
    rms = np.array([20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9) for s in sec]); rms = rms[:-4]
    spread = float(np.percentile(rms, 90) - np.percentile(rms, 10)); early = float(rms[:2].mean() - rms.max())
    S = np.abs(np.fft.rfft(y[:sr * 40] * np.hanning(len(y[:sr * 40])))) ** 2; f = np.fft.rfftfreq(len(y[:sr * 40]), 1 / sr)
    band = lambda a, b: float(S[(f >= a) & (f < b)].sum() / S.sum())
    b = {"low": band(30, 250), "mid": band(250, 1000), "pres": band(1000, 4000), "air": band(4000, 16000)}
    width = float(np.std(st[:, 0] - st[:, 1]) / (np.std(st.sum(1)) + 1e-9)) if st.shape[1] > 1 else 0
    on = np.diff(np.array([np.sqrt(np.mean(y[i:i + sr // 20] ** 2)) for i in range(0, len(y) - sr // 20, sr // 20)])); beat = float(np.percentile(on, 98) / (np.sqrt(np.mean(y ** 2)) + 1e-9))
    full = min(b["low"], .35) + min(b["pres"], .15) * 2   # fuller spectrum = more layers at once
    s = 10 - .6 * spread - .6 * max(0, -8 - early) + 6 * full + 4 * min(width, .6) - 6 * beat
    return round(s, 2), {"spread_db": round(spread, 1), "hook_db": round(early, 1), "width": round(width, 2), "beat": round(beat, 2), **{k: round(v, 3) for k, v in b.items()}}
def audios(r):
    out = []
    def walk(x):
        if isinstance(x, str) and x.lower().endswith((".mp3", ".flac", ".wav")) and os.path.exists(x): out.append(x)
        elif isinstance(x, dict): [walk(v) for v in x.values()]
        elif isinstance(x, (list, tuple)): [walk(v) for v in x]
    walk(r); return list(dict.fromkeys(out))
c = Client("ACE-Step/Ace-Step-v1.5", download_files="/tmp/sp"); fails = 0
for n in names:
    p = P[n]; cands = []
    for k in range(N):
        try:
            t = time.time()
            r = c.predict(simple_query_input="", selected_model="acestep-v15-xl-turbo", generation_mode="custom", param_14=None, param_17=None, param_18="", param_47=None, param_4=p["caption"], param_5="[Instrumental]\n\n" + p["structure"], param_6=p["bpm"], param_7=p["key"], param_10=8, param_12=True, param_13="-1",
                          param_15=p.get("duration", 60), param_16=2, param_30="flac", param_38=False, api_name="/generation_wrapper")
            for a in audios(r):
                s, m = score(a); cands.append((s, a, m)); print(n, k, s, m)
            if not audios(r): print("RAW", str(r)[:1500])
            print("time", round(time.time() - t), "files", len(audios(r)))
        except Exception as e:
            print("FAIL", n, k, type(e).__name__, str(e)[:300]); fails += 1
            if fails > 5: break
            time.sleep(20)
    if not cands: continue
    cands.sort(key=lambda x: -x[0]); s, a, m = cands[0]; dst = f"music/v2/{n}-xl.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-af", CHAIN, "-ar", "48000", "-b:a", "256k", dst], check=True)
    json.dump({"name": n + "-xl", "mood": p["mood"], "file": dst, "score": s, "metrics": m, "model": "acestep-v15-xl-turbo", "status": "pending"}, open(f"music/v2/{n}-xl.json", "w"), indent=1)
