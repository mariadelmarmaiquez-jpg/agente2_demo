"""
Context management for long conversations.

When the conversation exceeds a configurable message threshold, the oldest
messages are summarised by the LLM and replaced with a single summary
message.  This keeps the effective context within the model's window while
preserving the essential information.

The summary is stored in a JSON file so it can be restored if the agent
restarts mid-session.
"""

import json
import threading
from pathlib import Path
from typing import Optional

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

# ---- Configuration ----

# Maximum number of recent messages to keep in full before summarising
MAX_RECENT_MESSAGES = 20

# When summarising, keep the most recent N messages intact and summarise
# everything before them.
KEEP_RECENT = 10

# ---- Storage for summaries ----

_DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data" / "memory"
_SUMMARY_FILE = _DATA_DIR / "conversation_summaries.json"
_lock = threading.Lock()


def _ensure_dir():
    _DATA_DIR.mkdir(parents=True, exist_ok=True)


def _load_summaries() -> dict:
    if not _SUMMARY_FILE.exists():
        return {}
    with open(_SUMMARY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_summaries(data: dict):
    _ensure_dir()
    with open(_SUMMARY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_summary(session_id: str, summary: str):
    """Persist the running summary for a session."""
    with _lock:
        data = _load_summaries()
        data[session_id] = summary
        _save_summaries(data)


def load_summary(session_id: str) -> Optional[str]:
    """Load the stored summary for a session, or None."""
    with _lock:
        data = _load_summaries()
        return data.get(session_id)


def needs_summarisation(messages: list) -> bool:
    """Return True if the conversation is long enough to warrant summarisation."""
    # Only count user/AI messages, not system messages
    count = sum(
        1 for m in messages
        if isinstance(m, (HumanMessage, AIMessage))
        or (isinstance(m, dict) and m.get("role") in ("user", "assistant"))
    )
    return count > MAX_RECENT_MESSAGES


def build_summary_prompt(messages_to_summarise: list) -> str:
    """
    Build a prompt that asks the LLM to summarise the given messages.
    """
    lines = []
    for msg in messages_to_summarise:
        if isinstance(msg, HumanMessage):
            lines.append(f"User: {msg.content}")
        elif isinstance(msg, AIMessage):
            lines.append(f"Assistant: {msg.content}")
        elif isinstance(msg, dict):
            role = msg.get("role", "unknown")
            lines.append(f"{role.capitalize()}: {msg.get('content', '')}")

    conversation_text = "\n".join(lines)

    return (
        "Summarise the following conversation in 3-5 sentences. "
        "Preserve key facts, user requests, decisions made, and any "
        "important context that would be needed to continue the conversation.\n\n"
        f"{conversation_text}\n\n"
        "Summary:"
    )


def split_messages(messages: list) -> tuple[list, list]:
    """
    Split messages into (old_messages_to_summarise, recent_messages_to_keep).

    System messages are always kept.  The most recent KEEP_RECENT user/AI
    messages are preserved; everything older is returned for summarisation.
    """
    # Separate system messages from conversation messages
    system_msgs = [m for m in messages if isinstance(m, SystemMessage)]
    conv_msgs = [m for m in messages if not isinstance(m, SystemMessage)]

    if len(conv_msgs) <= KEEP_RECENT:
        return [], messages  # nothing to summarise

    to_summarise = conv_msgs[:-KEEP_RECENT]
    to_keep = system_msgs + conv_msgs[-KEEP_RECENT:]

    return to_summarise, to_keep


def inject_summary(messages: list, summary: str) -> list:
    """
    Prepend a summary message at the beginning of the conversation
    (right after any system messages).
    """
    summary_msg = SystemMessage(
        content=f"[Summary of earlier conversation]\n{summary}"
    )

    system_msgs = [m for m in messages if isinstance(m, SystemMessage)]
    other_msgs = [m for m in messages if not isinstance(m, SystemMessage)]

    return system_msgs + [summary_msg] + other_msgs
