"""Slideshow scorecard for state/tiktok-metrics-summary.md (Scout 12/22/2026, ADOPT NOW know-how).
Targets are ONE creator's own targets (Jordan Rich, youtube.com/watch?v=ylEh8TtlmAw, summary:
soloadlab.com/playbooks/tiktok-slideshows-claude-chatgpt), not a TikTok standard: saves 5 %, shares 0.4 %,
likes 7 % of views. Use them to see which step is weakest and which post to remake. No network, no secrets.
Usage: from tt_scorecard import section; L += section(rows)   |   test: python3 scripts/tt_scorecard.py state/tiktok-metrics.csv
"""
import datetime

TARGETS = (("saves", 5.0), ("shares", 0.4), ("likes", 7.0))


def _n(v):
    try:
        return int(float(v or 0))
    except (TypeError, ValueError):
        return 0


def section(rows, today=None, min_age=2, min_views=100):
    today = today or datetime.date.today()
    hi = (today - datetime.timedelta(days=min_age)).isoformat()
    rec = [x for x in rows if str(x.get("published", ""))[:10] <= hi and _n(x.get("views")) >= min_views]
    L = ["", f"## Scorecard (posts >= {min_age} days old with >= {min_views} views: {len(rec)})",
         "Reference targets from one creator, not a TikTok rule. Weakest line = what the next batch fixes first."]
    views = sum(_n(x.get("views")) for x in rec)
    if len(rec) < 3 or not views:
        L.append("- not enough data yet (need 3 posts)")
        return L
    for k, t in TARGETS:
        r = 100 * sum(_n(x.get(k)) for x in rec) / views
        L.append(f"- {k}: {r:.2f} % of views (target {t:g} %, {r / t:.0%} of target)")
    best = sorted(rec, key=lambda x: -(_n(x.get("saves")) + _n(x.get("shares"))) / _n(x.get("views")))[:3]
    L.append("Best saves + shares per view (make a part 2 with a new angle):")
    for x in best:
        v = _n(x.get("views"))
        L.append(f"- {100 * (_n(x.get('saves')) + _n(x.get('shares'))) / v:.1f} % | {v} views | {str(x.get('caption', ''))[:80]}")
    return L


if __name__ == "__main__":
    import csv, sys
    rows = list(csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else "state/tiktok-metrics.csv")))
    print("\n".join(section(rows)))
