"""Director agent: split into scenes and mark pacing and pauses."""
import json
import re
from dataclasses import dataclass

from ..llm import LLM
from ..text import split_scenes

PACES = {"slow", "normal", "fast"}


@dataclass
class Scene:
    index: int
    text: str
    pause_after: float
    pace: str = "normal"


def direct(script: str, llm: LLM | None) -> list[Scene]:
    scenes: list[Scene] = []
    paragraphs = [p for p in re.split(r"\n\s*\n", script.strip()) if p.strip()]
    for pi, para in enumerate(paragraphs):
        chunks = split_scenes(para)
        for ci, text in enumerate(chunks):
            last_in_para = ci == len(chunks) - 1
            last_overall = last_in_para and pi == len(paragraphs) - 1
            if last_in_para and not last_overall:
                pause = 1.0
            elif text.rstrip()[-1:] in ".!?।":
                pause = 0.5
            else:
                pause = 0.3
            scenes.append(Scene(len(scenes), text, pause))
    if llm is not None and scenes:
        _apply_paces(scenes, llm)
    return scenes


def _apply_paces(scenes: list[Scene], llm: LLM) -> None:
    prompt = (
        f'For each of these {len(scenes)} narration scenes choose a pace: "slow", "normal" or "fast". '
        'Reply as JSON: {"paces": [...]} with exactly one entry per scene.\n\n'
        + "\n".join(f"{s.index + 1}. {s.text}" for s in scenes)
    )
    try:
        data = json.loads(llm.complete(prompt, json_mode=True))
        paces = data["paces"]
    except Exception:
        return
    if not isinstance(paces, list) or len(paces) != len(scenes) or not all(p in PACES for p in paces):
        return
    for s, p in zip(scenes, paces):
        s.pace = p
