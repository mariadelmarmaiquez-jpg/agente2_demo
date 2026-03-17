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

echo "→ Tool tests"
.venv/bin/python tests/test_tools.py
if [ $? -ne 0 ]; then
    echo "❌ Tool tests failed"
    exit 1
fi
echo ""

# Run integration tests (requires Ollama)
echo "→ Integration tests (requires Ollama running)"
.venv/bin/python tests/test_integration.py
if [ $? -ne 0 ]; then
    echo "❌ Integration tests failed"
    exit 1
fi

echo ""
echo "========================================"
echo "✅ ALL TESTS PASSED!"
echo "========================================"
