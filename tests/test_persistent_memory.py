"""Tests for persistent memory system (Fase 2)"""

import sys
import tempfile
import threading

import conftest  # noqa: F401 — sets up sys.path and env

from memory.persistent_memory import (
    extract_facts,
    save_user_facts,
    load_user_facts,
    format_memory_context,
)


class TempMemoryStorage:
    """Context manager that redirects memory storage to a temp file."""

    def __init__(self):
        self._orig_file = None
        self._orig_dir = None
        self._tmpdir = None

    def __enter__(self):
        import memory.persistent_memory as pm
        import shutil

        self._orig_file = pm._MEMORY_FILE
        self._orig_dir = pm._DATA_DIR
        self._tmpdir = tempfile.mkdtemp()
        pm._DATA_DIR = type(pm._DATA_DIR)(self._tmpdir)
        pm._MEMORY_FILE = pm._DATA_DIR / "user_memory.json"
        return self

    def __exit__(self, *args):
        import memory.persistent_memory as pm
        import shutil

        pm._MEMORY_FILE = self._orig_file
        pm._DATA_DIR = self._orig_dir
        shutil.rmtree(self._tmpdir, ignore_errors=True)


# ---- extract_facts tests ----

def test_extract_name():
    """Test extracting user name from message"""
    facts = extract_facts("My name is Maria")
    assert len(facts) >= 1, f"Expected at least 1 fact, got {len(facts)}"
    names = [f for f in facts if f["type"] == "name"]
    assert len(names) == 1, f"Expected 1 name fact, got {names}"
    assert "maria" in names[0]["value"].lower()
    print("  PASS test_extract_name")


def test_extract_location():
    """Test extracting location from message"""
    facts = extract_facts("I live in Madrid")
    assert len(facts) >= 1
    locations = [f for f in facts if f["type"] == "location"]
    assert len(locations) == 1
    assert "madrid" in locations[0]["value"].lower()
    print("  PASS test_extract_location")


def test_extract_preference():
    """Test extracting preferences from message"""
    facts = extract_facts("I like programming in Python")
    assert len(facts) >= 1
    prefs = [f for f in facts if f["type"] == "preference"]
    assert len(prefs) == 1
    assert "python" in prefs[0]["value"].lower()
    print("  PASS test_extract_preference")


def test_extract_no_facts():
    """Test that random messages return no facts"""
    facts = extract_facts("What is the weather today?")
    assert len(facts) == 0, f"Expected 0 facts from weather query, got {facts}"
    print("  PASS test_extract_no_facts")


def test_extract_spanish_name():
    """Test extracting name in Spanish"""
    facts = extract_facts("Me llamo Carlos")
    names = [f for f in facts if f["type"] == "name"]
    assert len(names) == 1
    assert "carlos" in names[0]["value"].lower()
    print("  PASS test_extract_spanish_name")


# ---- save / load tests ----

def test_save_and_load_facts():
    """Test saving and loading user facts"""
    with TempMemoryStorage():
        user_id = "test_user_1"

        # Save facts
        facts = [{"type": "name", "value": "Maria"}, {"type": "location", "value": "Madrid"}]
        save_user_facts(user_id, facts)

        # Load and verify
        loaded = load_user_facts(user_id)
        assert loaded.get("name") == "Maria", f"Expected 'Maria', got {loaded.get('name')}"
        assert loaded.get("location") == "Madrid", f"Expected 'Madrid', got {loaded.get('location')}"

    print("  PASS test_save_and_load_facts")


def test_load_nonexistent_user():
    """Test loading facts for a user that doesn't exist"""
    with TempMemoryStorage():
        loaded = load_user_facts("nonexistent_user")
        assert loaded == {}, f"Expected empty dict, got {loaded}"

    print("  PASS test_load_nonexistent_user")


def test_facts_overwrite_same_type():
    """Test that newer facts of the same type overwrite older ones"""
    with TempMemoryStorage():
        user_id = "test_user_2"

        save_user_facts(user_id, [{"type": "name", "value": "Maria"}])
        save_user_facts(user_id, [{"type": "name", "value": "Carmen"}])

        loaded = load_user_facts(user_id)
        assert loaded["name"] == "Carmen", f"Expected 'Carmen', got {loaded['name']}"

    print("  PASS test_facts_overwrite_same_type")


def test_multiple_users_isolated():
    """Test that different users have isolated memory"""
    with TempMemoryStorage():
        save_user_facts("user_a", [{"type": "name", "value": "Alice"}])
        save_user_facts("user_b", [{"type": "name", "value": "Bob"}])

        facts_a = load_user_facts("user_a")
        facts_b = load_user_facts("user_b")

        assert facts_a["name"] == "Alice"
        assert facts_b["name"] == "Bob"

    print("  PASS test_multiple_users_isolated")


def test_save_empty_facts():
    """Test that saving empty facts list does nothing"""
    with TempMemoryStorage():
        save_user_facts("user_x", [])
        loaded = load_user_facts("user_x")
        assert loaded == {}

    print("  PASS test_save_empty_facts")


# ---- format_memory_context tests ----

def test_format_memory_context_with_facts():
    """Test formatting memory context for prompt injection"""
    with TempMemoryStorage():
        user_id = "test_fmt"
        save_user_facts(user_id, [
            {"type": "name", "value": "Maria"},
            {"type": "location", "value": "Madrid"},
        ])

        ctx = format_memory_context(user_id)
        assert ctx is not None, "Expected non-None context"
        assert "name" in ctx
        assert "Maria" in ctx
        assert "location" in ctx
        assert "Madrid" in ctx

    print("  PASS test_format_memory_context_with_facts")


def test_format_memory_context_no_facts():
    """Test formatting memory context when no facts exist"""
    with TempMemoryStorage():
        ctx = format_memory_context("nobody")
        assert ctx is None, f"Expected None, got {ctx}"

    print("  PASS test_format_memory_context_no_facts")


# ---- thread safety test ----

def test_concurrent_saves():
    """Test that concurrent saves don't corrupt the file"""
    with TempMemoryStorage():
        errors = []

        def save_for_user(uid):
            try:
                save_user_facts(uid, [{"type": "name", "value": f"User_{uid}"}])
            except Exception as e:
                errors.append(str(e))

        threads = [threading.Thread(target=save_for_user, args=(f"u{i}",)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0, f"Concurrent save errors: {errors}"

        # Verify all saved correctly
        for i in range(10):
            facts = load_user_facts(f"u{i}")
            assert facts["name"] == f"User_u{i}"

    print("  PASS test_concurrent_saves")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  PERSISTENT MEMORY TESTS (Fase 2)")
    print("=" * 60)

    tests = [
        test_extract_name,
        test_extract_location,
        test_extract_preference,
        test_extract_no_facts,
        test_extract_spanish_name,
        test_save_and_load_facts,
        test_load_nonexistent_user,
        test_facts_overwrite_same_type,
        test_multiple_users_isolated,
        test_save_empty_facts,
        test_format_memory_context_with_facts,
        test_format_memory_context_no_facts,
        test_concurrent_saves,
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
        print("ALL PERSISTENT MEMORY TESTS PASSED!\n")
