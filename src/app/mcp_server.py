"""
MCP Server that exposes a single RAG search tool via FastMCP.

The agent connects to this server as an MCP Client and uses the
search_documents tool to query the RAG pipeline (PDF → chunks →
Ollama embeddings → ChromaDB similarity search).
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from fastmcp import FastMCP

# Load environment variables
load_dotenv()

# Create MCP server instance
mcp = FastMCP("RAGServer")


# --- Single Tool: search_documents (RAG) ---

@mcp.tool
def search_documents(query: str) -> str:
    """Search through uploaded PDF documents to find relevant information.

    Receives a natural-language query, performs similarity search against the
    ChromaDB vector store, and returns the top-k most relevant text chunks
    together with source citations (filename, page number).

    Use this when the user asks about documents, PDFs, files, policies,
    manuals, or uploaded documentation.
    """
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
        return (
            "No documents directory found. "
            "Please create 'data/documents/' and add PDF files to search."
        )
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
    print("Registered tools: search_documents")
    print("Registered resources: documents://list")

    mcp.run(transport="streamable-http", host="0.0.0.0", port=port)
