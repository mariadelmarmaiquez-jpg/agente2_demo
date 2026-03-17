"""Tests for RAG pipeline components (Fase 2)"""

import sys
import os
import inspect
import re
from pathlib import Path

import conftest  # noqa: F401 — sets up sys.path and env

from tools.rag.document_loader import load_documents
from tools.rag.embeddings import get_embeddings
from tools.rag.vector_store import search_vector_store, VectorStoreManager, _CHROMA_PERSIST_DIR
from tools.services.rag_search import search_documents
from tools import TOOLS

BASE_DIR = Path(__file__).resolve().parent.parent


# ================================================================
# DOCUMENT LOADER TESTS
# ================================================================

def test_document_loader_module_imports():
    """Verify document_loader module imports correctly"""
    assert callable(load_documents)
    print("  PASS test_document_loader_module_imports")


def test_document_loader_raises_on_missing_dir():
    """load_documents should raise FileNotFoundError for missing directory"""
    try:
        load_documents("nonexistent_dir_xyz")
        assert False, "Expected FileNotFoundError"
    except FileNotFoundError:
        pass  # expected

    print("  PASS test_document_loader_raises_on_missing_dir")


def test_document_loader_uses_chunking():
    """Verify that RecursiveCharacterTextSplitter is used with proper config"""
    import tools.rag.document_loader as dl

    source = inspect.getsource(dl.load_documents)

    assert "RecursiveCharacterTextSplitter" in source, "Missing text splitter"
    assert "chunk_size" in source, "Missing chunk_size config"
    assert "chunk_overlap" in source, "Missing chunk_overlap config"
    print("  PASS test_document_loader_uses_chunking")


def test_document_loader_chunk_config_values():
    """Verify chunk_size and chunk_overlap have reasonable values"""
    import tools.rag.document_loader as dl

    source = inspect.getsource(dl.load_documents)

    chunk_size_match = re.search(r"chunk_size\s*=\s*(\d+)", source)
    assert chunk_size_match, "Could not find chunk_size value"
    chunk_size = int(chunk_size_match.group(1))
    assert 100 <= chunk_size <= 5000, f"chunk_size {chunk_size} outside reasonable range"

    chunk_overlap_match = re.search(r"chunk_overlap\s*=\s*(\d+)", source)
    assert chunk_overlap_match, "Could not find chunk_overlap value"
    chunk_overlap = int(chunk_overlap_match.group(1))
    assert 0 < chunk_overlap < chunk_size, f"chunk_overlap {chunk_overlap} invalid vs chunk_size {chunk_size}"

    print(f"  PASS test_document_loader_chunk_config_values (size={chunk_size}, overlap={chunk_overlap})")


def test_document_loader_adds_metadata():
    """Verify documents get metadata (filename, page, source)"""
    import tools.rag.document_loader as dl

    source = inspect.getsource(dl.load_documents)

    assert "filename" in source, "Missing filename metadata"
    assert "page" in source, "Missing page metadata"
    assert "source" in source, "Missing source metadata"
    print("  PASS test_document_loader_adds_metadata")


def test_documents_directory_exists():
    """Verify the data/documents directory exists with PDF files"""
    docs_path = BASE_DIR / "data" / "documents"

    assert docs_path.exists(), f"Documents directory not found: {docs_path}"

    pdfs = list(docs_path.rglob("*.pdf"))
    assert len(pdfs) > 0, f"No PDF files in {docs_path}"

    print(f"  PASS test_documents_directory_exists ({len(pdfs)} PDF files found)")


# ================================================================
# EMBEDDINGS TESTS
# ================================================================

def test_embeddings_module_imports():
    """Verify embeddings module imports correctly"""
    assert callable(get_embeddings)
    print("  PASS test_embeddings_module_imports")


def test_embeddings_uses_ollama():
    """Verify embeddings use OllamaEmbeddings"""
    import tools.rag.embeddings as emb

    source = inspect.getsource(emb)

    assert "OllamaEmbeddings" in source, "Not using OllamaEmbeddings"
    print("  PASS test_embeddings_uses_ollama")


def test_embeddings_model_from_env():
    """Verify embedding model is configurable via environment"""
    import tools.rag.embeddings as emb

    source = inspect.getsource(emb.get_embeddings)

    assert "EMBEDDING_MODEL" in source or "OLLAMA_BASE_URL" in source, (
        "Embeddings not reading from environment variables"
    )
    print("  PASS test_embeddings_model_from_env")


def test_embeddings_env_configured():
    """Verify .env has EMBEDDING_MODEL set"""
    model = os.getenv("EMBEDDING_MODEL")
    assert model is not None and len(model) > 0, (
        "EMBEDDING_MODEL not set in .env"
    )
    print(f"  PASS test_embeddings_env_configured (model={model})")


# ================================================================
# VECTOR STORE TESTS
# ================================================================

