# CardDex V7 — voice activation (publisher only)

**Testers do not configure a voice server, URL, API key, or access code.** The app defaults to Rotom-style, offers Classic / Rotom / Kalos-style and automatically uses its own `/api/tts`. Both English and Swedish narration use the selected profile. These are inspired original voice profiles, not bundled official character recordings. No voice model, reference WAV, or real synthesized sample is included in this archive. There is no operating-system TTS fallback.

## Choose one deployment approach

### A. Shared phone beta: hosted neural voice (recommended for mobile testing)

This is the easiest user experience. Your testers open a single CardDex link or install its PWA; they choose a voice and press Play, or scan a card. You configure the service once as the app publisher. The PC may be turned off.

1. Put the **entire** `carddex-studio` project in your private repository. Do not upload `.env`, private recordings, model weights, user photos, or keys. Connect that repository to Netlify. The included `netlify.toml` publishes `www`, deploys `netlify/functions`, and redirects `/api/tts` to the voice function. Netlify Drop of only `www` cannot deploy dynamic voice. See https://docs.netlify.com/build/functions/get-started/.
2. In your own Supabase project, run the full `backend/schema.sql` (including the new V7 `reserve_voice_budget` function). In Netlify's **server-side environment variables**, set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`. They are never put in the app.
3. Obtain three **authorized** multilingual neural voices and audition them before inviting testers. Suggested voice-design briefs: Classic — composed, warm, precise, light electronic narrator; Rotom — bright, excited, expressive, brisk but intelligible; Kalos — friendly, warm feminine narrator. Use original voices or voices you have rights to use; do not assume an anime character recording or impersonation is cleared for a public app. The existing hosted adapter uses Eleven Multilingual v2, which supports English and Swedish. The local zero-shot pipeline remains available under option B. No particular commercial provider or model is mandatory if you replace the API implementation with a compatible licensed engine.
4. Add `ELEVENLABS_API_KEY` and the six environment variables below in Netlify. If a multilingual voice ID sounds good in both languages, the same authorized ID can be used for both languages. These are placeholders, not actual credentials.

```
LICENSED_VOICE_ID_CLASSIC_EN
LICENSED_VOICE_ID_CLASSIC_SV
LICENSED_VOICE_ID_ROTOM_EN
LICENSED_VOICE_ID_ROTOM_SV
LICENSED_VOICE_ID_KALOS_EN
LICENSED_VOICE_ID_KALOS_SV
```

5. Configure `TTS_DAILY_LIMIT` (default 10 requests, cap 100) and `TTS_MONTHLY_CHAR_LIMIT` (default 30,000, cap 250,000). Choose limits compatible with your actual provider plan, disable automatic paid overages where possible, and set spending alerts. The database reserves characters and requests before contacting the provider, so simultaneous requests cannot bypass the V7 global cap. Failed provider requests conservatively count toward the cap. This limits requests/characters, not a guaranteed SEK bill. The quota may be exhausted by an abusive caller; add per-user abuse protection before public launch. No service is purchased or provisioned by this project.
6. **Only after these prerequisites**, set `VOICE_PUBLIC_BETA=true` in the server environment and redeploy. The voice endpoint then accepts ordinary beta users without a shared token or login. With this flag off, it is closed by default. The beta report endpoint retains its separate existing authentication. Do not share either API key with testers.
7. On your actual phone open the deployed URL, pick each of the three voices, press Play voice preview, test both languages, scan an independent physical card, and verify automatic narration. Try repeated playback and check the provider usage dashboard. Confirm limits, privacy and rights before inviting testers. If the voice endpoint is unavailable, the app continues to work silently and displays a short retry message, not a setup instruction.

Netlify docs: https://docs.netlify.com/build/environment-variables/overview/ ; provider language docs: https://elevenlabs.io/docs/overview/capabilities/text-to-speech .

### B. Local neural inference on your own PC

Keep your desired zero-shot reference-based pipeline. Follow **voice/README.md** to install models and dependencies into the two virtual environments and supply authorized WAVs. Local XTTS-v2 is noncommercial under the bundled model's ordinary licence; use a suitable licence/model for distribution. Local Swedish uses the separate Chatterbox adapter. No model or reference is downloaded without the owner's action.

After this one-time installation, run `npm start`. It starts the app and automatically starts any prepared local voice engine; you no longer open two terminals or paste URLs. The voice models load on the first synthesis request. The local server binds to loopback only. Phone users cannot reach a PC's localhost; do not expose it directly on the internet. This option is for development on your own PC. The owner-only installation instructions are not shown in app settings.

### Packaged iOS/Android later

For a native Capacitor package, the publisher can set `NATIVE_VOICE_API` in `www/js/voice-config.js` to the deployed HTTPS CardDex `/api/tts` URL before building, and allow only the actual Capacitor origins in `VOICE_NATIVE_ORIGINS` on the server. No secret goes in that file. This is a build-time setting, not a user-visible text field. Native origins, CORS and physical devices still need a signed-build end-to-end test. Web/PWA uses same origin automatically and needs no URL configuration at all.

## Data and caching

The endpoint receives the chosen profile, language and card narration text (no card photo, microphone recording, or report access token). The app reuses recent audio in memory, and attempts a bounded local Cache API cache on supported secure origins. Real audio playback can still depend on browser audio permissions; a Play tap unlocks the audio context. If generation is slow, users see a generating message. No default browser/system voice is selected if generation fails. An actual licensed speech provider/model must be available; changing the interface cannot manufacture the missing audio.
