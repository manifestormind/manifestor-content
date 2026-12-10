# Posting plan (read by Make scenario "A – Publisher")

One file per publishing slot: `plan/YYYY-MM-DD-am.json` and `plan/YYYY-MM-DD-pm.json`
(date and slot in America/New_York time; am run ≈ 8:00 AM ET, pm run ≈ 6:00 PM ET).
A missing file = nothing to publish in that slot (scenario stops, ~1 credit).

## Format
```json
{
  "date": "2026-12-05",
  "slot": "am",
  "posts": [
    {
      "id": "2026-12-05-am-01",
      "channel": "instagram",          // instagram | facebook | youtube | pinterest
      "type": "reel",                  // instagram: reel | image ; facebook: reel | image ; youtube: short ; pinterest: pin (only types with a route in Make scenario A; image = JPEG 1080x1350, routes live since 12/04/2026)
      "media_url": "https://manifestormind.github.io/manifestor-content/media/video/2026-12-05-am-01.mp4",
      "cover_url": "",                 // optional (reel cover / video thumbnail)
      "title": "",                     // youtube + pinterest
      "caption": "",                   // instagram/facebook caption, youtube description, pinterest description
      "tags": "",                      // youtube tags, comma separated
      "link": "https://manifestormind.com/products/...?utm_source=pinterest&utm_medium=social&utm_campaign=...&utm_content=2026-12-05-am-01",
      "board_id": "",                  // pinterest board id
      "alt_text": "",                  // pinterest alt text (<=500), describe the image
      "synthetic": "false"             // "true" only if realistic AI people/voices (YouTube disclosure)
    }
  ]
}
```
Limits (enforced in Make too): YouTube title <=100, Pinterest title <=100, description <=800. Tags: comma separated.
Videos: 9:16 MP4 H.264/AAC, 3–90 s, <5 MB. Pins: 2:3 (1000x1500) PNG/JPG.
Media hosting: published from a history-less branch (force-pushed per batch) to keep the repo small; old media removed after publishing.
Rules: media must be public HTTPS (GitHub Pages), video < 5 MB (Make Free file limit), US English, content-rules.md in manifestor-ops.
Accounts: ONLY Facebook Page "Manifestor Mind", Instagram @manifestor_mind, YouTube Manifestor Mind, Pinterest manifestormind. Never personal profiles.


## Classic posts (added 12/04/2026)
- instagram `image` and facebook `image`: media_url = public JPEG, 1080x1350 (4:5), max 8 MB. caption = full caption.
- No carousel route yet.


CAROUSEL (12/10/2026, Instagram + Facebook via Zernio): `"type": "carousel"`, `"media_urls": [up to 10 image URLs in order]`, `"media_url"` = first slide (cover). 1080x1350 JPEG each.
