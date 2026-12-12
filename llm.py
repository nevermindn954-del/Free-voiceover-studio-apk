"""LLM providers: on-device llama.cpp, optional cloud adapters, automatic fallback.

Only prompt text is ever sent to a cloud provider. Cloud is OFF unless enabled in Config.
"""
import json
from pathlib import Path
from typing import Protocol

import requests

from .config import Config

TIMEOUT = 30

# kind: openai (chat/completions) | anthropic | gemini
PROVIDERS = {
    "groq": {"kind": "openai", "base_url": "https://api.groq.com/openai/v1", "model": "llama-3.3-70b-versatile"},
    "openrouter": {"kind": "openai", "base_url": "https://openrouter.ai/api/v1",
                   "model": "meta-llama/llama-3.3-70b-instruct:free"},
    "freellmapi": {"kind": "openai", "base_url": "http://127.0.0.1:3001/v1", "model": "auto"},
    "anthropic": {"kind": "anthropic", "base_url": "https://api.anthropic.com/v1", "model": "claude-haiku-5-5"},
    "gemini": {"kind": "gemini", "base_url": "https://generativelanguage.googleapis.com/v1beta",
               "model": "gemini-2.5-flash"},
    "custom": {"kind": "openai", "base_url": "", "model": ""},
}

# Model names FreeLLMAPI accepts. The Claude names are routing aliases: FreeLLMAPI answers them
# with a free pool model unless the user pinned that family to a provider serving real Claude.
FREELLMAPI_MODELS = [
    "auto", "auto:fast", "auto:smart", "fusion",
    "claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-2", "claude-haiku-5-5",
]


class LLM(Protocol):
    def complete(self, prompt: str, json_mode: bool = False) -> str: ...
    def close(self) -> None: ...


class LocalLLM:
    """llama.cpp on-device model, loaded lazily and freed in close()."""

    def __init__(self, model_path: Path):
        self.model_path = Path(model_path)
        self._llm = None

    def complete(self, prompt: str, json_mode: bool = False) -> str:
        if self._llm is None:
            if not self.model_path.exists():
                raise FileNotFoundError(f"Missing LLM model: {self.model_path}. Run setup.sh.")
            from llama_cpp import Llama
            self._llm = Llama(model_path=str(self.model_path), n_ctx=2048, n_threads=4, verbose=False)
        kw = {"response_format": {"type": "json_object"}} if json_mode else {}
        out = self._llm.create_chat_completion(messages=[{"role": "user", "content": prompt}],
                                               max_tokens=512, **kw)
        return out["choices"][0]["message"]["content"]

    def close(self) -> None:
        self._llm = None


class CloudLLM:
    def __init__(self, provider: str, key: str, base_url: str = "", model: str = ""):
        if provider not in PROVIDERS:
            raise ValueError(f"Unknown provider: {provider}")
        p = PROVIDERS[provider]
        self.provider, self.key, self.kind = provider, key, p["kind"]
        self.base_url = (base_url or p["base_url"]).rstrip("/")
        self.model = model or p["model"]
        if not self.base_url or not self.model:
            raise ValueError(f"Provider '{provider}' needs a base URL and a model name")

    def complete(self, prompt: str, json_mode: bool = False) -> str:
        if self.kind == "anthropic":
            r = requests.post(f"{self.base_url}/messages", timeout=TIMEOUT,
                              headers={"x-api-key": self.key, "anthropic-version": "2023-06-01"},
                              json={"model": self.model, "max_tokens": 1024,
                                    "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            return r.json()["content"][0]["text"]
        if self.kind == "gemini":
            body = {"contents": [{"parts": [{"text": prompt}]}]}
            if json_mode:
                body["generationConfig"] = {"responseMimeType": "application/json"}
            r = requests.post(f"{self.base_url}/models/{self.model}:generateContent", timeout=TIMEOUT,
                              headers={"x-goog-api-key": self.key}, json=body)
            r.raise_for_status()
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]
        body = {"model": self.model, "messages": [{"role": "user", "content": prompt}]}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        r = requests.post(f"{self.base_url}/chat/completions", timeout=TIMEOUT,
                          headers={"Authorization": f"Bearer {self.key}"}, json=body)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    def close(self) -> None:
        pass


class FallbackLLM:
    """Try the cloud model; on any error, 429 or bad JSON, use the on-device model."""

    def __init__(self, cloud: LLM, local: LLM):
        self.cloud, self.local = cloud, local

    def complete(self, prompt: str, json_mode: bool = False) -> str:
        try:
            text = self.cloud.complete(prompt, json_mode)
            if json_mode:
                json.loads(text)
            return text
        except Exception:
            return self.local.complete(prompt, json_mode)

    def close(self) -> None:
        self.cloud.close()
        self.local.close()


def get_llm(cfg: Config) -> LLM:
    local = LocalLLM(Path(cfg.data_dir) / "models" / "qwen2.5-1.5b-instruct-q4_k_m.gguf")
    if cfg.cloud_enabled and cfg.cloud_key and cfg.cloud_provider:
        cloud = CloudLLM(cfg.cloud_provider, cfg.cloud_key, cfg.cloud_base_url, cfg.cloud_model)
        return FallbackLLM(cloud, local)
    return local
