"""Tests for context management system (Fase 2)"""

import sys
import tempfile
import shutil

import conftest  # noqa: F401 — sets up sys.path and env

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from memory.context_manager import (
    needs_summarisation,
    split_messages,
    build_summary_prompt,
    save_summary,
    load_summary,
    inject_summary,
    MAX_RECENT_MESSAGES,
    KEEP_RECENT,
)


class TempSummaryStorage:
    """Context manager that redirects summary storage to a temp dir."""

    def __init__(self):
        self._orig_file = None
        self._orig_dir = None
        self._tmpdir = None

    def __enter__(self):
        import memory.context_manager as cm

        self._orig_file = cm._SUMMARY_FILE
        self._orig_dir = cm._DATA_DIR
        self._tmpdir = tempfile.mkdtemp()
        cm._DATA_DIR = type(cm._DATA_DIR)(self._tmpdir)
        cm._SUMMARY_FILE = cm._DATA_DIR / "conversation_summaries.json"
        return self

    def __exit__(self, *args):
        import memory.context_manager as cm

        cm._SUMMARY_FILE = self._orig_file
        cm._DATA_DIR = self._orig_dir
        shutil.rmtree(self._tmpdir, ignore_errors=True)


# ---- needs_summarisation tests ----

def test_no_summarisation_short_conversation():
    """Short conversations should NOT trigger summarisation"""
    messages = [HumanMessage(content=f"msg {i}") for i in range(5)]
    assert needs_summarisation(messages) is False
    print("  PASS test_no_summarisation_short_conversation")


def test_summarisation_triggered_long_conversation():
    """Conversations exceeding MAX_RECENT_MESSAGES should trigger summarisation"""
    messages = []
    for i in range(MAX_RECENT_MESSAGES + 5):
        if i % 2 == 0:
            messages.append(HumanMessage(content=f"User message {i}"))
        else:
            messages.append(AIMessage(content=f"AI response {i}"))

    assert needs_summarisation(messages) is True
    print("  PASS test_summarisation_triggered_long_conversation")


def test_summarisation_exact_threshold():
    """Exactly MAX_RECENT_MESSAGES should NOT trigger (only > triggers)"""
    messages = [HumanMessage(content=f"msg {i}") for i in range(MAX_RECENT_MESSAGES)]
    assert needs_summarisation(messages) is False
    print("  PASS test_summarisation_exact_threshold")


def test_system_messages_not_counted():
    """System messages should not count towards the threshold"""
    messages = [SystemMessage(content=f"sys {i}") for i in range(30)]
    assert needs_summarisation(messages) is False
    print("  PASS test_system_messages_not_counted")


def test_dict_messages_counted():
    """Dict-format messages with role user/assistant should be counted"""
    messages = [{"role": "user", "content": f"msg {i}"} for i in range(MAX_RECENT_MESSAGES + 1)]
    assert needs_summarisation(messages) is True
    print("  PASS test_dict_messages_counted")


# ---- split_messages tests ----

def test_split_preserves_recent():
    """split_messages should keep the KEEP_RECENT most recent messages"""
    total = KEEP_RECENT + 10
    conv = [HumanMessage(content=f"msg {i}") for i in range(total)]

    to_summarise, to_keep = split_messages(conv)

    assert len(to_summarise) == 10, f"Expected 10 to summarise, got {len(to_summarise)}"
    assert len(to_keep) == KEEP_RECENT, f"Expected {KEEP_RECENT} to keep, got {len(to_keep)}"

    # Verify the kept messages are the most recent
    assert to_keep[-1].content == f"msg {total - 1}"
    print("  PASS test_split_preserves_recent")


def test_split_preserves_system_messages():
    """System messages should always be in the kept group"""
    sys_msg = SystemMessage(content="System prompt")
    conv = [sys_msg] + [HumanMessage(content=f"msg {i}") for i in range(KEEP_RECENT + 5)]

    to_summarise, to_keep = split_messages(conv)

    system_in_keep = [m for m in to_keep if isinstance(m, SystemMessage)]
    assert len(system_in_keep) >= 1, "System message missing from kept messages"
    print("  PASS test_split_preserves_system_messages")


def test_split_short_conversation_no_split():
    """Short conversations should return empty to_summarise"""
    conv = [HumanMessage(content=f"msg {i}") for i in range(3)]
    to_summarise, to_keep = split_messages(conv)

    assert len(to_summarise) == 0
    assert len(to_keep) == 3
    print("  PASS test_split_short_conversation_no_split")


# ---- build_summary_prompt tests ----

def test_build_summary_prompt_contains_messages():
    """Summary prompt should include message contents"""
    messages = [
        HumanMessage(content="What is Python?"),
        AIMessage(content="Python is a programming language."),
    ]

    prompt = build_summary_prompt(messages)

    assert "What is Python?" in prompt
    assert "Python is a programming language." in prompt
    assert "User:" in prompt
    assert "Assistant:" in prompt
    assert "Summarise" in prompt or "Summary" in prompt
    print("  PASS test_build_summary_prompt_contains_messages")


