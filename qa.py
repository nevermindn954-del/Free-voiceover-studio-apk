"""QA agent: transcribe a rendered scene and compare it to its script text."""
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from ..text import wer
from .director import Scene


@dataclass
class QAResult:
    ok: bool
    wer: float
    note: str = ""


def qa_scene(scene: Scene, wav: Path, transcribe: Callable[[Path], str], threshold: float = 0.25) -> QAResult:
    if not re.search(r"[A-Za-z]", scene.text):
        return QAResult(True, 0.0, "skipped")  # Whisper tiny is unreliable outside Latin text
    score = wer(re.sub(r"[^\w\s']", "", scene.text), re.sub(r"[^\w\s']", "", transcribe(wav)))
    return QAResult(score <= threshold, score, "")


class WhisperTranscriber:
    """faster-whisper tiny, loaded lazily and freed in close()."""

    def __init__(self, model_dir: Path | None = None):
        self._model = None
        self.model_dir = model_dir

    def __call__(self, wav: Path) -> str:
        if self._model is None:
            from faster_whisper import WhisperModel
            self._model = WhisperModel("tiny", device="cpu", compute_type="int8",
                                       download_root=str(self.model_dir) if self.model_dir else None)
        segments, _ = self._model.transcribe(str(wav), language="en")
        return " ".join(s.text.strip() for s in segments)

    def close(self) -> None:
        self._model = None
