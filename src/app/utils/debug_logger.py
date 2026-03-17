"""Debug logging utility for the agent"""

import os
import sys

class DebugLogger:
    """Centralized debug logging for the agent"""

    def __init__(self):
        self.enabled = os.getenv("DEBUG", "false").lower() == "true"

    def log(self, message: str, always: bool = False):
        """Log a message if debug is enabled or always flag is set"""
        if self.enabled or always:
            print(message, file=sys.stderr, flush=True)

    def router(self, message: str):
        """Log router-related messages"""
        if self.enabled:
            print(f"🔧 [ROUTER] {message}", file=sys.stderr, flush=True)

    def tool(self, message: str):
        """Log tool execution messages"""
        if self.enabled:
            print(f"⚙️  [TOOL] {message}", file=sys.stderr, flush=True)

    def rag(self, message: str):
        """Log RAG-related messages"""
        if self.enabled:
            print(f"🔍 [RAG] {message}", file=sys.stderr, flush=True)

    def error(self, message: str):
        """Log errors (always shown)"""
        print(f"❌ [ERROR] {message}", file=sys.stderr, flush=True)

    def success(self, message: str):
        """Log success messages"""
        if self.enabled:
            print(f"✅ [SUCCESS] {message}", file=sys.stderr, flush=True)

# Singleton instance
_logger = DebugLogger()

def get_debug_logger() -> DebugLogger:
    """Get the debug logger instance"""
    return _logger
