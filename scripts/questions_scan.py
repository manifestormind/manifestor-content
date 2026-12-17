#!/usr/bin/env python3
"""Monthly: what people actually ask about manifestation (Reddit RSS + YouTube comments) -> state/questions.md
Free, no AI. Input for hooks only: we never copy posts, we read the QUESTIONS people ask. (Link Scout idea G-015, owner approved 12/17/2026)"""
import os, re, json, html, urllib.request, urllib.parse, collections, datetime, xml.etree.ElementTree as ET

import re as _re
_EN = set("how what why when can do does is are should will would i my you your it the a to of for if with not me this that in on".split())
_Q = _re.compile(r"^(how|what|why|when|where|which|who|can|could|do|does|did|is|are|am|should|will|would|has|have|any|anyone)\b", _re.I)
def real_q(t):
    """English, a real question (starts with a question word), about the practice rather than the video or its maker."""
    w = _re.findall(r"[a-z']+", t.lower())
    if len(w) < 5 or sum(x in _EN for x in w) / len(w) < 0.3: return False
    if not _Q.match(t.strip()): return False
    return not _re.search(r"\b(video|channel|subscribe|song|music|link|she said|he said|upload|part 2)\b", t, _re.I)

UA = {"User-Agent": "Mozilla/5.0 (compatible; manifestor-questions/1.0; +https://manifestormind.com)"}
SUBS = ["lawofattraction", "NevilleGoddard", "lawofassumption", "manifestation", "Journaling"]
YT_Q = ["law of assumption", "manifestation journal", "how to manifest", "self concept", "scripting manifestation"]
KEY = os.environ.get("YT_API_KEY", "")
def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r: return r.read().decode("utf-8", "replace")
    except Exception as e: return "ERR " + str(e)[:80]
qs, log = [], []
for s in SUBS:
    x = get(f"https://www.reddit.com/r/{s}/top/.rss?t=month&limit=100")
    if x.startswith("ERR"): x = get(f"https://old.reddit.com/r/{s}/top/.rss?t=month&limit=100")
    if x.startswith("ERR"): log.append(f"reddit r/{s}: {x}"); continue
    try:
        n = 0
        for e in ET.fromstring(x).iter("{http://www.w3.org/2005/Atom}entry"):
            t = html.unescape(e.findtext("{http://www.w3.org/2005/Atom}title") or "").strip()
            if "?" in t and 15 < len(t) < 160 and real_q(t): qs.append(("reddit r/" + s, t)); n += 1
        log.append(f"reddit r/{s}: {n} questions")
    except Exception as e: log.append(f"reddit r/{s}: blocked (Reddit serves a block page to GitHub runners)")
if KEY:
    for q in YT_Q:
        j = get("https://www.googleapis.com/youtube/v3/search?" + urllib.parse.urlencode({"part": "id", "q": q, "type": "video", "order": "viewCount", "maxResults": 5, "publishedAfter": (datetime.datetime.utcnow() - datetime.timedelta(days=90)).strftime("%Y-%m-%dT00:00:00Z"), "relevanceLanguage": "en", "key": KEY}))
        if j.startswith("ERR"): log.append(f"yt search {q}: {j}"); continue
        n = 0
        for it in json.loads(j).get("items", []):
            c = get("https://www.googleapis.com/youtube/v3/commentThreads?" + urllib.parse.urlencode({"part": "snippet", "videoId": it["id"]["videoId"], "order": "relevance", "maxResults": 50, "textFormat": "plainText", "key": KEY}))
            if c.startswith("ERR"): continue
            for th in json.loads(c).get("items", []):
                t = th["snippet"]["topLevelComment"]["snippet"]["textDisplay"].strip().replace("\n", " ")
                for sent in re.split(r"(?<=[?])\s+", t):
                    if sent.endswith("?") and 20 < len(sent) < 160 and real_q(sent): qs.append(("youtube: " + q, sent)); n += 1
        log.append(f"yt {q}: {n} questions")
else: log.append("yt: no YT_API_KEY")
# cluster by opening words (how do i / why / what if / can i ...)
seen, uniq = set(), []
for src, t in qs:
    k = re.sub(r"[^a-z ]", "", t.lower())[:60]
    if k not in seen: seen.add(k); uniq.append((src, t))
starts = collections.Counter(" ".join(re.sub(r"[^a-z' ]", "", t.lower()).split()[:3]) for _, t in uniq)
words = collections.Counter(w for _, t in uniq for w in re.findall(r"[a-z']{5,}", t.lower()) if w not in {"about","there","their","would","could","should","anyone","someone","really","being","doing","which","where","while","still","after","before","manifest","manifesting","manifestation","think","thing","things","people","other"})
out = [f"# What people ask about manifestation – {datetime.date.today():%m/%d/%Y}", "", "Use: hook ideas only (answer the question in OUR words). Never copy a post. Skip anything about health, money promises or specific persons' results.", "",
       "## Sources", *[f"- {l}" for l in log], "", f"## Most common question openers ({len(uniq)} unique questions)", *[f"- {k} … ({v})" for k, v in starts.most_common(15)], "",
       "## Most common topics", ", ".join(f"{w} ({c})" for w, c in words.most_common(30)), "", "## Questions (sample, max 120)", *[f"- [{s}] {t}" for s, t in uniq[:120]]]
open("state/questions.md", "w").write("\n".join(out) + "\n"); print("\n".join(log)); print("unique", len(uniq))
