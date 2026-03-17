#!/bin/bash
# Script to run the interactive agent

cd "$(dirname "$0")/src"
source ../.venv/bin/activate
export DEBUG=false
export PYTHONPATH="$(pwd)/app:$PYTHONPATH"
python3 app/main.py
