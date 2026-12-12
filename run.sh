#!/data/data/com.termux/files/usr/bin/bash
# Start Voiceover Studio, then open http://127.0.0.1:8080 in your phone browser.
cd "$(dirname "$0")" || exit 1
exec python -m vostudio.app
