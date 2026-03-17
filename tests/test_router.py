"""Tests for router functionality"""

import sys
import os

# Add src/app to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'app'))

from agent.router import extract_user_query, select_tool, TOOL_KEYWORDS
from langchain_core.messages import HumanMessage


def test_extract_user_query():
    """Test user query extraction from messages"""
    # Test with HumanMessage
    messages = [HumanMessage(content="Hello world")]
    assert extract_user_query(messages) == "Hello world"

    # Test with dict message
    messages = [{"role": "user", "content": "Test query"}]
    assert extract_user_query(messages) == "Test query"

    # Test with multiple messages (should get latest)
    messages = [
        {"role": "user", "content": "First"},
        {"role": "ai", "content": "Response"},
        {"role": "user", "content": "Second"}
    ]
    assert extract_user_query(messages) == "Second"

    print("✓ test_extract_user_query passed")


def test_select_tool():
    """Test tool selection based on keywords"""
    # Test weather tool
    tool, keywords = select_tool("What's the weather in London?")
    assert tool == "get_weather"
    assert "weather" in keywords

    # Test news tool
    tool, keywords = select_tool("Get me the latest news")
    assert tool == "get_news"
    assert "news" in keywords

    # Test web search
    tool, keywords = select_tool("Search for Python tutorials")
    assert tool == "web_search"
    assert "search for" in keywords or "search" in str(keywords)

    # Test knowledge base
    tool, keywords = select_tool("What is LangChain?")
    assert tool == "search_knowledge"
    assert "what is" in keywords

    # Test RAG documents
    tool, keywords = select_tool("What's in the uploaded documents?")
    assert tool == "search_documents"
    assert "document" in keywords or "uploaded" in keywords

    # Test no tool match
    tool, keywords = select_tool("Hello how are you?")
    assert tool is None
    assert keywords == []

    print("✓ test_select_tool passed")


def test_tool_keywords_coverage():
    """Ensure all tools have keyword mappings"""
    expected_tools = [
        "get_weather",
        "get_news",
        "web_search",
        "search_knowledge",
        "search_documents"
    ]

    for tool in expected_tools:
        assert tool in TOOL_KEYWORDS, f"Missing keywords for {tool}"
        assert len(TOOL_KEYWORDS[tool]) > 0, f"No keywords defined for {tool}"

    print("✓ test_tool_keywords_coverage passed")


if __name__ == "__main__":
    test_extract_user_query()
    test_select_tool()
    test_tool_keywords_coverage()
    print("\n✅ All router tests passed!")
