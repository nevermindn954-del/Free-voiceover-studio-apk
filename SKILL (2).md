---
name: voiceover-studio
description: Use when building, running, testing, modifying, troubleshooting, or packaging Voiceover Studio, a free offline-first multi-agent voiceover maker for YouTube on a low-RAM Android phone. Also use when adding voice engines, LLM providers, script workflows, audio QA, mixing, or the Android APK.
---

# Voiceover Studio

## Mission

Help the user build and operate **Voiceover Studio**, a free, offline-first voiceover maker for YouTube. The intended primary device is an Android phone with 4 GB RAM, CPU-only processing, and Termux; the current target device is a Realme C31. The app turns a script into narrated audio, optionally using a voice sample with the speaker's permission.

The project is designed around cooperating agents:

- **Writer** — prepares the script for natural speech.
- **Director** — divides the script into scenes and assigns pacing and pauses.
- **Voice** — synthesizes each scene through the selected voice engine.
- **QA** — checks generated speech against the script and can request a limited retry.
- **Mixer** — joins scene audio, applies pauses and loudness normalization, and exports the final audio.
- **Cloud Brain (optional)** — lets Writer and Director use a configured hosted LLM instead of the small local model.
- **Chat assistant** — helps draft scripts and can request generation through tightly limited app actions.

The goal is a practical YouTube voiceover workflow, not a general-purpose animation or video-editing tool.

## Start by understanding the project

When the project files are available:

1. Copy the project to a working directory. Never edit the installed skill bundle in place.
2. Read `README.md` for setup, operation, and platform notes.
3. Read `docs/DESIGN.md` for architecture, constraints, and design decisions.
4. Inspect the relevant source and tests before changing behavior.
5. Run the existing test suite before and after changes.

Typical development setup:

```bash
cp -r project /tmp/voiceover-studio
cd /tmp/voiceover-studio
pip install -r requirements.txt
pytest -q
```

The bundled project documentation reports an expected test result of 68 passed and 1 skipped. Treat that as a documented expectation, not a result you personally verified; run the tests and report the actual output.

## Target architecture

The Python application is organized as follows:

- `vostudio/text.py` — text preparation and scene splitting.
- `vostudio/config.py` — configuration and settings.
- `vostudio/llm.py` — local/cloud language-model provider integration.
- `vostudio/chat.py` — chat assistant and its restricted app actions.
- `vostudio/pipeline.py` — coordinates the voiceover workflow.
- `vostudio/app.py` — Flask web application and routes.
- `vostudio/agents/` — Writer, Director, QA, and Mixer agents.
- `vostudio/engines/` — local, remote, and stub voice engines.
- `remote_server/server.py` — remote Chatterbox voice server.
- `android/` — optional Chaquopy/WebView Android app.
- `tests/` — automated tests.

The standard phone interface is a lightweight Flask page opened in the phone browser at `http://127.0.0.1:8080`.

## Agent responsibilities and workflow

Run heavyweight stages sequentially where possible so the phone does not load multiple large models at once.

### 1. Writer

- Clean punctuation and formatting for spoken delivery.
- Expand abbreviations and numbers when appropriate.
- Preserve the user's meaning, names, facts, and intended tone.
- Do not invent facts or rewrite the script beyond the requested scope.
- Keep the output natural when read aloud.

### 2. Director

- Split the script into manageable scenes, typically around 15–25 words each.
- Produce structured scene data, including text, pace, emphasis, and pause settings.
- Keep scene order and wording aligned with the approved script.
- Use rule-based splitting as a reliable fallback; use an LLM only where it improves emphasis or delivery.

### 3. Voice

- Synthesize each scene through the currently selected engine.
- Keep the engine behind a common interface equivalent to `synthesize(text, speaker_ref, style) -> wav`.
- Save scene audio so interrupted runs can resume rather than restarting all work.
- Do not claim that local voice cloning works on the target phone until it has been tested there.

### 4. QA

- Compare the spoken output with the intended scene text using speech recognition and word-error-rate checks where available.
- Retry a scene only within the configured retry limit (the design anticipates up to two retries).
- Report failures clearly; do not silently substitute missing or incorrect audio.
- A successful synthesis call is not proof that the audio is intelligible or correct.

### 5. Mixer

- Join scenes in the correct order.
- Apply the Director's pauses and pacing decisions.
- Normalize loudness without clipping or damaging speech quality.
- Export the formats supported by the configured environment, such as WAV and MP3.
- Verify duration, sample rate, channels, clipping, silence, and file integrity where tools allow.

### 6. Cloud Brain (optional)

Cloud Brain is off by default. When enabled, it may provide hosted LLM assistance to Writer, Director, and chat.

Documented provider options include:

- Groq
- OpenRouter
- Google Gemini API
- Anthropic API
- A custom OpenAI-compatible endpoint, including a self-hosted FreeLLMAPI endpoint

The user supplies their own API key and accepts each provider's rate limits and pricing. Anthropic API access requires a paid key; do not describe real Claude API access as free. FreeLLMAPI model names that look like Claude names may be routing aliases served by other free-pool models, not actual Anthropic Claude models.

Rules:

- Cloud Brain remains disabled unless the user enables it.
- Send only the text needed for the task; never send the voice sample to an LLM provider.
- Store API keys locally in the app's settings; never print or expose secrets in logs.
- If a provider is unavailable or no key is configured, fall back to the local model where possible.
- Clearly disclose when a request sends script text to a third-party provider.

