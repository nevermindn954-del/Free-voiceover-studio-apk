"""Client for a remote voice server (e.g. Chatterbox on Colab or a PC)."""
import itertools
import json
from pathlib import Path

import requests

from .base import EngineError

_counter = itertools.count()


class RemoteEngine:
    def __init__(self, url: str, out_dir: Path):
        self.url = url.rstrip("/")
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)

    def synthesize(self, text: str, speaker_ref: Path, style: dict) -> Path:
        try:
            with open(speaker_ref, "rb") as f:
                r = requests.post(
                    f"{self.url}/synthesize",
                    data={"text": text, "style": json.dumps(style)},
                    files={"speaker_ref": f},
                    timeout=300,
                )
            r.raise_for_status()
        except (requests.RequestException, OSError) as e:
            raise EngineError(f"Remote voice server failed: {e}") from e
        out = self.out_dir / f"remote_{next(_counter)}.wav"
        out.write_bytes(r.content)
        return out

    def close(self) -> None:
        pass
