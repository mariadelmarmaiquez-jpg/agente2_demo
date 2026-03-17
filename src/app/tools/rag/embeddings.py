"""Ollama embeddings wrapper for RAG"""

import os
from dotenv import load_dotenv
from langchain_ollama import OllamaEmbeddings

# Load environment variables
load_dotenv()

def get_embeddings():
    """
    Get Ollama embeddings instance.

    Returns:
        OllamaEmbeddings: Configured embeddings instance

    Raises:
        Exception: If embedding model is not available
    """
    try:
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        model = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")

        embeddings = OllamaEmbeddings(
            base_url=base_url,
            model=model
        )

        # Test if model is available by embedding a test string
        embeddings.embed_query("test")

        return embeddings

    except Exception as e:
        raise Exception(
            f"Embedding model '{model}' not available. "
            f"Please run: ollama pull {model}\n"
            f"Error: {str(e)}"
        )
