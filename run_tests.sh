#!/bin/bash
# Run all tests for the agent

cd "$(dirname "$0")"

echo "========================================"
echo "  Running Agent Test Suite"
echo "========================================"
echo ""

# Set test environment
export DEBUG=false

# Run unit tests
echo "📋 Running unit tests..."
echo ""

echo "→ Router tests"
.venv/bin/python tests/test_router.py
if [ $? -ne 0 ]; then
    echo "❌ Router tests failed"
    exit 1
fi
echo ""

echo "-> Tool tests"
.venv/bin/python tests/test_tools.py
if [ $? -ne 0 ]; then
    echo "Tool tests failed"
    exit 1
fi
echo ""

# ---- Fase 2 unit tests (no server/Ollama required) ----
echo "Running Fase 2 unit tests..."
echo ""

echo "-> Persistent memory tests"
.venv/bin/python tests/test_persistent_memory.py
if [ $? -ne 0 ]; then
    echo "Persistent memory tests failed"
    exit 1
fi
echo ""

echo "-> Context manager tests"
.venv/bin/python tests/test_context_manager.py
if [ $? -ne 0 ]; then
    echo "Context manager tests failed"
    exit 1
fi
echo ""

echo "-> RAG pipeline tests"
.venv/bin/python tests/test_rag_pipeline.py
if [ $? -ne 0 ]; then
    echo "RAG pipeline tests failed"
    exit 1
fi
echo ""

echo "-> MCP server & client tests"
.venv/bin/python tests/test_mcp.py
if [ $? -ne 0 ]; then
    echo "MCP tests failed"
    exit 1
fi
echo ""

echo "-> Fase 2 integration tests"
.venv/bin/python tests/test_fase2_integration.py
if [ $? -ne 0 ]; then
    echo "Fase 2 integration tests failed"
    exit 1
fi
echo ""

# Run full integration tests (requires Ollama + MCP server running)
echo "-> Full integration tests (requires Ollama + MCP server running)"
.venv/bin/python tests/test_integration.py
if [ $? -ne 0 ]; then
    echo "Integration tests failed"
    exit 1
fi

echo ""
echo "========================================"
echo "ALL TESTS PASSED!"
echo "========================================"
