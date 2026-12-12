# Voiceover Studio Native Android

## Version 0.3.0

### Implemented in this milestone
- Dark native Android interface.
- Android system TTS voice picker, plus speech speed and pitch controls.
- Script preview using the selected TTS voice.
- Generate speech to a WAV file in app-specific Music storage.
- Play the generated WAV.
- Save/copy the WAV to a user-selected folder using Android's document picker.
- Share the generated WAV using Android's share sheet.
- Optional OpenAI-compatible chat-completions endpoint for Writer and Director prompts. The user supplies endpoint, model ID and API key at runtime. The key is not persisted by this screen.
- Microphone recording and audio sample selection (reference sample only; no voice cloning).

### Not implemented yet
- MP3 encoding/download. This build intentionally does not rename WAV data as MP3. A real MP3 encoder still needs to be selected, licensed, integrated and tested.
- Full Writer/Director multi-agent orchestration, scene-by-scene audio synthesis, QA retries, Mixer, silence/pause controls, normalization and multitrack mixing.
- Voice cloning and local neural TTS models.

### Cloud API compatibility
The Writer and Director buttons send the script and their prompt to the endpoint entered by the user, using the OpenAI-compatible `/chat/completions` request format. Provider support depends on the provider implementing this API shape. Do not paste a key into a shared/public device. Voice sample recordings are not sent.

### Build
GitHub Actions builds a debug APK from this directory. Install the artifact on Android 10+ and test on the target device.
