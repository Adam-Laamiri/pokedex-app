# CardDex V11 — verification speed update

Merge the contents of `carddex-studio` into your existing V10 checkout; preserve `.git` and local secrets. Run `npm test`, stage the updated files, commit and push. Netlify will redeploy. No SQL migrations, credentials, subscriptions or voice configuration changes are required. The service worker shell has a new cache version. Close/reopen the installed PWA after deployment; refresh in Safari if necessary.

## Recognition changes
- Preload the existing MobileNet model during camera use. No new paid service.
- When a complete catalogue, a unique exact name + repeated full collector-number evidence, matching HP, strong full-image and neural scores, and no known close rival support a printing, verify that printing and up to four credible indexed rivals first. Fetch their detail records in parallel with image verification. All other cases use the original full 48-card visual shortlist and edition logic, including the same ambiguity thresholds.
- Cache up to 96 reference-image feature records per running page, including neural embeddings; cache query descriptors for the same captured image. This avoids repeat downloads/inference when a narrow comparison falls back or another scan compares the same cards. Cache is in-memory, not permanent storage.
- Reference image and full-detail requests use six concurrent workers instead of three and four respectively. This is a network-concurrency adjustment; actual speed depends on the device and connection.
- Store `verificationMs` and `fastEdition` (if applicable) in recognition diagnostics.

## Tests performed
- `npm test`: 71/71 passed.
- `python tests/browser_flow.py`: passed (camera video fixture, OCR/reference/network test doubles).
- `python tests/browser_isolated.py`: passed (fixture UI, search and mobile layout).
- `python tests/browser_voice.py`: passed (fixture audio; no actual ElevenLabs requests).
- `python tests/browser_visual_speed.py`: passed (real canvas descriptor comparison, synthetic reference artwork and mocked model/downloads). Six reference loads first pass and zero on second pass; identical scores and equivalence to previous pixel comparison.
- Unit tests cover unique full collector numbers, incomplete catalogues, near-identical editions, conflicting OCR/cloud fields, weak images, missing neural data and visual rivals. A synthetic example narrows 48 same-name candidates to one.

No live TCGdex requests, physical iPhone timing or actual MobileNet runtime tests were performed. The fast lane is intentionally conservative and may not trigger on scans with partial numbers. The complete comparison remains potentially slow on cold startup, weak network or large candidate sets. The update does not claim unchanged production accuracy or a measured speed improvement on mobile. Compare elapsed times and correct printing IDs on identical cards before and after deployment.
