# Local reference-conditioned voice — Windows

Three profiles: classic (calm), rotom (energetic, bright, light electronic texture), kalos (friendly feminine). These are style labels, not supplied original character recordings or guaranteed replicas. Use only a voice recording you own or have permission to clone, for the intended purpose. The speech engine is not a soundboard or the operating system TTS. The pipeline conditions neural speech on a clean WAV reference, applies profile-specific generation settings, mild parallel bandpass/modulation and peak limiting, and caches generated WAVs. Exact prosody and perceived quality must be auditioned. No source recordings, model weights or actual synthesized preview WAV are bundled.

## Layout

```
voice/
  engine.py             # inference, reference conditioning, audio postprocessing
  generate.py           # command-line test WAV generator
  serve.py              # loopback-only voice API
  download_models.py    # model installer
  requirements-xtts.txt
  requirements-sv.txt
  models/xtts-v2/       # config.json, model.pth, vocab.json, speakers_xtts.pth
  models/chatterbox/    # optional Swedish model files
  refs/en/{classic_ref,rotom_ref,kalos_ref}.wav
  refs/sv/{classic_ref,rotom_ref,kalos_ref}.wav
  output/               # generated test files
  cache/                # cached narration, private
```

## English: XTTS-v2

Official model: https://huggingface.co/coqui/XTTS-v2/tree/v2.0.2

Library: https://github.com/idiap/coqui-ai-TTS

Read the model licence before downloading: XTTS-v2 weights and generated output are noncommercial under the Coqui Public Model License, unless separately authorized. Do not deploy commercially using that licence. Reference recordings require their own permissions. The model supports English, not Swedish.

Run from the root `carddex-studio` directory in PowerShell, with Python 3.11 installed. CPU is the baseline; GPU installation depends on hardware and CUDA compatibility. These dependency installation commands have not been executed in the test environment.

```powershell
py -3.11 -m venv voice/.venv-xtts
.\voice\.venv-xtts\Scripts\python.exe -m pip install --upgrade pip
.\voice\.venv-xtts\Scripts\python.exe -m pip install torch==2.5.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cpu
.\voice\.venv-xtts\Scripts\python.exe -m pip install -r voice/requirements-xtts.txt
.\voice\.venv-xtts\Scripts\python.exe voice/download_models.py --license-accepted
```

Place an authorized approximately 10-second, clean, single-speaker WAV at `voice/refs/en/rotom_ref.wav`. No background music, dialogue overlap or strong processing; natural energetic speech is preferable. 6–30 seconds accepted. Add the other two references when available.

```powershell
.\voice\.venv-xtts\Scripts\python.exe voice/generate.py --profile rotom --language en
```

Expected successful output: `voice/output/rotom_test_en.wav`. Replace `rotom` with `classic` or `kalos` for those profiles. Optional `--text "Your test sentence"` and `--device cpu`. If a required reference or model is missing the command fails explicitly, rather than producing a fake WAV.

## Connect to CardDex on this PC

After the one-time installation above (including authorized references), run the app from the project root:

```powershell
npm start
```

V7 automatically starts a prepared English/Swedish local voice engine and routes app speech to it. No separate terminal or URL in Settings is needed. Open http://localhost:8083, select a voice and press Play voice preview. If dependencies/weights/references are missing, the owner sees a diagnostic in the terminal; the app displays a simple unavailable message. CPU generation may take substantial time. The old device TTS fallback is removed.

For debugging only, the owner can still run `voice/serve.py` manually using the installed virtual environment. This is not a user workflow.

## Optional Swedish: separate zero-shot engine

XTTS cannot synthesize Swedish officially. Chatterbox multilingual supports Swedish; the separate legacy adapter uses `chatterbox-tts==0.1.4` and `t3_23lang.safetensors` to avoid known later Swedish regression reports. This adapter and its dependency installation/inference have not been tested end-to-end. Use a separate environment because the engine dependencies differ.

Official library: https://github.com/resemble-ai/chatterbox
Official model: https://huggingface.co/ResembleAI/chatterbox
Review its model and software licences before use.

```powershell
py -3.11 -m venv voice/.venv-sv
.\voice\.venv-sv\Scripts\python.exe -m pip install --upgrade pip
.\voice\.venv-sv\Scripts\python.exe -m pip install -r voice/requirements-sv.txt
.\voice\.venv-sv\Scripts\python.exe voice/download_models.py --engine chatterbox --license-accepted
```

Place authorized Swedish reference recordings in `voice/refs/sv/` with the same filenames. Then:

```powershell
.\voice\.venv-sv\Scripts\python.exe voice/generate.py --engine chatterbox --language sv --profile rotom
```

Expected output: `voice/output/rotom_test_sv.wav`. The Node proxy routes Swedish to port 8788 and English to 8787. You still see only three voice profiles.

## Phone and release

Netlify Drop hosts the frontend only. A phone cannot reach the PC's localhost. For phone narration, the publisher deploys the licensed service once as described in ../OWNER-VOICE-SETUP.md. Users never enter a URL or voice token. The optional Netlify adapter supports separate authorized hosted voice IDs for each language/profile; it is not the local neural server. No service is provisioned or subscribed automatically. Keep refs, weights and generated caches private. Do not expose the loopback server directly to the internet. This package is not a licensed official Pokémon product.
