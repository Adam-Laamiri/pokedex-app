# V9 recognition test report

## Scope
- 52 Node unit tests passed (42 prior tests, 10 new recognition tests): image-first shortlist, OCR-independent retrieval, exact-set differentiation, unknown/ambiguous handling, quantization, metric weighting, deduplication and guarded image-only acceptance.
- Offline Chromium integration: camera flow, UI and voice integration passed. External OCR/model/API/voice responses are mocked in these suites, not verified live.
- Python metric trainer exercised on synthetic numeric vectors: 60 training cards and 20 separate validation cards, 40 validation queries. Baseline and learned top-1 both 100% in this artificial fixture, so no metric was selected. This verifies the training-selection code path, not real card recognition.
- Python builder and benchmark scripts syntax-checked; live model download and catalogue build not executed (DNS/network inaccessible).
- Private-photo diagnostic using actual perspective correction and local pixel similarity: 10/11 first-ranked labels, of which nine were identical reference photos, and 1/2 unseen views of Tauros. V8-style fine descriptor comparator ranked neither held-out view correctly in this specific test; V9 multiscale aligned comparator ranked the rotated view correctly. The keyboard scene still has an incorrect crop and fails. This is not end-to-end scanning, neural retrieval, full catalogue verification or statistically meaningful accuracy. No photos or new reference descriptors from the private diagnostic were published in the patch.

## Limitations
The full visual dataset is not populated; a live model/corpus is needed to run the new workflow. The optional metric is not a backbone fine-tune. Physical iPhone exact edition accuracy is unknown; 80% is a target, not achieved evidence. Real API/CDN connectivity, full-catalogue mobile memory, performance and availability, near-identical variant differentiation, and the full independent benchmark are unverified. No backend, voice, CSS, subscription or database changes were made.
