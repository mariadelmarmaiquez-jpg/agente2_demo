#!/bin/bash
# Run the agent in normal mode (no debug)

cd "$(dirname "$0")"

export DEBUG=false
.venv/bin/python src/app/main.py
