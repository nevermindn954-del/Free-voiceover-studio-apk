"""On-device voice engine: Kokoro ONNX base speech + kNN-VC voice conversion.

Both models load lazily and are freed in close(). If the converter (torch/kNN-VC)
is unavailable, base speech is produced and `warning` explains that the voice was not cloned.
"""
import itertools
import wave
from pathlib import Path

from .base import EngineError

_counter = itertools.count()
KOKORO_MODEL = "kokoro-v1.0.int8.onnx"
KOKORO_VOICES = "voices-v1.0.bin"
SPEED = {"slow": 0.9, "normal": 1.0, "fast": 1.1}


def _duration(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


class LocalEngine:
    def __init__(self, model_dir: Path, out_dir: Path):
        self.model_dir = Path(model_dir)
        self.out_dir = Path(out_dir)
        self._tts = None
        self._vc = None
        self.warning = ""

    def _check_models(self) -> None:
        for name in (KOKORO_MODEL, KOKORO_VOICES):
            if not (self.model_dir / name).exists():
                raise EngineError(f"Missing model file: {self.model_dir / name}. Run setup.sh.")

    def _load_tts(self):
        if self._tts is None:
            from kokoro_onnx import Kokoro
            self._tts = Kokoro(str(self.model_dir / KOKORO_MODEL), str(self.model_dir / KOKORO_VOICES))
        return self._tts

    def _load_vc(self):
        if self._vc is None:
            try:
                import torch
                self._vc = torch.hub.load("bshall/knn-vc", "knn_vc", prematched=True,
                                          trust_repo=True, pretrained=True, device="cpu")
            except Exception as e:  # torch missing or hub unreachable
                self.warning = f"Voice cloning unavailable ({e}); used the base voice."
                self._vc = False
        return self._vc or None

    def synthesize(self, text: str, speaker_ref: Path, style: dict) -> Path:
        self._check_models()
        if _duration(Path(speaker_ref)) < 10.0:
            raise EngineError("Voice sample must be at least 10 seconds long.")
        import soundfile as sf
        self.out_dir.mkdir(parents=True, exist_ok=True)
        base = self.out_dir / f"local_base_{next(_counter)}.wav"
        tts = self._load_tts()
        samples, rate = tts.create(text, voice="af_heart", speed=SPEED.get(style.get("pace", "normal"), 1.0), lang="en-us")
        sf.write(str(base), samples, rate, subtype="PCM_16")
        vc = self._load_vc()
        if vc is None:
            return base
        import torch
        import torchaudio
        matching = vc.get_matching_set([str(speaker_ref)])
        query = vc.get_features(str(base))
        out = vc.match(query, matching, topk=4)
        final = self.out_dir / f"local_{next(_counter)}.wav"
        torchaudio.save(str(final), out[None], 16000, encoding="PCM_S", bits_per_sample=16)
        return final

    def close(self) -> None:
        self._tts = None
        self._vc = None
