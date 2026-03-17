"""Agent state definition"""

from typing import TypedDict, Annotated, Optional
from langgraph.graph.message import add_messages


class AgentState(TypedDict, total=False):
    """Shared agent state with message history, routing, and session info"""
    messages: Annotated[list, add_messages]  # Required: message history
    next: str               # Router decision ("tools" or "answer")
    tool_name: str          # Which tool to execute
    user_id: str            # User / session identifier for persistent memory
    summary: str            # Running summary of older conversation turns
