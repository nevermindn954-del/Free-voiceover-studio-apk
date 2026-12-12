"""App configuration, stored as JSON on the device."""
import json
from dataclasses import dataclass, asdict, fields
from pathlib import Path


@dataclass
class Config:
    data_dir: Path = Path.home() / "voiceover-studio"
    engine: str = "local"          # local | remote | stub
    remote_url: str = ""
    cloud_enabled: bool = False    # Cloud Brain is OFF by default
    cloud_provider: str = ""       # gemini|groq|openrouter|anthropic|freellmapi|custom
    cloud_key: str = ""
    cloud_base_url: str = ""
    cloud_model: str = ""


def save_config(cfg: Config, path) -> None:
    d = asdict(cfg)
    d["data_dir"] = str(cfg.data_dir)
    Path(path).write_text(json.dumps(d, indent=2))


def load_config(path) -> Config:
    p = Path(path)
    if not p.exists():
        return Config()
    raw = json.loads(p.read_text())
    known = {f.name for f in fields(Config)}
    raw = {k: v for k, v in raw.items() if k in known}
    if "data_dir" in raw:
        raw["data_dir"] = Path(raw["data_dir"])
    return Config(**raw)
