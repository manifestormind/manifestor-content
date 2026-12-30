"""Newest Nora films for open.manifestormind.com/links (12/30/2026): only films really public on YouTube (channel feed), poster from our own file.
Writes state/hub-films.json and media/hub/<id>.jpg. Runs inside guard.yml six times a day."""
import glob, json, os, re, subprocess, urllib.request
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UCIRJaBfMVejAxZ9pgGp91nA"; OUT = "state/hub-films.json"
def norm(t): return re.sub(r"\W+", " ", re.sub(r"#\w+", "", t.replace("&amp;", "&").replace("&#39;", "'"))).strip().lower()
def main():
    x = urllib.request.urlopen(urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read().decode()
    live = {norm(t): (i, d[:10]) for i, t, d in re.findall(r"<yt:videoId>([^<]+)</yt:videoId>.*?<title>([^<]+)</title>.*?<published>([^<]+)</published>", x, re.S)}
    have = {f["id"]: f for f in (json.load(open(OUT)) if os.path.exists(OUT) else [])}
    for f in sorted(glob.glob("plan/*.json") + glob.glob("plan-done/*.json")):
        d = json.load(open(f))
        for p in d if isinstance(d, list) else d.get("posts") or d.get("items") or []:
            if not (isinstance(p, dict) and p.get("channel") == "youtube" and str(p.get("id", "")).startswith("nora-")): continue
            k = p["id"][:-3]; hit = live.get(norm(p.get("title", ""))); v = p.get("media_url", "").split("/manifestor-content/")[-1]; j = f"media/hub/{k}.jpg"
            if k in have or not hit or not os.path.exists(v): continue
            os.makedirs("media/hub", exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.2", "-i", v, "-vf", "scale=480:-2", "-frames:v", "1", "-q:v", "4", j], check=True)
            have[k] = {"id": k, "yt": hit[0], "date": hit[1], "title": re.sub(r"\s*#\w+", "", p["title"]).strip(), "poster": j}
    L = sorted(have.values(), key=lambda a: a["date"], reverse=True); json.dump(L, open(OUT, "w"), indent=1, ensure_ascii=False); print("films on the page:", [(a["id"], a["yt"]) for a in L])
if __name__ == "__main__": main()
