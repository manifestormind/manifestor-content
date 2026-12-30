"""Guard of everything that must run without the owner's computer. PUBLIC repo = free minutes without a monthly end.
(12/30/2026: the older watchdog lives in the private repo and stopped together with it when the 2,000 free minutes ran out on 12/28.)
First sight of a problem: start the workflow again, say nothing. Still bad on the next run: one Telegram message, never the same twice. python3 scripts/guard.py [--test]"""
import datetime, json, os, sys, urllib.request
C = "manifestormind/manifestor-content"; F = "state/guard.json"; T = os.environ.get("GH_TOKEN", "")
W = {"comments.yml": (4, "odpovede na komentáre"), "dm.yml": (4, "súkromné správy"), "telegram-commands.yml": (4, "Telegram tlačidlá"), "zernio-auto.yml": (8, "zverejňovanie"),
     "publish-health.yml": (10, "kontrola, či príspevky naozaj vyšli"), "pin-rss.yml": (8, "Pinterest"), "zernio-guide.yml": (30, "posielanie denníka v správe"), "film-critic-check.yml": (30, "druhý kritik filmov")}
def api(p, body=None):
    r = urllib.request.urlopen(urllib.request.Request("https://api.github.com/repos/" + C + "/" + p, data=json.dumps(body).encode() if body else None, headers={"Accept": "application/vnd.github+json", **({"Authorization": "Bearer " + T} if T else {})}), timeout=40).read()
    return json.loads(r) if r else {}
def load(f, d):
    try: return json.load(open(f))
    except Exception: return d
def decide(bad, seen):
    """bad = {key: text}; returns (texts to tell now, new memory). memory: 1 = seen once, 2 = told"""
    tell = [t for k, t in bad.items() if seen.get(k) == 1]; return tell, {k: 2 if seen.get(k, 0) >= 1 else 1 for k in bad}
def test():
    t, s = decide({"a": "A"}, {}); assert not t and s == {"a": 1}
    t, s = decide({"a": "A"}, s); assert t == ["A"] and s == {"a": 2}
    t, s = decide({"a": "A"}, s); assert not t and s == {"a": 2}
    t, s = decide({}, s); assert not t and s == {}; print("test ok")
def main():
    now = datetime.datetime.now(datetime.timezone.utc); bad, rows = {}, []
    def row(good, text): rows.append(("ok   " if good else "BAD  ") + text)
    for w, (h, what) in W.items():
        try:
            r = next((x for x in api(f"actions/workflows/{w}/runs?per_page=20")["workflow_runs"] if x["conclusion"] == "success"), None)
            age = (now - datetime.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))).total_seconds() / 3600 if r else 999; good = age <= h
            row(good, f"{what}: {age:.1f} h")
            if not good:
                bad[w] = f"{what}: naposledy pred {age:.0f} h"
                try: api(f"actions/workflows/{w}/dispatches", {"ref": "main"}); rows[-1] += " (started again)"
                except Exception as e: rows[-1] += f" (restart failed: {type(e).__name__})"
        except Exception as e: row(False, f"{what}: {type(e).__name__}"); bad[w] = f"{what}: neviem overiť"
    for u in ("open.manifestormind.com", "free.manifestormind.com", "manifestormind.com"):
        try: s = urllib.request.urlopen(urllib.request.Request("https://" + u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).status
        except Exception as e: s = getattr(e, "code", type(e).__name__)
        good = s in (200, 403); row(good, f"{u}: {s}")             # 403 = shop firewall against robots, the page is up
        if not good: bad[u] = f"stránka {u} neodpovedá ({s})"
    # the way to an e-mail: the page has its form, all three files of the journal can be downloaded
    P = "https://manifestormind.github.io/manifestor-content/free/MANIFESTOR-MIND_7-Day-Gratitude-Journal_"
    for name, u, need in (("stránka denníka s formulárom", "https://open.manifestormind.com/journal/", b'data-sender-form-id="3e831427eabd8ca5Qmo"'), ("denník US Letter", P + "Print-US-Letter.pdf", b"%PDF"), ("denník A4", P + "Print-A4.pdf", b"%PDF"), ("denník tablet", P + "Tablet.pdf", b"%PDF")):
        try: good = need in urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        except Exception: good = False
        row(good, name)
        if not good: bad[name] = f"{name}: nefunguje, ženy nedostanú darček"
    # all our places: the hub must carry every official link (state/brand-links.json) and no profile may be gone
    L = load("state/brand-links.json", {}); P7 = ("instagram", "tiktok", "youtube", "facebook", "pinterest", "shop", "etsy")
    try: hub = urllib.request.urlopen(urllib.request.Request(L["hub"], headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode()
    except Exception: hub = ""
    miss = [k for k in P7 if L.get(k, "?") not in hub]; row(not miss, "stránka so všetkými našimi účtami" + (": chýba " + ", ".join(miss) if miss else f": {len(P7)} odkazov"))
    if miss: bad["hub"] = "stránka so všetkými účtami: chýba " + ", ".join(miss)
    for k in P7:
        try: s = urllib.request.urlopen(urllib.request.Request(L[k], headers={"User-Agent": "Mozilla/5.0"}), timeout=40).status
        except Exception as e: s = getattr(e, "code", type(e).__name__)
        row(s not in (404, 410), f"profil {k}: {s}")             # networks often refuse robots (403, 429); only "does not exist" is an alarm
        if s in (404, 410): bad["profile " + k] = f"profil {k}: adresa neexistuje"
    for ch, d in (load("state/publish-health.json", {}).get("summary") or {}).items():
        row(not d.get("alarm"), f"naozaj vyšlo {ch}: {d.get('published_5d')} z {d.get('due_5d')} za 5 dní")
        if d.get("alarm"): bad["health " + ch] = f"{ch}: nič nevyšlo 48 hodín"
    n = sum(os.path.getsize(os.path.join(p, f)) for p, _, fs in os.walk(".") if ".git" + os.sep not in p + os.sep for f in fs) / 1e6
    row(n < 1040, f"veľkosť verejnej stránky {n:.0f} MB, limit 1 GB")
    if n >= 1040: bad["size"] = f"verejná stránka má {n:.0f} MB, limit je 1 GB"
    tell, mem = decide(bad, load(F, {})); json.dump(mem, open(F, "w"), indent=1)
    open("state/guard.md", "w").write(f"# Guard {now:%m/%d/%Y %H:%M} UTC\n\n" + "\n".join("- " + r for r in rows) + "\n"); print("\n".join(rows)); print("tell", tell)
    if tell and os.environ.get("TELEGRAM_BOT_TOKEN"):
        sys.path.insert(0, "scripts"); import tg; tg.send("🛠 Stráž automatiky\n" + "\n".join("• " + x for x in tell) + "\n\nReštart som už skúsil. Nič nemusíš robiť, oprava je na agentoch.")
if __name__ == "__main__": test() if "--test" in sys.argv else main()
