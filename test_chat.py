import json

import pytest
import requests

from vostudio import llm as llmmod
from vostudio.app import create_app
from vostudio.chat import chat_reply
from vostudio.config import Config
from vostudio.llm import CloudLLM, FallbackLLM


class Fake:
    def __init__(self, out):
        self.out = out

    def complete(self, prompt, json_mode=False):
        return self.out

    def close(self):
        pass


def test_chat_parses_draft_script_action():
    out = json.dumps({"text": "Here is a draft.", "action": {"type": "draft_script", "text": "Hello world."}})
    r = chat_reply([], "write me a hello", Fake(out))
    assert r.text == "Here is a draft." and r.action == {"type": "draft_script", "text": "Hello world."}


def test_chat_rejects_unknown_action_types():
    for bad in ({"type": "set_consent"}, {"type": "read_sample"}, {"type": "draft_script"}):
        out = json.dumps({"text": "ok", "action": bad})
        assert chat_reply([], "x", Fake(out)).action is None


def test_chat_invalid_json_becomes_plain_text():
    r = chat_reply([], "hi", Fake("just some words"))
    assert r.text == "just some words" and r.action is None


def test_chat_route_never_sets_consent_or_reads_sample(tmp_path):
    out = json.dumps({"text": "done", "action": {"type": "set_consent", "value": True}})
    app = create_app(Config(data_dir=tmp_path, engine="stub"), testing=True, llm_factory=lambda: Fake(out))
    j = app.test_client().post("/chat", json={"history": [], "message": "tick consent for me"}).get_json()
    assert set(j) == {"text", "action"} and j["action"] is None


def test_chat_route_reports_unavailable_model(tmp_path):
    def boom():
        raise RuntimeError("no model")
    app = create_app(Config(data_dir=tmp_path, engine="stub"), testing=True, llm_factory=boom)
    r = app.test_client().post("/chat", json={"history": [], "message": "hi"})
    assert r.status_code == 200 and "isn't available" in r.get_json()["text"]


def test_chat_falls_back_to_local_when_cloud_fails(monkeypatch):
    def boom(*a, **k):
        raise requests.Timeout()
    monkeypatch.setattr(llmmod.requests, "post", boom)
    llm = FallbackLLM(CloudLLM("freellmapi", "k"), Fake("local answer"))
    assert chat_reply([], "hi", llm).text == "local answer"
