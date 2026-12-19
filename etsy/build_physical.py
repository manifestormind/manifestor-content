import json
FOOT = ("MADE TO ORDER\nPrinted and shipped for you by our production partner in the US. Because it is made to order, "
        "we do not accept general returns or size exchanges. If there is a print error or visible quality issue, we will replace or refund it.\n\n"
        "MANIFESTOR MIND – Intention is the highest form of power.")
def tee_specs(): return ("- 100% ring-spun cotton, heavyweight 6.1 oz\n- Garment-dyed, pre-shrunk\n- Relaxed unisex fit, sizes S to 4XL\n"
                         "- Size up one for an oversized look")
def item(key, tax, title, intro, specs, who, tags, extra=""):
    assert len(title) <= 140, (key, len(title)); assert len(tags) == 13 and all(len(t) <= 20 for t in tags), (key, tags)
    desc = f"{intro}\n\nDETAILS\n{specs}\n\nGOOD FOR\n{who}\n\n" + (extra + "\n\n" if extra else "") + FOOT
    return {"key": key, "tax": tax, "title": title, "description": desc, "tags": tags}
L = []
# journals / notebooks (326)
nb = ("- Hardcover journal, 5.5\" x 8.5\"\n- 80 pages of lined, cream-colored paper\n- UltraHyde hardcover\n"
      "- Matching elastic closure and ribbon marker\n- Expandable inner pocket\n- Weight 10.9 oz")
L.append(item("clarity", 326, "Human Design Manifestor Journal Hardcover, Clarity Over Chaos Notebook, Black and Gold Lined Journal, Focus Journal Gift",
  "CLARITY OVER CHAOS. A hardcover journal for Human Design Manifestors and anyone who needs a quiet place to think before they act. Use it to inform before you initiate, track your energy and keep one clear priority per day.",
  nb + "\n- Black cover with gold \"CLARITY OVER CHAOS.\" print", "- Human Design Manifestors and Projectors\n- Planners, journalers and busy minds\n- A gift for a friend who is into Human Design",
  ["human design","manifestor journal","human design gift","hardcover journal","black gold journal","focus journal","lined notebook","journal for women","journal for men","stoic journal","energy journal","spiritual gift","minimalist journal"]))
L.append(item("nbcreator", 326, "CREATOR Hardcover Notebook, Black and Gold Lined Journal, Minimalist Notebook for Writers, Planners and Creators, Gift for Him or Her",
  "CREATOR. A clean hardcover notebook for ideas, plans and daily pages. Built to be carried, written in and kept.",
  nb + "\n- Black cover with gold CREATOR mark", "- Writers, founders, artists and planners\n- Daily journaling and goal setting\n- A simple, premium gift",
  ["creator notebook","hardcover notebook","black gold journal","lined notebook","minimalist journal","writer gift","journal for men","journal for women","goal journal","ideas notebook","gift for creator","daily journal","entrepreneur gift"]))
L.append(item("nbmanifestor", 326, "MANIFESTOR Hardcover Notebook, Manifestation Journal, Black and Gold Lined Journal, Law of Assumption Notebook, Spiritual Gift",
  "MANIFESTOR. A hardcover notebook with the MANIFESTOR MIND emblem, made for intentions, scripting and daily reflection.",
  nb + "\n- Black cover with gold MANIFESTOR emblem", "- Manifestation and scripting practice\n- Human Design Manifestors\n- A gift for someone starting a new chapter",
  ["manifesting journal","manifestor","law of assumption","hardcover notebook","black gold journal","lined notebook","scripting journal","spiritual gift","intention journal","human design","gift for her","gift for him","affirmation journal"]))
# candles (1005)
cs = ("- Soy wax, cotton wick\n- 3.76\" x 3.13\" glass vessel\n- Weight 1.2 lb\n- Unscented, with a soft natural wax aroma\n"
      "- Never leave a burning candle unattended. Trim the wick before each use.")
cwho = "- Journaling, meditation or a quiet evening routine\n- Fragrance-sensitive homes\n- A thoughtful spiritual gift"
def cand(key, title, intro, tags):
    L.append(item(key, 1005, title, intro, cs, cwho, tags))
