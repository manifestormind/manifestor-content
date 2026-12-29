"""MANIFESTOR MIND – Instagram + Facebook via Zernio (scheduled at exact US times). Never prints secrets.
  sweep    : move IG + FB entries from plan/*.json (today and later) to plan-zernio/ so Make no longer publishes them
  schedule : create Zernio posts with scheduledFor (America/New_York) for today and tomorrow; idempotent (state/zernio-done.json)
Times (owner 12/10: people are on phones in the evening): 07:30, 11:30, 14:00, 18:30, 20:30, 22:00 ET; Stories 09:30 and 21:15 ET.
Tomorrow is scheduled only after the Kritik approved it (state/critic/<date>.ok) or after 20:00 ET as a fallback.
Music: IG reels get a Meta-library track that FITS THE NICHE (uplifting/calm queries first, trending list only last, block-filtered; heavy/988 topics calm), no track repeat within 60 days, no artist twice within 14 days (state/used-audio.json)."""
import os, sys, json, glob, random, datetime, time, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, os.path.dirname(__file__))
KEY = os.environ["ZERNIO_API_KEY"]; BASE = "https://zernio.com/api/v1"; TZ = "America/New_York"
SLOTS = ["07:30", "09:30", "11:30", "14:00", "16:00", "18:30", "20:30", "22:00"]  # 7th slot added 12/16 for SYSTEM v5 (up to 7 IG/day)
STORY_SLOTS = ["09:30", "21:15"]
# Owner 12/21/2026 (records/data/decisions.csv "funnel"): Instagram max 3 posts/day, quality over volume. state/ig-cap.txt holds the cap.
# Posts over the cap are NOT deleted: they stay in plan-zernio and still feed TikTok; only Instagram skips them. Facebook unchanged.
CAP_SLOTS = ["09:30", "14:00", "20:30"]
def ig_cap():
    try: return int(open("state/ig-cap.txt").read().split()[0])
    except Exception: return 99
def ig_keep(mine, done, cap):
    """Keep at most `cap` IG posts of a day: already scheduled first, then one reel, one carousel (v5 first), one more reel/carousel."""
    if len(mine) <= cap: return mine
    keep = [p for p in mine if p["id"] in done][:cap]
    # E-11 (owner A-0023): the day's Triple Hook post always keeps its place, so test and normal posts run on the same days
    keep += [p for p in mine if p.get("priority") and p not in keep][:max(0, cap - len(keep))]   # owner-approved new looks 12/26/2026 always run
    keep += [p for p in mine if p.get("th") and p not in keep][:max(0, cap - len(keep))]
    rest = [p for p in mine if p not in keep]
    # E-04 series reels (-s1) and v5 text carousels first; carousel-made reels (v5r, repeats of a carousel) last
    rest.sort(key=lambda p: 0 if ("-s1" in p["id"] or (p.get("type") == "carousel" and p.get("system") == "v5")) else 2 if "v5r" in p["id"] else 1)
    for want in ("reel", "carousel", "reel", "carousel", "image"):
        if len(keep) >= cap: break
        nxt = next((p for p in rest if p.get("type") == want and p not in keep), None)
        if nxt: keep.append(nxt)
    for p in rest:
        if len(keep) >= cap: break
        if p not in keep: keep.append(p)
    return [p for p in mine if p in keep]

def call(method, path, body=None, params=None):
    u = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    r = urllib.request.Request(u, method=method, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "ManifestorMind/1.0"})
    try: return json.load(urllib.request.urlopen(r, timeout=120))
    except urllib.error.HTTPError as e: return {"_error": e.code, "_body": e.read().decode()[:500]}

def tg(text):
    try:
        import tg as T; T.send(text)
    except Exception as e: print("tg failed", type(e).__name__)

def load(f, d):
    try: return json.load(open(f))
    except Exception: return d

def save(f, o):
    os.makedirs(os.path.dirname(f) or ".", exist_ok=True); json.dump(o, open(f, "w"), indent=1, ensure_ascii=False)

def now_et():
    import tg as T; return T.ny_now()

def sweep():
    n = 0; t = now_et().strftime("%Y-%m-%d")
    for f in sorted(glob.glob("plan/20*-*.json")):
        b = os.path.basename(f)
        if b[:10] < t: continue
        d = json.load(open(f)); keep, move = [], []
        for p in d["posts"]: (move if p.get("channel") in ("instagram", "facebook") else keep).append(p)
        if not move: continue
        z = load("plan-zernio/" + b, {"posts": []}); ids = {p["id"] for p in z["posts"]}
        z["posts"] += [p for p in move if p["id"] not in ids]; save("plan-zernio/" + b, z)
        d["posts"] = keep; save(f, d); n += len(move)
    print("swept", n)

HEAVY = ("988", "suicide", "grief", "therapy", "sad", "pain", "trigger", "shadow", "anxiety", "lonely")
# Owner 12/13/2026: tone first. Niche = manifestation, personal growth, visualization, wellness, quantum/consciousness (Dispenza, Lipton, Proctor, Hay). NOT a club. Reference vibe: "I'm Happy - Sleeping Lion" (warm, hopeful, easy tempo).
NICHE = ["feel good", "uplifting", "hopeful", "inspirational", "positive vibes", "acoustic happy", "sunrise", "morning light", "peaceful", "gratitude", "calm piano", "soft piano", "ambient", "cinematic hopeful"]
# Proven in the niche (12/13/2026 scan of @drjoedispenza, @conscious_soulll, @powerofpositivity, @brucelipton reels; see manifestor-ops records/music-niche.md)
STYLE = ["cinematic", "cinematic emotional", "orchestral", "epic inspirational", "ambient", "new age", "meditation", "emotional piano", "soft piano", "piano", "slowed", "slowed reverb", "dreamy", "ethereal", "inspirational", "uplifting", "hopeful", "motivational", "peaceful", "healing", "spiritual", "relaxing", "strings", "film score", "instrumental", "lofi calm", "acoustic", "sunrise", "nature", "gratitude instrumental", "inner peace", "tranquility", "morning mist", "take a moment to breathe", "freedom instrumental", "future self", "dream big", "oceans instrumental", "woodland", "beautiful moments", "little joys", "piano instrumental cover", "interstellar piano"]
CALM = ["handpan", "meditation", "calm piano", "ambient", "soft piano", "healing", "gratitude", "cinematic"]

