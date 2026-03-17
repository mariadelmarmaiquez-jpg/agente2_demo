"""FAISS vector store manager with singleton pattern"""

import threading
from typing import List, Optional
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from .embeddings import get_embeddings
from .document_loader import load_documents


class VectorStoreManager:
    """
    Singleton manager for FAISS vector store.
    Provides thread-safe lazy initialization.
    """

    _instance = None
    _lock = threading.Lock()
    _vector_store: Optional[FAISS] = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def _initialize(self):
        """
        Initialize the vector store (called on first query).
        Thread-safe lazy loading.
        """
        if self._initialized:
            return

        with self._lock:
            if self._initialized:
                return

            try:
                print("Initializing RAG system...")

                # Get embeddings
                embeddings = get_embeddings()

                # Load and chunk documents
                documents = load_documents()

                # Build FAISS index
                self._vector_store = FAISS.from_documents(documents, embeddings)

                self._initialized = True
                print("RAG system initialized successfully!")

            except Exception as e:
                print(f"Failed to initialize RAG system: {str(e)}")
                raise

    def search(self, query: str, k: int = 3) -> List[Document]:
        """
        Search for relevant documents.

        Args:
            query: Search query
            k: Number of results to return

        Returns:
            List of relevant Document objects with metadata
        """
        # Lazy initialization on first search
        if not self._initialized:
            self._initialize()

        if self._vector_store is None:
            raise RuntimeError("Vector store not initialized")

        # Perform similarity search
        results = self._vector_store.similarity_search(query, k=k)

        return results

    def reset(self):
        """Reset the vector store (useful for testing or reloading documents)"""
        with self._lock:
            self._vector_store = None
            self._initialized = False


# Singleton instance
_manager = VectorStoreManager()


def search_vector_store(query: str, k: int = 3) -> List[Document]:
    """
    Convenience function to search the vector store.

    Args:
        query: Search query
        k: Number of results to return

    Returns:
        List of relevant documents
    """
    return _manager.search(query, k=k)
