import os
import resource
import time
from pathlib import Path

import pytest

from vostudio.engines.base import EngineError
from vostudio.engines.local import LocalEngine
from vostudio.engines.stub import write_tone


def test_local_engine_missing_models_raises_engineerror(tmp_path):
    ref = tmp_path / "ref.wav"
    write_tone(ref, 12.0)
    e = LocalEngine(tmp_path / "nomodels", tmp_path / "out")
    with pytest.raises(EngineError) as ei:
        e.synthesize("hello", ref, {})
    assert "nomodels" in str(ei.value)


def test_local_engine_short_sample_rejected(tmp_path):
    (tmp_path / "m").mkdir()
    ref = tmp_path / "ref.wav"
    write_tone(ref, 3.0)
    e = LocalEngine(tmp_path / "m", tmp_path / "out")
    e._check_models = lambda: None  # models not under test here
    with pytest.raises(EngineError) as ei:
        e.synthesize("hello", ref, {})
    assert "10 seconds" in str(ei.value)


def test_local_engine_close_releases_models(tmp_path):
    e = LocalEngine(tmp_path, tmp_path / "out")
    e._tts = object()
    e._vc = object()
    e.close()
    assert e._tts is None and e._vc is None


@pytest.mark.skipif(not os.environ.get("VOSTUDIO_MODELS"), reason="models not installed")
def test_local_engine_real_synthesis(tmp_path):
    ref = Path(os.environ["VOSTUDIO_REF"])
    e = LocalEngine(Path(os.environ["VOSTUDIO_MODELS"]), tmp_path)
    t = time.time()
    out = e.synthesize("This is a short test of the local voice engine.", ref, {})
    print("seconds", round(time.time() - t, 1), "peak_rss_kb", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    assert out.stat().st_size > 1000
