"""Voice engine interface."""
from pathlib import Path
from typing import Protocol


class EngineError(Exception):
    """Raised when a voice engine cannot produce audio."""


class VoiceEngine(Protocol):
    def synthesize(self, text: str, speaker_ref: Path, style: dict) -> Path:
        """Return a 16-bit mono WAV of `text` spoken in the reference voice."""

    def close(self) -> None:
        """Free any loaded models."""
