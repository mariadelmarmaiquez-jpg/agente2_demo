"""Router node: analyzes user query and selects appropriate tool"""

from langchain_core.messages import HumanMessage
from utils.debug_logger import get_debug_logger
from .state import AgentState

logger = get_debug_logger()

# Tool keyword mappings
# Ordered from most specific to most generic to avoid false matches
TOOL_KEYWORDS = {
    "search_documents": ["document", "pdf", "file", "uploaded", "policy", "manual", "documentation", "git", "git "],
    "get_weather": ["weather", "temperature", "forecast", "climate"],
    "get_news": ["news", "headlines", "articles"],
    "web_search": ["search for", "find information", "look up", "web ", "internet"],
    "search_knowledge": ["what is", "tell me about", "langchain", "langgraph", "ollama", "knowledge"],
}

# Tools served via MCP (RAG search)
MCP_TOOLS = {"search_documents"}

# Tools invoked directly (local)
LOCAL_TOOLS = set(TOOL_KEYWORDS.keys()) - MCP_TOOLS


def extract_user_query(messages: list) -> str:
    """Extract the latest user query from messages"""
    for msg in reversed(messages):
        # Handle HumanMessage objects
        if isinstance(msg, HumanMessage):
            return msg.content

        # Handle dict messages
        if isinstance(msg, dict):
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role == "user" and content:
                return content

        # Handle other message objects with content attribute
        if hasattr(msg, "content") and msg.content and not msg.content.startswith("Tool "):
            # Skip AI/tool messages, only return user messages
            if hasattr(msg, "type") and msg.type != "ai":
                return msg.content

    return ""


def select_tool(query: str) -> tuple[str | None, list[str]]:
    """
    Select appropriate tool based on query keywords.

    Returns:
        Tuple of (tool_name, matched_keywords)
    """
    query_lower = query.lower()
    matched_keywords = []

    for tool_name, keywords in TOOL_KEYWORDS.items():
        for keyword in keywords:
            if keyword in query_lower:
                matched_keywords.append(keyword)
                return tool_name, matched_keywords

    return None, matched_keywords


def router(state: AgentState) -> dict:
    """
    Analyze user query and route to appropriate tool or direct answer.

    Args:
        state: Current agent state with messages

    Returns:
        Updated state with routing decision
    """
    # Extract user query
    user_query = extract_user_query(state["messages"])

    if not user_query:
        logger.error("No user query found in messages")
        return {"next": "answer", "tool_name": None}

    logger.router(f"Query: '{user_query}'")

    # Select tool based on keywords
    tool_name, matched_keywords = select_tool(user_query)

    # Determine routing decision
    decision = "tools" if tool_name else "answer"

    # Log routing decision
    if tool_name:
        via = "MCP" if tool_name in MCP_TOOLS else "local"
        logger.router(f"Matched keywords: {matched_keywords}")
        logger.router(f"Selected tool: {tool_name} (via {via})")
        logger.router(f"Decision: {decision}")
    else:
        logger.router("No tool needed, direct answer")

    return {"next": decision, "tool_name": tool_name}
