# CardDex V9 — recognition-only update

**Keep your existing V8 repository and hosting.** This patch changes the scanner and its tests/tools; it does not change CSS, voice code, accounts, billing, Supabase migrations, Netlify configuration, or any secret. It does not contain downloaded TCGdex images or model weights. Existing settings migrate once to AI enabled. If a user explicitly turns AI off after updating, that preference remains.

## Install

Copy the contents of the patch's `carddex-studio` folder into your existing repository root (the folder containing `package.json`). Overwrite matching files but preserve `.git`, `.env`, the existing reference-index.json and any previously generated reference data. In IntelliJ:

```powershell
npm test
git add .
git status
git commit -m "CardDex V9 visual recognition"
git push
```

Netlify should redeploy. Check Settings shows V9. No changes to the existing ElevenLabs or Supabase keys, and no new service charges are introduced by this recognition code. A full catalogue build can use GitHub Actions minutes and bandwidth: check your allowance first. Model inference runs in the browser, not a billed per-scan AI endpoint. First use may need extra time to download the MobileNet model from its public hosting.

## Critical: populate the neural index

V8's complete catalogue reference index is empty, and the development environment cannot access TCGdex's live API or download MobileNet. This update adds catalogue-wide neural retrieval but **cannot perform catalogue-wide retrieval until you build and deploy that index**. Candidate-specific neural comparison and the new local image comparison still run without the index (provided the model and reference images are reachable). Confirm the rights to use the source card images and derived data for your use before bulk downloading/indexing/training. Publicly accessible images are not automatically licensed for commercial use. TCGdex has missing images/sets and edition/variant information may be incomplete.

1. In GitHub, open your CardDex repository → Actions → **Build CardDex V9 neural index** → Run workflow (main).
2. Start with language `en`, limit `500`, train_sample `400`. Check `rights_confirmed` only after you verify permission. This first run validates the process, not full catalogue coverage. Do not select `0` until this succeeds and you've checked runtime/allowance. `0` requests all available images for that language; a large job may time out. You can run `ja` separately later. No automatic deployment or paid training service is used.
3. Open the completed run and download `carddex-v9-vision-candidate-en` from Artifacts. Extract it. Inspect `training-en.json` and `failed-*.json` (inside the candidate folders). The training report is based on synthetic image variations, not photos taken on phones.
4. Copy **the generated `vision-index/en` folder** into `www/assets/vision-index/`, so the resulting path is `www/assets/vision-index/en/manifest.json` plus `part-0000.json`, etc. The generated index is sharded. Do not copy raw reference photos or private reports into the repo. You may also copy the generated `reference-index.json` into `www/assets/reference-index.json` after reviewing it (it merges your existing legacy vectors). Keep Japanese index folders separate. Only publish data you have rights to use.
5. Commit those generated files and push. Netlify redeploys. The app loads the index automatically; no URL or key needs to be entered. A 500-card trial is incomplete; repeat for a substantially larger or full catalogue after validation. The app reports the actual indexed count in Recognition diagnostics. Large indexes need mobile memory and download testing.

The builder uses the same MobileNet V2 alpha 1.0 embedding pipeline as the browser. It saves quantized embeddings, not image files. It optionally trains a small positive per-channel metric using simulated illumination, glare, blur and rotation. Train and validation card IDs are disjoint, and the metric is retained only if it improves held-out synthetic retrieval. **This is metric learning, not full neural-network backbone fine-tuning.** No new trained neural weights or metric on real TCGdex data are shipped. No performance guarantee is implied by synthetic validation. If the builder fails before writing an index, inspect the Actions log; do not deploy an empty candidate.

## Verify the 80% target

Use at least 50–100 different real cards, including duplicate artwork from different sets, foil, reverse holo, non-foil, Japanese if relevant, older and new prints. Use photos never supplied as reference/training images. Label the actual TCGdex ID (set + local ID) and language before scanning. Count each first automatic scan as correct exact ID, wrong ID, or abstention/timeout/no capture. **Accuracy = correct exact IDs / all attempts**, not correct / accepted results. A wrong set is a failure even if the species is correct. A foil variant with no visible distinguishing feature cannot be guaranteed from one image; the price variant remains user-confirmed. Report variant accuracy separately where labels exist. Set a minimum of 80% before launch, and also track false positives separately. Keep the approved user correction workflow enabled (if previously activated), but don't use the benchmark photos for training until after measuring.

Optional end-to-end photo benchmark (no voice requests, no report uploads): install `playwright`, run `python -m playwright install chromium`, then create a private JSON manifest e.g. `[{"image":"photo1.jpg","id":"base1-58","language":"en"}]` (use real correct IDs for your photos) and run:

```powershell
python tests/benchmark_v9.py --url https://YOUR-SITE.netlify.app --manifest private-reference/benchmark.json
```

The output `private-benchmark-v9.json` is ignored by Git. This is a photo-upload benchmark on Chromium, not a physical iPhone live-camera benchmark. It hasn't been run against the live service in this environment. It counts failed captures/timeouts in the denominator. The first run may take time due to downloads. If scanning fails, copy Recognition diagnostics (raw OCR, visual similarities, actual index count, candidate IDs, capture details). Avoid sharing personal information. The two independent Tauros photos used locally remain a small diagnostic sample, not a launch benchmark.