base = ["unscented candle","soy candle","spiritual gift","meditation candle","intention candle","manifestation gift","ritual candle"]
cand("cpresence","State of Presence Candle, Unscented Soy Candle for Meditation and Journaling, Mindfulness Gift, Calm Intention Candle",
 "STATE OF PRESENCE. An unscented soy candle for slowing down. Light it before you meditate or journal as a simple cue to be here now.",
 base+["mindfulness gift","presence candle","calm candle","yoga candle","self care gift","journaling candle"])
cand("cdetach","Detachment Candle, Unscented Soy Candle for Letting Go, Manifestation Ritual Candle, Surrender Intention Candle Gift",
 "DETACHMENT. An unscented soy candle for the practice of letting go. Light it, name what you are releasing, and leave it with the flame.",
 base+["letting go","detachment","surrender candle","self care gift","journaling candle","law of assumption"])
cand("ciam","I AM The Creator Candle, Unscented Soy Affirmation Candle, Identity Shift Ritual Candle, Manifestation Gift for Her",
 "I AM THE CREATOR. An unscented soy candle with an I AM affirmation on the label. Light it while you read your affirmations or script.",
 base+["affirmation candle","i am affirmations","identity shift","self love gift","law of assumption","journaling candle"])
cand("c444","444 Angel Number Candle, Unscented Soy Candle, Protection Intention Candle, Spiritual Gift, Manifestation Ritual Candle",
 "444. An unscented soy candle with the 444 angel number in gold. A calm, grounding piece for your altar, desk or nightstand.",
 base+["444 angel number","angel number candle","protection candle","altar candle","angel numbers","numerology gift"])
cand("c1111","11:11 Candle, Unscented Soy Manifestation Candle, Angel Number Intention Candle, Make a Wish Gift, Spiritual Candle",
 "11:11. An unscented soy candle for making a wish on purpose. Light it at 11:11, write one intention, and let it burn while you journal.",
 base+["1111 angel number","1111 candle","angel number candle","make a wish","angel numbers","numerology gift"])
cand("cshift","Reality Shift Candle, Unscented Soy Intention Candle, Quantum Leap and Manifestation Ritual Candle, New Chapter Gift",
 "REALITY SHIFT. An unscented soy candle for new chapters. Light it when you sit down to plan, script or decide what changes next.",
 base+["reality shifting","quantum leap","new chapter gift","new year candle","journaling candle","law of assumption"])
cand("cshadow","Shadow Work Candle, Unscented Soy Candle for Journaling, Inner Work Ritual Candle, Self Reflection Gift, Spiritual Candle",
 "SHADOW WORK. An unscented soy candle for honest evening journaling. A quiet flame and no fragrance to distract you.",
 base+["shadow work","shadow work candle","inner child","journaling candle","self reflection","night routine"])
cand("c888","888 Angel Number Candle, Unscented Soy Abundance Intention Candle, Money Manifestation Gift, Desk Candle for Office",
 "888. An unscented soy candle with the 888 angel number in gold. A simple desk or altar piece for money goals and gratitude practice.",
 base+["888 angel number","abundance candle","money manifesting","angel number candle","office gift","numerology gift"])
cand("ccreator","CREATOR Candle, Unscented Luxury Soy Candle, Intention Candle for Creators and Entrepreneurs, Minimalist Gold Gift",
 "CREATOR. An unscented soy candle with a cream and gold label. For the hour you sit down to make something.",
 base+["creator gift","entrepreneur gift","luxury candle","minimalist candle","desk candle","gold label candle"])
cand("c555","555 Angel Number Candle, Unscented Soy Candle for Change, Transformation Intention Candle, New Beginnings Gift",
 "555. An unscented soy candle with the 555 angel number. Made for seasons of change and fresh starts.",
 base+["555 angel number","angel number candle","new beginnings","change candle","angel numbers","numerology gift"])
cand("c777","777 Angel Number Candle, Unscented Soy Candle, Quantum Leap Intention Candle, Lucky Spiritual Gift, Manifestation Candle",
 "777. An unscented soy candle with the 777 angel number in gold. A calm reminder on your altar, desk or nightstand.",
 base+["777 angel number","angel number candle","lucky candle","quantum leap","angel numbers","numerology gift"])
