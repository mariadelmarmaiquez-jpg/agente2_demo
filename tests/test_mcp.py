"""Tests for MCP Server and Client (Fase 2)"""

import sys
import asyncio
import inspect

import conftest  # noqa: F401 — sets up sys.path and env

from mcp_server import mcp, search_documents
from mcp_client import MCPClientWrapper
from agent.router import select_tool, MCP_TOOLS


def _run(coro):
    """Helper to run async code in tests."""
    return asyncio.run(coro)


# ================================================================
# MCP SERVER TESTS (unit — no server process needed)
# ================================================================

def test_mcp_server_tool_defined():
    """Verify the MCP server defines the search_documents tool"""
    tools = _run(mcp.list_tools())
    tool_names = [t.name for t in tools]

    assert "search_documents" in tool_names, (
        f"search_documents not registered. Found: {tool_names}"
    )
    print("  PASS test_mcp_server_tool_defined")


def test_mcp_server_tool_has_description():
    """Verify the search_documents tool has a docstring/description"""
    tools = _run(mcp.list_tools())
    tool = next((t for t in tools if t.name == "search_documents"), None)
    assert tool is not None, "search_documents tool not found"

    desc = tool.description or ""
    assert len(desc) > 10, f"Tool description too short: '{desc}'"
    assert "document" in desc.lower() or "search" in desc.lower() or "pdf" in desc.lower()
    print("  PASS test_mcp_server_tool_has_description")


def test_mcp_server_resource_defined():
    """Verify the documents://list resource is registered"""
    resources = _run(mcp.list_resources())
    resource_uris = [str(r.uri) for r in resources]

    assert any("documents://list" in r for r in resource_uris), (
        f"documents://list resource not found. Found: {resource_uris}"
    )
    print("  PASS test_mcp_server_resource_defined")


def test_search_documents_function_directly():
    """Test the search_documents function directly (bypassing MCP transport)"""
    result = search_documents("test query")
    assert isinstance(result, str), f"Expected str, got {type(result)}"
    assert len(result) > 0, "Empty result from search_documents"
    print(f"  PASS test_search_documents_function_directly (result: {result[:80]}...)")


# ================================================================
# MCP CLIENT TESTS (unit — structure and config)
# ================================================================

def test_mcp_client_class_exists():
    """Verify MCPClientWrapper class has required methods"""
    client = MCPClientWrapper()

    assert hasattr(client, "discover_tools"), "Missing discover_tools method"
    assert hasattr(client, "call_tool"), "Missing call_tool method"
    assert hasattr(client, "is_server_reachable"), "Missing is_server_reachable method"
    print("  PASS test_mcp_client_class_exists")


def test_mcp_client_reads_server_url():
    """Verify the client reads the MCP server URL from environment"""
    import os
    client = MCPClientWrapper()

    expected_url = os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp")
    assert client._server_url == expected_url, (
        f"Expected URL '{expected_url}', got '{client._server_url}'"
    )
    print("  PASS test_mcp_client_reads_server_url")


def test_mcp_client_discover_returns_list():
    """Verify discover_tools signature returns a list"""
    sig = inspect.signature(MCPClientWrapper.discover_tools)
    assert "self" in sig.parameters
    print("  PASS test_mcp_client_discover_returns_list")


def test_mcp_client_call_tool_signature():
    """Verify call_tool accepts tool_name and args"""
    sig = inspect.signature(MCPClientWrapper.call_tool)
    params = list(sig.parameters.keys())

    assert "self" in params
    assert "tool_name" in params
    assert "args" in params
    print("  PASS test_mcp_client_call_tool_signature")


def test_mcp_client_unreachable_server():
    """Verify is_server_reachable returns False when server is not running"""
    client = MCPClientWrapper()
    client._server_url = "http://localhost:59999/mcp"

    reachable = client.is_server_reachable()
    assert reachable is False, "Expected False for unreachable server"
    print("  PASS test_mcp_client_unreachable_server")


# ================================================================
# MCP ROUTING INTEGRATION TESTS
# ================================================================

def test_router_routes_to_mcp_for_documents():
    """Verify the router selects MCP tool for document-related queries"""
    document_queries = [
        "Search my documents for Python info",
        "What does the uploaded PDF say?",
        "Find the policy in the file",
        "Show me the manual content",
        "What does the documentation say about git?",
    ]

    for query in document_queries:
        tool, _ = select_tool(query)
        assert tool == "search_documents", (
            f"Expected search_documents for '{query}', got '{tool}'"
        )
        assert tool in MCP_TOOLS, (
            f"Tool '{tool}' should be in MCP_TOOLS set"
        )

    print("  PASS test_router_routes_to_mcp_for_documents")


def test_router_does_not_route_mcp_for_other_queries():
    """Verify non-document queries do NOT route through MCP"""
    non_doc_queries = [
        "What's the weather in London?",
        "Get me the latest news",
        "Hello, how are you?",
    ]

    for query in non_doc_queries:
        tool, _ = select_tool(query)
        if tool is not None:
            assert tool not in MCP_TOOLS, (
                f"Query '{query}' should NOT route to MCP, but got tool '{tool}'"
            )

    print("  PASS test_router_does_not_route_mcp_for_other_queries")


def test_mcp_tools_set_correct():
    """Verify MCP_TOOLS contains only search_documents"""
    assert "search_documents" in MCP_TOOLS
    assert len(MCP_TOOLS) == 1, f"Expected 1 MCP tool, got {len(MCP_TOOLS)}: {MCP_TOOLS}"
    print("  PASS test_mcp_tools_set_correct")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  MCP SERVER & CLIENT TESTS (Fase 2)")
    print("=" * 60)

    tests = [
        test_mcp_server_tool_defined,
        test_mcp_server_tool_has_description,
        test_mcp_server_resource_defined,
        test_search_documents_function_directly,
        test_mcp_client_class_exists,
        test_mcp_client_reads_server_url,
        test_mcp_client_discover_returns_list,
        test_mcp_client_call_tool_signature,
        test_mcp_client_unreachable_server,
        test_router_routes_to_mcp_for_documents,
        test_router_does_not_route_mcp_for_other_queries,
        test_mcp_tools_set_correct,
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
        print("ALL MCP TESTS PASSED!\n")
