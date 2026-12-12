"""Text utilities: scene splitting and word error rate."""
import re

_SENT_END = re.compile(r"(?<=[.!?।॥])\s+")


def split_scenes(script: str, min_words: int = 15, max_words: int = 25) -> list[str]:
    """Split a script into scenes of min_words..max_words (last may be shorter)."""
    if not script or not script.strip():
        raise ValueError("Script is empty")
    sentences = [s.split() for s in _SENT_END.split(script.strip()) if s.strip()]
    scenes: list[str] = []
    cur: list[str] = []

    def flush():
        nonlocal cur
        if cur:
            scenes.append(" ".join(cur))
            cur = []

    for sent in sentences:
        if len(cur) + len(sent) <= max_words:
            cur += sent
            if len(cur) >= min_words:
                flush()
            continue
        if len(cur) >= min_words:
            flush()
        rest = sent
        while cur or rest:
            room = max_words - len(cur)
            if len(rest) <= room:
                cur += rest
                rest = []
                if len(cur) >= min_words:
                    flush()
                break
            cur += rest[:room]
            rest = rest[room:]
            flush()
    flush()
    return scenes


def wer(reference: str, hypothesis: str) -> float:
    """Word-level edit distance divided by reference length."""
    r, h = reference.lower().split(), hypothesis.lower().split()
    if not r:
        return 0.0 if not h else 1.0
    prev = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        cur = [i]
        for j, hw in enumerate(h, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (rw != hw)))
        prev = cur
    return prev[-1] / len(r)
