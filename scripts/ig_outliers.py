"""Outlier + sends-per-reach section for state/ig-metrics-summary.md (Scout 12/15/2026, ADOPT NOW know-how).
Source of the method (public talks, nothing copied): outlier = views / median views of the same post type in the
same window (>= 3x = outlier, RUNBOOK 4 step 2c); Instagram's top ranking signal for reach to non-followers is
sends/shares, so we track shares per 1,000 accounts reached, not likes. No network, no secrets.
Usage: from ig_outliers import section; L += section(rows)   |   test: python3 scripts/ig_outliers.py state/ig-metrics.csv
"""
import datetime, statistics


def _n(v):
    try:
        return int(float(v or 0))
    except (TypeError, ValueError):
        return 0


def section(rows, today=None, days=30, min_age=2, mult=3.0):
    today = today or datetime.date.today()
    lo = (today - datetime.timedelta(days=days + min_age)).isoformat()
    hi = (today - datetime.timedelta(days=min_age)).isoformat()
    L = ["", f"## Outliers ({lo} to {hi}): views >= {mult:g}x median of the same type",
         "Use: turn every outlier topic into a SERIES (same moment/feeling, new angle) – Producer + Director."]
    found = False
    for ty in ("video", "carousel", "image"):
        rec = [x for x in rows if lo <= x.get("published", "") <= hi and x.get("type") == ty]
        if len(rec) < 5:
            continue
        med = statistics.median(_n(x.get("views")) for x in rec) or 1
        outs = sorted((x for x in rec if _n(x.get("views")) >= mult * med and _n(x.get("views")) >= 10),
                      key=lambda x: -_n(x.get("views")))
        L.append(f"- {ty}: median {med:g} views over {len(rec)} posts")
        for x in outs[:5]:
            found = True
            v, r = _n(x.get("views")), _n(x.get("reach"))
            L.append(f"  - {_n(x.get('views')) / med:.1f}x | {x.get('published')} | {v} views, reach {r} | "
                     f"{x.get('caption', '')[:70]} | {x.get('track', '')}")
    if not found:
        L.append("- none yet (no post at >= 3x median)")
    # sends per reach (shares per 1,000 accounts reached) – the share signal decides reach to non-followers
    rec = [x for x in rows if lo <= x.get("published", "") <= hi and _n(x.get("reach")) > 0]
    reach = sum(_n(x.get("reach")) for x in rec)
    shares = sum(_n(x.get("shares")) for x in rec)
    saves = sum(_n(x.get("saves")) for x in rec)
    L += ["", "## Sends per reach (same window)"]
    if reach:
        L.append(f"- all posts: {shares} shares, {saves} saves on {reach} accounts reached = "
                 f"{1000 * shares / reach:.1f} shares and {1000 * saves / reach:.1f} saves per 1,000 reached")
        top = sorted((x for x in rec if _n(x.get("shares")) > 0),
                     key=lambda x: -_n(x.get("shares")) / max(_n(x.get("reach")), 1))[:3]
        for x in top:
            L.append(f"  - {1000 * _n(x['shares']) / max(_n(x['reach']), 1):.0f}/1k | {x['published']} | {x.get('caption', '')[:70]}")
        if not top:
            L.append("  - 0 shares: no post gave people a reason to send it (aim: 'this is me / this is you' lines)")
    else:
        L.append("- no reach data")
    return L


if __name__ == "__main__":
    import csv, sys
    rows = list(csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else "state/ig-metrics.csv")))
    print("\n".join(section(rows)))
