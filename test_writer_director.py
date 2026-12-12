import json

from vostudio.agents.director import Scene, direct
from vostudio.agents.writer import write


class FakeLLM:
    def __init__(self, out):
        self.out = out

    def complete(self, prompt, json_mode=False):
        return self.out

    def close(self):
        pass


SCRIPT = "This is the first sentence of the script and it is fairly long. " * 3


def test_writer_falls_back_to_input_on_empty_output():
    assert write(SCRIPT, FakeLLM("")) == SCRIPT
    assert write(SCRIPT, FakeLLM("short")) == SCRIPT  # under half the input length


def test_writer_uses_good_output():
    good = SCRIPT.replace("fairly", "very")
    assert write(SCRIPT, FakeLLM(good)) == good.strip()


def test_director_rule_based_without_llm():
    text = " ".join(["word"] * 16) + ".\n\n" + " ".join(["more"] * 16) + "."
    scenes = direct(text, None)
    assert len(scenes) == 2
    assert scenes[0].pause_after == 1.0       # paragraph end
    assert scenes[1].pause_after == 0.5       # sentence end
    assert all(isinstance(s, Scene) and s.pace == "normal" for s in scenes)


def test_director_ignores_bad_llm_tags():
    text = " ".join(["word"] * 16) + "."
    for bad in ["garbage", json.dumps({"paces": ["sprint"]}), json.dumps([1, 2])]:
        assert direct(text, FakeLLM(bad))[0].pace == "normal"
    assert direct(text, FakeLLM(json.dumps({"paces": ["slow"]})))[0].pace == "slow"


def test_director_scene_indexes_sequential():
    text = " ".join(f"w{i}" for i in range(100))
    scenes = direct(text, None)
    assert [s.index for s in scenes] == list(range(len(scenes)))