# Owner 12/15/2026: topic -> music mood (instrumental first). First matching topic wins; default = uplifting.
MOODS = {
  "calm":       ["calm piano", "soft piano", "meditation", "ambient", "healing", "handpan"],
  "love":       ["romantic piano", "tender acoustic", "soft love instrumental", "emotional piano", "warm acoustic", "gentle strings"],
  "money":      ["confident inspirational", "uplifting cinematic", "success instrumental", "motivational instrumental", "bright orchestral"],
  "worth":      ["emotional piano", "hopeful strings", "healing", "inspirational piano", "cinematic emotional"],
  "gratitude":  ["gratitude instrumental", "morning light", "acoustic happy", "warm acoustic", "peaceful", "sunrise"],
  "manifest":   ["ethereal", "dreamy cinematic", "ambient", "interstellar piano", "new age", "cosmic ambient"],
  "motivation": ["epic inspirational", "cinematic", "motivational", "film score", "orchestral"],
  "uplifting":  ["uplifting", "hopeful", "inspirational", "feel good instrumental", "positive vibes"],
}
TOPICS = [
  ("love",       ("love", "partner", "relationship", "text", "reply", "dating", "heart", "soulmate", "attachment", "him ", "her ")),
  ("money",      ("money", "abundance", "wealth", "rich", "income", "salary", "financial", "spend", "dollar")),
  ("worth",      ("worth", "enough", "self-love", "apolog", "boundar", "healing", "letting go", "let go", "people pleas", "no.")),
  ("gratitude",  ("grateful", "gratitude", "thank", "morning", "calm", "peace", "breathe", "slow")),
  ("manifest",   ("manifest", "visualiz", "assum", "369", "3-6-9", "quantum", "universe", "frequency", "identity", "future self", "law of")),
  ("motivation", ("stop waiting", "discipline", "start", "action", "decide", "proof", "goal", "january", "2027")),
]
def mood_of(caption):
    c = caption.lower()
    for m, keys in TOPICS:
        if any(k in c for k in keys): return m
    return "uplifting"

BLOCK = [l.strip().lower() for l in (open("state/audio-block.txt").read().splitlines() if os.path.exists("state/audio-block.txt") else []) if l.strip()]

def pick(acc, caption, used):
    """Owner 12/12: music must be viral. Non-heavy reels: Instagram's live TRENDING list (no q) first, always.
    Heavy/988 topics: calm tracks. A track may return after 14 days (trends repeat; same-week repeats stay blocked)."""
    import datetime as _dt
    heavy = any(w in caption.lower() for w in HEAVY)
    cutoff = (_dt.date.today() - _dt.timedelta(days=60)).isoformat()
    recent = {k for k, v in used.items() if str((v or {}).get("date", "")) >= cutoff}
    acut = (_dt.date.today() - _dt.timedelta(days=14)).isoformat()
    rartists = {str(v.get("title", "")).split(" - ")[-1].lower() for v in used.values() if v and str(v.get("date", "")) >= acut}
    mood = "calm" if heavy else mood_of(caption)
    # Owner 12/15/2026: music must FIT the post's topic, never random. 3 queries of the topic's mood first, then 1 general niche query; no raw trending list (it returned rap/club).
    qs = random.sample(MOODS[mood], 3) + random.sample(NICHE, 1)
    cands, seen = [], set()
    # Owner 12/15/2026: known emotional hits that fit the topic come FIRST (viral pattern); a hit returns after 21 days, an artist after 7.
    hits = load("state/hits-available.json", {}) if "load" in globals() else {}
    hcut = (_dt.date.today() - _dt.timedelta(days=21)).isoformat(); a7 = (_dt.date.today() - _dt.timedelta(days=7)).isoformat()
    hrecent = {k for k, v in used.items() if str((v or {}).get("date", "")) >= hcut}
    hart = {str(v.get("title", "")).split(" - ")[-1].lower() for v in used.values() if v and str(v.get("date", "")) >= a7}
    hl = [h for h in hits.get(mood, []) if h["id"] not in hrecent and h["artist"].lower() not in hart and not any(b in (h["title"] + " " + h["artist"]).lower() for b in BLOCK)]
    random.shuffle(hl)
    for h in hl[:3]:
        seen.add(h["id"]); cands.append({"audioId": h["id"], "title": h["title"], "displayArtist": h["artist"]})
    for q in qs:
        r = call("GET", f"/accounts/{acc}/instagram/audio", params={"audioType": "music", **({"q": q} if q else {})})
        lst = r.get("audio") or r.get("assets") or r.get("data") or []
        top = []
        for x in lst:
            a = str(x.get("audioId") or x.get("audio_id") or x.get("id"))
            name = f"{x.get('title')} {x.get('displayArtist') or x.get('igUsername') or ''}".lower()
            artist = str(x.get("displayArtist") or x.get("display_artist") or "").lower()
            if a in recent or a in seen or (artist and artist in rartists) or any(b in name for b in BLOCK): continue
            seen.add(a); top.append(x)
        top = top[:10]
        random.shuffle(top); cands += top   # niche candidates first (trending list comes last and is block-filtered)
    return cands, heavy, mood

LETTER_CTA = {"instagram": "Want a free printable letter from your future self? Comment LETTER and we'll send it to you.",
              "facebook": "Want a free printable letter from your future self? Comment LETTER and we'll reply with it."}
def with_cta(text, ch, p):
    """Owner 12/18/2026: every post must tell people clearly what to comment. One plain line before the hashtags.
    Skipped when the post already asks for a comment keyword or is a funnel post."""
    if p.get("no_cta"): return text   # strategy 12/28/2026: at most every third post asks for something
    if p.get("funnel") or any("Comment " + k in text for k in ("GUIDE", "JOURNAL", "LETTER")): return text
    if ch == "instagram" and p.get("type") != "carousel": return text   # owner 12/26/2026: no comment request under every post
    lines = text.rstrip().split("\n"); i = len(lines)
    while i > 0 and lines[i - 1].strip().startswith("#"): i -= 1
    head, tags = "\n".join(lines[:i]).rstrip(), "\n".join(lines[i:])
    return head + "\n\n" + LETTER_CTA[ch] + ("\n\n" + tags if tags else "")
def caption(p, ch):
    # Instagram: no raw link (not clickable there; "link in bio" lives in the caption text). Facebook: link appended.
    # Kritik 12/12: append only if the caption does not already carry the link (FB captions often end with it -> was posted twice)
    c = with_cta(p["caption"], ch, p) if ch in LETTER_CTA else p["caption"]
    link = p.get("link")
    if not link or ch != "facebook" or link in c: return c
    return c + "\n\n" + free_letter_link(link)
HOME_LINK = ("https://manifestormind.com/?", "https://manifestormind.com?")
def free_letter_link(link):
    """RUNBOOK 3 VOLUME+FUNNEL (owner 12/21): one free offer everywhere. A plain shop-homepage link on Facebook goes to the free letter
    page instead (same UTM, so GA still shows the post). Product links (E-06) stay as they are."""
    if link.startswith(HOME_LINK):
        return "Free printable letter: https://open.manifestormind.com/free/?" + link.split("?", 1)[1]
    return link

BASE_IMG = "https://manifestormind.github.io/manifestor-content/media/img/"

