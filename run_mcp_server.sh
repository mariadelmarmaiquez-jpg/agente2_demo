#!/bin/bash
# Launch the MCP Server
# Usage: ./run_mcp_server.sh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Activate virtual environment if it exists
if [ -f "$SCRIPT_DIR/.venv/bin/activate" ]; then
    source "$SCRIPT_DIR/.venv/bin/activate"
fi

# Set PYTHONPATH so imports resolve correctly
export PYTHONPATH="$SCRIPT_DIR/src/app:$PYTHONPATH"

# Load .env
if [ -f "$SCRIPT_DIR/src/.env" ]; then
    set -a
    source "$SCRIPT_DIR/src/.env"
    set +a
fi

# Run the MCP server
exec python3 "$SCRIPT_DIR/src/app/mcp_server.py"
