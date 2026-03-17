"""Executes tools in parallel (legacy — tool execution is handled inline in graph.py)"""

from tools import TOOLS

# Note: ToolNode was removed from langgraph.prebuilt in v1.x.
# Tool execution is now handled by the execute_tools function in graph.py.
tool_names = [t.name for t in TOOLS]