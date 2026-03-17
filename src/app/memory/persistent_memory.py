"""
Persistent memory system for storing user facts across conversations.

Stores key information about the user (name, preferences, mentioned topics)
in a JSON file keyed by user/session ID.  Facts are extracted after each
assistant turn and loaded at the start of every new turn so the LLM can
personalise responses.
"""

import json
import os
import re
import threading
from pathlib import Path
from typing import Optional

# Default storage directory
_DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data" / "memory"
_MEMORY_FILE = _DATA_DIR / "user_memory.json"
_lock = threading.Lock()


def _ensure_dir():
    """Create the memory directory if it doesn't exist."""
    _DATA_DIR.mkdir(parents=True, exist_ok=True)


def _load_all() -> dict:
    """Load the full memory file."""
    if not _MEMORY_FILE.exists():
        return {}
    with open(_MEMORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_all(data: dict):
    """Persist the full memory file."""
    _ensure_dir()
    with open(_MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ---- Patterns that indicate personal facts worth remembering ----

_FACT_PATTERNS = [
    # "My name is …" / "I'm called …"
    (r"(?:my name is|me llamo|i'?m called|i am called)\s+(\w+)", "name"),
    # "I live in …" / "Vivo en …"
    (r"(?:i live in|vivo en|i'?m from|soy de)\s+(.+?)(?:\.|,|$)", "location"),
    # "I work as …" / "I'm a …" (profession)
    (r"(?:i work as|trabajo como|i'?m a|soy)\s+([\w\s]+?)(?:\.|,|$)", "profession"),
    # "I like …" / "I prefer …"
    (r"(?:i (?:like|love|prefer|enjoy)|me gusta)\s+(.+?)(?:\.|,|$)", "preference"),
    # "My favourite … is …"
    (r"(?:my fav(?:ou?rite)?|mi favorit[oa]?)\s+(\w+)\s+is\s+(.+?)(?:\.|,|$)", "favourite"),
]


def extract_facts(text: str) -> list[dict]:
    """
    Extract personal facts from a user message using pattern matching.

    Returns a list of dicts like {"type": "name", "value": "Maria"}.
    """
    facts = []
    text_lower = text.lower().strip()

    for pattern, fact_type in _FACT_PATTERNS:
        match = re.search(pattern, text_lower, re.IGNORECASE)
        if match:
            value = " ".join(match.groups()).strip()
            if value:
                facts.append({"type": fact_type, "value": value})

    return facts


def save_user_facts(user_id: str, facts: list[dict]):
    """
    Save extracted facts for a user.  New facts are merged with existing
    ones; facts of the same type are updated (most recent wins).

    Args:
        user_id: Unique user or session identifier.
        facts:   List of {"type": …, "value": …} dicts.
    """
    if not facts:
        return

    with _lock:
        data = _load_all()
        user_data = data.get(user_id, {"facts": {}})

        for fact in facts:
            # Store by type so newer values overwrite older ones
            user_data["facts"][fact["type"]] = fact["value"]

        data[user_id] = user_data
        _save_all(data)


def load_user_facts(user_id: str) -> dict:
    """
    Load all stored facts for a user.

    Args:
        user_id: Unique user or session identifier.

    Returns:
        Dict of {fact_type: value}, e.g. {"name": "Maria", "location": "Madrid"}.
    """
    with _lock:
        data = _load_all()
        user_data = data.get(user_id, {})
        return user_data.get("facts", {})


def format_memory_context(user_id: str) -> Optional[str]:
    """
    Build a human-readable summary of what we know about the user,
    ready to be injected into the LLM system prompt.

    Returns None if we have no stored facts.
    """
    facts = load_user_facts(user_id)
    if not facts:
        return None

    lines = ["Known information about this user:"]
    for fact_type, value in facts.items():
        lines.append(f"  - {fact_type}: {value}")

    return "\n".join(lines)
