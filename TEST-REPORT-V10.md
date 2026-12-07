# V10 verification

- `npm test`: 65/65 passed (V3–V10 regression tests, including parser, catalogue disambiguation, model loading/inference, consent, quota-before-provider, mock API and endpoint-disabled behavior).
- `tests/browser_flow.py`: passed, simulated video stream, geometry, OCR/card-API test doubles, camera closure before analysis completes, saved-image retry and report workflow.
- `tests/browser_isolated.py`: passed, fixture catalogue, mobile layout, demo, settings, collection and SEK display.
- `tests/browser_voice.py`: passed, fixture WAV decoding/cache and voice profile regression (not a live neural voice call).
- `tests/browser_smoke.py`: direct localhost navigation blocked by the test environment (`ERR_BLOCKED_BY_ADMINISTRATOR`), so the isolated browser suite was used instead.
- Digit MLP trained using 10,800 synthetic glyph images; 1,800 glyphs from separate font files held out for testing; final 76.5% isolated-glyph classification accuracy across 12 classes (0–9, slash, reject). This is not a real-card accuracy metric.
- Complete real-photo field test: rectified images from 11 supplied photographs, browser JS crop/segmentation and neural inference, native Tesseract 5.5 English data instead of browser WASM. Two known upside-down inputs were turned upright manually for this field-only test. No photographs were used in glyph training. Header-name OCR, live card catalogue, automatic orientation, live phone camera, and whole-card exact ID were not measured. The complete run used the refined rectified images; a second run from the original photos using the bundled harness was interrupted after nine, with identical results on those nine.

| Photograph | Printed HP | Read HP | Printed collector | Raw read before catalogue |
|---|---:|---:|---|---|
| Pawmi | 60 | 60 | 037/103 | None (numerator 37 repeated in conflicting alternatives) |
| Tauros flat | 130 | 130 | 077/103 | 077/103 |
| Miraidon | 120 | 120 | 042/103 | 042/103 |
| Tauros rotated | 130 | 130 | 077/103 | 077/103 |
| Tauros keyboard | 130 | None | 077/103 | None (incorrect crop) |
| Pikachu | 50 | 50 | 031/128 | 9/30 (separate anniversary marking, not primary collector number) |
| Mewtwo | 130 | 130 | 104 | None |
| Lycanroc | 130 | None | 138/128 | None |
| Jirachi ex | 160 | 160 | 102/128 | 102/128 |
| Eevee | 70 | 70 | 116/128 | None (116/128 and 176/128 alternatives) |
| Japanese Magikarp | 30 | None | 165/108 | None |

Totals: HP 8/11, exact primary collector number 4/11, both 4/11. No wrong HP accepted in this sample; one wrong raw collector marking accepted before catalogue validation. Tests with fixture TCGdex records verify the catalogue rejects incompatible alternate markings and resolves unique supported alternatives; this has not been evaluated against a real full catalogue. The optional cloud provider was mocked, not called live. These results do not meet the earlier 80% target. No production accuracy claim is made.

Reproduce the numeric sample with `python tests/field_photos_v10.py /path/to/private/photos` (Python Playwright, Chromium, native Tesseract). The private photographs are not distributed. Reproduce synthetic digit training with `python tools/train-digits-v10.py` on a Linux system with suitable fonts or pass a font directory. The supplied model is already trained; normal deployment does not require Python or training.