# Owner 12/17 late: rotate the last TikTok slide instead of always the free-letter domain:
# free letter (open.manifestormind.com) -> product that fits the post (manifestormind.com) -> shop (manifestormind.com).
TT_PRODUCTS = [("enough", "Enough: Self-Worth Workbook", ("people pleas", "boundar", "self-worth", "self worth", "not enough", "say no", "said yes")),
    ("securelove", "Secure Love: Attachment Workbook", ("attachment", "calm love", "reread the text", "anxious", "relationship", "dating")),
    ("money", "Money With Intention: Budget Workbook", ("money", "budget", "bank app", "spending", "saving")),
    ("gratitude", "Thank You, Already: Gratitude Journal", ("gratitude", "grateful", "thank you")),
    ("loa", "Law of Assumption Workbook", ("law of assumption", "369", "scripting", "living in the end", "assume", "i am ")),
    ("shadow", "Shadow Work Journal", ("shadow", "trigger", "inner child", "strong reaction")),
    ("dreamlife", "Dream Life System: Vision Board Kit", ("vision board", "dream life", "visualiz")),
    ("humandesign", "Human Design Workbook", ("human design", "manifestor type", "your type", "inner authority")),
    ("belonging", "Belonging: Social Confidence Workbook", ("lonely", "loneliness", "friend", "belong", "small talk")),
    ("cards", "Money Affirmation Cards", ("affirmation card",))]
def tt_cta(p, n):
    """returns (image url, caption line) for the n-th TikTok post"""
    mode = n % 3; cap = p.get("caption", "").lower()
    if mode == 1:
        for key, name, kws in TT_PRODUCTS:
            if any(k in cap for k in kws):
                return BASE_IMG + "tt-cta-p-%s.jpg" % key, "The whole practice on paper: %s. Printable PDF at manifestormind.com" % name
        mode = 2
    if mode == 2: return BASE_IMG + "tt-cta-shop.jpg", "Printable journals and kits: manifestormind.com"
    if (n // 3) % 2: return BASE_IMG + "tt-cta-letters.jpg", "Write a letter to a stranger, get one back (free, 18+): open.manifestormind.com/letters"   # E-12, owner A-0024
    return BASE_IMG + "tt-cta-letter.jpg", "Or type open.manifestormind.com/free into your browser."

TT_LETTER = "Comment LETTER for a free printable letter from your future self."   # owner 12/18: keyword CTA on TikTok too (Zernio auto-replies publicly)
# Owner 12/26/2026 ("1. fix everything, 2. fewer TikToks"): the same request + address under every post reads as spam and can cost reach.
# Now only every third TikTok post asks (LETTER line + address + last slide + pinned comment); the others are pure content. Metric: median views, 14 posts.
def tt_asks(n): return n % 3 == 0
def tt_desc(p, cta_line):
    cap = p["caption"].replace("Comment GUIDE", "Follow for more")
    if not cta_line: return cap[:3900]
    return (cap + "\n\n" + TT_LETTER + " " + cta_line)[:3900]
def tt_offer(p, done):
    """(last slides, caption line) for the next TikTok post; empty when this post does not ask"""
    if p.get("no_cta"): return [], ""
    n = sum(1 for k in done if k.endswith("-tt"))
    if not tt_asks(n): return [], ""
    img, line = tt_cta(p, n // 3); return [{"type": "image", "url": img}], line

# 12/22/2026: photo posts work again (live test), so state/tt-photo-mode.txt = photo; tt_watch() falls back to video if TikTok rejects one.
# 12/20/2026: Zernio reports TikTok is rejecting PUBLIC photo posts (TikTok-side issue). Until state/tt-photo-mode.txt says "photo",
# every TikTok slideshow is rendered into a silent MP4 (3.5 s per slide, 1080x1920, cream padding) and posted as a video (videos publish fine).
def load_txt(f):
    try: return open(f).read().strip()
    except Exception: return ""

def tt_cap():
    try: return max(1, min(4, int(open("state/tt-cap.txt").read().split()[0])))
    except Exception: return 4
def tt_photo_mode():
    try: return open("state/tt-photo-mode.txt").read().strip()
    except Exception: return "video"

def tt_video(items, key, text):
    import subprocess, tempfile, urllib.request
    os.makedirs("media/tt", exist_ok=True); out = f"media/tt/{key}-own.mp4"
    if not os.path.exists(out):
        tmp = tempfile.mkdtemp(); parts = []
        for i, it in enumerate(items):
            f = f"{tmp}/{i:02d}.jpg"; urllib.request.urlretrieve(it["url"], f)
            seg = f"{tmp}/{i:02d}.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", "3.5", "-i", f, "-vf",
                "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=0xF7F1E6,format=yuv420p,fps=30",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", seg], check=True)
            parts.append(seg)
        lst = f"{tmp}/list.txt"; open(lst, "w").write("".join(f"file '{x}'\n" for x in parts))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", tmp + "/silent.mp4"], check=True)
        tt_mix(tmp + "/silent.mp4", out, tt_track(key, text)); return tt_push(out, key)
    return "https://raw.githubusercontent.com/manifestormind/manifestor-content/main/" + out

# Owner 12/22/2026: the trending library picks sounded "like a circus" (they were chosen by track NAME, nobody had heard them). TikTok now gets ONLY our own
# instrumental tracks with status "approved" (music/v3/*.json, approved by the owner by ear), mixed into the video file. No library sound, no fallback:
# without an approved track the post is not made.
TT_MOOD = {"calm": ["calm", "inspiring"], "love": ["calm", "inspiring"], "gratitude": ["calm", "inspiring"], "worth": ["calm", "inspiring"],
           "money": ["epic", "inspiring"], "motivation": ["epic", "inspiring"], "manifest": ["inspiring", "epic"], "uplifting": ["inspiring", "epic"]}
def tt_track(key, text):
    tracks = [j for j in (load(f, {}) for f in sorted(glob.glob("music/v3/*.json"))) if j.get("status") == "approved" and "facebook" not in j.get("channels", []) and os.path.exists(j.get("file", ""))]   # tracks with channels = FB/YT only
    heavy = any(w in text.lower() for w in HEAVY)
    want = ["calm"] if heavy else TT_MOOD[mood_of(text)]
    ok = [t for t in tracks if t["mood"] in want]
    if not ok: raise RuntimeError("no approved own track for " + key)
    used = load("state/tt-own-music.json", {})
    last = max(used, key=lambda n: used[n].get("n", 0), default=None)
    ok = [t for t in ok if t["name"] != last] or ok          # never the same track twice in a row
    # least recently used first; on a tie the better fitting mood
    t = sorted(ok, key=lambda t: (used.get(t["name"], {}).get("n", 0), want.index(t["mood"])))[0]
    used[t["name"]] = {"n": max([v.get("n", 0) for v in used.values()] or [0]) + 1, "post": key}; save("state/tt-own-music.json", used)
    return t

def tt_mix(silent, out, t):
    """video + own track: strong start (no quiet intro), climax in the last third of short videos, seamless repeat for long ones, -14 LUFS."""
    import subprocess
    def dur(f): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True, check=True).stdout)
    n = dur(silent); beg, end = float(t.get("play_from", 0)), float(t["play_to"])
    if n <= end - beg:
        off = min(max(beg, float(t.get("climax_sec", 10)) - 0.7 * n), end - n)
        ins = ["-ss", str(off), "-t", str(n), "-i", t["file"]]; fc = "[1:a]anull[m]"
    else:
        k = int(n // (end - beg - 2)) + 1
        ins = ["-ss", str(beg), "-t", str(end - beg), "-i", t["file"]] * k; fc = ""; prev = "1:a"
        for i in range(2, k + 1): fc += f"[{prev}][{i}:a]acrossfade=d=2:c1=tri:c2=tri[x{i}];"; prev = f"x{i}"
        fc += f"[{prev}]atrim=0:{n}[m]"
    fc += f";[m]loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=in:d=0.15,afade=t=out:st={max(0, n - 1.5)}:d=1.5,aresample=48000[o]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, *ins, "-filter_complex", fc, "-map", "0:v", "-map", "[o]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(n), "-movflags", "+faststart", out], check=True)
    a = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", out], capture_output=True, text=True, check=True).stdout)
    if a < n - 0.3: os.remove(out); raise RuntimeError(f"music shorter than the video: {a} < {n}")

