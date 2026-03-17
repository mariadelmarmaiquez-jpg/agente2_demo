"""Tests for tool functionality"""

import sys
import os

# Add src/app to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'app'))

from tools import TOOLS


def test_tools_imported():
    """Test that all tools are imported correctly"""
    assert len(TOOLS) == 5, f"Expected 5 tools, got {len(TOOLS)}"

    tool_names = [tool.name for tool in TOOLS]

    expected_tools = [
        "search_knowledge",
        "web_search",
        "get_weather",
        "get_news",
        "search_documents"
    ]

    for expected in expected_tools:
        assert expected in tool_names, f"Tool '{expected}' not found in TOOLS"

    print(f"✓ test_tools_imported passed - Found {len(TOOLS)} tools")


def test_tools_have_descriptions():
    """Test that all tools have proper descriptions"""
    for tool in TOOLS:
        assert tool.description, f"Tool '{tool.name}' has no description"
        assert len(tool.description) > 10, f"Tool '{tool.name}' description too short"

    print("✓ test_tools_have_descriptions passed")


def test_knowledge_base_tool():
    """Test the hardcoded knowledge base tool"""
    from tools.services.knowledge_base import search_knowledge

    # Test LangChain query
    result = search_knowledge.invoke({"query": "What is LangChain?"})
    assert "LangChain" in result
    assert "framework" in result.lower()

    # Test LangGraph query
    result = search_knowledge.invoke({"query": "Tell me about LangGraph"})
    assert "LangGraph" in result
    assert "graph" in result.lower()

    # Test Ollama query
    result = search_knowledge.invoke({"query": "What is Ollama?"})
    assert "Ollama" in result
    assert "local" in result.lower()

    # Test unknown query
    result = search_knowledge.invoke({"query": "What is quantum physics?"})
    assert "No information found" in result

    print("✓ test_knowledge_base_tool passed")


if __name__ == "__main__":
    test_tools_imported()
    test_tools_have_descriptions()
    test_knowledge_base_tool()
    print("\n✅ All tool tests passed!")
