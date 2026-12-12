# Voiceover Studio Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A free, offline-first Termux app that turns a script into a voiceover in a cloned voice using cooperating agents, with an optional cloud LLM and an optional remote voice engine.

**Architecture:** A Python package `vostudio` with small modules: text utils, a voice-engine interface (local / remote / stub), an LLM-provider interface (on-device / cloud adapters with automatic fallback), five pipeline agents plus an orchestrator that saves per-scene progress, and a Flask page on localhost. Models load one at a time and are freed after use.

**Tech Stack:** Python 3.11+, Flask, pytest, llama-cpp-python (Qwen2.5-1.5B-Instruct Q4), Kokoro-82M ONNX + kNN-VC, faster-whisper (tiny), ffmpeg, requests.

**Spec:** `docs/DESIGN.md`

## Global Constraints

- Allowed licenses only: MIT, Apache-2.0, BSD, CC-BY. No XTTS v2, F5-TTS weights or Fish-Speech weights.
- Peak working set target under ~2.5GB RAM; agents run one at a time; every model is unloaded after its agent finishes.
- CPU only, no GPU, no root; target is Termux (F-Droid) on Android.
- No accounts, usage caps or paywalls. Works fully offline after setup.
- Voice cloning requires the consent checkbox before any sample is used.
- Cloud Brain is OFF by default, enabled by a settings toggle; keys are stored only on the phone; only script text is ever sent, never the voice sample.
- Chatterbox's built-in watermark is never disabled in the remote engine.
- The chat assistant may only call `draft_script` and `start_generation`; it can never set consent or read the voice sample, and `start_generation` needs a user confirm tap.
- Scene size 15–25 words; QA retries a scene at most 2 times.

## Review Focus

- Empty or whitespace-only script: reject with a clear message, no crash.
- Script with no sentence-ending punctuation or one huge paragraph: still splits into 15–25 word scenes.
- Non-English or mixed-script text (e.g. Bengali): passes through splitting and mixing unchanged; QA skips WER if the text has no Latin words and notes it.
- App killed mid-run (low-memory kill): rerun resumes from saved scene files, not from scratch.
- Cloud provider returns 429, timeout or garbage JSON: pipeline falls back to the on-device model and continues.

---

### Task 1: Project skeleton and text utilities

**Files:**
- Create: `vostudio/__init__.py`, `vostudio/text.py`, `vostudio/config.py`, `tests/test_text.py`, `requirements.txt`, `pytest.ini`

**Interfaces:**
- Produces: `split_scenes(script: str, min_words: int = 15, max_words: int = 25) -> list[str]`; `wer(reference: str, hypothesis: str) -> float`; `Config` dataclass with `data_dir: Path`, `engine: str = "local"`, `remote_url: str = ""`, `cloud_enabled: bool = False`, `cloud_provider: str = ""`, `cloud_key: str = ""`; `load_config(path) -> Config`, `save_config(cfg, path) -> None`.

- [ ] **Step 1: Write failing tests** in `tests/test_text.py`: `test_split_respects_bounds` (every scene 15–25 words except the last, which may be shorter), `test_split_no_punctuation_blob` (400 words, no punctuation, still bounded), `test_split_empty_raises_valueerror`, `test_split_bengali_preserved` (joined scenes equal the input words), `test_wer_identical_is_zero`, `test_wer_one_substitution_in_four_words_is_0_25`, `test_config_roundtrip_defaults_cloud_off`.
- [ ] **Step 2: Run** `pytest tests/test_text.py -v` → FAIL (module missing).
- [ ] **Step 3: Implement** `text.py` and `config.py` per the signatures. Split on sentence punctuation (including `।`) first, then pack or hard-wrap by words. WER is word-level edit distance divided by reference length. Config stored as JSON.
- [ ] **Step 4: Run** the same command → all PASS.
- [ ] **Step 5: Commit** `feat: text utils and config`.

### Task 2: Voice engine interface, stub and remote client

**Files:**
- Create: `vostudio/engines/__init__.py`, `vostudio/engines/base.py`, `vostudio/engines/stub.py`, `vostudio/engines/remote.py`, `tests/test_engines.py`

