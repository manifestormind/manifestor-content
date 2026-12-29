"""Wakes the inbox agent the moment a new comment or private message waits, and tells the owner when something waits too long.
Why: 12/29/2026 a YouTube comment was read at 15:54 UTC but the agent only ran at 18:37 UTC (4 runs a day).
Wake = POST to the agent's own Fire URL (secrets INBOX_FIRE_URL, INBOX_FIRE_TOKEN; without them this step only watches).
Never prints secrets, never sends message texts anywhere. state/inbox-wait.json = when each item was first seen."""
import datetime, json, os, urllib.request, urllib.error
LATE = 3          # hours until the owner gets one Telegram line
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
def waiting():
    w = {str(x.get("commentId")): f"{x.get('platform', '?')} komentár čaká na odpoveď" for x in load("state/comments-queue.json", [])}
    for x in load("state/replies-out.json", []): w["out:" + str(x.get("commentId"))] = f"{x.get('platform', '?')} odpoveď je napísaná, ale nie je odoslaná"
    box = load("state/dm-in.json", [])
    for x in box if isinstance(box, list) else []: w["dm:" + str(x.get("id") or x.get("key") or x.get("m") or len(w))] = "súkromná správa čaká na odpoveď"
    return w
def fire(url, token):
    r = urllib.request.Request(url, data=b'{"text":"new message waiting"}', method="POST", headers={"Authorization": "Bearer " + token, "Content-Type": "application/json",
        "anthropic-version": "2023-06-01", "anthropic-beta": "experimental-cc-routine-2026-04-01"})
    try: urllib.request.urlopen(r, timeout=60).read(); return "woken"
    except urllib.error.HTTPError as e: return f"wake failed {e.code}"
    except Exception as e: return "wake failed " + type(e).__name__
def step(st, w, now, wake, tell):
    """st: {key: {"seen","woken","told"}}; returns the new state and a status line"""
    st = {k: st.get(k, {"seen": now.isoformat()}) for k in w}; note = "nothing waits"
    todo = [k for k in w if not k.startswith("out:") and (not st[k].get("woken") or (now - datetime.datetime.fromisoformat(st[k]["woken"])).total_seconds() > 5400)]
    if w: note = f"{len(w)} waiting"
    if todo:
        r = wake(); note += "; " + r
        if r == "woken":
            for k in todo: st[k]["woken"] = now.isoformat()
    late = [k for k in w if not st[k].get("told") and (now - datetime.datetime.fromisoformat(st[k]["seen"])).total_seconds() > LATE * 3600]
    if late and tell("⏰ Čaká viac ako %d hodiny:\n" % LATE + "\n".join("• " + w[k] for k in late)):
        for k in late: st[k]["told"] = now.isoformat()
    return st, note
if __name__ == "__main__":
    U, T = os.environ.get("INBOX_FIRE_URL", ""), os.environ.get("INBOX_FIRE_TOKEN", "")
    def tell(t):
        try: import tg; tg.send(t); return True
        except Exception as e: print("telegram failed", type(e).__name__); return False
    st, note = step(load("state/inbox-wait.json", {}), waiting(), datetime.datetime.utcnow().replace(microsecond=0), (lambda: fire(U, T)) if U and T else (lambda: "no wake secret yet"), tell)
    json.dump(st, open("state/inbox-wait.json", "w"), indent=1); print(note)
