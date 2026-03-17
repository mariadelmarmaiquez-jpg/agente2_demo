"""Integration tests for Fase 2 — all components working together"""

import sys
import os
import inspect
import tempfile
import shutil
from pathlib import Path

import conftest  # noqa: F401 — sets up sys.path and env

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from agent.state import AgentState
from agent.graph import create_graph, _local_tool_map
from agent.answer import answer
from memory.persistent_memory import extract_facts, save_user_facts, format_memory_context
from memory.context_manager import (
    needs_summarisation,
    split_messages,
    build_summary_prompt,
    save_summary,
    load_summary,
    inject_summary,
    MAX_RECENT_MESSAGES,
)


class TempStorageContext:
    """Redirects both memory and summary storage to temp dirs."""

    def __init__(self):
        self._tmpdir = None

    def __enter__(self):
        import memory.persistent_memory as pm
        import memory.context_manager as cm

        self._tmpdir = tempfile.mkdtemp()
        tmp_path = type(pm._DATA_DIR)(self._tmpdir)

        self._orig_pm_dir = pm._DATA_DIR
        self._orig_pm_file = pm._MEMORY_FILE
        self._orig_cm_dir = cm._DATA_DIR
        self._orig_cm_file = cm._SUMMARY_FILE

        pm._DATA_DIR = tmp_path
        pm._MEMORY_FILE = tmp_path / "user_memory.json"
        cm._DATA_DIR = tmp_path
        cm._SUMMARY_FILE = tmp_path / "conversation_summaries.json"
        return self

    def __exit__(self, *args):
        import memory.persistent_memory as pm
        import memory.context_manager as cm

        pm._DATA_DIR = self._orig_pm_dir
        pm._MEMORY_FILE = self._orig_pm_file
        cm._DATA_DIR = self._orig_cm_dir
        cm._SUMMARY_FILE = self._orig_cm_file
        shutil.rmtree(self._tmpdir, ignore_errors=True)


# ================================================================
# AGENT STATE TESTS
# ================================================================

def test_agent_state_has_required_fields():
    """AgentState should have all fields needed for Fase 2"""
    annotations = AgentState.__annotations__

    required_fields = ["messages", "next", "tool_name", "user_id", "summary"]
    for field in required_fields:
        assert field in annotations, f"AgentState missing field: {field}"

    print("  PASS test_agent_state_has_required_fields")


# ================================================================
# GRAPH STRUCTURE TESTS
# ================================================================

def test_graph_has_manage_context_node():
    """Graph should include manage_context node for context management"""
    source = inspect.getsource(create_graph)

    assert "manage_context" in source, "Missing manage_context node in graph"
    print("  PASS test_graph_has_manage_context_node")


def test_graph_has_save_memory_node():
    """Graph should include save_memory node for persistent memory"""
    source = inspect.getsource(create_graph)

    assert "save_memory" in source, "Missing save_memory node in graph"
    print("  PASS test_graph_has_save_memory_node")


def test_graph_flow_order():
    """Verify graph flow: START -> manage_context -> router -> ... -> save_memory -> END"""
    source = inspect.getsource(create_graph)

    assert 'START, "manage_context"' in source, "Missing START -> manage_context edge"
    assert '"manage_context", "router"' in source, "Missing manage_context -> router edge"
    assert '"answer", "save_memory"' in source, "Missing answer -> save_memory edge"
    assert '"save_memory", END' in source, "Missing save_memory -> END edge"
    print("  PASS test_graph_flow_order")


def test_graph_uses_mcp_client():
    """Graph should use MCPClientWrapper for RAG tool execution"""
    source = inspect.getsource(create_graph)

    assert "mcp_client" in source, "Graph does not reference MCP client"
    assert "MCP_TOOLS" in source, "Graph does not check MCP_TOOLS"
    print("  PASS test_graph_uses_mcp_client")


def test_graph_local_tool_map():
    """Graph should have local tools mapped correctly"""
    expected_local_tools = ["search_knowledge", "web_search", "get_weather", "get_news"]
    for tool_name in expected_local_tools:
        assert tool_name in _local_tool_map, f"Missing local tool: {tool_name}"

    assert "search_documents" not in _local_tool_map, (
        "search_documents should NOT be in local tools — it goes via MCP"
    )
    print("  PASS test_graph_local_tool_map")