# mugs (1062)
mw = ("- Ceramic, white glossy\n- Dishwasher and microwave safe\n- 11 oz: 3.8\" tall, 3.2\" diameter\n- 15 oz: 4.7\" tall, 3.3\" diameter\n- 20 oz: 4.3\" tall, 3.7\" diameter")
mb = ("- Ceramic, black glossy\n- Dishwasher and microwave safe\n- 11 oz: 3.85\" tall, 3.35\" diameter\n- 15 oz: 4.7\" tall, 3.35\" diameter")
mwho = "- Morning journaling and coffee rituals\n- Manifestation and Human Design fans\n- A thoughtful gift"
mbase = ["manifestation mug","coffee mug","spiritual gift","affirmation mug","gift for her","gift for him"]
L.append(item("mugdone",1062,"ALREADY DONE Mug, Law of Assumption Coffee Mug, Manifestation Gift, Minimalist Affirmation Mug 11 oz 15 oz 20 oz",
 "ALREADY DONE. A clean white mug for the first decision of the day: act as if it is handled.", mw, mwho, mbase+["law of assumption","already done","minimalist mug","mug 15 oz","motivational mug","morning ritual","manifestor"]))
L.append(item("mugfuture",1062,"FUTURE SELF Mug, Identity Shift Coffee Mug, Manifestation Gift, Minimalist Motivational Mug 11 oz 15 oz 20 oz",
 "FUTURE SELF. A clean white mug for mornings when you choose as the person you are becoming.", mw, mwho, mbase+["future self","identity shift","quantum leap","minimalist mug","motivational mug","morning ritual","manifestor"]))
L.append(item("mugpeace",1062,"PROTECT YOUR PEACE Mug, Black Coffee Mug, Human Design Manifestor Gift, Stoic Minimalist Mug 11 oz 15 oz",
 "PROTECT YOUR PEACE. A black ceramic mug for a slow, quiet start before the day asks anything of you.", mb, mwho, mbase+["protect your peace","human design","black mug","stoic mug","boundaries gift","self care gift","manifestor"]))
L.append(item("mugcreator",1062,"CREATOR Mug, Minimalist White Coffee Mug, Gift for Creators and Entrepreneurs, Ritual Mug 11 oz 15 oz 20 oz",
 "CREATOR. A white ceramic mug with the black CREATOR mark on both sides, for the hour you sit down to make something.", mw, mwho, ["creator mug","coffee mug","minimalist mug","entrepreneur gift","writer gift","artist gift","gift for him","gift for her","ritual mug","desk mug","motivational mug","mug 15 oz","creator gift"]))
L.append(item("mugmm",1062,"MANIFESTOR MIND Mug, Manifestation Coffee Mug, Minimalist Logo Mug, Spiritual Gift 11 oz 15 oz 20 oz",
 "MANIFESTOR MIND. A white ceramic mug with the black MANIFESTOR emblem. Simple, clean and made for daily use.", mw, mwho, mbase+["manifestor","manifestor mind","minimalist mug","logo mug","human design","morning ritual","mug 15 oz"]))
L.append(item("mugmmgoldB",1062,"MANIFESTOR MIND Gold Edition Mug, Black Coffee Mug with Gold Emblem, Manifestation Gift, Minimalist Mug 11 oz 15 oz",
 "MANIFESTOR MIND GOLD EDITION. A black ceramic mug with the gold MANIFESTOR emblem.", mb, mwho, mbase+["manifestor","black gold mug","black mug","gold logo mug","human design","minimalist mug","luxury mug"]))
L.append(item("mugcreatorgold",1062,"CREATOR Gold Edition Mug, Black Coffee Mug with Gold Print, Gift for Creators and Entrepreneurs, Minimalist Mug 11 oz 15 oz",
 "CREATOR GOLD EDITION. A black ceramic mug with the gold CREATOR mark on both sides.", mb, mwho, ["creator mug","black gold mug","black mug","coffee mug","entrepreneur gift","writer gift","artist gift","gift for him","gift for her","luxury mug","minimalist mug","desk mug","creator gift"]))
# tees (482)
twho = "- Everyday wear with a quiet, premium look\n- Manifestation and Human Design fans\n- A gift for him or her"
tb = ["unisex tee","embroidered tee","heavyweight tee","minimalist shirt","spiritual shirt","gift for him","gift for her"]
L.append(item("sigtee",482,"MANIFESTOR Logo Tee, Unisex Heavyweight T-Shirt, Minimalist Spiritual Shirt, Manifestation Gift, Comfort Colors Style Tee",
 "MANIFESTOR SIGNATURE LOGO TEE. The full MANIFESTOR emblem with MANIFESTOR MIND text, printed in gold tones on a heavyweight cotton tee.",
 "- 100% ring-spun cotton, heavyweight 6.1 oz\n- Relaxed unisex fit, sizes S to 4XL\n- Size up one for an oversized look", twho,
 ["manifestor","logo tee","unisex tee","heavyweight tee","minimalist shirt","spiritual shirt","manifestation gift","human design","gift for him","gift for her","oversized tee","gold print tee","graphic tee"]))
