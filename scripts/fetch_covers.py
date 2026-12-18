"""One-off helper: saves each product's public cover image (og:image of its shop page) to media/covers/<key>.jpg for the TikTok product slides."""
import re, urllib.request, io, sys, os
os.makedirs("media/covers", exist_ok=True)
from PIL import Image
B = "https://manifestormind.com/products/"
P = {"enough": "enough-self-worth-workbook-people-pleasing-boundaries-worksheets-30-day-journal-pdf",
 "securelove": "secure-love-anxious-attachment-workbook-relationship-anxiety-secure-attachment-journal-pdf",
 "money": "money-with-intention-budget-planner-workbook-money-mindset-journal-30-day-spending-tracker-pdf",
 "gratitude": "gratitude-journal-thank-you-already-90-day-guided-gratitude-journal-with-daily-prompts-gratitude-in-advance-printable-digital-pdf",
 "loa": "law-of-assumption-workbook-scripting-journal-5-methods-21-day-manifestation-plan-pdf",
 "shadow": "shadow-work-journal-30-day-guided-prompts-inner-child-trigger-worksheets-pdf",
 "dreamlife": "dream-life-system-manifestation-workbook-vision-board-kit-30-day-journal-pdf",
 "humandesign": "human-design-workbook-read-your-human-design-chart-all-5-types-authority-profile-30-day-journal-pdf",
 "belonging": "belonging-social-confidence-workbook-loneliness-journal-friendship-worksheets-for-social-anxiety-pdf",
 "cards": "money-affirmation-cards-printable-abundance-cards-369-money-script-phone-wallpapers-pdf",
 "openwhen": "open-when-letters-to-yourself-12-letters-from-your-future-self-printable-letter-kit-with-envelopes-seals-pdf"}
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"}
for k, slug in P.items():
    try:
        h = urllib.request.urlopen(urllib.request.Request(B + slug, headers=UA), timeout=40).read().decode("utf-8", "replace")
        m = re.search(r'property="og:image"[^>]*content="([^"]+)"', h) or re.search(r'content="([^"]+)"[^>]*property="og:image"', h)
        if not m: print(k, "no og:image"); continue
        u = m.group(1).replace("&amp;", "&")
        im = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())).convert("RGB")
        im.thumbnail((1000, 1000)); im.save("media/covers/%s.jpg" % k, quality=90); print(k, im.size)
    except Exception as e: print(k, "ERR", type(e).__name__, str(e)[:80])
