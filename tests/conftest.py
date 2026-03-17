"""Shared test configuration — sets up sys.path and environment for all tests."""

import sys
import os

# Add src/app to path so test modules can import application code
_APP_PATH = os.path.join(os.path.dirname(__file__), '..', 'src', 'app')
if _APP_PATH not in sys.path:
    sys.path.insert(0, _APP_PATH)

# Load environment variables from src/.env
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '..', 'src', '.env'))

# Disable debug output during tests
os.environ['DEBUG'] = 'false'
