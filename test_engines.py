import threading
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from vostudio.config import Config
from vostudio.engines import get_engine
from vostudio.engines.base import EngineError
from vostudio.engines.remote import RemoteEngine
from vostudio.engines.stub import StubEngine, write_tone


def dur(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def test_stub_wav_length_scales_with_words(tmp_path):
    ref = tmp_path / "ref.wav"
    write_tone(ref, 1.0)
    e = StubEngine(tmp_path)
    short = e.synthesize("one two", ref, {})
    long = e.synthesize("one two three four five six seven eight", ref, {})
    assert dur(long) > dur(short) * 3


def test_get_engine_selects_by_config(tmp_path):
    assert isinstance(get_engine(Config(data_dir=tmp_path, engine="stub")), StubEngine)
    r = get_engine(Config(data_dir=tmp_path, engine="remote", remote_url="http://x:1"))
    assert isinstance(r, RemoteEngine)


def test_remote_engine_posts_and_saves_wav(tmp_path):
    src = tmp_path / "served.wav"
    write_tone(src, 0.5)
    seen = {}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            n = int(self.headers["Content-Length"])
            seen["body"] = self.rfile.read(n)
            seen["path"] = self.path
            data = src.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ref = tmp_path / "ref.wav"
    write_tone(ref, 1.0)
    out = RemoteEngine(f"http://127.0.0.1:{srv.server_port}", tmp_path).synthesize("hello there", ref, {"pace": "slow"})
    srv.shutdown()
    assert seen["path"] == "/synthesize"
    assert b"hello there" in seen["body"]
    assert out.exists() and dur(out) == pytest.approx(0.5, abs=0.05)


def test_remote_engine_unreachable_raises_engineerror(tmp_path):
    ref = tmp_path / "ref.wav"
    write_tone(ref, 1.0)
    with pytest.raises(EngineError):
        RemoteEngine("http://127.0.0.1:1", tmp_path).synthesize("hi", ref, {})
