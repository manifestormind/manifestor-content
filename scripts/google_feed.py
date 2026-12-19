"""Supplemental feed for Google Merchant Center (account 5937755628).
Reads the Fourthwall feed and writes feeds/google-supplemental.tsv:
- shipping_label per product type -> matches the shipping rate table in Merchant Center (Printful US flat rates)
- excluded_destination for digital PDFs (Google free listings do not support digital goods)."""
import re, urllib.request, xml.etree.ElementTree as ET
SRC = "https://manifestormind.com/.well-known/merchant-center/rss.xml"
G = "{http://base.google.com/ns/1.0}"
RULES = [("digital", r"\bpdf\b|printable|digital|wallpaper"), ("candle", r"candle"), ("mug", r"\bmug\b"),
         ("fleece", r"hoodie|sweatshirt|crewneck"), ("journal", r"journal|notebook"), ("tee", r"\btee\b|t-shirt|shirt"),
         ("hat", r"\bhat\b|\bcap\b|snapback|trucker"), ("tote", r"\btote\b")]
req = urllib.request.Request(SRC, headers={"User-Agent": "Mozilla/5.0 manifestor-feed"})
root = ET.fromstring(urllib.request.urlopen(req, timeout=60).read())
rows, counts = [], {}
for it in root.iter("item"):
    pid = (it.findtext(G + "id") or "").strip(); title = (it.findtext(G + "title") or "").lower()
    label = next((l for l, rx in RULES if re.search(rx, title)), "other")
    counts[label] = counts.get(label, 0) + 1
    excl = "Free_listings,Shopping_ads,Display_ads" if label == "digital" else ""
    rows.append((pid, "" if label == "digital" else label, excl))
import os; os.makedirs("feeds", exist_ok=True)
with open("feeds/google-supplemental.tsv", "w") as f:
    f.write("id\tshipping_label\texcluded_destination\n")
    for r in rows: f.write("\t".join(r) + "\n")
print(len(rows), counts)