def tt_push(out, key):
    import subprocess
    subprocess.run(["git", "config", "user.name", "manifestor-bot"]); subprocess.run(["git", "config", "user.email", "bot@users.noreply.github.com"])
    subprocess.run(["git", "add", out]); subprocess.run(["git", "commit", "-qm", "tiktok video " + key])
    for _ in range(4):
        if subprocess.run(["git", "pull", "-q", "--rebase", "--autostash", "-X", "theirs"]).returncode == 0 and subprocess.run(["git", "push", "-q"]).returncode == 0: break
        subprocess.run(["git", "rebase", "--abort"]); time.sleep(7)
    time.sleep(20)
    return "https://raw.githubusercontent.com/manifestormind/manifestor-content/main/" + out

def tt_reel(url, key, text):
    """the day's reel with one of our own tracks instead of its original sound"""
    import tempfile, urllib.request
    os.makedirs("media/tt", exist_ok=True); out = f"media/tt/{key}-own.mp4"
    if not os.path.exists(out):
        src = tempfile.mkdtemp() + "/v.mp4"; urllib.request.urlretrieve(url, src); tt_mix(src, out, tt_track(key, text)); return tt_push(out, key)
    return "https://raw.githubusercontent.com/manifestormind/manifestor-content/main/" + out

def tt_sound(key, safe=False, text=""):
    """Owner 12/23/2026: auto_add_music put a talking man under our quotes (sound "Motivate For Free", 12/22 and 12/23). Photo posts now get a fixed track
    from state/tt-sounds.json (approved by the owner by ear), least used first, via musicSoundInfo (docs.zernio.com/platforms/tiktok/fields: works for photos)."""
    d = load("state/tt-sounds.json", {"sounds": []}); ok = [x for x in d["sounds"] if x.get("status") == "approved"]
    if safe: ok = [x for x in ok if x.get("proven")] or ok[:2]      # 12/24: a retry only uses a track TikTok has already published for us
    if not ok: raise RuntimeError("no approved TikTok sound")
    # Owner 12/24/2026: the track must fit the emotion of the post, not just be the next one in line. Topic of the text -> mood (same mood_of as Instagram);
    # heavy topics -> calm only. Among fitting tracks: least used first, then the better fit (earlier in the track's mood list); never the track of the previous post.
    mood = "calm" if any(w in text.lower() for w in HEAVY) else mood_of(text)
    fit = [x for x in ok if mood in (x.get("moods") or [])]
    prev = d.get("prev"); fit = [x for x in fit if x["id"] != prev] or fit
    pool = fit or [x for x in ok if x["id"] != prev] or ok
    t = min(pool, key=lambda x: (x.get("n", 0), (x.get("moods") or [mood]).index(mood) if mood in (x.get("moods") or []) else 9))
    t["n"] = t.get("n", 0) + 1; t["last"] = key; d["prev"] = t["id"]; d.setdefault("moodlog", {})[key] = mood
    for k in list(d["moodlog"])[:-300]: d["moodlog"].pop(k)
    by = d.setdefault("by", {}); by[key] = t["id"]
    for k in list(by)[:-300]: by.pop(k)
    save("state/tt-sounds.json", d)
    return t["id"]

def tt_sound_result(key, published):
    """12/24/2026: known songs from the Commercial Music Library are licensed per region and TikTok only says no at publish time.
    published -> the track is proven; failed with a track that was never proven -> the track is rejected and never picked again. Returns True when the track got rejected."""
    d = load("state/tt-sounds.json", {"sounds": []}); sid = (d.get("by") or {}).get(key)
    t = next((x for x in d["sounds"] if x["id"] == sid), None)
    if not t: return False
    if published:
        if t.get("proven"): return False
        t["proven"] = True; save("state/tt-sounds.json", d); return False
    if t.get("proven"): return False
    t["status"] = "rejected"; t["rejected"] = now_et().strftime("%m/%d/%Y"); save("state/tt-sounds.json", d); return True

def tt_post_body(title, items, desc, key, video=False, safe=False):
    if tt_photo_mode() == "photo" and not video:
        return {"content": title, "mediaItems": items, "tiktokSettings": {"privacy_level": "PUBLIC_TO_EVERYONE", "allow_comment": True,
            "media_type": "photo", "photo_cover_index": 0, "description": desc, "musicSoundInfo": {"musicSoundId": tt_sound(key, safe, title + " " + desc)},
            "content_preview_confirmed": True, "express_consent_given": True}}
    ts = {"privacy_level": "PUBLIC_TO_EVERYONE", "allow_comment": True, "allow_duet": True, "allow_stitch": True,
          "content_preview_confirmed": True, "express_consent_given": True}
    return {"content": desc[:2100], "mediaItems": [{"type": "video", "url": tt_video(items, key, desc.split("\n\nFollow for one small shift")[0])}], "tiktokSettings": ts}

def media_feed(p, ch):
    """IG/FB feed: a carousel with room for it ends with the 'Comment LETTER' slide when its caption carries the LETTER line."""
    m = media(p)
    if p.get("type") == "carousel" and len(m) < 10 and ch in LETTER_CTA and "Comment LETTER" in caption(p, ch):
        m = m + [{"type": "image", "url": BASE_IMG + "cta-letter.jpg"}]
    return m

def media(p):
    if p.get("type") == "reel": return [{"type": "video", "url": p["media_url"]}]
    return [{"type": "image", "url": u} for u in (p.get("media_urls") or [p["media_url"]])][:10]

