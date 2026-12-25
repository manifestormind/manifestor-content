"""Direct messages on Instagram (Zernio) and the Facebook Page (Graph API) -> encrypted inbox for the Inbox agent. THIS REPO IS PUBLIC:
never print or store a message, a name or a user id in the clear. Texts are sealed with state/dm-inbox.pub (private key only in the private repo).
Answers come back sealed for this job (key derived from our API key) in state/dm-out.json. Only people who wrote to us first get an answer."""
# FB_MSG_TOKEN (12/25/2026) = Page token with pages_messaging for private messages; publishing keeps FB_PAGE_TOKEN
import os, sys, json, hashlib, base64, datetime, urllib.request, urllib.parse, urllib.error
from nacl.public import PrivateKey, PublicKey, SealedBox
Z, F = os.environ["ZERNIO_API_KEY"], (os.environ.get("FB_MSG_TOKEN") or os.environ.get("FB_PAGE_TOKEN")); FTOK = "msg" if os.environ.get("FB_MSG_TOKEN") else "page"; PAGE = os.environ.get("FB_PAGE_ID") or "1388556527676541"; DEBUG = os.environ.get("DEBUG") == "1"
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
def save(f, o): json.dump(o, open(f, "w"), indent=1)
def http(method, url, body=None, headers=None):
    r = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json", "User-Agent": "manifestor", **(headers or {})})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e:
        try: b = json.load(e)
        except Exception: b = {}
        er = b.get("error"); return {"_error": e.code, "_why": str(er.get("message") if isinstance(er, dict) else er)[:140]}
    except Exception as e: return {"_error": type(e).__name__, "_why": ""}
def z(m, p, body=None, params=None): return http(m, "https://zernio.com/api/v1" + p + ("?" + urllib.parse.urlencode(params) if params else ""), body, {"Authorization": "Bearer " + Z})
def g(m, p, params=None, body=None): return http(m, "https://graph.facebook.com/v26.0" + p + "?" + urllib.parse.urlencode({**(params or {}), "access_token": F or ""}), body)
def tg(t):
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if tok and chat: http("POST", f"https://api.telegram.org/bot{tok}/sendMessage", {"chat_id": chat, "text": t})
me = PrivateKey(hashlib.sha256(("dm-bridge|" + Z).encode()).digest()); open("state/dm-bridge.pub", "w").write(base64.b64encode(bytes(me.public_key)).decode())
seal = SealedBox(PublicKey(base64.b64decode(open("state/dm-inbox.pub").read())))
h = lambda s: hashlib.sha256((Z + str(s)).encode()).hexdigest()[:16]      # salted id: cannot be traced back to a person
seen = load("state/dm-seen.json", {}); inbox = load("state/dm-in.json", []); out = load("state/dm-out.json", []); status = []; route = {}; new = sent = 0
def add(plat, key, name, msgs, last_id):
    global new
    if seen.get(key) == h(last_id): return
    seen[key] = h(last_id); new += 1
    inbox[:] = [x for x in inbox if x["id"] != key] + [{"id": key, "blob": base64.b64encode(seal.encrypt(json.dumps({"platform": plat, "name": name, "messages": msgs}, ensure_ascii=False).encode())).decode()}]
# ---- Instagram through Zernio ----
r = z("GET", "/inbox/conversations", params={"limit": 50, "sortOrder": "desc"}); L = r.get("data") or []
status.append(f"zernio {r.get('_error', 'ok')} {r.get('_why', '')} conversations {len(L)}")
for c in L:
    key = h("z" + str(c["id"])); aid = c.get("accountId"); aid = aid.get("_id") if isinstance(aid, dict) else aid; route[key] = ("z", c["id"], aid)
    mm = z("GET", f"/inbox/conversations/{c['id']}/messages", params={"accountId": aid, "limit": 10}); M = mm.get("messages") or mm.get("data") or []
    if DEBUG: print("message keys:", sorted(M[0].keys()) if M else sorted(mm.keys()), "| directions:", sorted({str(x.get("direction")) for x in M}))
    M = sorted(M, key=lambda x: str(x.get("createdAt") or x.get("timestamp") or x.get("sentAt") or ""))
    if not M or str(M[-1].get("direction", "")).lower() not in ("incoming", "inbound", "received"): continue
    add(c.get("platform"), key, c.get("participantName"), [{"who": "them" if str(x.get("direction")).lower() in ("incoming", "inbound", "received") else "us", "text": (x.get("text") or x.get("message") or "[attachment]")[:1500],
        "at": x.get("createdAt") or x.get("timestamp") or x.get("sentAt")} for x in M], M[-1].get("id"))
# ---- Facebook Page ----
if F:
    r = g("GET", f"/{PAGE}/conversations", {"platform": "messenger", "fields": "id,participants,messages.limit(8){id,message,from,created_time}", "limit": 25}); L = r.get("data", [])
    status.append(f"facebook ({FTOK} token) {r.get('_error', 'ok')} {r.get('_why', '')} conversations {len(L)}")
    for c in L:
        key = h("f" + c["id"]); M = list(reversed(c.get("messages", {}).get("data", []))); them = next((p for p in c.get("participants", {}).get("data", []) if p.get("id") != PAGE), {})
        route[key] = ("f", them.get("id"), None)
        if not M or (M[-1].get("from") or {}).get("id") == PAGE: continue
        add("facebook", key, them.get("name"), [{"who": "us" if (x.get("from") or {}).get("id") == PAGE else "them", "text": (x.get("message") or "[attachment]")[:1500], "at": x.get("created_time")} for x in M], M[-1]["id"])
# ---- answers written by the agent ----
BLOCKED = ("(#10)", "(#200)", "(#230)", "does not have the permission", "have roles on the app")
left = []
for x in out:
    if x.get("done"): continue
    if x["id"] not in route: left.append(x); continue
    kind, cid, aid = route[x["id"]]; text = SealedBox(me).decrypt(base64.b64decode(x["blob"])).decode()
    res = z("POST", f"/inbox/conversations/{cid}/messages", {"accountId": aid, "message": text}) if kind == "z" else g("POST", f"/{PAGE}/messages", None, {"recipient": {"id": cid}, "messaging_type": "RESPONSE", "message": {"text": text}})
    if "_error" in res and kind == "f" and any(k in res["_why"] for k in BLOCKED):
        # Meta lets an app without App Review answer only people who have a role on the app: hand the ready answer to the owner once, do not retry
        status.append(f"facebook send not allowed by Meta ({res['_error']}); answer handed to Telegram"); tg("💬 Facebook: prišla súkromná správa a odpoveď je pripravená, ale Meta ju našej aplikácii nedovolila odoslať. Odošli ju prosím v schránke stránky Manifestor Mind:\n\n" + text)
    elif "_error" in res: status.append(f"send failed {res['_error']} {res['_why']}"); x["fails"] = x.get("fails", 0) + 1; (left.append(x) if x["fails"] < 5 else tg("⚠️ Odpoveď na súkromnú správu sa nepodarilo odoslať, pozri ju prosím v aplikácii."))
    else: sent += 1
save("state/dm-seen.json", seen); save("state/dm-in.json", inbox); save("state/dm-out.json", left)
status.append(f"new {new}, open {len(inbox)}, sent {sent}"); open("state/dm-status.txt", "w").write("\n".join(status) + "\n"); print("\n".join(status))
if new: tg(f"💬 Nové súkromné správy (Instagram/Facebook): {new}. Odpoviem pri najbližšej kontrole správ.")