**Interfaces:**
- Consumes: `Config` (Task 1).
- Produces: `class VoiceEngine(Protocol)` with `synthesize(self, text: str, speaker_ref: Path, style: dict) -> Path` (returns a 16-bit mono WAV path) and `close(self) -> None`; `get_engine(cfg: Config) -> VoiceEngine`; `StubEngine` (writes a sine tone whose length is proportional to word count, and also records the text so QA tests can fake transcripts); `RemoteEngine(url: str)` posting multipart `text`, `style` JSON and `speaker_ref` file to `{url}/synthesize` and saving the returned WAV.

- [ ] **Step 1: Write failing tests**: `test_stub_wav_length_scales_with_words`, `test_get_engine_selects_by_config` (engine `"stub"` and `"remote"`), `test_remote_engine_posts_and_saves_wav` (use a local `http.server` thread returning a WAV), `test_remote_engine_unreachable_raises_engineerror`.
- [ ] **Step 2: Run** `pytest tests/test_engines.py -v` → FAIL.
- [ ] **Step 3: Implement** the modules. Define `EngineError` in `base.py`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: voice engine interface, stub, remote`.

### Task 3: Local voice engine (Kokoro + kNN-VC)

**Files:**
- Create: `vostudio/engines/local.py`, `tests/test_local_engine.py`

**Interfaces:**
- Consumes: `VoiceEngine`, `EngineError` (Task 2).
- Produces: `LocalEngine(model_dir: Path)` implementing `VoiceEngine`. It runs Kokoro ONNX for base speech, then kNN-VC to match the reference voice. It loads models lazily on first call and frees them in `close()`.

- [ ] **Step 1: Write failing tests** that run on any machine: `test_local_engine_missing_models_raises_engineerror` (clear message naming the missing path), `test_local_engine_close_releases_models` (internal handles are None after `close`), and a skipped-unless-models-present integration test `test_local_engine_real_synthesis` that asserts a non-empty WAV and records elapsed seconds and peak RSS in the output.
- [ ] **Step 2: Run** `pytest tests/test_local_engine.py -v` → FAIL.
- [ ] **Step 3: Implement** `LocalEngine`. The builder picks kNN-VC vs OpenVoice v2 converter by measuring speed and RAM on a real run; if kNN-VC does not fit, swap the converter behind the same class and note the measurement in `README.md`. If the reference sample is under 10 seconds, raise `EngineError` asking for a longer sample.
- [ ] **Step 4: Run** → unit tests PASS, integration test skipped on the build machine.
- [ ] **Step 5: Commit** `feat: local voice engine`.

### Task 4: LLM providers with fallback

**Files:**
- Create: `vostudio/llm.py`, `tests/test_llm.py`

**Interfaces:**
- Consumes: `Config`.
- Produces: `class LLM(Protocol)` with `complete(self, prompt: str, json_mode: bool = False) -> str`; `LocalLLM(model_path: Path)` (llama.cpp, lazy load, `close()`); `CloudLLM(provider: str, key: str, base_url: str = "", model: str = "")` with adapters for `"gemini"`, `"groq"`, `"openrouter"`, `"anthropic"` and `"custom"` (any OpenAI-compatible endpoint; `base_url` and `model` required; `Config` gains `cloud_base_url` and `cloud_model`); `get_llm(cfg: Config) -> LLM`, which returns `FallbackLLM(cloud, local)` when `cloud_enabled` is true and a key is set, otherwise the local model only. `FallbackLLM.complete` falls back to local on any exception, HTTP 429 or invalid JSON when `json_mode` is set.

- [ ] **Step 1: Write failing tests** with mocked HTTP: `test_cloud_off_by_default_uses_local`, `test_cloud_429_falls_back_to_local`, `test_cloud_timeout_falls_back_to_local`, `test_cloud_invalid_json_falls_back_when_json_mode`, `test_each_provider_builds_expected_request` (URL, auth header shape, prompt in body), `test_voice_sample_never_in_request` (assert request bodies contain no file bytes).
- [ ] **Step 2: Run** `pytest tests/test_llm.py -v` → FAIL.
- [ ] **Step 3: Implement** with `requests` and a 30s timeout. Provider URLs and model names come from a single dict at the top of the file.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: llm providers with fallback`.

