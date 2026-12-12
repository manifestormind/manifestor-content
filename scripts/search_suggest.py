#!/usr/bin/env python3
"""Free keyword research for YouTube Shorts titles and Pinterest pin titles.

Idea from PurffleShorts (MIT, "search-led SEO": topics and keywords from real
YouTube searches, no key). Own code, stdlib only, no account, no key.
Reads the public Google/YouTube search-suggest endpoint (what people type),
for our niche seeds, and writes state/search-suggest.md for the Producer.

Run in GitHub Actions (the agent session proxy blocks the host).
"""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

SEEDS = [
    "law of assumption", "369 method", "manifestation", "manifest money",
    "manifest love", "manifest specific person", "identity shift", "visualization",
    "affirmations for", "gratitude journal", "self worth", "self love affirmations",
    "human design manifestor", "scripting manifestation", "neville goddard",
    "manifestation journal", "2027 manifestation", "new year intentions",
]
MODIFIERS = ["", " how to", " for beginners", " in 2027", " tips", " journal", " affirmations"]
SOURCES = {"youtube": "yt", "google": None}
UA = "Mozilla/5.0 (X11; Linux x86_64) manifestor-keyword-research/1.0"


def suggest(q, ds):
    params = {"client": "firefox", "hl": "en", "gl": "us", "q": q}
    if ds:
        params["ds"] = ds
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    return [s for s in data[1] if isinstance(s, str)]


def main(out="state/search-suggest.md", dry=False):
    seeds = SEEDS[:2] if dry else SEEDS
    mods = MODIFIERS[:2] if dry else MODIFIERS
    results, errors = {}, 0
    for src, ds in SOURCES.items():
        for seed in seeds:
            got = []
            for m in mods:
                try:
                    for s in suggest(seed + m, ds):
                        if s not in got:
                            got.append(s)
                except Exception as e:  # never fail the whole run on one query
                    errors += 1
                    print(f"warn {src} {seed+m!r}: {e}", file=sys.stderr)
                time.sleep(0.4)
            results.setdefault(seed, {})[src] = got
    ok = sum(len(v.get("youtube", [])) + len(v.get("google", [])) for v in results.values())
    if ok == 0:
        print("no suggestions returned", file=sys.stderr)
        return 1
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"# Search suggestions ({now})", "",
        "What US users really type (YouTube + Google suggest, keyless). Producer: put a real",
        "phrase from here at the START of every YouTube Short title and Pinterest pin title;",
        "keep our own wording after it. Built by scripts/search_suggest.py.",
        "SKIP phrases that promise results or speed (fast, instantly, in 24 hours, overnight),",
        "control another person (specific person, to text/chase/want you), spells, subliminal, frequency.",
        "Good: how to, for beginners, explained, journal, example, how to write, affirmations.",
        "",
    ]
    for seed, by in results.items():
        lines.append(f"## {seed}")
        for src in ("youtube", "google"):
            items = by.get(src, [])[:15]
            if items:
                lines.append(f"- {src}: " + " · ".join(items))
        lines.append("")
    lines.append(f"_{ok} suggestions, {errors} failed queries._")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {out}: {ok} suggestions, {errors} errors")
    return 0


if __name__ == "__main__":
    sys.exit(main(dry="--dry" in sys.argv))
