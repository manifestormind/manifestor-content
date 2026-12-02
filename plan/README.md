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
      "type": "reel",                  // instagram: reel|image ; facebook: video|photo ; youtube: short ; pinterest: pin
      "media_url": "https://manifestormind.github.io/manifestor-content/media/video/2026-12-05-am-01.mp4",
      "cover_url": "",                 // optional (reel cover / video thumbnail)
      "title": "",                     // youtube + pinterest
      "caption": "",                   // instagram/facebook caption, youtube description, pinterest description
      "tags": "",                      // youtube tags, comma separated
      "link": "https://manifestormind.com/products/...?utm_source=pinterest&utm_medium=social&utm_campaign=...&utm_content=2026-12-05-am-01",
      "board_id": ""                   // pinterest board id
    }
  ]
}
```
Rules: media must be public HTTPS (GitHub Pages), video < 5 MB (Make Free file limit), US English, content-rules.md in manifestor-ops.
Accounts: ONLY Facebook Page "Manifestor Mind", Instagram @manifestor_mind, YouTube Manifestor Mind, Pinterest manifestormind. Never personal profiles.
