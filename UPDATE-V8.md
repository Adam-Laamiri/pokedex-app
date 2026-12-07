# CardDex V8 — update your existing Netlify deployment

This is an incremental beta, not a second app. Keep your existing GitHub repository, Netlify project, Supabase project, three ElevenLabs voice IDs and API key. No paid service is created by this update.

## 1. Update code and continue your scanner tests

1. Extract the update ZIP. It contains a `carddex-studio` folder with changed and new files only. Copy the **contents** into the root of your existing V7 repository, where `package.json` lives. Merge folders and overwrite matching files. Do not copy the parent folder into the repository. Do not delete `.git` or your private `.env`. Existing `www/assets/reference-index.json` and voice configuration are intentionally not overwritten by the patch.
2. In IntelliJ terminal, run:

```powershell
npm test
git status
git add .
git diff --cached --stat
git commit -m "CardDex V8 recognition and membership update"
git push
```

If you use the complete ZIP instead, copy its contents carefully: it includes the original small reference data and empty starter full index, so preserve your own index and owner-specific configuration first. Never commit secrets, user photos or private reports.

3. Netlify redeploys from your existing branch. Reopen CardDex on your phone. If the previous version is still shown, reload the browser, close/reopen the installed app, and verify Settings says V8. The service worker shell has a new version. Do not clear site data unless necessary: it removes local collections/reports.
4. Open Settings → Voice & language → Narration speed (default 0.85×, 0.70–1.20×). Replay a voice or scan a card. Audio playback is slowed locally without consuming extra provider credits for the same recording. Automatic narration uses pitch-preserving waveform overlap/add when Web Audio is unlocked; browser audio with preserved pitch is the fallback. Actual iPhone playback and subjective quality still need checking.

The V7 shared voice endpoint continues to work before you activate accounts. Your existing configured `TTS_DAILY_LIMIT` and `TTS_MONTHLY_CHAR_LIMIT` remain in force. Do not increase the monthly budget beyond the provider allowance. Existing cache entries on the same device may be replayed without a new server request.

## 2. Enable automatic central bug reports and review-based learning

In Supabase SQL Editor, run `backend/v8-migration.sql` (not the old schema). It is additive to the existing V7 database and does not delete prior reports or quota history. It replaces the existing global budget function with a compatible version. The migration is not live-tested in the development container. Use a Supabase backup or test project for critical data before migration.

Set these Netlify environment variables (Functions scope, production context):

```
CARDDEX_REVIEW_INDEX=true
CARDDEX_PUBLIC_REPORTS=true
```

The second flag permits unauthenticated beta report uploads from the same origin, with a global daily quota of 200; it is for closed beta use, not strong identity-based abuse prevention. Alternatively keep it false and enable accounts in step 3. If you have not created an admin secret, generate one with `node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"` and store it as secret `ADMIN_ACCESS_TOKEN` in Netlify. Never put this in the client or GitHub.

Redeploy. On the phone, scan a card, tap Report incorrect scan (also available after an inconclusive scan), select the correct printing, compare both photos, consent and submit. No endpoint or token entry in Settings. Failed uploads remain local and can be retried under Settings → Send pending reports.

Open `https://YOUR-SITE.netlify.app/admin.html`, authenticate with your admin token, review a report, and verify the exact edition and image rights. Approve it. If you activate its exemplar, the next online reference-index refresh (about 2 minutes) can retrieve that vector as an additional candidate. Only the compact reference vector, language and card ID are returned publicly, not the photograph or notes. Rejection or returning to pending removes the vector from subsequent refreshes. The candidate must still pass visual/text verification against canonical catalogue data; this is reference retrieval, **not automatic neural-network retraining**. Use `tools/learn_reports.py` and an independent held-out set before releasing large trained index changes. The owner dashboard can show account, report, cache and TTS budget counters. Old approved reports can be re-approved to generate a vector.

## 3. Turn on individual allowances

In Supabase → Authentication, enable email/password sign-in, keep email confirmation enabled, and set Site URL to your exact production Netlify HTTPS URL. Add that same URL to allowed redirects. Default Supabase mail delivery may be restricted; configure SMTP for real public signups. The app supports signup, login, refresh and logout; self-service password reset/account deletion UI is not included yet. Handle those through owner support for closed beta.

Get the Supabase legacy anon key (NOT the service role key) from Project Settings → API Keys and add these Netlify variables:

```
SUPABASE_ANON_KEY=YOUR_LEGACY_ANON_KEY
CARDDEX_V8_ACCOUNTS=true
CARDDEX_PUBLIC_REPORTS=false
```

Redeploy. Go to Settings → Account & membership → Create account, confirm the email if needed, then sign in. Existing Supabase server credentials and ElevenLabs IDs remain untouched. Account identity is validated by Supabase, with Secure HttpOnly cookies for this same-origin HTTPS PWA. Native Capacitor cookie/auth/billing flows are not verified; test the deployed PWA first.

