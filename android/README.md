# Voiceover Studio Native Android MVP

This is the first native Android milestone. It provides a Kotlin Android interface, script editor, audio sample import, microphone recording, Android system TTS preview, and speech-to-file export.

## Current limitations
- The Writer, Director, QA, Mixer, cloud LLM and voice-cloning pipeline are not integrated yet.
- Importing/recording a reference sample does not clone a voice.
- Speech output uses the Android system TextToSpeech engine. Offline speech depends on a voice pack installed on the device.
- The Python Termux project at the repository root remains separate and is not called by this APK.

## Build
The GitHub Actions workflow builds a debug APK from this directory. Install the artifact on Android 10+ for testing.
