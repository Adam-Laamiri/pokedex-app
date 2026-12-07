# CardDex V10 — HP and collector-number recognition

This update is applied to an existing V9 installation. It preserves the approved anime UI, existing audio, membership, report and pricing services, GitHub history and Netlify environment variables.

## Install

1. Extract the update ZIP. Copy the contents of `carddex-studio/` into the existing V9 project (replace matching files, never delete `.git` or `.env`).
2. From the existing project root run `npm test`, `git add .`, `git status`, `git commit -m "CardDex V10 numeric recognition"`, `git push`.
3. Wait for Netlify's deployment to complete. Reopen CardDex from Safari, go to Settings and check that the footer says V10. The service worker has a new cache version. If the installed PWA is still old, close it and reopen the same URL in Safari. Avoid clearing website data without exporting the collection and local reports first.

## Local recognition (no extra setup or cost)

- Straight-line refinement of card boundaries and a small border margin so HP and collector numbers are less likely to be clipped.
- Separate OCR for HP and collector numbers, multiple crops, polarity/contrast processing, character-component grouping and trained glyph inference.
- The glyph MLP is bundled (`www/assets/digit-model-v10.json`); the training script is included. It is not a full card classifier. Training used synthetic glyphs only. No font files or raw private test photographs are included.
- Candidate evidence is compared against same-name TCGdex records. Conflicting OCR is not automatically a confirmed number. An agreed exact pair may be confirmed from a unique catalogue ID when independent readings agree and no contradicting visual/HP evidence exists. Card profile HP and number are sourced from the confirmed card record, not invented from missing text.
- Earlier V9 neural index and MobileNet remain unchanged. V10 does not populate that catalogue-wide index.
- Manual retry accepts standalone promo/collector numbers as well as `037/103`.

The local engine still has serious limitations on small collector print and reflective cards. See TEST-REPORT-V10.md. If the catalogue cannot confirm a card, no market value should be attributed to an unverified printing.

## Optional enhanced AI (recommended for testing hard cards)

A separate cloud image-reading fallback is implemented, but **disabled by default**. It is not part of the ElevenLabs subscription or ChatGPT plan and is not needed for local recognition. No API credentials, paid requests or new services were activated during development. It requires a one-time publisher setup:

1. In the existing Supabase SQL Editor run `backend/v10-vision.sql` (requires the original V7 `beta_quota` table). This only adds a separate quota function, not a new project or voice limits.
2. Create a restricted API key in an OpenAI API project at https://platform.openai.com/api-keys. Check billing and the current model prices first. Keep the key server-side. Do not send it to ChatGPT or commit it to GitHub. Use a project with an appropriate budget/usage controls; a provider budget alert is not necessarily a hard spending cap.
3. In the existing Netlify project add these environment variables, scoped to Functions if available:

   - `OPENAI_VISION_API_KEY`: your API key (secret)
   - `VISION_PUBLIC_BETA`: `true`
   - `VISION_DAILY_LIMIT`: `30`
   - `VISION_MONTHLY_LIMIT`: `300`

   The limits are shared across this deployment, independent of voice limits, and fail closed if Supabase is unavailable. The endpoint permits public beta use when enabled; same-origin checks are not authentication. Keep the beta private or restrict access to your test group and monitor usage. Limit settings are capped at 100/day and 1000/month.
4. Redeploy. Open CardDex, go to Settings > Recognition & privacy, enable **Enhanced AI reading when local scan is uncertain**. The switch is only shown when the server is configured. This is the user's explicit opt-in to sending cropped card photos; it can be disabled at any time. No user enters a server URL or API key.
5. Scan a card. If local fields are missing or a number is rejected during catalogue validation, the app may send one cropped photo to the server for enhanced reading. The OpenAI API receives a fixed instruction to transcribe only visible fields, uses `gpt-4.1-mini`, requests structured JSON, and disables response storage (`store:false`). Provider abuse-monitoring retention may still apply. The model's output is evidence, not an authoritative card record. Conflicts are kept uncertain and checked against TCGdex.
6. To disable the hosted service set `VISION_PUBLIC_BETA=false` and redeploy. Local recognition and voices remain available.

Official API documentation: https://developers.openai.com/api/docs/guides/images-vision ; https://developers.openai.com/api/docs/guides/structured-outputs ; TCGdex card schema: https://tcgdex.dev/reference/card

## Test order

Try Pawmi, Tauros, Miraidon, Eevee, Lycanroc, Jirachi ex and the 30th-anniversary Pikachu. Check exact collector number and HP, not merely the correct Pokémon name. Try several previously unseen cards. Report the exact printed collector number and captured photo when it fails. Keep a test set that was not used as reference/training data. The optional hosted provider has only been tested with simulated API responses here and requires real end-to-end testing before launch.
