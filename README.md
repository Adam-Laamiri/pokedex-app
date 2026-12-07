# CardDex — V8 Anime Edition

**Start here: [UPDATE-V8.md](UPDATE-V8.md).** The following V7 reference documentation is retained for existing voice/local-engine setup, but V8 migration, reports, accounts and billing instructions take precedence.

# CardDex — V7 Anime Edition · managed-voice beta

New mobile-first interface based on the approved blue anime mockup: home, continuous camera scanner, holographic identification, card profile, collection, market lookup, database, settings and corrections. Independent anime-inspired trading-card companion; not an official Pokémon product. This package is a **testable beta source project**, not a signed store release. No subscriptions, payment or account are required for the basic PWA. No live external service credentials are included.

## Start on Windows

1. Extract the entire ZIP into a new folder. Open the extracted `carddex-studio` directory in IntelliJ, not the Java `src` directory.
2. Open Terminal in the folder containing `package.json`. Run `npm start` (Node.js 22+). No install needed for the static web app.
3. Visit `http://localhost:8083`. Try demo works without external card data; its illustrated sample is explicitly marked as a demo, not a real print. Real scans require internet access for the OCR library and card catalogue.
4. On your phone: drag the **www** folder onto https://app.netlify.com/drop, open the assigned HTTPS link in Safari or Chrome. In Safari use Share → Add to Home Screen. When updating a previous deploy, deploy the new folder to the same site, refresh the PWA; if it is stuck on an earlier version, remove/reinstall the PWA or clear site data. Export old collection before clearing. The service worker has a new version.

The drag/drop method hosts only the static PWA: it does **not** deploy server functions. Do not expect central reports or premium voice from a static deployment alone. For plug-and-play voice for phone testers, follow [OWNER-VOICE-SETUP.md](OWNER-VOICE-SETUP.md) once as the publisher, then share the ordinary app link. Users never enter a voice URL or API key.

## How to scan

- Open camera and show one card in good light. The engine looks for four card corners, checks stability, captures and freezes a photo, stops the camera, rectifies the card and analyzes the frozen image using targeted OCR and visual comparison. Missing OCR fields need not prevent confirmation when sufficient independent evidence agrees; contradictions and ambiguity still prevent confirmation. Retry analyzes the saved photo without opening the camera. No button is required on a confident scan. Use manual capture or search when needed.
- If the system is uncertain, it should abstain. Some finishes share the same visual design; no finish-specific price is guaranteed. Camera/library loading may be slow on the first scan. The full catalogue index is not populated; a separate nine-card local seed descriptor index is included. Local-only results are explicitly unverified, with no price or collection insertion. Online catalogue verification remains necessary. English is the default card print language; Japanese card language is experimental and can be selected in Settings. Swedish and English core UI labels and narration are supported; provider content, some UI/status text and attack names remain in their original language.
- The profile includes attacks and damage, rarity, lore when available and price-source rows. Foreign values convert to SEK when the exchange rate API responds, otherwise original currencies are shown. The app abstains from stating a single SEK value when the finish cannot be resolved. These are indicative provider prices, not an appraisal or counterfeit check.
- Sound: the new two-tone chime is generated locally. System speech has been removed. Choose one of three reference-conditioned profiles (classic, rotom, kalos). The app automatically requests speech at its own `/api/tts`. See OWNER-VOICE-SETUP.md for hosted activation or voice/README.md for the optional local neural TTS installation. Local `npm start` automatically launches prepared speech engines. No speech is produced until a licensed hosted voice or authorized local reference and model are available. Browser autoplay can still block audio; tap Play entry. No original Rotom audio or licensed voice model is bundled. The demo has no real market price.
- Report incorrect scan: captured crop, selected correct reference, optional note and explicit consent. Search the catalogue if the correct print is not in the dropdown. Reports are stored in IndexedDB locally; export them from Settings. If central endpoint + beta token are set, submit to the central review queue. Pending reports can be retried. Never automatically trust a report or use one without permission.

## Optional central report and premium voice deployment

1. Create your own Supabase project. Run `backend/schema.sql` in its SQL editor. Tables have RLS enabled, no direct anonymous access. The service role must never be exposed in a browser.
2. Put this source in a private Git repository (exclude `.env`, private photos, reports, secrets and build outputs). Connect the repository to Netlify, using the included `netlify.toml` to publish `www` and deploy server functions. Alternatively use the Netlify CLI. Netlify Drop alone only deploys static files.
3. Configure server-side environment variables in Netlify: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `BETA_ACCESS_TOKEN` (random >=20 bytes). Generate a long token locally, share only with beta testers and rotate when needed. This is a shared beta access code, not user authentication.
4. For optional authenticated central reporting, set Beta access token and `https://YOUR-SITE/.netlify/functions/report` as report endpoint. Voice uses the app-owned `/api/tts` automatically and does not send the report token. No voice connection field exists in Settings. See OWNER-VOICE-SETUP.md.
5. For hosted neural voice, follow OWNER-VOICE-SETUP.md. After configuring the authorized voices, database budget RPC, provider key and appropriate quotas, the publisher explicitly enables `VOICE_PUBLIC_BETA=true`. The monthly character cap defaults to 30,000. No user token or URL is needed for voice. If the service is not activated, speech is unavailable, not replaced with the old system voices.
6. Set a separate random `ADMIN_ACCESS_TOKEN` (at least 24 characters) in Netlify. Open `https://YOUR-SITE/admin.html`, enter that owner token and review submitted crops, exact IDs and notes. Approve only verified, authorized examples. You can also use Supabase Table Editor. The owner dashboard exports approved images in batches of up to 200; it does not expose them to ordinary users. Verify the photo/reference, card ID, language, and rights. Export approved data for building a reference index. Set a retention period and delete reports from server after review; the app's local-delete button only affects the device.