### Task 5: Writer and Director agents

**Files:**
- Create: `vostudio/agents/__init__.py`, `vostudio/agents/writer.py`, `vostudio/agents/director.py`, `tests/test_writer_director.py`

**Interfaces:**
- Consumes: `LLM` (Task 4), `split_scenes` (Task 1).
- Produces: `write(script: str, llm: LLM) -> str` (cleaned script; returns the input unchanged if the LLM output is empty or shorter than half the input); `direct(script: str, llm: LLM | None) -> list[Scene]` where `Scene` is a dataclass `index: int, text: str, pause_after: float, pace: str` (`pace` in `{"slow","normal","fast"}`).

- [ ] **Step 1: Write failing tests** with a fake LLM: `test_writer_falls_back_to_input_on_empty_output`, `test_director_rule_based_without_llm` (sentence end → 0.5s pause, paragraph end → 1.0s), `test_director_ignores_bad_llm_tags`, `test_director_scene_indexes_sequential`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** Director is rule-based first; the LLM only adds `pace` and may be skipped.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: writer and director agents`.

### Task 6: QA and Mixer agents

**Files:**
- Create: `vostudio/agents/qa.py`, `vostudio/agents/mixer.py`, `tests/test_qa_mixer.py`

**Interfaces:**
- Consumes: `wer` (Task 1), `Scene` (Task 5), `VoiceEngine` (Task 2).
- Produces: `qa_scene(scene: Scene, wav: Path, transcribe: Callable[[Path], str], threshold: float = 0.25) -> QAResult` (`ok: bool, wer: float, note: str`; `ok=True` with note `"skipped"` when the scene text has no Latin words); `mix(scene_wavs: list[tuple[Path, float]], out_dir: Path, name: str) -> dict[str, Path]` returning `{"wav": ..., "mp3": ...}`, with loudness normalized via ffmpeg `loudnorm` and the given pause (seconds) after each scene.

- [ ] **Step 1: Write failing tests**: `test_qa_passes_matching_transcript`, `test_qa_fails_above_threshold`, `test_qa_skips_non_latin_text`, `test_mix_total_duration_includes_pauses` (using stub WAVs), `test_mix_outputs_wav_and_mp3`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** The real transcriber is a `faster-whisper` tiny wrapper in the same file, `WhisperTranscriber`, loaded lazily and closed after the run; tests use fake callables.
- [ ] **Step 4: Run** → PASS (ffmpeg required).
- [ ] **Step 5: Commit** `feat: qa and mixer agents`.

### Task 7: Pipeline orchestrator with resume

**Files:**
- Create: `vostudio/pipeline.py`, `tests/test_pipeline.py`

**Interfaces:**
- Consumes: everything above.
- Produces: `run_pipeline(script: str, speaker_ref: Path, consent: bool, cfg: Config, on_progress: Callable[[str, str], None], job_dir: Path) -> dict[str, Path]`. It raises `ConsentError` when `consent` is false and `ValueError` on an empty script. Progress calls are `(agent_name, status)` with status in `{"running","done","skipped","failed"}`. Scene WAVs and a `state.json` are saved in `job_dir`; a rerun with the same `job_dir` skips scenes already rendered and QA-passed. QA re-renders a failed scene at most 2 times, then keeps the best take and notes it.

- [ ] **Step 1: Write failing tests** with `StubEngine` and a fake LLM/transcriber: `test_requires_consent`, `test_empty_script_rejected`, `test_progress_reports_each_agent_in_order`, `test_resume_skips_rendered_scenes`, `test_qa_retries_max_two_then_continues`, `test_engine_unload_after_voice_step`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** Order: Writer → Director → Voice(+QA per scene) → Mixer; call `close()` on each model holder when its agent finishes.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: pipeline orchestrator`.

### Task 8: Web UI

**Files:**
- Create: `vostudio/app.py`, `vostudio/templates/index.html`, `vostudio/static/style.css`, `tests/test_app.py`

