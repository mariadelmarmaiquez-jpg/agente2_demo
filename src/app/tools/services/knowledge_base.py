"""Internal knowledge base tool"""

from langchain_core.tools import tool

@tool
def search_knowledge(query: str) -> str:
    """Search the internal knowledge base for information about LangChain, LangGraph, and Ollama."""
    
    KNOWLEDGE_BASE = {
        "langchain": "LangChain is a framework for building applications with LLMs",
        "langgraph": "LangGraph allows you to create flows and agents using graphs",
        "ollama": "Ollama allows you to run open source models locally"
    }

    query_lower = query.lower()

    for key, value in KNOWLEDGE_BASE.items():
        if key in query_lower:
            return value
    return "No information found in the internal knowledge base"