Neither Netlify, Supabase nor ElevenLabs was deployed or tested with real credentials in this environment. Test end-to-end before giving the beta access code to other people. The DB is a controlled beta queue, not a fully authenticated public reporting system. Before open public use, add per-user abuse protection, a retention/deletion workflow, privacy disclosures, error monitoring and budget alarms.

## Optional visual index learning

`tools/build_reference.py` uses rights-cleared, tightly cropped card reference images and approved report photos to build a compact nearest-neighbour index. It does not need PyTorch or an external API. Install Pillow if needed (`python -m pip install Pillow`). Manifest is a JSON array with `id`, `language` (`en`/`ja`) and `image` path relative to the manifest. For reports, export JSON from Settings and write an approval file (JSON array of report UUIDs). E.g.:

```sh
python tools/build_reference.py --manifest private-manifest.json --reports private-reports.json --approved approved-ids.json
```

This produces `www/assets/reference-index.json`. Deploy after evaluating against a separate held-out set. The model learns by adding verified exemplars to a visual search index; it is **not automatic CNN retraining**. This package has a small separate seed descriptor index from nine user-provided test photos; it contains no raw user photos or full database of card artwork. Use permitted reference images, not indiscriminate marketplace scraping. Existing synthetic CNN layout model remains only an OCR-region fallback; MobileNet is optional pretrained reranking, not a custom Pokémon classifier. Never claim real-card accuracy from synthetic tests.

## Test and release

`npm test` runs automated tests without installing dependencies. `tests/browser_isolated.py` and `tests/browser_flow.py` require Python Playwright and Chromium. They exercise UI navigation, a simulated video stream, geometry, analysis, correction and abstention with controlled fixtures; they are not physical camera tests. `tests/photo_geometry.py` checks the boundary detector against your own photo folder. See TEST-REPORT.md and RELEASE.md for limits and test protocol. Capacitor wrapper configuration is included but native builds, permissions, signing, iOS WebView camera and store submission are unverified. Do not submit to stores until these gates and intellectual-property review pass.

Sources: https://tcgdex.dev/faq ; https://tcgdex.dev/errors/language-invalid ; https://frankfurter.dev/v1/ ; https://pokeapi.co/ ; https://capacitorjs.com/docs/ ; https://elevenlabs.io/docs/api-reference/text-to-speech/convert/

## V7 quick start (Swedish)

1. Extrahera ZIP-filen till en ny mapp och öppna `carddex-studio` i IntelliJ.
2. Kör `npm start` i mappen med package.json. Besök http://localhost:8083.
3. Try demo visar designen utan API. Scan Card öppnar kameran automatiskt. Card Database och Market Prices erbjuder sökning.
4. För mobiltest, ladda upp **www** till Netlify Drop (endast statisk app). Öppna HTTPS-adressen i Safari och välj Lägg till på hemskärmen. För central rapportering, admin och premiumröst, använd i stället repository-baserad Netlify-deploy och följ serverinstruktionerna ovan.
5. Betala inte för ett abonnemang innan du har testat kameran och valt en behaglig, tillåten röst. Ingen betaltjänst har startats.

## Reference catalogue and supervised learning

After confirming that you have the right to use the intended reference artwork, `python -m pip install Pillow` then `python tools/import_catalogue.py --language en --limit 200 --rights-confirmed` imports a batch of low-resolution references privately. Use `--ids` with an authorized list to target specific cards. Repeat with an appropriate limit and language; review the reported failed IDs. Compile with `python tools/build_reference.py --manifest private-reference/manifest-en.json`. This builds a compact descriptor index; it does not copy photographs into the distributed frontend. The package does not contain a populated full-card image index or any of the user's photos.

For the next learning cycle, export approved reports from admin.html. Keep the report export private, create a separate private holdout manifest of accurately labeled, tightly cropped independent photos, then run `python tools/learn_reports.py --reports approved-private-reports.json --holdout private-holdout/manifest.json`. The script merges approved exemplars, compares retrieval results before and after, refuses a candidate that increases false matches or fails to improve correct matches, and writes the index only if its check passes. This is a conservative evaluation of nearest-neighbour retrieval, not proof of end-to-end OCR or camera accuracy. Redeploy after a physical scanner regression test. Do not mix holdout photos into training.

## Design reference

The original approved mockup is included in `docs/design-reference.png`. The shipped implementation uses original vector scenery, an original electric assistant face and lightning emblem, light cyan panels and light-blue framing, rather than a copy of the exact official Rotom character or logo. Check rights and name clearance before distributing publicly. The mockup's sample card art and price were illustrative and must not be used as live data.