**Interfaces:**
- Consumes: `run_pipeline`, `Config`.
- Produces: Flask app factory `create_app(cfg: Config) -> Flask` with routes `GET /`, `POST /generate` (multipart: `sample`, `script`, `consent`), `GET /status/<job_id>` (JSON per-agent status), `GET /download/<job_id>/<fmt>`, `GET/POST /settings` (engine selector, remote URL, Cloud Brain toggle/provider/key). Jobs run in a background thread. The page works at phone width (single column, 16px gutters, large tap targets).

- [ ] **Step 1: Write failing tests** with Flask's test client and the stub engine: `test_generate_without_consent_returns_400`, `test_generate_empty_script_returns_400`, `test_status_reports_agents_and_completes`, `test_download_wav_and_mp3`, `test_settings_cloud_off_by_default`, `test_settings_key_not_echoed_back_in_html`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** routes and the single template; no external CDN assets (must work offline).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: web ui`.

### Task 8b: Chat assistant

**Files:**
- Create: `vostudio/chat.py`, `tests/test_chat.py`; Modify: `vostudio/app.py`, `vostudio/templates/index.html`

**Interfaces:**
- Consumes: `LLM` (Task 4), `create_app` (Task 8).
- Produces: `chat_reply(history: list[dict], user_msg: str, llm: LLM) -> ChatReply` (`text: str, action: dict | None`), where action is `{"type": "draft_script", "text": str}` or `{"type": "start_generation"}`; any other action type or invalid JSON yields `action=None` and plain text. Route `POST /chat` (JSON `{history, message}` → `{text, action}`); the page shows a chat panel, applies `draft_script` to the script box, and shows a Confirm button for `start_generation`.

- [ ] **Step 1: Write failing tests**: `test_chat_parses_draft_script_action`, `test_chat_rejects_unknown_action_types` (e.g. `set_consent`), `test_chat_invalid_json_becomes_plain_text`, `test_chat_route_never_sets_consent_or_reads_sample`, `test_chat_falls_back_to_local_when_cloud_fails`.
- [ ] **Step 2: Run** `pytest tests/test_chat.py -v` → FAIL.
- [ ] **Step 3: Implement** with a short system prompt listing the two allowed actions and the JSON reply format.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: chat assistant`.

### Task 9: Setup, remote server, docs and package

**Files:**
- Create: `setup.sh`, `run.sh`, `remote_server/server.py`, `remote_server/colab.md`, `README.md`

**Interfaces:**
- Consumes: the full app.
- Produces: `setup.sh` (Termux `pkg install` of python, ffmpeg, clang, cmake; `pip install -r requirements.txt`; downloads the model files into `~/voiceover-studio/models/` with a checksum check; exits non-zero with a clear message on failure); `run.sh` (starts the app on `127.0.0.1:8080`); `remote_server/server.py` (Flask server exposing `POST /synthesize` using Chatterbox with its watermark left on); `README.md` with the exact commands: `adb push voiceover-studio /sdcard/`, copying into Termux, `bash setup.sh`, `bash run.sh`, opening `http://127.0.0.1:8080`, enabling swap/virtual RAM tips, and a note that on-device speed and quality are untested until run on the phone.

- [ ] **Step 1: Write a failing test** `tests/test_setup_scripts.py::test_scripts_pass_shellcheck_and_syntax` (`bash -n` on both scripts) and `test_readme_mentions_adb_push_and_consent`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Write** the scripts and README.
- [ ] **Step 4: Run** the full suite `pytest -v` → all PASS; then `python -m compileall vostudio remote_server`.
- [ ] **Step 5: Package** `zip -r voiceover-studio.zip voiceover-studio -x '*/__pycache__/*'` and commit `feat: setup scripts, remote server, docs`.

---

**Self-review notes:** every spec section maps to a task (agents 5–6, engines 2–3, Cloud Brain 4, UI 8, delivery 9, resume 7, consent 7–8). Types match across tasks (`Scene`, `VoiceEngine`, `LLM`, `Config`). Review Focus items are pinned by tests in Tasks 1, 4, 6 and 7.
