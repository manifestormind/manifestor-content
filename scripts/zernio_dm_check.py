"""Read-only check: can our Zernio key use comment-to-DM automations on Instagram and Facebook? Creates and sends nothing.
Prints HTTP codes, counts and permission names only, never ids, tokens or message texts. (Link Scout 12/10/2026)"""
import json, os, urllib.error, urllib.request
BASE = "https://zernio.com/api/v1"
def get(path):
    r = urllib.request.Request(BASE + path, headers={"Authorization": "Bearer " + os.environ["ZERNIO_API_KEY"], "User-Agent": "ManifestorMind/1.0"})
    try: return 200, json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e:
        try: b = json.load(e)
        except ValueError: b = {}
        return e.code, {"code": b.get("code"), "error": str(b.get("error"))[:160]}
    except (urllib.error.URLError, TimeoutError) as e: return 0, {"error": type(e).__name__}
def names(o):
    """permission/scope names anywhere in the answer"""
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, (dict, list)): yield from names(v)
            elif isinstance(v, (bool, str)) and any(w in (k + str(v)).lower() for w in ("messag", "comment")) and len(str(v)) < 60: yield f"{k}={v}"
    elif isinstance(o, list):
        for v in o:
            if isinstance(v, str) and any(w in v.lower() for w in ("messag", "comment")) and len(v) < 60: yield v
            else: yield from names(v)
c, d = get("/comment-automations")
print("comment-automations:", c, d if c != 200 else f"{len(d.get('automations', []))} existing")
c, d = get("/accounts")
print("accounts:", c)
for a in d.get("accounts", []) if c == 200 else []:
    hc, h = get(f"/accounts/{a.get('_id') or a.get('id')}/health")
    print(a.get("platform"), "health:", hc, h if hc != 200 else (h.get("status"), sorted(set(names(h)))))
