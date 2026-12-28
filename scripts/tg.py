import re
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
MENU = [("status", "stav a najbližšie príspevky"), ("pause", "STOP publikovania"), ("resume", "znova spustiť publikovanie"),
        ("pomoc", "všetky príkazy"), ("zoznam", "čo sleduje Scout")]
def commands():
    if not os.path.exists("state/menu_v1"):
        call("setMyCommands", commands=json.dumps([{"command": c, "description": d} for c, d in MENU]))
        open("state/menu_v1", "w").write("ok")
    off = int(open("state/tg_offset").read().strip() or 0)
    res = call("getUpdates", offset=off + 1, timeout=0, allowed_updates=json.dumps(["message", "callback_query"])).get("result", [])
    changed = False
    for u in res:
        off = max(off, u["update_id"]); changed = True
        cq = u.get("callback_query")
        if cq:  # owner tapped a button under an approval message
            msg = cq.get("message") or {}
            if str((msg.get("chat") or {}).get("id")) != CHAT: continue
            try: call("answerCallbackQuery", callback_query_id=cq["id"], text="Zapísané ✅")
            except Exception: pass
            try: call("editMessageReplyMarkup", chat_id=CHAT, message_id=msg["message_id"], reply_markup=json.dumps({"inline_keyboard": []}))
            except Exception: pass
            m = {"chat": msg.get("chat"), "text": "/" + (cq.get("data") or "")}
        else:
            m = u.get("message") or {}
        if str((m.get("chat") or {}).get("id")) != CHAT: continue
        raw = (m.get("text") or "").strip(); t = raw.lower(); arg = raw.split(None, 1)[1].strip() if " " in raw else ""
        # plain "ano"/"nie" typed as a REPLY to an approval message -> same as /ano A-00xx (owner 12/14/2026: a typed "Ano" was lost)
        if t.strip(" .!") in ("ano", "áno", "nie", "ok", "súhlasím", "suhlasim") and not t.startswith("/"):
            rid = re.search(r"MAIL-\w+|A-\d{4}", ((m.get("reply_to_message") or {}).get("text") or ""))
            if rid: raw = ("/nie " if t.startswith("nie") else "/ano ") + rid.group(0); t = raw.lower(); arg = raw.split(None, 1)[1]
            else:
                send("Nevidím, ku ktorému návrhu to patrí. Klikni na tlačidlo pod návrhom, alebo odpovedz priamo na správu s návrhom (Reply), alebo napíš /ano A-0001."); continue
        if t.startswith("/stop"):   # autopilot: hold back one announced piece
            if re.fullmatch(r"[\w-]{3,80}", arg):
                open("state/autopilot-stop.txt", "a").write(arg + "\n"); send(f"🛑 Zastavené: {arg}. Nepôjde von.")
            else: send("Napíš /stop a názov z oznamu.")
        elif t.startswith("/pause"):
            for p in plans("plan"): shutil.move(f"plan/{p}", f"plan-paused/{p}")
            send("⏸ Publikovanie POZASTAVENÉ. Naplánované príspevky čakajú. Spustíš ho príkazom /resume.")
        elif t.startswith("/resume"):
            for p in plans("plan-paused"): shutil.move(f"plan-paused/{p}", f"plan/{p}")
            send(f"▶️ Publikovanie znova BEŽÍ. Naplánovaných slotov: {len(plans())}.")
        elif t.startswith("/status") or t.startswith("/start"):
            nxt = plans()[:4]; paused = plans("plan-paused")
            send("📊 MANIFESTOR MIND – stav\n" + ("⏸ POZASTAVENÉ\n" if paused else "▶️ beží\n") +
                 "Najbližšie sloty: " + (", ".join(nxt) if nxt else "žiadne") + "\nVšetky príkazy: /pomoc")
        elif t.startswith(("/ano", "/áno", "/nie", "/volba", "/voľba")):
            parts = arg.split()
            if not parts: send("Napíš aj číslo, napr. /ano A-0001"); continue
            pid = parts[0].upper()
            dec = "ano" if t.startswith(("/ano", "/áno")) else "nie" if t.startswith("/nie") else "volba " + (parts[1] if len(parts) > 1 else "?")
            with open("state/decisions.jsonl", "a") as f:
                f.write(json.dumps({"id": pid, "decision": dec, "ts": datetime.datetime.utcnow().isoformat() + "Z"}) + "\n")
            word = {"ano": "ÁNO", "nie": "NIE"}.get(dec, "možnosť " + dec.split()[-1])
            send(f"✅ Zapísané: {pid} → {word}. Vykoná sa automaticky, nič ďalšie nerobíš.")
        elif t.startswith("/sleduj"):
            if not arg: send("Napíš účet alebo odkaz, napr. /sleduj @menouctu alebo /sleduj https://www.instagram.com/..."); continue
            wl = open("state/watchlist.txt").read().split("\n") if os.path.exists("state/watchlist.txt") else []
            if arg not in wl: wl.append(arg)
            open("state/watchlist.txt", "w").write("\n".join(x for x in wl if x.strip()) + "\n")
            send(f"👁 Scout bude sledovať: {arg}\nZoznam: /zoznam")
        elif t.startswith("/nesleduj"):
            wl = [x for x in (open("state/watchlist.txt").read().split("\n") if os.path.exists("state/watchlist.txt") else []) if x.strip() and x != arg]
            open("state/watchlist.txt", "w").write("\n".join(wl) + ("\n" if wl else ""))
            send(f"Odstránené zo sledovania: {arg}")
        elif t.startswith("/zoznam"):
            wl = [x for x in (open("state/watchlist.txt").read().split("\n") if os.path.exists("state/watchlist.txt") else []) if x.strip()]
            send("👁 Scout sleduje:\n" + ("\n".join("• " + x for x in wl) if wl else "zatiaľ nič – pridaj /sleduj @ucet"))
        elif t.startswith("/pomoc") or t.startswith("/help"):
            send("🤖 MANIFESTOR MIND – príkazy\n"
                 "/status – stav a najbližšie príspevky\n"
                 "/pause – STOP: nič sa nezverejní, kým nedáš /resume\n"
                 "/resume – znova spustí publikovanie\n"
                 "/ano A-0001 – schváliš návrh\n"
                 "/nie A-0001 – zamietneš návrh\n"
                 "/volba Q-0001 2 – vyberieš možnosť 2\n"
                 "/sleduj @ucet – Scout začne sledovať účet alebo odkaz\n"
                 "/nesleduj @ucet · /zoznam\n"
                 "Alebo len pošli odkaz (YouTube, Instagram, GitHub) – Scout ho preskúma a zapojí, čo pomôže")
        elif re.search(r"https?://", raw):
            urls = re.findall(r"https?://\S+", raw)
            note = re.sub(r"https?://\S+", "", raw).strip()
            with open("state/inbox-links.txt", "a") as f:
                for u_ in urls:
                    f.write(f"{datetime.datetime.utcnow().isoformat()}Z\t{u_}\t{note}\n")
            send(f"📥 Prijaté ({len(urls)}). Scout to dnes preskúma: nástroje, skilly, postupy. Čo nám pomôže, zapojí sám; čo sa týka e-shopu, peňazí alebo účtov, pošle na schválenie.")
        else:
            send("Rozumiem príkazom (/pomoc) alebo mi pošli odkaz z YouTube, Instagramu či GitHubu – Scout ho preskúma.")
    if changed: open("state/tg_offset", "w").write(str(off))
def check():
    if plans("plan-paused"): return
    now = ny_now(); have = plans()
    days = [(now + datetime.timedelta(days=d)).strftime("%Y-%m-%d") for d in (1, 2)]
    if not any(p.startswith(days[0]) or p.startswith(days[1]) for p in have):
        send("ℹ️ INFO: na najbližšie 2 dni nie je pripravený obsah. Agenti to riešia, nič nerobíš.")
if __name__ == "__main__":
    {"commands": commands, "check": check, "send": lambda: send(sys.argv[2])}[sys.argv[1]]()
