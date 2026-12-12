"""Chat assistant. It may only draft a script or ask to start a generation; the user confirms."""
import json
from dataclasses import dataclass

from .llm import LLM

SYSTEM = (
    "You are the assistant inside a voiceover app. Help the user write and improve narration scripts. "
    'Reply ONLY as JSON: {"text": "<your reply>", "action": null}. When the user wants a script written '
    'or rewritten, set action to {"type": "draft_script", "text": "<the full script>"}. When they ask to '
    'generate or record the voiceover, set action to {"type": "start_generation"}. No other actions exist.'
)


@dataclass
class ChatReply:
    text: str
    action: dict | None = None


def _clean_action(action) -> dict | None:
    if not isinstance(action, dict):
        return None
    if action.get("type") == "start_generation":
        return {"type": "start_generation"}
    if action.get("type") == "draft_script" and isinstance(action.get("text"), str) and action["text"].strip():
        return {"type": "draft_script", "text": action["text"]}
    return None


def chat_reply(history: list[dict], user_msg: str, llm: LLM) -> ChatReply:
    lines = [SYSTEM, ""]
    for m in history[-10:]:
        who = "User" if m.get("role") == "user" else "Assistant"
        lines.append(f"{who}: {str(m.get('content', ''))[:2000]}")
    lines += [f"User: {user_msg[:4000]}", "Assistant:"]
    raw = llm.complete("\n".join(lines), json_mode=True)
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError
    except ValueError:
        return ChatReply(raw.strip(), None)
    text = data.get("text")
    return ChatReply(text if isinstance(text, str) and text else raw.strip(), _clean_action(data.get("action")))