def test_build_summary_prompt_handles_dicts():
    """Summary prompt should handle dict-format messages"""
    messages = [
        {"role": "user", "content": "Hello there"},
        {"role": "assistant", "content": "Hi!"},
    ]

    prompt = build_summary_prompt(messages)
    assert "Hello there" in prompt
    assert "Hi!" in prompt
    print("  PASS test_build_summary_prompt_handles_dicts")


# ---- save_summary / load_summary tests ----

def test_save_and_load_summary():
    """Test persisting and loading a conversation summary"""
    with TempSummaryStorage():
        session_id = "sess_001"
        summary_text = "The user asked about Python and the agent explained it."

        save_summary(session_id, summary_text)
        loaded = load_summary(session_id)

        assert loaded == summary_text, f"Expected '{summary_text}', got '{loaded}'"

    print("  PASS test_save_and_load_summary")


def test_load_nonexistent_summary():
    """Loading a non-existent session should return None"""
    with TempSummaryStorage():
        loaded = load_summary("nonexistent_session")
        assert loaded is None, f"Expected None, got {loaded}"

    print("  PASS test_load_nonexistent_summary")


def test_summary_update_overwrites():
    """Saving a new summary should overwrite the old one"""
    with TempSummaryStorage():
        session_id = "sess_002"
        save_summary(session_id, "First summary")
        save_summary(session_id, "Updated summary")

        loaded = load_summary(session_id)
        assert loaded == "Updated summary"

    print("  PASS test_summary_update_overwrites")


def test_multiple_sessions_isolated():
    """Different sessions should have independent summaries"""
    with TempSummaryStorage():
        save_summary("sess_a", "Summary A")
        save_summary("sess_b", "Summary B")

        assert load_summary("sess_a") == "Summary A"
        assert load_summary("sess_b") == "Summary B"

    print("  PASS test_multiple_sessions_isolated")


# ---- inject_summary tests ----

def test_inject_summary_adds_system_message():
    """inject_summary should add a SystemMessage with the summary"""
    messages = [
        SystemMessage(content="You are a helpful assistant"),
        HumanMessage(content="Hello"),
    ]

    result = inject_summary(messages, "User previously asked about weather.")

    assert len(result) == 3, f"Expected 3 messages, got {len(result)}"

    system_msgs = [m for m in result if isinstance(m, SystemMessage)]
    assert len(system_msgs) == 2, f"Expected 2 system messages, got {len(system_msgs)}"

    summary_found = any("User previously asked about weather." in m.content for m in system_msgs)
    assert summary_found, "Summary not found in injected messages"

    assert isinstance(result[-1], HumanMessage)
    print("  PASS test_inject_summary_adds_system_message")


def test_inject_summary_no_system_messages():
    """inject_summary should work even without existing system messages"""
    messages = [HumanMessage(content="Hi")]

    result = inject_summary(messages, "Previous context here.")

    assert len(result) == 2
    assert isinstance(result[0], SystemMessage)
    assert "Previous context here." in result[0].content
    print("  PASS test_inject_summary_no_system_messages")


# ---- Configuration value tests ----

def test_config_values():
    """Verify that configuration constants are reasonable"""
    assert MAX_RECENT_MESSAGES > 0, "MAX_RECENT_MESSAGES must be positive"
    assert KEEP_RECENT > 0, "KEEP_RECENT must be positive"
    assert KEEP_RECENT <= MAX_RECENT_MESSAGES, "KEEP_RECENT should not exceed MAX_RECENT_MESSAGES"
    print("  PASS test_config_values")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  CONTEXT MANAGEMENT TESTS (Fase 2)")
    print("=" * 60)

    tests = [
        test_no_summarisation_short_conversation,
        test_summarisation_triggered_long_conversation,
        test_summarisation_exact_threshold,
        test_system_messages_not_counted,
        test_dict_messages_counted,
        test_split_preserves_recent,
        test_split_preserves_system_messages,
        test_split_short_conversation_no_split,
        test_build_summary_prompt_contains_messages,
        test_build_summary_prompt_handles_dicts,
        test_save_and_load_summary,
        test_load_nonexistent_summary,
        test_summary_update_overwrites,
        test_multiple_sessions_isolated,
        test_inject_summary_adds_system_message,
        test_inject_summary_no_system_messages,
        test_config_values,
    ]

    passed = 0
    failed = 0

    for test_fn in tests:
        try:
            test_fn()
            passed += 1
        except AssertionError as e:
            print(f"  FAIL {test_fn.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"  ERROR {test_fn.__name__}: {e}")
            failed += 1

    print(f"\nResults: {passed} passed, {failed} failed")

    if failed > 0:
        sys.exit(1)
    else:
        print("ALL CONTEXT MANAGEMENT TESTS PASSED!\n")
