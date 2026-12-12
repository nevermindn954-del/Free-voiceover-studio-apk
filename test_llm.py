import json

import pytest
import requests

from vostudio import llm
from vostudio.config import Config
from vostudio.llm import CloudLLM, FallbackLLM, LocalLLM, get_llm


class Resp:
    def __init__(self, status=200, body=None):
        self.status_code = status
        self._body = body or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}")

    def json(self):
        return self._body


class FakeLocal:
    closed = False

    def complete(self, prompt, json_mode=False):
        return '{"from": "local"}' if json_mode else "local"

    def close(self):
        self.closed = True


def openai_body(text):
    return {"choices": [{"message": {"content": text}}]}


def test_cloud_off_by_default_uses_local(tmp_path):
    assert isinstance(get_llm(Config(data_dir=tmp_path)), LocalLLM)
    cfg = Config(data_dir=tmp_path, cloud_enabled=True, cloud_provider="groq", cloud_key="")
    assert isinstance(get_llm(cfg), LocalLLM)  # enabled but no key
    cfg.cloud_key = "k"
    assert isinstance(get_llm(cfg), FallbackLLM)


def test_cloud_429_falls_back_to_local(monkeypatch):
    monkeypatch.setattr(llm.requests, "post", lambda *a, **k: Resp(429))
    assert FallbackLLM(CloudLLM("groq", "k"), FakeLocal()).complete("hi") == "local"


def test_cloud_timeout_falls_back_to_local(monkeypatch):
    def boom(*a, **k):
        raise requests.Timeout()

    monkeypatch.setattr(llm.requests, "post", boom)
    assert FallbackLLM(CloudLLM("groq", "k"), FakeLocal()).complete("hi") == "local"


def test_cloud_invalid_json_falls_back_when_json_mode(monkeypatch):
    monkeypatch.setattr(llm.requests, "post", lambda *a, **k: Resp(200, openai_body("not json")))
    f = FallbackLLM(CloudLLM("groq", "k"), FakeLocal())
    assert json.loads(f.complete("hi", json_mode=True)) == {"from": "local"}
    assert f.complete("hi") == "not json"  # plain mode keeps cloud text


@pytest.mark.parametrize("provider,url_part,hdr", [
    ("groq", "api.groq.com", "Authorization"),
    ("openrouter", "openrouter.ai", "Authorization"),
    ("freellmapi", "127.0.0.1:3001/v1/chat/completions", "Authorization"),
    ("anthropic", "api.anthropic.com/v1/messages", "x-api-key"),
    ("gemini", "generativelanguage.googleapis.com", "x-goog-api-key"),
])
def test_each_provider_builds_expected_request(monkeypatch, provider, url_part, hdr):
    seen = {}

    def post(url, **k):
        seen["url"], seen["kw"] = url, k
        body = {"content": [{"text": "ok"}]} if provider == "anthropic" else (
            {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]} if provider == "gemini" else openai_body("ok"))
        return Resp(200, body)

    monkeypatch.setattr(llm.requests, "post", post)
    assert CloudLLM(provider, "SECRET").complete("PROMPT-TEXT") == "ok"
    assert url_part in seen["url"]
    assert "SECRET" in seen["kw"]["headers"][hdr]
    assert "PROMPT-TEXT" in json.dumps(seen["kw"]["json"])


def test_freellmapi_defaults_and_aliases():
    c = CloudLLM("freellmapi", "k")
    assert c.base_url == "http://127.0.0.1:3001/v1" and c.model == "auto"
    assert "auto" in llm.FREELLMAPI_MODELS and "fusion" in llm.FREELLMAPI_MODELS
    assert "claude-opus-5-5" in llm.FREELLMAPI_MODELS  # routing alias, not real Claude


def test_custom_requires_base_url_and_model():
    with pytest.raises(ValueError):
        CloudLLM("custom", "k")
    CloudLLM("custom", "k", base_url="http://x/v1", model="m")


def test_voice_sample_never_in_request(monkeypatch):
    seen = {}

    def post(url, **k):
        seen.update(k)
        return Resp(200, openai_body("ok"))

    monkeypatch.setattr(llm.requests, "post", post)
    CloudLLM("groq", "k").complete("only script text")
    assert "files" not in seen and "data" not in seen
