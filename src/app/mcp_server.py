"""MCP Server exposing agent tools via FastMCP"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from fastmcp import FastMCP

# Load environment variables
load_dotenv()

# Create MCP server instance
mcp = FastMCP("AgentToolsServer")


# --- Tool: search_documents (RAG) ---

@mcp.tool
def search_documents(query: str) -> str:
    """Search through uploaded PDF documents to find relevant information.
    Use this when the user asks about documents, PDFs, files, policies, manuals,
    or uploaded documentation."""
    from tools.rag.vector_store import search_vector_store

    try:
        results = search_vector_store(query, k=3)

        if not results:
            return "No relevant information found in the uploaded documents."

        response_parts = []
        for i, doc in enumerate(results, start=1):
            content = doc.page_content.strip()
            filename = doc.metadata.get("filename", "Unknown")
            page = doc.metadata.get("page", "?")
            response_parts.append(
                f"**Result {i}** (from {filename}, page {page}):\n{content}\n"
            )

        response = "\n".join(response_parts)
        response += "\n---\nNote: These results are from your uploaded PDF documents."
        return response

    except FileNotFoundError:
        return "No documents directory found. Please create 'data/documents/' and add PDF files to search."
    except ValueError as e:
        return str(e)
    except Exception as e:
        error_msg = str(e)
        if "ollama pull" in error_msg:
            return error_msg
        return (
            f"Error searching documents: {error_msg}\n\n"
            "Make sure you have:\n"
            "1. Added PDF files to data/documents/\n"
            "2. Installed dependencies: pip install -r src/requirements.txt\n"
            "3. Downloaded embedding model: ollama pull nomic-embed-text"
        )


# --- Tool: search_knowledge ---

@mcp.tool
def search_knowledge(query: str) -> str:
    """Search the internal knowledge base for information about LangChain, LangGraph, and Ollama."""
    KNOWLEDGE_BASE = {
        "langchain": "LangChain is a framework for building applications with LLMs",
        "langgraph": "LangGraph allows you to create flows and agents using graphs",
        "ollama": "Ollama allows you to run open source models locally",
    }

    query_lower = query.lower()
    for key, value in KNOWLEDGE_BASE.items():
        if key in query_lower:
            return value
    return "No information found in the internal knowledge base"


# --- Tool: web_search ---

@mcp.tool
def web_search(query: str) -> str:
    """Search for information on the internet using DuckDuckGo."""
    from langchain_community.tools import DuckDuckGoSearchRun

    try:
        search_tool = DuckDuckGoSearchRun()
        result = search_tool.run(query)
        return result[:500]
    except Exception as e:
        return f"Web search error: {str(e)}"


# --- Tool: get_weather ---

@mcp.tool
def get_weather(city: str) -> str:
    """Get current weather information for a city."""
    import random

    temps = [15, 20, 25, 30, 22]
    conditions = ["sunny", "cloudy", "rainy"]
    temp = random.choice(temps)
    condition = random.choice(conditions)
    return f"{city}: {temp}\u00b0C, {condition}"


# --- Tool: get_news ---

@mcp.tool
def get_news(topic: str) -> str:
    """Get recent news about a specific topic."""
    news = [
        f"Breaking news on {topic}: Revolutionary breakthrough announced",
        f"{topic} news: Experts predict massive impact",
    ]
    return news[0]


# --- Resource: list available documents ---

@mcp.resource("documents://list")
def list_documents() -> str:
    """List available PDF files in the data/documents/ directory."""
    base_dir = Path(__file__).resolve().parent.parent.parent
    docs_path = base_dir / "data" / "documents"

    if not docs_path.exists():
        return "No documents directory found."

    pdf_files = list(docs_path.rglob("*.pdf"))
    if not pdf_files:
        return "No PDF files found."

    return "\n".join(f"- {f.name}" for f in pdf_files)


# --- Server entry point ---

if __name__ == "__main__":
    port = int(os.getenv("MCP_SERVER_PORT", "8000"))

    print(f"MCP Server starting on http://localhost:{port}")
    print("Registered tools: search_documents, search_knowledge, web_search, get_weather, get_news")
    print("Registered resources: documents://list")

    mcp.run(transport="streamable-http", host="0.0.0.0", port=port)
