"""Probe: can Zernio read/write comments on our TikTok account (personal account, developer-app lane)? Prints status codes only."""
import os, json, urllib.request, urllib.error
K = os.environ["ZERNIO_API_KEY"]
def call(m, path, body=None):
    r = urllib.request.Request("https://zernio.com/api/v1" + path, method=m, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": "Bearer " + K, "Content-Type": "application/json", "User-Agent": "x"})
    try: return 200, json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: return e.code, e.read().decode()[:400]
c, a = call("GET", "/accounts")
tt = next(x for x in a.get("accounts", []) if x.get("platform") == "tiktok")
print("account keys:", sorted(k for k in tt if "oken" not in k)[:40])
for k in ("accountType", "connectionType", "appType", "lane", "scopes", "isBusiness", "metadata", "platformData"):
    if k in tt: print(k, "=", json.dumps(tt[k])[:300])
aid = tt.get("_id")
done = json.load(open("state/zernio-done.json")); pid = done["2026-12-17-am-c1-ig-tt"]["zernio"]
for path in (f"/inbox/comments/{pid}?accountId={aid}", f"/inbox/comments?accountId={aid}&platform=tiktok&limit=5"):
    c, r = call("GET", path); print("GET", path.split("?")[0], "->", c, (json.dumps(r) if c == 200 else r)[:300])
c, r = call("POST", "/comment-automations", {"profileId": tt.get("profileId") if isinstance(tt.get("profileId"), str) else (tt.get("profileId") or {}).get("_id"), "accountId": aid,
    "name": "probe (inactive)", "keywords": ["letter"], "matchMode": "word", "commentReply": "probe", "isActive": False})
print("POST /comment-automations ->", c, (json.dumps(r) if c == 200 else r)[:300])
if c == 200:
    i = (r.get("automation") or r).get("_id"); print("cleanup", call("DELETE", f"/comment-automations/{i}")[0])
