"""Optional high-quality voice server (Chatterbox, MIT). Run on a PC or Colab GPU.

    pip install chatterbox-tts flask
    python server.py --host 0.0.0.0 --port 5000

Chatterbox embeds an inaudible watermark in its audio; it is left on.
"""
import argparse
import io
import json
import tempfile

from flask import Flask, request, send_file

app = Flask(__name__)
_model = None


def model():
    global _model
    if _model is None:
        import torch
        from chatterbox.tts import ChatterboxTTS
        _model = ChatterboxTTS.from_pretrained("cuda" if torch.cuda.is_available() else "cpu")
    return _model


@app.post("/synthesize")
def synthesize():
    import torchaudio
    text = request.form.get("text", "").strip()
    style = json.loads(request.form.get("style", "{}") or "{}")
    ref = request.files.get("speaker_ref")
    if not text or ref is None:
        return {"error": "text and speaker_ref are required"}, 400
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        ref.save(tmp.name)
        exaggeration = {"slow": 0.4, "normal": 0.5, "fast": 0.6}.get(style.get("pace", "normal"), 0.5)
        wav = model().generate(text, audio_prompt_path=tmp.name, exaggeration=exaggeration)
    buf = io.BytesIO()
    torchaudio.save(buf, wav, model().sr, format="wav")
    buf.seek(0)
    return send_file(buf, mimetype="audio/wav")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5000)
    a = ap.parse_args()
    app.run(host=a.host, port=a.port)
