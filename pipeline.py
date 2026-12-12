"""Pipeline orchestrator: Writer -> Director -> Voice (+QA) -> Mixer, with resume."""
import hashlib
import json
import shutil
from pathlib import Path
from typing import Callable

from .agents.director import Scene, direct
from .agents.mixer import mix
from .agents.qa import WhisperTranscriber, qa_scene
from .agents.writer import write
from .config import Config
from .engines import get_engine
from .llm import get_llm

MAX_RETRIES = 2


class ConsentError(Exception):
    """The user has not confirmed they may use the voice sample."""


def _close(obj) -> None:
    if obj is not None and hasattr(obj, "close"):
        obj.close()


def run_pipeline(script: str, speaker_ref: Path, consent: bool, cfg: Config,
                 on_progress: Callable[[str, str], None], job_dir: Path, *,
                 engine=None, llm=None, transcribe=None) -> dict[str, Path]:
    if not consent:
        raise ConsentError("Confirm that the voice sample is yours or you have permission to use it.")
    if not script or not script.strip():
        raise ValueError("Script is empty")
    job_dir = Path(job_dir)
    job_dir.mkdir(parents=True, exist_ok=True)
    state_path = job_dir / "state.json"
    digest = hashlib.sha256(script.encode()).hexdigest()

    state = None
    if state_path.exists():
        saved = json.loads(state_path.read_text())
        if saved.get("hash") == digest:
            state = saved

    def save():
        state_path.write_text(json.dumps(state, indent=2))

    if state is None:
        llm = llm or get_llm(cfg)
        on_progress("writer", "running")
        cleaned = write(script, llm)
        on_progress("writer", "done")
        on_progress("director", "running")
        scenes = direct(cleaned, llm)
        on_progress("director", "done")
        _close(llm)
        state = {"hash": digest, "notes": [], "scenes": [
            {"index": s.index, "text": s.text, "pause_after": s.pause_after, "pace": s.pace, "wav": "", "done": False}
            for s in scenes]}
        save()
    else:
        on_progress("writer", "skipped")
        on_progress("director", "skipped")

    engine = engine or get_engine(cfg)
    transcriber = transcribe or WhisperTranscriber(Path(cfg.data_dir) / "models")
    on_progress("voice", "running")
    on_progress("qa", "running")
    qa_available = True
    try:
        for item in state["scenes"]:
            if item["done"] and (job_dir / item["wav"]).exists():
                continue
            scene = Scene(item["index"], item["text"], item["pause_after"], item["pace"])
            best, best_wer = None, 9.0
            for attempt in range(1 + MAX_RETRIES):
                take = engine.synthesize(scene.text, speaker_ref, {"pace": scene.pace})
                if not qa_available:
                    best = take
                    break
                try:
                    result = qa_scene(scene, take, transcriber)
                except Exception as e:  # Whisper missing or failed: accept the take
                    qa_available = False
                    state["notes"].append(f"QA unavailable: {e}")
                    best = take
                    break
                if result.wer < best_wer:
                    best, best_wer = take, result.wer
                if result.ok:
                    break
            if getattr(engine, "warning", ""):
                note = engine.warning
                if note not in state["notes"]:
                    state["notes"].append(note)
            dest = job_dir / f"scene_{item['index']}.wav"
            shutil.copyfile(best, dest)
            item["wav"], item["done"] = dest.name, True
            save()
    finally:
        _close(engine)
        _close(transcriber if transcribe is None else None)
    on_progress("voice", "done")
    on_progress("qa", "done" if qa_available else "skipped")

    on_progress("mixer", "running")
    out = mix([(job_dir / i["wav"], i["pause_after"]) for i in state["scenes"]], job_dir, "voiceover")
    on_progress("mixer", "done")
    return out
