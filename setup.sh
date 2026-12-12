#!/data/data/com.termux/files/usr/bin/bash
# One-time setup for Voiceover Studio inside Termux (F-Droid version).
set -e
HOME_DIR="${VOSTUDIO_HOME:-$HOME/voiceover-studio}"
MODELS="$HOME_DIR/models"
mkdir -p "$MODELS"

echo "==> Installing system packages"
pkg update -y
pkg install -y python ffmpeg clang cmake make libopenblas rust binutils

echo "==> Installing Python packages"
pip install --upgrade pip
pip install -r requirements.txt
pip install kokoro-onnx faster-whisper llama-cpp-python

echo "==> Optional: voice cloning (kNN-VC needs torch)"
if pip install torch torchaudio; then
  echo "torch installed: voice cloning available"
else
  echo "WARNING: torch could not be installed on this device."
  echo "         The local engine will speak in the base voice (NOT cloned)."
  echo "         Use the Remote engine (see README) for real cloning."
fi

fetch() {  # fetch URL DEST MIN_BYTES
  if [ -s "$2" ] && [ "$(wc -c < "$2")" -ge "$3" ]; then echo "have $(basename "$2")"; return; fi
  echo "==> Downloading $(basename "$2")"
  curl -L --fail --retry 3 -o "$2" "$1"
  [ "$(wc -c < "$2")" -ge "$3" ] || { echo "ERROR: $(basename "$2") looks incomplete"; rm -f "$2"; exit 1; }
}
fetch "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx" "$MODELS/kokoro-v1.0.int8.onnx" 50000000
fetch "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin" "$MODELS/voices-v1.0.bin" 5000000
fetch "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf" "$MODELS/qwen2.5-1.5b-instruct-q4_k_m.gguf" 900000000

echo "Done. Start the app with: bash run.sh"
