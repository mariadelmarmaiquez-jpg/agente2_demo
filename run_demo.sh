#!/bin/bash
# Script to run the agent demo

cd "$(dirname "$0")/src"
source ../.venv/bin/activate
export PYTHONPATH="$(pwd)/app:$PYTHONPATH"
python3 app/demo.py
