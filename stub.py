"""Test engine: writes a tone whose length scales with word count."""
import itertools
import math
import struct
import wave
from pathlib import Path

RATE = 16000
_counter = itertools.count()


def write_tone(path: Path, seconds: float) -> Path:
    n = int(RATE * seconds)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * 220 * i / RATE))) for i in range(n)))
    return Path(path)


class StubEngine:
    def __init__(self, out_dir: Path):
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.texts: list[str] = []

    def synthesize(self, text: str, speaker_ref: Path, style: dict) -> Path:
        self.texts.append(text)
        secs = 0.1 * len(text.split())
        return write_tone(self.out_dir / f"stub_{next(_counter)}.wav", secs)

    def close(self) -> None:
        pass
