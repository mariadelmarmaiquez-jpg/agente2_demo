#!/usr/bin/env python3
"""Quick test script for RAG implementation"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src', 'app'))

def test_embeddings():
    """Test embedding model availability"""
    print("Testing embeddings...")
    try:
        from tools.rag.embeddings import get_embeddings
        embeddings = get_embeddings()
        test_vec = embeddings.embed_query("test")
        print(f"✓ Embeddings working! Vector dimension: {len(test_vec)}")
        return True
    except Exception as e:
        print(f"✗ Embeddings failed: {e}")
        return False

def test_document_loader():
    """Test document loading"""
    print("\nTesting document loader...")
    try:
        from tools.rag.document_loader import load_documents
        docs = load_documents()
        print(f"✓ Loaded {len(docs)} document chunks")
        if docs:
            print(f"  Sample: {docs[0].metadata}")
        return True
    except Exception as e:
        print(f"✗ Document loading failed: {e}")
        return False

def test_vector_store():
    """Test vector store search"""
    print("\nTesting vector store...")
    try:
        from tools.rag.vector_store import search_vector_store
        results = search_vector_store("What is Python?", k=2)
        print(f"✓ Vector store working! Found {len(results)} results")
        if results:
            print(f"  Top result from: {results[0].metadata.get('filename')}")
        return True
    except Exception as e:
        print(f"✗ Vector store failed: {e}")
        return False

def test_rag_tool():
    """Test the RAG tool directly"""
    print("\nTesting RAG tool...")
    try:
        from tools.services.rag_search import search_documents
        result = search_documents.invoke({"query": "What is Git?"})
        print(f"✓ RAG tool working!")
        print(f"  Response preview: {result[:200]}...")
        return True
    except Exception as e:
        print(f"✗ RAG tool failed: {e}")
        return False

def main():
    print("=" * 60)
    print("RAG System Verification")
    print("=" * 60)

    tests = [
        test_embeddings,
        test_document_loader,
        test_vector_store,
        test_rag_tool
    ]

    results = [test() for test in tests]

    print("\n" + "=" * 60)
    print(f"Results: {sum(results)}/{len(results)} tests passed")
    print("=" * 60)

    if all(results):
        print("\n✓ All tests passed! RAG system is ready to use.")
        print("\nTry these queries in the agent:")
        print("  - 'What documents do I have?'")
        print("  - 'Tell me about Python variables'")
        print("  - 'How do I use git branches?'")
        return 0
    else:
        print("\n✗ Some tests failed. Check the error messages above.")
        print("\nCommon fixes:")
        print("  1. Install dependencies: pip install -r src/requirements.txt")
        print("  2. Download model: ollama pull nomic-embed-text")
        print("  3. Add PDFs to: data/documents/")
        return 1

if __name__ == "__main__":
    sys.exit(main())
