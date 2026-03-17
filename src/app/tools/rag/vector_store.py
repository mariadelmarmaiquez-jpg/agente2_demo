"""ChromaDB vector store manager with singleton pattern"""

import threading
from pathlib import Path
from typing import List, Optional
import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document
from .embeddings import get_embeddings
from .document_loader import load_documents


# Persistent storage path
_CHROMA_PERSIST_DIR = str(
    Path(__file__).resolve().parent.parent.parent.parent.parent / "data" / "chromadb"
)
_COLLECTION_NAME = "rag_documents"


class VectorStoreManager:
    """
    Singleton manager for ChromaDB vector store.
    Provides thread-safe lazy initialization with persistent storage.
    """

    _instance = None
    _lock = threading.Lock()
    _vector_store: Optional[Chroma] = None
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
                print("Initializing RAG system with ChromaDB...")

                embeddings = get_embeddings()

                # Create persistent ChromaDB client
                client = chromadb.PersistentClient(path=_CHROMA_PERSIST_DIR)

                # Check if collection already has documents
                self._vector_store = Chroma(
                    client=client,
                    collection_name=_COLLECTION_NAME,
                    embedding_function=embeddings,
                )

                existing_count = self._vector_store._collection.count()

                if existing_count == 0:
                    # First run: load and index documents
                    print("No existing index found. Loading documents...")
                    documents = load_documents()

                    self._vector_store.add_documents(documents)
                    print(f"Indexed {len(documents)} chunks into ChromaDB.")
                else:
                    print(f"Loaded existing ChromaDB index with {existing_count} chunks.")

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
        if not self._initialized:
            self._initialize()

        if self._vector_store is None:
            raise RuntimeError("Vector store not initialized")

        results = self._vector_store.similarity_search(query, k=k)

        return results

    def reset(self):
        """Reset the vector store (useful for testing or reloading documents)"""
        with self._lock:
            if self._vector_store is not None:
                try:
                    client = chromadb.PersistentClient(path=_CHROMA_PERSIST_DIR)
                    client.delete_collection(_COLLECTION_NAME)
                except Exception:
                    pass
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