def test_vector_store_module_imports():
    """Verify vector_store module imports correctly"""
    assert callable(search_vector_store)
    print("  PASS test_vector_store_module_imports")


def test_vector_store_uses_chromadb():
    """Verify ChromaDB is used as vector store"""
    import tools.rag.vector_store as vs

    source = inspect.getsource(vs)

    assert "Chroma" in source, "Not using ChromaDB"
    assert "PersistentClient" in source, "Not using persistent ChromaDB storage"
    print("  PASS test_vector_store_uses_chromadb")


def test_vector_store_singleton_pattern():
    """Verify VectorStoreManager uses singleton pattern"""
    instance1 = VectorStoreManager()
    instance2 = VectorStoreManager()

    assert instance1 is instance2, "VectorStoreManager is not a singleton"
    print("  PASS test_vector_store_singleton_pattern")


def test_vector_store_has_search_method():
    """Verify VectorStoreManager has search method with k parameter"""
    sig = inspect.signature(VectorStoreManager.search)
    params = list(sig.parameters.keys())

    assert "query" in params, "search() missing 'query' parameter"
    assert "k" in params, "search() missing 'k' parameter"
    print("  PASS test_vector_store_has_search_method")


def test_vector_store_default_top_k():
    """Verify default k value is reasonable"""
    sig = inspect.signature(VectorStoreManager.search)
    k_param = sig.parameters["k"]

    assert k_param.default is not inspect.Parameter.empty, "k should have a default value"
    assert 1 <= k_param.default <= 10, f"Default k={k_param.default} outside reasonable range"
    print(f"  PASS test_vector_store_default_top_k (k={k_param.default})")


def test_vector_store_has_reset():
    """Verify VectorStoreManager has a reset method"""
    assert hasattr(VectorStoreManager, "reset"), "Missing reset() method"
    print("  PASS test_vector_store_has_reset")


def test_chromadb_persist_directory():
    """Verify ChromaDB persist path is configured"""
    assert _CHROMA_PERSIST_DIR is not None
    assert "chromadb" in _CHROMA_PERSIST_DIR.lower() or "chroma" in _CHROMA_PERSIST_DIR.lower()
    print(f"  PASS test_chromadb_persist_directory (path={_CHROMA_PERSIST_DIR})")


# ================================================================
# RAG SEARCH TOOL TESTS
# ================================================================

def test_rag_search_tool_defined():
    """Verify rag_search.py defines search_documents as a LangChain tool"""
    assert hasattr(search_documents, "name"), "Not a LangChain tool"
    assert search_documents.name == "search_documents"
    print("  PASS test_rag_search_tool_defined")


def test_rag_search_tool_has_description():
    """Verify the RAG search tool has a proper description"""
    desc = search_documents.description
    assert desc and len(desc) > 20, f"Description too short: {desc}"
    print("  PASS test_rag_search_tool_has_description")


def test_rag_search_tool_in_tools_list():
    """Verify search_documents is exported in TOOLS list"""
    tool_names = [t.name for t in TOOLS]
    assert "search_documents" in tool_names, (
        f"search_documents not in TOOLS. Found: {tool_names}"
    )
    print("  PASS test_rag_search_tool_in_tools_list")


# ================================================================
# END-TO-END RAG PIPELINE CONFIG TEST
# ================================================================

def test_rag_pipeline_env_complete():
    """Verify all RAG-related env vars are set"""
    required_vars = {
        "OLLAMA_BASE_URL": "Ollama server URL",
        "EMBEDDING_MODEL": "Embedding model name",
    }

    missing = []
    for var, desc in required_vars.items():
        val = os.getenv(var)
        if not val:
            missing.append(f"{var} ({desc})")

    assert len(missing) == 0, f"Missing env vars: {', '.join(missing)}"
    print("  PASS test_rag_pipeline_env_complete")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  RAG PIPELINE TESTS (Fase 2)")
    print("=" * 60)

    tests = [
        test_document_loader_module_imports,
        test_document_loader_raises_on_missing_dir,
        test_document_loader_uses_chunking,
        test_document_loader_chunk_config_values,
        test_document_loader_adds_metadata,
        test_documents_directory_exists,
        test_embeddings_module_imports,
        test_embeddings_uses_ollama,
        test_embeddings_model_from_env,
        test_embeddings_env_configured,
        test_vector_store_module_imports,
        test_vector_store_uses_chromadb,
        test_vector_store_singleton_pattern,
        test_vector_store_has_search_method,
        test_vector_store_default_top_k,
        test_vector_store_has_reset,
        test_chromadb_persist_directory,
        test_rag_search_tool_defined,
        test_rag_search_tool_has_description,
        test_rag_search_tool_in_tools_list,
        test_rag_pipeline_env_complete,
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
        print("ALL RAG PIPELINE TESTS PASSED!\n")