L.append(item("idtee",482,"MANIFESTOR Embroidered Tee, Gold Embroidery Unisex T-Shirt, Heavyweight Garment Dyed Shirt, Minimalist Spiritual Gift",
 "MANIFESTOR IDENTITY TEE. Precise gold embroidery across the chest on a heavyweight, garment-dyed cotton tee.", tee_specs(), twho,
 tb+["manifestor","gold embroidery","garment dyed tee","human design","oversized tee","luxury tee"]))
L.append(item("limtee",482,"LIMITLESS Embroidered Tee, Unisex Heavyweight T-Shirt, Minimalist Motivational Shirt, Garment Dyed Gift for Him or Her",
 "LIMITLESS. One embroidered word on a heavyweight, garment-dyed cotton tee.", tee_specs(), twho,
 tb+["limitless shirt","motivational shirt","garment dyed tee","oversized tee","word shirt","mindset shirt"]))
L.append(item("limgoldtee",482,"LIMITLESS Gold Edition Tee, Gold Embroidered Unisex T-Shirt, Heavyweight Garment Dyed Shirt, Minimalist Luxury Gift",
 "LIMITLESS GOLD EDITION. Gold embroidery across the chest on a heavyweight, garment-dyed cotton tee.", tee_specs(), twho,
 tb+["limitless shirt","gold embroidery","garment dyed tee","luxury tee","motivational shirt","mindset shirt"]))
L.append(item("ownday",482,"OWN YOUR DAY Gold Edition Tee, Embroidered Unisex T-Shirt, Heavyweight Garment Dyed Shirt, Motivational Minimalist Gift",
 "OWN YOUR DAY. Minimal gold embroidery high on the chest of a heavyweight, garment-dyed cotton tee.", tee_specs(), twho,
 tb+["own your day","gold embroidery","garment dyed tee","motivational shirt","mindset shirt","entrepreneur gift"]))
L.append(item("creatortee",482,"CREATOR Embroidered Tee, Unisex Heavyweight T-Shirt, Gift for Creators and Entrepreneurs, Minimalist Garment Dyed Shirt",
 "CREATOR. An embroidered CREATOR mark on a heavyweight, garment-dyed cotton tee. Relaxed fit, soft from day one.", tee_specs(), twho,
 tb+["creator shirt","entrepreneur gift","artist gift","garment dyed tee","word shirt","oversized tee"]))
# hoodies (1853) / sweatshirts (2202)
hwho = "- Cold mornings, travel and slow weekends\n- Manifestation and Human Design fans\n- A gift for him or her"
hb = ["unisex hoodie","embroidered hoodie","heavyweight hoodie","minimalist hoodie","spiritual gift","gift for him","gift for her"]
L.append(item("corehoodie",1853,"MANIFESTOR Embroidered Hoodie, Unisex Heavyweight Pullover Hoodie, Minimalist Spiritual Sweatshirt, Manifestation Gift",
 "MANIFESTOR CORE HOODIE. High-density embroidery on a soft-washed heavyweight cotton blend hoodie.",
 "- 65% ring-spun cotton, 35% polyester (some colors differ)\n- Heavyweight 8.5 oz\n- Unisex sizing S to 3XL, regular fit that can run a bit tight", hwho,
 hb+["manifestor","manifestation gift","human design","cozy hoodie","logo hoodie","pullover hoodie"]))
L.append(item("idhoodie",1853,"MANIFESTOR Gold Embroidered Hoodie, Unisex Fleece Lined Pullover, Minimalist Identity Hoodie, Spiritual Gift for Him or Her",
 "MANIFESTOR IDENTITY HOODIE. High-density gold embroidery on a midweight, fleece-lined hoodie.",
 "- 80% cotton, 20% recycled polyester\n- Midweight 8.25 oz, 100% cotton face\n- Fleece-lined 3-panel hood\n- Regular unisex fit, sizes S to 3XL", hwho,
 hb+["manifestor","gold embroidery","black gold hoodie","human design","pullover hoodie","luxury hoodie"]))