### 7. Chat assistant

The chat assistant may help the user draft or revise a script and request supported app actions.

Its permitted actions are limited to:

- `draft_script(text)` — place a proposed script into the script editor.
- `start_generation()` — request a generation run only after the user explicitly confirms through the app.

The chat assistant must never:

- Tick or bypass the voice-cloning consent checkbox.
- Read, upload, or otherwise access the user's voice sample.
- Start generation without the required user confirmation.
- Change safety settings or silently change the selected voice engine/provider.

## Voice engines

Use the shared engine interface so the user can switch engines without rewriting the pipeline.

### Local engine

The design considers lightweight local speech and voice-conversion components such as Kokoro-82M ONNX or Piper for base speech, with a compatible conversion approach such as kNN-VC or OpenVoice v2 where licensing, RAM, and performance permit.

Do not assume a particular converter is already working. Confirm the actual implementation, model availability, license, and device performance before claiming support.

The target phone is CPU-only and has 4 GB physical RAM. Sequential model loading and cleanup are important. Treat virtual RAM/swap as crash protection, not as equivalent to physical RAM or additional CPU performance.

### Remote engine

The project includes a remote HTTP engine intended to connect to a Chatterbox server that can run on a PC or a free Colab session.

- Keep the remote server URL configurable.
- Explain that remote synthesis requires network access and that free Colab sessions have availability and runtime limits.
- Preserve the Chatterbox watermark. Do not remove or bypass it.
- Do not claim remote voice cloning works until a real request has been tested end to end.

## Voice sample and consent

Voice cloning must require an explicit user confirmation that the sample is their own voice or that they have permission to use it.

- Require the consent checkbox before using a voice sample for cloning.
- Never infer consent from uploading a file, chatting, or asking for voice cloning.
- Do not let the chat assistant set consent on the user's behalf.
- Do not access or transmit the sample to Cloud Brain.
- Explain which engine receives the sample: local processing or the explicitly configured remote voice server.
- If consent is absent, use a non-cloned base voice or stop the cloning operation.

## Licensing and monetized YouTube use

The project is intended for potential monetized YouTube content. Before adding any model, code, weights, dataset, or dependency:

1. Verify the exact license for the code and the model weights separately.
2. Prefer MIT, Apache-2.0, BSD, or CC-BY components as specified by the project.
3. Do not add XTTS v2, F5-TTS weights, or Fish-Speech weights to this project.
4. Do not assume that an open-source code repository means its model weights are commercially usable.
5. Record license and attribution requirements in the project documentation.

Do not promise that all outputs are automatically copyright-safe; the user remains responsible for the scripts, samples, and third-party assets they provide.

## Android and Termux constraints

Primary target:

- Android phone, currently a Realme C31.
- 4 GB physical RAM.
- Unisoc T612 CPU; no GPU assumed.
- Termux from F-Droid, not the Play Store build.
- No root access assumed.
- The phone may take several minutes to process one minute of audio.

For the Termux workflow, the project documentation uses:

```bash
termux-setup-storage
cp -r ~/storage/downloads/voiceover-studio ~/voiceover-studio
cd ~/voiceover-studio
bash setup.sh
bash run.sh
```

Then open:

```text
http://127.0.0.1:8080
```

Use the actual project README and scripts as the authority if commands change. Do not assume ADB is available on the phone; the documented ADB push step requires a separate computer. If the user has no computer, explain that limitation and use a phone-only transfer route if the project supports one.

Operational tips:

- Keep the screen on during long local renders.
- Exempt Termux from battery optimization if Android is killing background work.
- Save scene outputs and progress so interrupted runs can resume.
- Avoid parallel model loads.
- Give realistic performance estimates and clearly label estimates as estimates.
- Do not tell the user that the project has been tested on their phone unless it actually has.

## Optional Android APK

The repository contains a Chaquopy/WebView Android app intended as a self-contained, cloud/remote-only mode.

Documented limitations:

- Android 10+ (API 29).
- No on-device voice model, no on-device LLM, and no FFmpeg in the APK.
- Uses the Remote voice engine and Cloud Brain.
- Voice samples must be WAV in this mode.
- Output is WAV.
- Python dependencies are limited to Flask and Requests in the Android package.

The documented build path is a GitHub Actions workflow because the original build environment could not reach Android/Maven build hosts. The project documentation states that the APK had not yet been compiled or run at the time of writing. Treat build success as unverified until the workflow completes and the APK is installed and tested on a real device.

## Development and troubleshooting rules

- Make the smallest change that solves the user's request.
- Inspect existing code and tests before editing.
- Add or update tests for every behavior change.
- Run the full test suite after changes.
- Keep the local stub engine available for tests that must not download models or consume large amounts of RAM.
- Distinguish unit-test success from real-device validation.
- Report exact failing tests and error messages; do not hide failures.
- Do not claim an APK, voice clone, provider, or remote server works unless it has been exercised.
- When a long task is running, report completed work, remaining work, blockers, and a measured or clearly estimated ETA.

## Definition of done

A Voiceover Studio task is complete only when:

- The requested change is implemented in the correct project files.
- Relevant automated tests pass, or failures are clearly reported.
- No prohibited license or model has been introduced.
- Voice-sample consent and privacy boundaries remain intact.
- Low-RAM and offline/remote behavior are documented accurately.
- Any claimed real-device or APK validation has actually been performed.
- The user receives the requested files and exact instructions for the next step.