- Free: 100 server narration requests per account each UTC calendar week (Monday reset).
- Plus: 100 server narration requests per account each UTC day (midnight reset).
- A previously cached recording on the device can be replayed without another allowance debit. Server-shared audio cache hits count as a narration request but do not consume additional provider credits. Exact text, voice ID, profile and language form the cache key; changing the market price may create a new audio entry. Cache is bounded/evicted; it is not an unlimited archive.
- Global daily new-generation and monthly character caps still protect your budget, so a personal allowance is a maximum, not a guaranteed number of new generations. Provider failures can consume a reservation; counters intentionally fail closed. Keep your provider credit limit enabled. V8 supports higher owner-set caps after migration but does not raise yours automatically.
- Sign-in is only required for new hosted voice requests and central reports in account mode. Card scanning and local collections remain available without an account.

To test the paid allowance without charging anyone, create a test user, copy their UUID from Supabase Authentication → Users, then in SQL Editor run (replace UUID):

```sql
insert into public.carddex_entitlements(user_id,manual_plus)
values ('YOUR-TEST-USER-UUID',true)
on conflict(user_id) do update set manual_plus=true;
```

To revert, update `manual_plus=false` for that same user ID. `backend/v8-smoke.sql` is an optional rollback-only database test for the newest test user. Run it in an isolated test project or during private testing; it uses synthetic cache data in a rolled-back transaction. It tests limits without making a voice request or charge.

## 4. Optional: Stripe test-mode subscription integration

The subscription price is **not decided**. V8 does not activate billing automatically or charge anyone. Use a Stripe test/sandbox account first. Create a monthly recurring price in SEK at your chosen price. Enable the Stripe customer portal (including cancellation). Create a webhook endpoint at `https://YOUR-SITE.netlify.app/.netlify/functions/stripe-webhook` listening to `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`.

Add these environment variables, keeping the secret key and webhook secret server-side:

```
CARDDEX_BILLING=true
CARDDEX_SITE_URL=https://YOUR-SITE.netlify.app
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PRICE_ID=price_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

Redeploy, sign in, tap Upgrade to Plus and use Stripe's official test payment details. Verify the signed webhook updates the user entitlement, then test cancellation in the customer portal and downgrade. Test webhooks, renewals, failures, duplicate checkout, privacy, taxes, and refunds before offering a live subscription. Live Stripe keys are blocked unless `CARDDEX_ALLOW_LIVE_BILLING=true` is explicitly set. Do not enable that during beta. App Store and Play Store digital subscription rules may require native in-app purchase rather than web checkout; no store billing is included or claimed. A real subscription launch also needs terms, privacy, cancellation policy, tax and pricing review.

## 5. Build the comprehensive visual index (owner, optional but important)

The container cannot reach TCGdex and no bulk image rights have been established. V8 therefore **does not contain thousands of precomputed reference vectors**. It does fetch the live full catalogue list for dictionary correction and candidate ranking; it also compares candidate artwork. The supplied V7 small photo index remains, and verified corrections can expand the online index. The full offline visual catalogue remains the critical gap if OCR produces no useful evidence.

Once you have confirmed rights to use the reference images and generated descriptors, use the included GitHub Actions workflow `Build authorized reference index`. Start with 500 English cards. Enter `rights_confirmed=true`, language `en`, and limit 500 (0 means all; large runs may time out or hit quotas). Download the resulting `reference-candidate` artifact; inspect `failed-en.json`, and independently test accuracy before copying the candidate `reference-index.json` into `www/assets/reference-index.json` and committing it. For Japanese, repeat after committing the English index to merge the two languages. Alternatively use the existing Python tools on your own PC. The workflow never automatically overwrites or deploys the index; it needs your authorization and review. For a large catalogue, consider sharding and measuring mobile memory/performance.

## 6. Test V8 on your iPhone

Try 20–50 different real cards, including Pawmi, Cacturne, Trainer and Energy, holographic, Japanese, and near-identical editions. Hold still until “Photo captured”; then move the card away. Check the focus guidance, image sharpness, correct edition, correct value, voice speed, settings persistence, no duplicate generation on replay, and central report delivery. On a failed scan, open Recognition diagnostics and copy the raw OCR, corrected name candidates, capture sharpness, collector number, catalogue count and candidate scores. Don't submit unrelated personal data. Keep track of correct, incorrect and abstained scans separately; never count a suggestion as an automatic success.

Read `TEST-REPORT.md` for the exact test scope. This is not a verified production/store release. The important live blockers are full reference data, real physical iPhone accuracy, migration and signup testing, real Stripe sandbox verification and native builds.
