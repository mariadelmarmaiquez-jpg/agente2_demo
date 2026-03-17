#!/bin/bash
# Run the agent with debug mode enabled

cd "$(dirname "$0")"

echo "=========================================="
echo "  Starting Agent in DEBUG MODE"
echo "=========================================="
echo ""
echo "Debug indicators:"
echo "  🔧 = Router selecting tool"
echo "  ⚙️  = Tool execution starting"
echo "  🔍 = RAG search initiated"
echo "  📚 = RAG search results"
echo "  💬 = Direct answer (no tool)"
echo "  ✅ = Success"
echo "  ❌ = Error"
echo ""
echo "=========================================="
echo ""

export DEBUG=true
.venv/bin/python src/app/main.py
