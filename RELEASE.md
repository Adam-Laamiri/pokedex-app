# V7 Anime Edition — managed voice beta

V7 retains the V6 interface and scanner. It removes the ordinary user voice endpoint setting and always uses the app-owned `/api/tts` for PWA. Local `npm start` automatically launches prepared voice engines. Hosted neural voice requires one-time publisher activation, with three approved profiles, a server-only API key and quota database; ordinary beta users need no link, key or token. Voice audio is reused in memory and on supported secure local cache storage. AudioContext playback is unlocked by user gestures. No system voice fallback, mock speech or real voice sample is distributed. The app can function silently if speech is not yet activated. Provider, model and reference files are not included. See OWNER-VOICE-SETUP.md and TEST-REPORT.md.

# V6 Anime Edition — frozen-photo and voice beta

Blue frame replaces red. Frozen capture stops the camera before analysis; uncertainty preserves photo for retry and correction. Improved targeted catalogue queries, OCR cancellation, image matching and confidence gates. Includes nine-card local sample descriptors; unverified local results do not carry prices or collection insertion. Voice picker has exactly three profiles, local zero-shot speech code, optional separate Swedish engine and no OS speech fallback.

Before public release: populate rights-cleared reference index, validate independent real cards and both physical mobile platforms, connect actual voice references/models and audition, verify API coverage and prices, configure authenticated report/voice services, review consent, retention, intellectual property and name clearance, build/sign native apps, satisfy store requirements. This is a source beta, not a signed launch-ready app. No paid account created.
