# CardDex V7 — verification report

Tests executed for this update:
- Node tests: 32/32 passed, including V6 regressions; ordinary user voice settings contain no endpoint; three fixed profiles; local engine readiness checks; anonymous hosted beta voice routing with mocked quota/provider; budget rejection before provider call; client requests only the app-owned endpoint; stale URL/token ignored; cache reuse; user-friendly errors.
- Isolated Chromium UI smoke: passed, using mocked card data. Demo, collection, pricing, languages and mobile widths preserved.
- Browser voice flow: passed. Three profiles, English and Swedish, playback completion of a valid synthetic WAV fixture, in-session cache reuse, service failure handling, automatic demo narration and no user configuration. This validates client audio decoding and integration, not the quality of a neural voice. No synthetic tone is shipped as a voice.
- Browser scanner flow: passed with a simulated camera, controlled OCR and API responses. Frozen capture, retry, correction and navigation unchanged.
- Python voice validation/DSP: 5/5 passed using a synthetic waveform.
- JavaScript syntax checks passed.
- Real local HTTP proxy test passed with a simulated loopback engine returning a fixture WAV; no manual endpoint or token required. Automatic startup of an installed real neural engine remains unverified.

Live Netlify/Supabase/provider activation, SQL budget migration against a real database, licensed voice IDs, model downloads, actual speech inference, physical iPhone/Android camera and playback, and native builds have not been tested. The publisher must activate and audition voices before giving testers a working speech-enabled app. No paid service activated. Persistent Cache API is implemented; the offline browser fixture tests in-session reuse, not persistence across a device restart.

Reproduce: `npm test`; `python tests/browser_isolated.py`; `python tests/browser_flow.py`; `python tests/browser_voice.py`; `python tests/test_voice_local.py`. Browser tests need Playwright/Chromium. See prior V6 report below for inherited recognition limitations.

# CardDex V6 — verification report

- Node automated tests: 28/28 passing.
- Python local voice validation and DSP: 5/5 passing (synthetic waveform, not neural speech).
- Browser flow: simulated camera video and controlled API/OCR responses. Auto capture, camera stops before recognition completes, uncertain result retains frozen photo, retry uses saved photo with camera off, correction consent/report storage and subsequent navigation passed.
- Isolated browser UI: demo, search fixture, SEK, collection, language and exactly three voice options passed. Device voice not used.
- Photo probe: 11 supplied photos, nine used as seed descriptors, two independent Tauros holdouts. Correct card ranked first on 10/11, including 1/2 holdouts. Strict image-only threshold accepted 5/11, all seed photos, no wrong acceptance in this small sample. Keyboard-background holdout incorrectly ranked Mewtwo first but was rejected. Japanese Magikarp ranked first at low confidence and was rejected. These are visual-ranking tests, NOT end-to-end accuracy. No real OCR, API lookup, foil identification or live prices tested on these photos. No original photos distributed.
- Python voice source compilation passed. Missing reference error checked. No model weights or authorized voice samples available; actual neural WAV generation, quality, dependencies and Swedish adapter remain unverified.
- Mobile device camera, actual network APIs, central report server, external voice server, native packaging/signing and store submission not tested. No paid service activated.

Reproduce: `npm test`; `python tests/test_voice_local.py`; install Playwright + Chromium for `tests/browser_flow.py` and `tests/browser_isolated.py`. Photo probe requires the original supplied photographs; they are not in the zip. For live tests try cards not represented in the seed index, move away immediately after capture, retry on uncertain results, verify correct print/foil against provider, and measure latency. Test on iPhone Safari HTTPS and Android before field beta. Never treat ranking as a verified market value.
