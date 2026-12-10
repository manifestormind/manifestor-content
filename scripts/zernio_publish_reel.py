"""Publish ONE Instagram reel via Zernio with Meta-library audio. Never prints secrets.
usage: zernio_publish_reel.py <plan_json> <post_id> <audioId> [audioVolume]"""
import os, sys, json, urllib.request
KEY = os.environ["ZERNIO_API_KEY"]; BASE = "https://zernio.com/api/v1"
def call(method, path, body=None):
    r = urllib.request.Request(BASE + path, method=method, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "ManifestorMind/1.0"})
    try: return json.load(urllib.request.urlopen(r, timeout=120))
    except urllib.error.HTTPError as e: print("HTTP", e.code, e.read().decode()[:800]); sys.exit(1)
plan, pid, audio = sys.argv[1:4]; vol = int(sys.argv[4]) if len(sys.argv) > 4 else 80
p = next(x for x in json.load(open(plan))["posts"] if x["id"] == pid)
acc = next(a for a in call("GET", "/accounts")["accounts"] if a.get("platform") == "instagram")
caption = p["caption"] + ("\n\n" + p["link"] if p.get("link") else "")
res = call("POST", "/posts", {"content": caption, "mediaItems": [{"type": "video", "url": p["media_url"]}],
    "platforms": [{"platform": "instagram", "accountId": acc.get("_id") or acc.get("id"),
        "platformSpecificData": {"shareToFeed": True, "audioConfiguration": {"audioId": audio, "audioVolume": vol, "videoVolume": 0}}}],
    "publishNow": True})
post = res.get("post", res)
print("status:", post.get("status")); print("url:", post.get("platformPostUrl") or json.dumps(post)[:600])
