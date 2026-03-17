"""Agent state definition"""

from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages

class AgentState(TypedDict, total=False):
    """Shared agent state with message history and routing info"""
    messages: Annotated[list, add_messages]  # Required: message history
    next: str  # Optional: router decision ("tools" or "answer")
    tool_name: str  # Optional: which tool to execute