# ================================================================
# MEMORY + CONTEXT INTEGRATION
# ================================================================

def test_memory_extract_and_inject_flow():
    """Test the full flow: extract facts -> save -> format for context"""
    with TempStorageContext():
        user_id = "integration_user"

        user_msg = "My name is Maria and I live in Barcelona"
        facts = extract_facts(user_msg)
        assert len(facts) >= 1, f"Expected facts, got {facts}"

        save_user_facts(user_id, facts)

        ctx = format_memory_context(user_id)
        assert ctx is not None
        assert "maria" in ctx.lower() or "barcelona" in ctx.lower()

    print("  PASS test_memory_extract_and_inject_flow")


def test_context_manager_full_cycle():
    """Test summarisation cycle: detect -> split -> build prompt -> save -> inject"""
    with TempStorageContext():
        messages = []
        for i in range(MAX_RECENT_MESSAGES + 10):
            if i % 2 == 0:
                messages.append(HumanMessage(content=f"User message {i}"))
            else:
                messages.append(AIMessage(content=f"AI response {i}"))

        assert needs_summarisation(messages) is True

        to_summarise, to_keep = split_messages(messages)
        assert len(to_summarise) > 0
        assert len(to_keep) > 0

        prompt = build_summary_prompt(to_summarise)
        assert len(prompt) > 0

        session_id = "test_session"
        mock_summary = "User asked many questions. Agent responded to each."
        save_summary(session_id, mock_summary)

        loaded = load_summary(session_id)
        assert loaded == mock_summary

        injected = inject_summary(to_keep, mock_summary)
        summary_msgs = [m for m in injected if isinstance(m, SystemMessage) and "Summary" in m.content]
        assert len(summary_msgs) >= 1, "Summary not injected as SystemMessage"

    print("  PASS test_context_manager_full_cycle")


# ================================================================
# ANSWER NODE INTEGRATION
# ================================================================

def test_answer_prompt_supports_memory_and_summary():
    """Verify the answer node injects memory and summary into context"""
    source = inspect.getsource(answer)

    assert "format_memory_context" in source, "Answer does not inject persistent memory"
    assert "summary" in source, "Answer does not inject conversation summary"
    assert "SystemMessage" in source or "system_prompt" in source.lower(), (
        "Answer does not build system prompt"
    )
    print("  PASS test_answer_prompt_supports_memory_and_summary")


def test_agent_prompt_file_mentions_memory():
    """Verify the agent prompt text references user info and summary"""
    prompt_path = Path(__file__).resolve().parent.parent / "src" / "app" / "utils" / "prompts" / "agent_prompt.txt"
    assert prompt_path.exists(), f"Agent prompt file not found: {prompt_path}"

    content = prompt_path.read_text()

    assert "user" in content.lower(), "Prompt does not mention user information"
    assert "summary" in content.lower() or "context" in content.lower(), (
        "Prompt does not mention summary/context"
    )
    print("  PASS test_agent_prompt_file_mentions_memory")


# ================================================================
# ENV / CONFIG COMPLETENESS
# ================================================================

def test_env_has_all_fase2_vars():
    """Verify .env has all variables needed for Fase 2"""
    required = {
        "OLLAMA_BASE_URL": "LLM and embeddings server",
        "MODEL_NAME": "LLM model name",
        "EMBEDDING_MODEL": "Embedding model for RAG",
        "MCP_SERVER_PORT": "MCP server port",
        "MCP_SERVER_URL": "MCP server full URL",
    }

    missing = []
    for var, desc in required.items():
        if not os.getenv(var):
            missing.append(f"{var} ({desc})")

    assert len(missing) == 0, f"Missing .env vars: {', '.join(missing)}"
    print("  PASS test_env_has_all_fase2_vars")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  FASE 2 INTEGRATION TESTS")
    print("=" * 60)

    tests = [
        test_agent_state_has_required_fields,
        test_graph_has_manage_context_node,
        test_graph_has_save_memory_node,
        test_graph_flow_order,
        test_graph_uses_mcp_client,
        test_graph_local_tool_map,
        test_memory_extract_and_inject_flow,
        test_context_manager_full_cycle,
        test_answer_prompt_supports_memory_and_summary,
        test_agent_prompt_file_mentions_memory,
        test_env_has_all_fase2_vars,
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
        print("ALL FASE 2 INTEGRATION TESTS PASSED!\n")
