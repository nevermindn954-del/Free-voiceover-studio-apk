"""Writer agent: tidy a script for speech."""
from ..llm import LLM

PROMPT = (
    "Rewrite this script so it reads naturally aloud: fix punctuation, spell out numbers and "
    "abbreviations, keep the meaning and the language. Return only the script.\n\n{script}"
)


def write(script: str, llm: LLM) -> str:
    try:
        out = llm.complete(PROMPT.format(script=script)).strip()
    except Exception:
        return script
    if not out or len(out) < len(script) / 2:
        return script
    return out
