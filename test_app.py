import io
import time
import wave

import pytest

from vostudio.app import create_app
from vostudio.config import Config
from vostudio.engines.stub import write_tone

SCRIPT = " ".join(f"Word{i}" for i in range(40)) + "."


@pytest.fixture
def client(tmp_path):
    cfg = Config(data_dir=tmp_path, engine="stub")
    app = create_app(cfg, testing=True)
    return app.test_client()


def sample(tmp_path):
    p = tmp_path / "s.wav"
    write_tone(p, 12.0)
    return (io.BytesIO(p.read_bytes()), "s.wav")


def post(client, tmp_path, **over):
    data = {"sample": sample(tmp_path), "script": SCRIPT, "consent": "on"}
    data.update(over)
    data = {k: v for k, v in data.items() if v is not None}
    return client.post("/generate", data=data, content_type="multipart/form-data")


def test_generate_without_consent_returns_400(client, tmp_path):
    assert post(client, tmp_path, consent=None).status_code == 400


def test_generate_empty_script_returns_400(client, tmp_path):
    assert post(client, tmp_path, script="  ").status_code == 400


def test_status_reports_agents_and_completes(client, tmp_path):
    r = post(client, tmp_path)
    assert r.status_code == 200
    job = r.get_json()["job_id"]
    for _ in range(100):
        s = client.get(f"/status/{job}").get_json()
        if s["finished"]:
            break
        time.sleep(0.1)
    assert s["finished"] and not s.get("error")
    assert s["agents"]["mixer"] == "done" and s["agents"]["writer"] in ("done", "skipped")


def test_download_wav_and_mp3(client, tmp_path):
    job = post(client, tmp_path).get_json()["job_id"]
    for _ in range(100):
        if client.get(f"/status/{job}").get_json()["finished"]:
            break
        time.sleep(0.1)
    assert client.get(f"/download/{job}/wav").status_code == 200
    assert client.get(f"/download/{job}/mp3").status_code == 200
    assert client.get(f"/download/{job}/exe").status_code == 404


def test_settings_cloud_off_by_default(client):
    assert b'name="cloud_enabled" checked' not in client.get("/settings").data


def test_settings_key_not_echoed_back_in_html(client):
    client.post("/settings", data={"engine": "stub", "cloud_enabled": "on", "cloud_provider": "freellmapi",
                                   "cloud_key": "SUPERSECRETKEY"})
    assert b"SUPERSECRETKEY" not in client.get("/settings").data


def test_oversized_upload_rejected(client, tmp_path):
    big = (io.BytesIO(b"0" * (60 * 1024 * 1024)), "big.wav")
    r = client.post("/generate", data={"sample": big, "script": "hi.", "consent": "on"},
                    content_type="multipart/form-data")
    assert r.status_code == 413
