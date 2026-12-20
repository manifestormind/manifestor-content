"""Original instrumental music for MANIFESTOR MIND with ACE-Step 1.5 (MIT licence, commercial use allowed).
Owner 12/20/2026 (approved): own instrumental tracks in the style/mood of top cinematic composers (Hans Zimmer-like epic, Einaudi-like piano,
ambient), no vocals; batch approved weekly in Telegram. Runs on a CPU GitHub runner (DiT-only, turbo, 8 steps).
Usage: python music_gen.py <out_dir> <n>  -> next prompts from music/prompts.json not yet in music/library.json."""
import os, sys, json, time, subprocess
ACE = os.environ.get("ACE_DIR", "ace"); sys.path.insert(0, ACE)
from acestep.handler import AceStepHandler
from acestep.inference import GenerationParams, GenerationConfig, generate_music
out, n = sys.argv[1], int(sys.argv[2])
os.makedirs(out, exist_ok=True)
prompts = json.load(open("music/prompts.json"))
lib = json.load(open("music/library.json")) if os.path.exists("music/library.json") else []
have = {x["name"] for x in lib}
todo = [p for p in prompts if p["name"] not in have][:n]
dit = AceStepHandler()
print(dit.initialize_service(project_root=ACE, config_path="acestep-v15-turbo", device="cpu"))
for p in todo:
    t0 = time.time()
    params = GenerationParams(caption=p["caption"], lyrics="[Instrumental]", instrumental=True, duration=p.get("duration", 40),
                              bpm=p.get("bpm"), inference_steps=8, thinking=False, use_cot_metas=False, use_cot_caption=False,
                              use_cot_language=False, seed=p.get("seed", -1))
    r = generate_music(dit, None, params, GenerationConfig(batch_size=1, audio_format="wav"), save_dir=out)
    if not r.success: print("FAIL", p["name"], r.error); continue
    src = r.audios[0]["path"]; dst = f"music/{p['name']}.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", "afade=t=in:d=0.5,areverse,afade=t=in:d=2.5,areverse,loudnorm=I=-14:TP=-1.5:LRA=11", "-b:a", "192k", dst], check=True)
    lib.append({"name": p["name"], "mood": p["mood"], "caption": p["caption"], "file": dst, "status": "pending", "seconds": round(time.time() - t0)})
    json.dump(lib, open("music/library.json", "w"), indent=1)
    print("OK", p["name"], round(time.time() - t0), "s")
