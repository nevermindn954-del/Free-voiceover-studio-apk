import json

import pytest

from vostudio.config import Config
from vostudio.engines.stub import StubEngine, write_tone
from vostudio.pipeline import ConsentError, run_pipeline

SCRIPT = " ".join(f"Word{i}" for i in range(40)) + "."


class NoLLM:
    def complete(self, prompt, json_mode=False):
        raise RuntimeError("offline")

    def close(self):
        self.closed = True


class CountingEngine(StubEngine):
    def __init__(self, d):
        super().__init__(d)
        self.calls = 0
        self.closed_at = None
        self.events = []

    def synthesize(self, text, ref, style):
        self.calls += 1
        return super().synthesize(text, ref, style)

    def close(self):
        self.events.append("engine_closed")


@pytest.fixture
def env(tmp_path):
    ref = tmp_path / "ref.wav"
    write_tone(ref, 12.0)
    return tmp_path, ref, Config(data_dir=tmp_path, engine="stub")


def good(text_by_engine):
    # transcriber that always matches the most recent script text
    return lambda p: text_by_engine.texts[-1]


def test_requires_consent(env):
    tmp, ref, cfg = env
    with pytest.raises(ConsentError):
        run_pipeline(SCRIPT, ref, False, cfg, lambda a, s: None, tmp / "job")


def test_empty_script_rejected(env):
    tmp, ref, cfg = env
    with pytest.raises(ValueError):
        run_pipeline("  ", ref, True, cfg, lambda a, s: None, tmp / "job")


def test_progress_reports_each_agent_in_order(env):
    tmp, ref, cfg = env
    eng = CountingEngine(tmp / "s")
    seen = []
    out = run_pipeline(SCRIPT, ref, True, cfg, lambda a, s: seen.append((a, s)), tmp / "job",
                       engine=eng, llm=NoLLM(), transcribe=good(eng))
    firsts = [a for a, s in seen if s == "running"]
    assert firsts == ["writer", "director", "voice", "qa", "mixer"]
    assert out["wav"].exists() and out["mp3"].exists()
    assert seen[-1] == ("mixer", "done")


def test_resume_skips_rendered_scenes(env):
    tmp, ref, cfg = env
    eng = CountingEngine(tmp / "s")
    run_pipeline(SCRIPT, ref, True, cfg, lambda a, s: None, tmp / "job", engine=eng, llm=NoLLM(), transcribe=good(eng))
    first = eng.calls
    assert first >= 2
    # simulate a kill before the last scene finished: mark it undone
    st = json.loads((tmp / "job" / "state.json").read_text())
    st["scenes"][-1]["done"] = False
    (tmp / "job" / "state.json").write_text(json.dumps(st))
    eng2 = CountingEngine(tmp / "s2")
    run_pipeline(SCRIPT, ref, True, cfg, lambda a, s: None, tmp / "job", engine=eng2, llm=NoLLM(), transcribe=good(eng2))
    assert eng2.calls == 1


def test_qa_retries_max_two_then_continues(env):
    tmp, ref, cfg = env
    eng = CountingEngine(tmp / "s")
    n = len(__import__("vostudio.text", fromlist=["x"]).split_scenes(SCRIPT))
    out = run_pipeline(SCRIPT, ref, True, cfg, lambda a, s: None, tmp / "job", engine=eng, llm=NoLLM(),
                       transcribe=lambda p: "completely wrong transcript")
    assert eng.calls == 3 * n  # 1 render + 2 retries per scene
    assert out["wav"].exists()


def test_engine_unload_after_voice_step(env):
    tmp, ref, cfg = env
    eng = CountingEngine(tmp / "s")

    def progress(agent, status):
        eng.events.append(f"{agent}:{status}")

    run_pipeline(SCRIPT, ref, True, cfg, progress, tmp / "job", engine=eng, llm=NoLLM(), transcribe=good(eng))
    assert eng.events.index("engine_closed") < eng.events.index("mixer:running")
