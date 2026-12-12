# Voiceover Studio — design

Date: 2026-12-11. Status: draft, awaiting approval.

## Intent and why
A free app that turns a script into a YouTube-ready voiceover in the user's own cloned voice, using several cooperating agents. It must run on the user's phone (Realme C31, 4GB RAM, plus ~4GB virtual RAM, no GPU, Android, ADB access). The user makes YouTube content, possibly monetized, so everything shipped must be licensed for commercial use.

## Goals
- Runs fully offline on the phone after setup. No accounts, no usage caps, no paywalls.
- Script in, narrated audio (WAV/MP3) out, in a voice cloned from a short sample the user supplies.
- Multiple agents with clear jobs, visible progress per agent.
- Voice step is a swappable engine: on-device by default, optional remote engine (Chatterbox on Colab or a PC) for higher quality when online.
- Setup by one folder + ADB push + one setup script.

## Non-goals
- Not a hosted service, no multi-user, no accounts.
- No training or fine-tuning of voice models.
- No native Android APK in v1 (Termux + local web page instead).

## Anti-goals
- Any component with a non-commercial license (this rules out XTTS v2, F5-TTS weights, Fish-Speech weights).
- Crashing the phone by exceeding RAM; every model load must be sequential and freed after use.
- Removing or disabling safeguards on third-party models. Chatterbox's built-in watermark stays on in the remote engine.

## Constraints
- 4GB RAM; ~4GB virtual RAM is flash-backed swap: treat as a safety net against OOM kills, not as extra speed. Peak working set target under ~2.5GB.
- CPU only (Unisoc T612). Expect slow generation: several minutes of processing per minute of audio.
- Termux from F-Droid (not Play Store). No root assumed.
- Allowed licenses: MIT, Apache-2.0, BSD, CC-BY.
- Voice cloning requires an explicit consent checkbox ("this is my voice or I have permission") before a sample is used. This is my call, not the user's request; it is a single checkbox, not a gate on content or length.

## Approaches considered
1. **All on-device (Termux).** Works offline; slow, lower clone fidelity, can't be tested on the real device from the build environment.
2. **Phone UI + free cloud GPU.** Best quality; not local, depends on Colab free limits.
3. **Swappable engine, on-device default (chosen by the user).** Offline today, higher quality available when online. Small extra code for the engine interface.

## Design (my calls unless noted)
**Shape:** Python app in Termux serving a mobile-friendly local web page (Flask, to avoid heavy UI libraries) on localhost, opened in the phone's browser.

**Agents** (run one at a time; each loads, works, unloads):
- Writer: tidies script, fixes punctuation for speech, expands numbers/abbreviations. LLM: Qwen2.5-1.5B-Instruct Q4 (Apache-2.0) via llama.cpp (`llama-cpp-python` or llama-server binary). Fallback to Qwen2.5-0.5B if RAM-pressured.
- Director: splits script into scenes (sentence groups, ~15–25 words) and tags pace/pause per scene as JSON. Rule-based first; LLM only to add emphasis tags.
- Voice: for each scene, calls the active voice engine.
- QA: transcribes each rendered scene with whisper tiny/base (via faster-whisper or whisper.cpp, MIT), compares to script text (word error rate); re-renders a scene up to 2 times if WER is above a threshold.
- Mixer: joins scenes with director-set pauses, normalizes loudness, exports WAV and MP3 (ffmpeg).

- Cloud Brain (optional, OFF by default, enabled by a settings toggle; added at user's request, design approved 2026-12-11): a 6th agent slot that lets Writer/Director use a stronger hosted LLM instead of the tiny on-device one, when online. Provider interface `complete(prompt) -> text` with adapters for: Google Gemini API free tier, Groq free tier, OpenRouter free models, and Anthropic (Claude) API. The user pastes their own key in settings; keys are stored only on the phone. Claude is not free: the Anthropic API needs a paid key, and every provider enforces its own rate limits that the app cannot remove. If no key is set or the network fails, the app falls back to the on-device model automatically. Only script text is sent, never the voice sample.

**Chat assistant (added at user's request, 2026-12-11, my interpretation):** a chat panel in the UI that talks to whichever LLM the user configured (on-device by default, or any cloud provider). It can also operate the app through two actions: `draft_script(text)` fills the script box, and `start_generation()` queues a run only after the user taps a confirm button. It can never tick the consent checkbox or touch the voice sample. Providers: the Cloud Brain adapters plus a generic `custom` adapter for any OpenAI-compatible endpoint (user sets base URL, model name and key), so any free-tier key works. Claude Haiku 5.5 works through the Anthropic adapter but needs a paid Anthropic key; it is not free.

**Voice engines** (common interface `synthesize(text, speaker_ref, style) -> wav`):
- `local`: Kokoro-82M ONNX or Piper (base speech, Apache/MIT) followed by voice conversion to the reference sample (kNN-VC, MIT, with WavLM features). Decision point left to the builder: kNN-VC vs OpenVoice v2 converter, whichever fits the RAM/time budget on a T612 in a real test.
- `remote`: HTTP client to a Chatterbox server (MIT) run on Colab or a PC; the repo includes the server script and a Colab notebook.

**UI:** one page: upload/record voice sample, consent checkbox, script box, engine selector (local / remote URL), Generate, per-agent progress list, audio player, download.

**Storage:** all files under `~/voiceover-studio/` in Termux; samples, scene audio, outputs, logs.

**Delivery:** folder `voiceover-studio/` with `setup.sh` (installs Termux packages, models) and `README.md` giving the exact `adb push` and run commands. The build environment cannot reach the phone, so delivery is a zip.

## Left to the builder
- Exact model versions, quantization, download sources (must be reachable from Termux).
- Choosing kNN-VC vs OpenVoice after measuring speed/RAM; chunk size tuning.
- WER threshold and retry policy.
- Error handling for low-memory kills (resume from saved scenes).

## Verification plan
Unit-test text splitting, WER check and mixer on the build machine with a stub engine; syntax-check all code; document that on-device speed/quality are untested until run on the phone.
