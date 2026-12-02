"""Telegram helper + commands for MANIFESTOR MIND automation (runs in GitHub Actions)."""
import json, os, sys, glob, shutil, datetime, urllib.request, urllib.parse
TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]; CHAT = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
API = f"https://api.telegram.org/bot{TOKEN}/"
def call(method, **params):
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(API + method, data=data, timeout=30) as r:
        return json.load(r)
def send(text):
    call("sendMessage", chat_id=CHAT, text=text[:4000], disable_web_page_preview="true")
def ny_now():
    # America/New_York without tz database: EST/EDT rule (2nd Sun Mar – 1st Sun Nov)
    u = datetime.datetime.utcnow(); y = u.year
    def nth_sunday(month, n):
        d = datetime.datetime(y, month, 1)
        d += datetime.timedelta(days=(6 - d.weekday()) % 7)
        return d + datetime.timedelta(weeks=n - 1)
    start = nth_sunday(3, 2) + datetime.timedelta(hours=7); end = nth_sunday(11, 1) + datetime.timedelta(hours=6)
    return u + datetime.timedelta(hours=-4 if start <= u < end else -5)
def plans(folder="plan"):
    return sorted(os.path.basename(p) for p in glob.glob(f"{folder}/20*-*.json"))
def commands():
    off = int(open("state/tg_offset").read().strip() or 0)
    res = call("getUpdates", offset=off + 1, timeout=0).get("result", [])
    changed = False
    for u in res:
        off = max(off, u["update_id"]); changed = True
        m = u.get("message") or {}
        if str((m.get("chat") or {}).get("id")) != CHAT: continue
        t = (m.get("text") or "").strip().lower()
        if t.startswith("/pause"):
            for p in plans("plan"): shutil.move(f"plan/{p}", f"plan-paused/{p}")
            send("⏸ Publikovanie POZASTAVENÉ. Naplánované príspevky čakajú. Spustíš ho príkazom /resume.")
        elif t.startswith("/resume"):
            for p in plans("plan-paused"): shutil.move(f"plan-paused/{p}", f"plan/{p}")
            send(f"▶️ Publikovanie znova BEŽÍ. Naplánovaných slotov: {len(plans())}.")
        elif t.startswith("/status") or t.startswith("/start"):
            nxt = plans()[:4]; paused = plans("plan-paused")
            send("📊 MANIFESTOR MIND – stav\n" + ("⏸ POZASTAVENÉ\n" if paused else "▶️ beží\n") +
                 "Najbližšie sloty: " + (", ".join(nxt) if nxt else "žiadne") + "\nPríkazy: /pause /resume /status")
    if changed: open("state/tg_offset", "w").write(str(off))
def check():
    if plans("plan-paused"): return
    now = ny_now(); have = set(plans()); missing = []
    for d in range(0, 3):
        day = (now + datetime.timedelta(days=d)).strftime("%Y-%m-%d")
        for slot in ("am", "pm"):
            if d == 0 and slot == "am" and now.hour >= 12: continue
            if f"{day}-{slot}.json" not in have: missing.append(f"{day}-{slot}")
    if missing:
        send("⚠️ MANIFESTOR MIND: chýba plán publikovania pre: " + ", ".join(missing) +
             ". Producent musí doplniť dávku (inak sa v týchto časoch nič nezverejní).")
if __name__ == "__main__":
    {"commands": commands, "check": check, "send": lambda: send(sys.argv[2])}[sys.argv[1]]()
