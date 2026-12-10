"""Builds PRIVATE previews (reel video + candidate Instagram-library tracks) and sends them to the owner's Telegram chat.
Audio previews are never committed to the (public) repo. Never prints secrets."""
import os, json, sys, subprocess, urllib.request, urllib.parse, uuid
KEY = os.environ["ZERNIO_API_KEY"]; TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]; CHAT = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
BASE = "https://zernio.com/api/v1"
def zget(path, params=None):
    u = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Bearer " + KEY, "User-Agent": "ManifestorMind/1.0"}), timeout=40))
def tg_video(path, caption):
    b = uuid.uuid4().hex; body = b""
    for k, v in (("chat_id", CHAT), ("caption", caption[:900])):
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body += f'--{b}\r\nContent-Disposition: form-data; name="video"; filename="p.mp4"\r\nContent-Type: video/mp4\r\n\r\n'.encode() + open(path, "rb").read() + f"\r\n--{b}--\r\n".encode()
    r = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/sendVideo", data=body, headers={"Content-Type": "multipart/form-data; boundary=" + b})
    urllib.request.urlopen(r, timeout=120)
video, wants = sys.argv[1], sys.argv[2].split("|")      # wants: "query::Title substring"
acc = next(a for a in zget("/accounts").get("accounts", []) if a.get("platform") == "instagram")
aid = acc.get("_id") or acc.get("id")
for w in wants:
    q, title = w.split("::")
    r = zget(f"/accounts/{aid}/instagram/audio", {"audioType": "music", **({"q": q} if q else {})})
    lst = r.get("audio") or r.get("assets") or r.get("data") or []
    t = next((x for x in lst if title.lower() in (x.get("title") or "").lower()), None)
    if not t: print("not found", title); continue
    url = t.get("downloadUrl") or t.get("download_url")
    if not url: print("no preview url", title); continue
    open("a.bin", "wb").write(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
    out = "prev.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-stream_loop", "-1", "-i", "a.bin", "-map", "0:v", "-map", "1:a", "-shortest",
                    "-af", "afade=t=in:d=0.4,loudnorm=I=-14:TP=-1.5", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", out], check=True)
    tg_video(out, f"UKÁŽKA hudby: {t.get('title')} - {t.get('displayArtist') or t.get('display_artist')}")
    os.remove(out); os.remove("a.bin"); print("sent", title)
