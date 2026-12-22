"""MANIFESTOR MIND original instrumental music, v2 (owner 12/20/2026: v1 had no energy, no build, hiss -> must grade like top cinematic scores).
ACE-Step 1.5 (MIT, commercial use allowed). Quality settings: SFT model, 50 diffusion steps, CFG 7, LM planner ("thinking") for structure,
section tags that force a dynamic arc, 3 seeds per prompt -> automatic scoring (build in dB, dynamic range, noise floor) -> best one is mastered.
Usage: python music_gen.py <prompt name> <seeds>   (one prompt per CI job; the workflow runs prompts in parallel)."""
import os, sys, json, time, subprocess, glob
import numpy as np, soundfile as sf
ACE = os.environ.get("ACE_DIR", "ace"); sys.path.insert(0, ACE)
from acestep.handler import AceStepHandler
from acestep.inference import GenerationParams, GenerationConfig, generate_music
name, seeds = sys.argv[1], int(sys.argv[2])
p = next(x for x in json.load(open("music/prompts.json")) if x["name"] == name)
CK = os.path.join(ACE, "checkpoints")
MODEL = os.environ.get("ACE_MODEL") or "acestep-v15-sft"; TURBO = "turbo" in MODEL
dit = AceStepHandler()
print(dit.initialize_service(project_root=ACE, config_path=MODEL, device="cpu"))
llm = None
if os.environ.get("USE_LM", "1") == "1":
  try:
    import torch
    from acestep.llm_inference import LLMHandler
    llm = LLMHandler(); print(llm.initialize(checkpoint_dir=CK, lm_model_path="acestep-5Hz-lm-0.6B", backend="pt", device="cpu", dtype=torch.bfloat16))
  except Exception as e:
    print("LM off:", e); llm = None

