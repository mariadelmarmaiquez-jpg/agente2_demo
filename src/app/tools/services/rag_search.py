"""RAG search tool for PDF documents"""

from langchain_core.tools import tool
from tools.rag.vector_store import search_vector_store
from utils.debug_logger import get_debug_logger

logger = get_debug_logger()


@tool
def search_documents(query: str) -> str:
    """Search through uploaded PDF documents to find relevant information. Use this when the user asks about documents, PDFs, files, policies, manuals, or uploaded documentation."""

    logger.rag(f"Searching documents for: '{query}'")

    try:
        # Search vector store
        results = search_vector_store(query, k=3)

        if not results:
            logger.rag("No results found")
            return "No relevant information found in the uploaded documents."

        logger.rag(f"Found {len(results)} relevant chunks")

        # Format results with source citations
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

        logger.rag(f"Returning {len(response)} chars")
        return response

    except FileNotFoundError:
        error_msg = "No documents directory found. Please create 'data/documents/' and add PDF files to search."
        logger.error(error_msg)
        return error_msg

    except ValueError as e:
        error_msg = str(e)
        logger.error(error_msg)
        return error_msg

    except Exception as e:
        error_msg = str(e)
        if "ollama pull" in error_msg:
            # Embedding model not available
            logger.error(f"Embedding model not available: {error_msg}")
            return error_msg
        else:
            logger.error(f"RAG search failed: {error_msg}")
            return (
                f"Error searching documents: {error_msg}\n\n"
                "Make sure you have:\n"
                "1. Added PDF files to data/documents/\n"
                "2. Installed dependencies: pip install -r src/requirements.txt\n"
                "3. Downloaded embedding model: ollama pull nomic-embed-text"
            )