def when(day, hhmm, now, k):
    """wall-clock string in ET; a slot already past today moves to now+15 min (+20 min per extra post)"""
    t = datetime.datetime.strptime(f"{day} {hhmm}", "%Y-%m-%d %H:%M")
    moved = t < now + datetime.timedelta(minutes=12)
    if moved: t = now + datetime.timedelta(minutes=15 + 20 * k)
    return t.strftime("%Y-%m-%dT%H:%M:00"), moved

def collab_pick(day, n=3):
    """state/collab-targets.txt = owner-approved usernames (one per line, # comments). state/collab-invited.json = {user: date}."""
    if not os.path.exists("state/collab-targets.txt"): return []
    tg_ = [l.strip().lstrip("@") for l in open("state/collab-targets.txt") if l.strip() and not l.startswith("#")]
    inv = load("state/collab-invited.json", {})
    cut = (datetime.date.fromisoformat(day) - datetime.timedelta(days=30)).isoformat()
    free = [u for u in tg_ if inv.get(u, "0000") < cut][:n]
    for u in free: inv[u] = day
    save("state/collab-invited.json", inv)
    return free

def schedule():
    if glob.glob("plan-paused/20*.json"): print("paused"); return
    now = now_et().replace(tzinfo=None); today = now.strftime("%Y-%m-%d")
    tomorrow = (now + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    done = load("state/zernio-done.json", {}); used = load("state/used-audio.json", {})
    acc = {x.get("platform"): (x.get("_id") or x.get("id")) for x in call("GET", "/accounts").get("accounts", [])}
    # Owner 12/26/2026: no Instagram posts or stories while this file exists (reconnect in progress). TikTok and Facebook go on.
    # Only the owner's yes after he has SEEN the first post on Instagram removes the file.
    if os.path.exists("state/ig-paused.txt"): acc.pop("instagram", None); print("instagram paused")
    # state/redo.txt: post ids whose music was wrong -> delete the still-scheduled Zernio post (never a published one), forget it, re-pick a niche track below
    rp = "state/redo.txt"
    if os.path.exists(rp):
        keep = []
        for pid in [l.strip() for l in open(rp).read().splitlines() if l.strip()]:
            z = (done.get(pid) or {}).get("zernio")
            if z:
                r = call("GET", f"/posts/{z}")
                st = str((r.get("post") or r).get("status", "")).lower()
                if st in ("scheduled", "draft"):
                    d = call("DELETE", f"/posts/{z}")
                    if "_error" in d: print("redo delete failed", pid, d["_error"]); keep.append(pid); continue
                    done.pop(pid, None); used = {k: v for k, v in used.items() if (v or {}).get("post") != pid}
                    save("state/zernio-done.json", done); save("state/used-audio.json", used); print("redo: removed", pid)
                else: print("redo skipped (status %s)" % st, pid)
        open(rp, "w").write("\n".join(keep) + ("\n" if keep else ""))
    log = []
    for day in (today, tomorrow):
        if day == tomorrow and not os.path.exists(f"state/critic/{day}.ok") and now.hour < 20:
            print("tomorrow waits for Kritik"); continue
        posts = []
        for slot in ("am", "pm"):
            posts += load(f"plan-zernio/{day}-{slot}.json", {"posts": []})["posts"]
        # Owner 12/28/2026: while state/social-paused.txt exists only posts he approved himself ("owner_ok": "MM/DD/YYYY") go out.
        if os.path.exists("state/social-paused.txt"): posts = [p for p in posts if p.get("owner_ok")]
        for p in [p for p in posts if p.get("film") and not p.get("ai")]: print("BLOCKED film without the AI label:", p["id"])
        posts = [p for p in posts if not (p.get("film") and not p.get("ai"))]
        late = 0
        for ch in ("instagram", "facebook"):
            if not acc.get(ch): print("no account", ch); continue
            if ch == "facebook" and os.environ.get("FB_PAGE_TOKEN"): print("facebook -> fb_direct.py"); continue   # option A 12/16/2026
            mine = [p for p in posts if p.get("channel") == ch]
            slots = SLOTS
            if ch == "instagram" and len(mine) > ig_cap():
                kept = ig_keep(mine, done, ig_cap()); print("ig cap", day, "held for IG (TikTok still uses them):", [p["id"] for p in mine if p not in kept])
                mine = kept; slots = CAP_SLOTS if len(mine) <= len(CAP_SLOTS) else SLOTS
            elif ch == "instagram" and len(mine) <= len(CAP_SLOTS): slots = CAP_SLOTS   # Producer 12/23: a plan written as 3 posts gets the same three times (E-08), not 07:30/09:30/11:30
            for i, p in enumerate(mine):
                if p["id"] in done: continue
                hhmm = p.get("time") or (slots[i] if i < len(slots) else slots[-1])   # "time": "HH:MM" ET in the plan wins (films approved for the evening, 12/28/2026)
                at, moved = when(day, hhmm, now, late); late += moved
                psd = {}
                if ch == "facebook" and p.get("type") == "reel": psd = {"contentType": "reel", "title": (p.get("title") or "")[:90]}
                if ch == "instagram" and p.get("type") == "reel": psd = {"shareToFeed": True}
                if ch == "instagram" and p.get("ai"): psd["isAiGenerated"] = True   # owner 12/28/2026: realistic AI always carries the AI label
                # Collab invites (owner approved 12/16/2026): up to 3 usernames per IG feed post/carousel/reel from the plan field "collaborators"
                if ch == "instagram" and p.get("type") == "carousel" and not p.get("collaborators") and not p.get("no_collab") and not p.get("funnel") and "988" not in p.get("caption", ""):
                    p["collaborators"] = collab_pick(day)   # auto: 3 approved niche accounts, each invited at most once per 30 days
                if ch == "instagram" and p.get("collaborators") and p.get("type") in ("image", "carousel", "reel"):
                    psd["collaborators"] = [u.lstrip("@") for u in p["collaborators"]][:3]
                # Trial reels need an IG account with 200+ followers (12/15 reel failed) -> only active when state/trial-enabled.txt exists (create it at 200 followers)
                # A-0011 (owner 12/13/2026): trial reels – shown first to non-followers; only reels marked "trial": true, never FB/Stories
                if ch == "instagram" and p.get("type") == "reel" and p.get("trial") and os.path.exists("state/trial-enabled.txt"): psd["trialParams"] = {"graduationStrategy": "SS_PERFORMANCE"}
                tries, mood = [None], ""
                # "own_music": true = the film was cut to our own track, it keeps its own sound (no library song)
                if ch == "instagram" and p.get("type") == "reel" and not p.get("own_music"):
                    cands, heavy, mood = pick(acc["instagram"], p["caption"], used); tries = cands[:6] or [None]
                    # Owner 12/26/2026: the plan may name the song (audio_id/audio_title); the picker above is the fallback.
                    # Voice videos take ONLY the approved instrumental tracks in state/voice-music.json (no singing, no audio of other Reels), least recently used first.
                    if p.get("voice"): tries = [{"audioId": v["id"], "title": v["title"], "displayArtist": v["artist"]} for v in sorted(load("state/voice-music.json", {"tracks": []})["tracks"], key=lambda v: str((used.get(v["id"]) or {}).get("date", "")))] or [None]
                    if p.get("audio_id"): tries = [{"audioId": p["audio_id"], "title": p.get("audio_title", ""), "displayArtist": p.get("audio_artist", "")}] + [c for c in tries if not c or str(c.get("audioId") or c.get("audio_id") or c.get("id")) != p["audio_id"]]
                res, title, aid = None, "", ""
                for c in tries:
                    d2 = dict(psd)
                    if c is not None:
                        aid = str(c.get("audioId") or c.get("audio_id") or c.get("id"))
                        title = f'{c.get("title")} - {c.get("displayArtist") or c.get("display_artist")}'
                        d2["audioConfiguration"] = {"audioId": aid, "audioVolume": 70 if heavy else 85, "videoVolume": 0}
                        # voice video: the spoken voice stays at full volume, the song runs quietly under it (media_url = version without baked music)
                        if p.get("voice"): d2["audioConfiguration"].update({"audioVolume": 10, "videoVolume": 100})
                    res = call("POST", "/posts", {"content": caption(p, ch), "mediaItems": media_feed(p, ch),
                        "platforms": [{"platform": ch, "accountId": acc[ch], **({"platformSpecificData": d2} if d2 else {})}],
                        "scheduledFor": at, "timezone": TZ})
                    if "_error" not in res: break
                    if res["_error"] >= 500: break   # unclear: the post may exist already – never retry (double post)
                    print("retry", p["id"], res["_error"], res["_body"][:160])
                if "_error" in res and res["_error"] < 500 and psd.get("collaborators"):   # invite rejected -> publish without collaborators
                    print("collab rejected, retry without", p["id"], res["_body"][:160]); psd.pop("collaborators", None)
                    res = call("POST", "/posts", {"content": caption(p, ch), "mediaItems": media_feed(p, ch),
                        "platforms": [{"platform": ch, "accountId": acc[ch], **({"platformSpecificData": psd} if psd else {})}],
                        "scheduledFor": at, "timezone": TZ})
                if "_error" in res and res["_error"] >= 500:
                    done[p["id"]] = {"zernio": None, "unsure": res["_error"]}; save("state/zernio-done.json", done)
                    print("unsure, not retried:", p["id"]); continue
                if "_error" in res:
                    tg(f"⚠️ {ch} {p['id']} sa nepodarilo naplánovať (skúsim pri ďalšom behu)."); continue
                done[p["id"]] = {"zernio": (res.get("post") or res).get("_id"), "at": at, **({"audio": aid} if aid else {})}
                if aid: used[aid] = {"title": title, "date": day, "post": p["id"], "mood": mood}
                save("state/zernio-done.json", done); save("state/used-audio.json", used)
                log.append(f"{at[5:7]}/{at[8:10]} {at[11:16]} {'IG' if ch == 'instagram' else 'FB'} {p.get('type')}" + (f" 🎵 {title}" if title else ""))
        # Stories: the day's first two IG reels, re-shared as Stories (no caption, no link sticker via API)
        reels = [p for p in posts if p.get("channel") == "instagram" and p.get("type") == "reel" and (len([q for q in posts if q.get("channel") == "instagram"]) <= ig_cap() or p in ig_keep([q for q in posts if q.get("channel") == "instagram"], done, ig_cap()))][:2]
        # TikTok (owner 12/16/2026): every IG text carousel also goes to TikTok as a photo post with TikTok's automatic music.
        # Idle until a TikTok account is connected in Zernio. Max 4 a day (TikTok business cap is 15 photo posts / 24 h).
        if acc.get("tiktok"):
            # Owner 12/18: TikTok mix = text slideshows first, then single quote slides (image posts), 4 a day, all photo mode (TikTok music)
            ig = [p for p in posts if p.get("channel") == "instagram" and not p.get("funnel") and not p.get("th")]   # Triple Hook never goes to TikTok (A-0023)
            ig = [p for p in ig if not p.get("ai")]   # 12/28/2026: TikTok (business account) refuses photo posts with the AI label, so AI pictures never go there as photos; they get their own labelled video
            car = [p for p in ig if p.get("type") == "carousel"]
            # 12/23/2026 (E-07, director-2026-12-21 §6.2): posts with channel "tiktok" are TikTok-only (series "Read this slowly · Day N", extra slideshows, quotes) and go first
            only = [p for p in posts if p.get("channel") == "tiktok" and not p.get("film")]
            cands = only + car[:3] + [p for p in ig if p.get("type") == "image"] + car[3:]
            # weekdays 10:30/13:00/17:30/21:30 ET; Sat+Sun the first slot moves to 09:00 (Buffer 2026: weekend mornings are TikTok's strongest window)
            SL = ["09:00" if datetime.date.fromisoformat(day).weekday() >= 5 else "10:30", "13:00", "17:30", "21:30"]
            # Director 12/24/2026 (E-17, prepared): state/tt-cap.txt = photo posts a day (1-3); no file = 4 as before. cands order decides what stays (TikTok-only posts first).
            cap = tt_cap()
            if cap < 4: SL = [SL[0], SL[2], SL[3]][:cap]
            taken = {(done.get(p["id"] + "-tt") or {}).get("at", "")[11:16] for p in cands if (done.get(p["id"] + "-tt") or {}).get("at", "").startswith(day)}
            free = [x for x in SL if x not in taken]      # a post already published earlier (ttnow) does not eat a slot of this day
            tts = list(zip([p for p in cands if p["id"] + "-tt" not in done], free))
            for p, slot in tts:
                tid = p["id"] + "-tt"
                at, moved = when(day, slot, now, late); late += moved
                title = p["caption"].split("\n")[0][:88]
                # Owner 12/17: TikTok gets hundreds of views but no link -> every post ends with a follow + typed-URL slide and caption line.
                # state/tiktok-cta.txt = domain shown (manifestormind.com until open.manifestormind.com has HTTPS)
                last, cta_line = tt_offer(p, done)
                desc = tt_desc(p, cta_line)
                items = media(p)[:9] + last
                body = tt_post_body(title, items, desc, tid)
                body.update({"platforms": [{"platform": "tiktok", "accountId": acc["tiktok"]}], "scheduledFor": at, "timezone": TZ})
                res = call("POST", "/posts", body)
                if "_error" in res: print("tiktok fail", p["id"], res["_error"], res["_body"][:200]); tg(f"⚠️ TikTok {p['id']} sa nepodarilo naplánovať (skúsim pri ďalšom behu)."); continue
                done[tid] = {"zernio": (res.get("post") or res).get("_id"), "at": at}; save("state/zernio-done.json", done)
                log.append(f"{at[5:7]}/{at[8:10]} {at[11:16]} TikTok {'slideshow' if p.get('type') == 'carousel' else 'citát'}")
        # Owner 12/28/2026: films with Nora (channel "tiktok", type "reel", film+ai) go out as they are, own sound, AI label on.
        if acc.get("tiktok"):
            for p in [p for p in posts if p.get("channel") == "tiktok" and p.get("film") and p.get("type") == "reel"]:
                vid = p["id"] + "-ttf"
                if vid in done: continue
                at, moved = when(day, p.get("time", "19:30"), now, late); late += moved
                res = call("POST", "/posts", {"content": p["caption"][:2100], "mediaItems": [{"type": "video", "url": p["media_url"]}],
                    "platforms": [{"platform": "tiktok", "accountId": acc["tiktok"]}],
                    "tiktokSettings": {"privacy_level": "PUBLIC_TO_EVERYONE", "allow_comment": True, "allow_duet": True, "allow_stitch": True,
                        "video_made_with_ai": True, "content_preview_confirmed": True, "express_consent_given": True},
                    "scheduledFor": at, "timezone": TZ})
                if "_error" in res: print("tiktok film fail", p["id"], res["_error"], res["_body"][:200]); continue
                done[vid] = {"zernio": (res.get("post") or res).get("_id"), "at": at}; save("state/zernio-done.json", done); log.append(f"{at[5:7]}/{at[8:10]} {at[11:16]} TikTok film (AI)")
        # state/tt-video.txt = off: no TikTok videos until the owner has approved the new calm tracks (12/22: our epic tracks = "5 of 10")
        reels_tt = [r for r in reels if not r.get("th")]
        if acc.get("tiktok") and reels_tt and load_txt("state/tt-video.txt") != "off":   # TikTok video test: 1 a day, 19:30 ET (records/data/decisions.csv 2026-12-18)
            p = reels_tt[0]; vid = p["id"] + "-ttv"
            if vid not in done:
                at, moved = when(day, "19:30", now, late); late += moved
                desc = tt_desc(p, "Printable journals and kits: manifestormind.com")[:2100]
                res = call("POST", "/posts", {"content": desc, "mediaItems": [{"type": "video", "url": tt_reel(p["media_url"], vid, p["caption"])}],
                    "platforms": [{"platform": "tiktok", "accountId": acc["tiktok"]}],
                    "tiktokSettings": {"privacy_level": "PUBLIC_TO_EVERYONE", "allow_comment": True, "allow_duet": True, "allow_stitch": True,
                        "content_preview_confirmed": True, "express_consent_given": True},
                    "scheduledFor": at, "timezone": TZ})
                if "_error" in res: print("tiktok video fail", p["id"], res["_error"], res["_body"][:200])
                else: done[vid] = {"zernio": (res.get("post") or res).get("_id"), "at": at}; save("state/zernio-done.json", done); log.append(f"{at[5:7]}/{at[8:10]} {at[11:16]} TikTok video")
        for j, p in enumerate(reels):
            if p.get("ai"): continue   # Stories have no AI label through the API -> no Story of an AI film
            sid = p["id"] + "-story"
            if sid in done or not acc.get("instagram"): continue
            at, moved = when(day, STORY_SLOTS[j], now, late); late += moved
            res = call("POST", "/posts", {"content": "", "mediaItems": [{"type": "video", "url": p.get("story_url") or p["media_url"]}],
                "platforms": [{"platform": "instagram", "accountId": acc["instagram"], "platformSpecificData": {"contentType": "story"}}],
                "scheduledFor": at, "timezone": TZ})
            if "_error" in res: print("story fail", res["_error"], res["_body"][:160]); continue
            done[sid] = {"zernio": (res.get("post") or res).get("_id"), "at": at}; save("state/zernio-done.json", done)
            log.append(f"{at[5:7]}/{at[8:10]} {at[11:16]} IG story")
    if log: tg("🗓 Naplánované (dátum a čas USA, východ):\n" + "\n".join(sorted(log)[:30]))
    print("\n".join(log) or "nothing new")

def tt_watch():
    """Photo mode = a fixed approved track (state/tt-sounds.json). If TikTok rejects a photo post again, the same post goes out as a video
    with our own approved track, once, under key <id>-f."""
    done = load("state/zernio-done.json", {}); now = now_et().replace(tzinfo=None); acc = None
    for k, v in list(done.items()):
        if not k.endswith("-tt") or k + "-f" in done or not v.get("at"): continue
        age = (now - datetime.datetime.fromisoformat(v["at"])).total_seconds() / 3600
        if not 0.2 < age < 20: continue
        r = call("GET", "/posts/" + v["zernio"]); p = r.get("post") or r
        st = str(p.get("status", "")).lower()
        if st == "published": tt_sound_result(k, True)
        if st != "failed": continue
        bad_track = tt_sound_result(k, False)      # an unproven (new) track: drop it and send the same photo post with a proven one
        pid = k[:-3]; post = next((x for f in sorted(glob.glob("plan-zernio/*.json"))[-40:] for x in load(f, {"posts": []})["posts"] if x["id"] == pid), None)
        if not post: continue
        acc = acc or {x.get("platform"): (x.get("_id") or x.get("id")) for x in call("GET", "/accounts").get("accounts", [])}
        last, cta_line = tt_offer(post, done); at = (now + datetime.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:00")
        body = tt_post_body(post["caption"].split("\n")[0][:88], media(post)[:9] + last, tt_desc(post, cta_line), k + "-f", video=not bad_track, safe=True)
        body.update({"platforms": [{"platform": "tiktok", "accountId": acc["tiktok"]}], "scheduledFor": at, "timezone": TZ})
        res = call("POST", "/posts", body)
        if "_error" in res: print("tt_watch fail", k, res["_error"]); continue
        done[k + "-f"] = {"zernio": (res.get("post") or res).get("_id"), "at": at}; save("state/zernio-done.json", done)
        print("tt_watch: photo rejected ->", "photo with a proven track" if bad_track else "video", k)
        tg(("⚠️ TikTok odmietol novú skladbu, vyradil som ju a príspevok ide znova s overenou hudbou: " if bad_track else "⚠️ TikTok odmietol foto príspevok, ide ako video s našou hudbou: ") + pid)

def publish():   # backwards compatible name
    sweep(); schedule()
    try: tt_watch()
    except Exception as e: print("tt_watch error", e)

def ttnow(pid, hhmm=None):
    """Owner asked for one TikTok post right now: publish plan post <pid> to TikTok in ~4 minutes (same CTA slide and caption as the schedule).
    ttretry:<pid>@HH:MM = a TikTok post that FAILED (checked via zernio-status) goes again today at HH:MM ET under key <pid>-tt-r."""
    done = load("state/zernio-done.json", {}); tid = pid + "-tt" + (("-r" if tt_photo_mode() == "photo" else "-rm") if hhmm else "")
    if tid in done: print("already on TikTok:", tid); return
    acc = {x.get("platform"): (x.get("_id") or x.get("id")) for x in call("GET", "/accounts").get("accounts", [])}
    p = next((x for f in sorted(glob.glob("plan-zernio/*.json"))[-40:] for x in load(f, {"posts": []})["posts"] if x["id"] == pid), None)
    if not (p and acc.get("tiktok")) or p.get("funnel") or p.get("ai"): print("not found / no tiktok / funnel post"); sys.exit(1)
    at = (now_et().replace(tzinfo=None) + datetime.timedelta(minutes=4)).strftime("%Y-%m-%dT%H:%M:00")
    if hhmm: at = now_et().strftime("%Y-%m-%d") + "T" + hhmm + ":00"
    last, cta_line = tt_offer(p, done)
    desc = tt_desc(p, cta_line)
    body = tt_post_body(p["caption"].split("\n")[0][:88], media(p)[:9] + last, desc, tid)
    body.update({"platforms": [{"platform": "tiktok", "accountId": acc["tiktok"]}], "scheduledFor": at, "timezone": TZ})
    res = call("POST", "/posts", body)
    if "_error" in res: print("tiktok fail", res["_error"], res["_body"][:300]); sys.exit(1)
    done[tid] = {"zernio": (res.get("post") or res).get("_id"), "at": at}; save("state/zernio-done.json", done); print("tiktok now:", tid, at, done[tid]["zernio"])

def ignow(pid):
    """One owner-approved Instagram post in ~3 minutes, also while state/ig-paused.txt exists (test after a reconnect). No collaborators, no story."""
    done = load("state/zernio-done.json", {})
    if done.get(pid): print("already sent:", pid, done[pid]); return
    acc = {x.get("platform"): (x.get("_id") or x.get("id")) for x in call("GET", "/accounts").get("accounts", [])}
    p = next((x for f in sorted(glob.glob("plan-zernio/*.json"))[-60:] for x in load(f, {"posts": []})["posts"] if x["id"] == pid), None)
    if not (p and acc.get("instagram")) or p.get("channel") != "instagram" or p.get("type") not in ("image", "carousel"): print("not found / wrong type"); sys.exit(1)
    at = (now_et().replace(tzinfo=None) + datetime.timedelta(minutes=3)).strftime("%Y-%m-%dT%H:%M:00")
    res = call("POST", "/posts", {"content": caption(p, "instagram"), "mediaItems": media_feed(p, "instagram"),
        "platforms": [{"platform": "instagram", "accountId": acc["instagram"]}], "scheduledFor": at, "timezone": TZ})
    if "_error" in res: print("ignow fail", res["_error"], res["_body"][:300]); sys.exit(1)
    done[pid] = {"zernio": (res.get("post") or res).get("_id"), "at": at}; save("state/zernio-done.json", done); print("instagram now:", pid, at, done[pid]["zernio"])

def ttdelete(ids):
    for i in ids.split(","):
        r = call("DELETE", "/posts/" + i); print("delete", i, "ok" if "_error" not in r else r)

def hold_youtube():
    """While social is paused, YouTube items without the owner's yes leave plan/ (Make publishes from there) and wait in plan-held/."""
    if not os.path.exists("state/social-paused.txt"): return
    t = now_et().strftime("%Y-%m-%d")
    for f in sorted(glob.glob("plan/20*.json")):
        if os.path.basename(f)[:10] < t: continue
        d = load(f, {"posts": []}); out = [p for p in d["posts"] if p.get("channel") != "pinterest" and not p.get("owner_ok")]
        if not out: continue
        h = "plan-held/plan/" + os.path.basename(f); old = load(h, {**d, "posts": []})
        ids = {p["id"] for p in old["posts"]}; old["posts"] += [p for p in out if p["id"] not in ids]; save(h, old)
        d["posts"] = [p for p in d["posts"] if p not in out]; save(f, d); print("held", os.path.basename(f), len(out))

def unschedule():
    """Owner 12/28/2026 "ANO, pozastavit": take back everything still waiting (never a published post). Zernio by status, Facebook by its own scheduled list and unpublished videos."""
    import fb_direct as F
    done = load("state/zernio-done.json", {}); held = load("plan-held/unscheduled-2026-12-28.json", {}); now = now_et().replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M:%S"); left = []
    sched = {str(q["id"]).split("_")[-1]: q["id"] for q in F.api(f"/{F.PAGE}/scheduled_posts", {"fields": "id", "limit": "100"}, method="GET").get("data", [])}
    print("facebook scheduled list:", len(sched))
    for pid, v in list(done.items()):
        if not isinstance(v, dict) or str(v.get("at", "")) <= now: continue
        if v.get("zernio"):
            r = call("GET", "/posts/" + v["zernio"]); st = str((r.get("post") or r).get("status", "")).lower()
            d = call("DELETE", "/posts/" + v["zernio"]) if st in ("scheduled", "draft") else {"_error": st or r.get("_error")}
        elif v.get("fb"):
            x = str(v["fb"]).split("_")[-1]; g = F.api("/" + str(v["fb"]), {"fields": "published"}, method="GET")
            ok = x in sched or g.get("published") is False
            d = F.api("/" + (sched.get(x) or str(v["fb"])), {}, method="DELETE") if ok else {"_error": "not found as scheduled", "_body": str(g)[:160]}
        else: continue
        if "_error" in d: left.append(pid); print("NOT removed", pid, v.get("at"), d["_error"], str(d.get("_body", ""))[:160])
        else: held[pid] = v; done.pop(pid); print("removed", pid, v.get("at"))
        save("state/zernio-done.json", done); save("plan-held/unscheduled-2026-12-28.json", held)
    rest = F.api(f"/{F.PAGE}/scheduled_posts", {"fields": "id,message,scheduled_publish_time", "limit": "100"}, method="GET").get("data", [])
    print("LEFT", left, "| facebook still scheduled:", [(q["id"], (q.get("message") or "")[:40]) for q in rest])

if sys.argv[1] == "unschedule": unschedule(); hold_youtube()
elif sys.argv[1].startswith("ttdelete:"): ttdelete(sys.argv[1].split(":", 1)[1])
elif sys.argv[1].startswith("ignow:"): ignow(sys.argv[1].split(":", 1)[1])
elif sys.argv[1].startswith("ttnow:"): ttnow(sys.argv[1].split(":", 1)[1])
elif sys.argv[1].startswith("ttretry:"): ttnow(*sys.argv[1].split(":", 1)[1].split("@"))
else: {"sweep": sweep, "schedule": schedule, "publish": publish}[sys.argv[1]](); hold_youtube()
