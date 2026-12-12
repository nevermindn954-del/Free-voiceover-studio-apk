"""Mixer agent: join scenes with pauses, normalize loudness, export WAV and MP3."""
import subprocess
import wave
from pathlib import Path


def mix(scene_wavs: list[tuple[Path, float]], out_dir: Path, name: str) -> dict[str, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = out_dir / f"{name}_raw.wav"
    params = None
    with wave.open(str(raw), "wb") as out:
        for path, pause in scene_wavs:
            with wave.open(str(path)) as w:
                p = (w.getnchannels(), w.getsampwidth(), w.getframerate())
                if params is None:
                    params = p
                    out.setnchannels(p[0]); out.setsampwidth(p[1]); out.setframerate(p[2])
                elif p != params:
                    raise ValueError("Scenes have different audio formats")
                out.writeframes(w.readframes(w.getnframes()))
            out.writeframes(b"\x00" * (int(params[2] * pause) * params[0] * params[1]))
    final_wav, final_mp3 = out_dir / f"{name}.wav", out_dir / f"{name}.mp3"
    rate = str(params[2])
    for cmd in (
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", "loudnorm", "-ar", rate, "-ac", "1", str(final_wav)],
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(final_wav), "-codec:a", "libmp3lame", "-q:a", "3", str(final_mp3)],
    ):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"ffmpeg failed: {r.stderr.strip()}")
    return {"wav": final_wav, "mp3": final_mp3}
