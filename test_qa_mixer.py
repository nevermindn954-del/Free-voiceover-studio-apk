import wave

import pytest

from vostudio.agents.director import Scene
from vostudio.agents.mixer import mix
from vostudio.agents.qa import qa_scene
from vostudio.engines.stub import write_tone


def scene(text):
    return Scene(0, text, 0.5)


def test_qa_passes_matching_transcript(tmp_path):
    r = qa_scene(scene("hello brave new world"), tmp_path / "x.wav", lambda p: "Hello brave new world")
    assert r.ok and r.wer == 0.0


def test_qa_fails_above_threshold(tmp_path):
    r = qa_scene(scene("hello brave new world"), tmp_path / "x.wav", lambda p: "totally different words here")
    assert not r.ok and r.wer > 0.25


def test_qa_skips_non_latin_text(tmp_path):
    called = []
    r = qa_scene(scene("আমি বাংলায় গান গাই"), tmp_path / "x.wav", lambda p: called.append(1) or "")
    assert r.ok and r.note == "skipped" and not called


def _dur(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def test_mix_total_duration_includes_pauses(tmp_path):
    a, b = tmp_path / "a.wav", tmp_path / "b.wav"
    write_tone(a, 1.0)
    write_tone(b, 2.0)
    out = mix([(a, 0.5), (b, 1.0)], tmp_path / "out", "job")
    assert _dur(out["wav"]) == pytest.approx(4.5, abs=0.4)  # loudnorm may trim/pad slightly


def test_mix_outputs_wav_and_mp3(tmp_path):
    a = tmp_path / "a.wav"
    write_tone(a, 1.0)
    out = mix([(a, 0.5)], tmp_path / "out", "job")
    assert out["wav"].suffix == ".wav" and out["wav"].stat().st_size > 1000
    assert out["mp3"].suffix == ".mp3" and out["mp3"].stat().st_size > 500