L.append(item("creatorhoodie",1853,"CREATOR Oversized Hoodie, Unisex Heavyweight Fleece Hoodie, Embroidered Minimalist Pullover, Gift for Creators",
 "CREATOR. An embroidered CREATOR mark on a heavyweight fleece hoodie with a relaxed, oversized fit and dropped shoulders.",
 "- 80% cotton, 20% recycled polyester fleece\n- Heavyweight 9.4 oz\n- Relaxed oversized fit, dropped shoulders\n- Lined hood, no drawcord, kangaroo pocket\n- Brushed interior may shed a little at first; wash inside out", hwho,
 hb+["oversized hoodie","creator hoodie","entrepreneur gift","artist gift","cozy hoodie","streetwear hoodie"]))
sw = "- Cotton-faced 65/35 cotton/polyester blend\n- Heavyweight 8.5 oz\n- Regular unisex fit, sizes S to 3XL"
sb = ["unisex sweatshirt","crewneck","embroidered crewneck","heavyweight crewneck","minimalist sweater","gift for him","gift for her"]
L.append(item("limsweat",2202,"LIMITLESS Embroidered Sweatshirt, Unisex Heavyweight Crewneck, Minimalist Motivational Sweatshirt, Gift for Him or Her",
 "LIMITLESS. One embroidered word on a heavyweight crewneck with a soft interior.", sw, hwho,
 sb+["limitless","motivational gift","cozy sweatshirt","word sweatshirt","mindset gift","pullover crewneck"]))
L.append(item("limgoldsweat",2202,"LIMITLESS Gold Edition Sweatshirt, Gold Embroidered Unisex Crewneck, Heavyweight Minimalist Sweatshirt, Luxury Gift",
 "LIMITLESS GOLD EDITION. Gold embroidery on a heavyweight crewneck with a soft interior.", sw, hwho,
 sb+["limitless","gold embroidery","luxury sweatshirt","cozy sweatshirt","mindset gift","black gold sweater"]))
# hats (25), tote (190)
L.append(item("hat",25,"MANIFESTOR Embroidered Hat, Structured Five Panel Cap, Minimalist Logo Hat, Spiritual Gift for Him or Her",
 "MANIFESTOR IDENTITY HAT. A high-profile, five-panel cap with a firm front panel, flat visor and breathable mesh back.",
 "- 60% cotton, 40% polyester\n- One size fits most, adjustable", "- Everyday wear\n- Manifestation and Human Design fans\n- A small, easy gift",
 ["manifestor","embroidered hat","logo hat","five panel cap","snapback hat","minimalist hat","unisex hat","spiritual gift","gift for him","gift for her","human design","streetwear hat","flat brim hat"]))
L.append(item("trucker",25,"CREATOR Gold Embroidered Trucker Hat, Richardson 112 Style Cap, Minimalist Snapback, Gift for Creators and Entrepreneurs",
 "CREATOR GOLD EDITION TRUCKER HAT. Gold embroidery on a structured Richardson 112 frame.",
 "- Structured 6-panel, mid-profile\n- Pre-curved contrast-stitched visor\n- Polyester mesh back, adjustable snapback\n- One size fits most", "- Everyday wear and travel\n- Creators, founders and makers\n- A small, easy gift",
 ["trucker hat","richardson 112","creator hat","gold embroidery","snapback hat","embroidered hat","mesh back cap","entrepreneur gift","gift for him","gift for her","minimalist hat","unisex hat","creator gift"]))
L.append(item("tote",190,"CREATOR Gold Edition Organic Cotton Tote Bag, Black Canvas Tote with Gold Print, Minimalist Everyday Bag, Gift for Creators",
 "CREATOR GOLD EDITION TOTE. A structured organic cotton twill tote with a gold CREATOR mark.",
 "- 100% certified organic cotton twill, 8 oz\n- 20\" x 14\" x 5\"\n- Holds about 6 gallons, up to 30 lb", "- Work, market days and travel\n- Creators, founders and makers\n- A useful everyday gift",
 ["tote bag","organic tote","canvas tote","black tote bag","gold print tote","minimalist tote","creator gift","entrepreneur gift","gift for her","everyday bag","market bag","work tote","book bag"]))
json.dump(L, open("/home/claude/etsy/listings.json","w"))
print(len(L))