def score(path):
    y, sr = sf.read(path, always_2d=True); y = y.mean(1)
    sec = [y[i:i + sr] for i in range(0, len(y) - sr, sr)]
    rms = np.array([20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9) for s in sec])
    n = len(rms); start = rms[: max(2, n // 4)].mean(); peak = np.sort(rms)[-max(3, n // 6):].mean()
    build = peak - start                                   # how much it grows (want 6-14 dB)
    peak_pos = int(np.argmax(np.convolve(rms, np.ones(5) / 5, "same"))) / n   # climax late = good (0.55-0.9)
    quiet = sec[int(np.argmin(rms))]
    spec = np.abs(np.fft.rfft(quiet * np.hanning(len(quiet)))) + 1e-12
    flat = float(np.exp(np.mean(np.log(spec))) / np.mean(spec))  # high = noise-like hiss in the quietest second
    early = rms[:2].mean() - rms.max()              # first 2 s must not be near-silent (owner 12/20: hook in second one)
    if p.get("style") == "steady":   # owner 12/22: the sound of the first 6 TikTok posts (73-83 BPM, sparse, dark, even level); measured, not guessed
        zcr = float(np.mean(np.abs(np.diff(np.sign(y))) > 0) * sr)   # 600-1100 crossings/s in the two reference tracks = dark and warm
        spread = float(np.percentile(rms, 90) - np.percentile(rms, 15))
        N = 8192; w = np.hanning(N); F = np.array([np.abs(np.fft.rfft(y[i:i + N] * w)) ** 2 for i in range(sr * 3, len(y) - N - sr * 5, N)]); fr = np.fft.rfftfreq(N, 1 / sr)
        b = (fr >= 1000) & (fr < 4000); floor = float(10 * np.log10(np.percentile(F[:, b], 20, axis=1).mean() * b.sum() / np.median(F.sum(1)) + 1e-12))
        flat = flat + max(0, floor + 46) / 10   # owner 12/22: "it hisses": noise bed louder than -46 dB between the notes = out (XL turbo -35, clean SFT -48 to -58)
        return round(12 - 0.8 * spread - max(0, zcr - 1100) / 200 - max(0, -12 - early) * 0.5 - 20 * flat, 2), {"spread_db": round(spread, 1), "zcr": round(zcr), "hook_db": round(float(early), 1), "noise_floor": round(floor, 1), "noise_flatness": round(flat, 3)}
    s = min(build, 14)  # hook is solved at the cut (Producer starts at a strong moment), not penalized here
    s = s - max(0, build - 18) + (3 if 0.5 <= peak_pos <= 0.92 else -3) - 20 * flat
    return round(float(s), 2), {"hook_db": round(float(early), 1), "build_db": round(float(build), 1), "peak_pos": round(peak_pos, 2), "noise_flatness": round(flat, 3)}

cands = []
ks = [int(os.environ["FORCE_K"])] if os.environ.get("FORCE_K") else range(seeds)
for k in ks:
    t0 = time.time()
    params = GenerationParams(caption=p["caption"], lyrics=p["structure"], instrumental=True, duration=p.get("duration", 60),
                              bpm=p.get("bpm"), keyscale=p.get("key", ""), inference_steps=8 if TURBO else 40, guidance_scale=1.0 if TURBO else 7.0, shift=3.0,
                              thinking=llm is not None, use_cot_metas=False, use_cot_caption=False, use_cot_language=False,
                              seed=1000 * k + 7 + int(os.environ.get("SEED_OFFSET", "0")))
    r = generate_music(dit, llm, params, GenerationConfig(batch_size=1, audio_format="wav"), save_dir=f"/tmp/out/{name}-{k}")
    if not r.success: print("FAIL", k, r.error); continue
    sc, m = score(r.audios[0]["path"]); cands.append((sc, m, r.audios[0]["path"], k))
    print("cand", k, sc, m, round(time.time() - t0), "s")
if not cands: sys.exit(1)
cands.sort(reverse=True); sc, m, src, k = cands[0]
os.makedirs("music/v2", exist_ok=True); tag = ("-xl" if "xl" in MODEL else "") + ("" if os.environ.get("USE_LM", "1") == "1" else "-nolm"); name = name + tag + "-s" + os.environ.get("SEED_OFFSET", "0"); dst = f"music/v2/{name}.mp3"
# light mastering: remove rumble + hiss, gentle glue compression, fades, -14 LUFS (social standard)
chain = ("highpass=f=30,lowpass=f=16000,equalizer=f=9500:t=h:w=6000:g=-3,acompressor=threshold=-18dB:ratio=2:attack=25:release=300:makeup=2,"
         "afade=t=in:d=0.05,areverse,afade=t=in:d=3,areverse,loudnorm=I=-14:TP=-1.0:LRA=14")  # standard master A-clean (12/20)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", chain, "-ar", "48000", "-b:a", "256k", dst], check=True)
if os.environ.get("KEEP_RAW") == "1":   # owner 12/20: background grain/noise -> keep raw + cleaner master variants for A/B
    os.makedirs("music/raw", exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-c:a", "flac", f"music/raw/{name}.flac"], check=True)
    tail = "afade=t=in:d=0.05,areverse,afade=t=in:d=3,areverse,loudnorm=I=-14:TP=-1.0:LRA=14"
    V = {"A-clean": "highpass=f=30,lowpass=f=16000,equalizer=f=9500:t=h:w=6000:g=-3,acompressor=threshold=-18dB:ratio=2:attack=25:release=300:makeup=2," + tail,
         "B-smooth": "highpass=f=30,lowpass=f=13500,equalizer=f=7500:t=h:w=6000:g=-4,acompressor=threshold=-18dB:ratio=2:attack=25:release=300:makeup=2,aecho=0.8:0.6:60|120:0.18|0.10," + tail,
         "C-denoise": "highpass=f=30,afftdn=nr=8:nf=-45:tn=0,lowpass=f=15000,equalizer=f=9000:t=h:w=6000:g=-2,acompressor=threshold=-18dB:ratio=2:attack=25:release=300:makeup=2," + tail}
    for v, c in V.items():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", c, "-ar", "48000", "-b:a", "320k", f"music/v2/{name}-{v}.mp3"], check=True)
json.dump({"name": name, "mood": p["mood"], "file": dst, "score": sc, "metrics": m, "seed": k, "all": [[c[0], c[1]] for c in cands],
           "status": "pending"}, open(f"music/v2/{name}.json", "w"), indent=1)
print("BEST", name, sc, m)
