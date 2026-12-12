# Voiceover Studio

Free, offline-first voiceover maker for your phone (Realme C31, 4GB RAM, Termux). Agents: Writer, Director, Voice, QA, Mixer, plus an optional Cloud Brain and a chat assistant. Every component is MIT, Apache or BSD licensed, so monetized YouTube use is fine.

**Status: untested on a real phone.** The logic is covered by tests on a PC with a stub voice. On-device speed, memory use and clone quality are unknown until you run it. Expect several minutes of processing per minute of audio.

## Install with ADB

1. On the phone install **Termux from F-Droid** (not the Play Store version). Open it once and run `termux-setup-storage`.
2. On your computer: `adb push voiceover-studio /sdcard/Download/`
3. In Termux:
   ```
   cp -r ~/storage/downloads/voiceover-studio ~/voiceover-studio
   cd ~/voiceover-studio
   bash setup.sh
   bash run.sh
   ```
4. Open `http://127.0.0.1:8080` in the phone browser.

Tips: keep the screen on and Termux unrestricted (battery settings) while rendering. Your extra virtual RAM only protects against crashes; it is slow storage, not speed. If the app is killed, run the same script again and it resumes from the saved scenes.

## Voice cloning

Add a clear 10+ second sample and tick the **consent** box (this is my voice, or I have permission to use it). Cloning on the phone needs `torch`; if it cannot be installed, setup tells you and the local engine uses the base voice. For real cloning use the Remote engine: `remote_server/server.py` (Chatterbox) on a PC or free Colab, see `remote_server/colab.md`, then choose Remote in Settings.

## Cloud Brain, chat and FreeLLMAPI (all optional, off by default)

Settings > Cloud Brain lets the Writer, Director and chat use a stronger hosted model. Bring your own key: Groq, OpenRouter, Gemini (free tiers), Anthropic (paid key), or any OpenAI-compatible endpoint (`custom`). Only script and chat text are sent; never your voice sample. If it fails, the on-device model takes over.

**FreeLLMAPI** (github.com/tashfeenahmed/freellmapi) is a self-hosted router that pools free-tier models behind one OpenAI-compatible URL. Run it on a PC or server (Node 20+, default port 3001), then in Settings pick provider `freellmapi`, set the base URL to `http://<that machine>:3001/v1`, and paste your FreeLLMAPI key. Model `auto` picks for you. Names such as `claude-opus-5-5`, `claude-sonnet-5-5` and `claude-fable-5-2` are routing aliases there: free pool models answer, not Anthropic's Claude. Free tiers have daily caps and no guarantees.

The chat assistant can write a script into the script box and ask to generate. It can never tick consent or touch your sample; you confirm every generation.

## Develop

`pip install -r requirements.txt && pytest -q`
