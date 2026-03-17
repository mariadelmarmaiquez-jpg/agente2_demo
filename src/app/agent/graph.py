"""Agent graph construction"""

from langgraph.graph import StateGraph, START, END
from langchain_core.messages import AIMessage, HumanMessage
from tools import TOOLS
from utils.debug_logger import get_debug_logger
from .state import AgentState
from .router import router
from .answer import answer

logger = get_debug_logger()


def create_graph():
    """
    Create and compile the agent graph.

    Graph flow:
    START -> router -> [tools OR answer] -> answer -> END
    """

    # Create tool lookup map
    tool_map = {tool.name: tool for tool in TOOLS}

    # Initialize graph
    graph = StateGraph(AgentState)

    def execute_tools(state: AgentState) -> dict:
        """
        Execute the selected tool based on router decision.

        Args:
            state: Current agent state

        Returns:
            Updated state with tool result
        """
        tool_name = state.get("tool_name")

        if not tool_name:
            logger.error("No tool_name in state")
            return {"messages": [AIMessage(content="Error: No tool selected")]}

        logger.tool(f"Executing: {tool_name}")

        # Check if tool exists
        if tool_name not in tool_map:
            logger.error(f"Tool '{tool_name}' not found. Available: {list(tool_map.keys())}")
            return {"messages": [AIMessage(content=f"Error: Tool '{tool_name}' not found")]}

        tool = tool_map[tool_name]

        # Extract user query from messages
        user_query = ""
        for msg in reversed(state["messages"]):
            if isinstance(msg, HumanMessage):
                user_query = msg.content
                break
            elif isinstance(msg, dict) and msg.get("role") == "user":
                user_query = msg.get("content", "")
                break

        if not user_query:
            logger.error("No user query found for tool execution")
            return {"messages": [AIMessage(content="Error: No user query found")]}

        logger.tool(f"Query: {user_query[:100]}{'...' if len(user_query) > 100 else ''}")

        # Execute tool
        try:
            # Tools expect different input formats, handle both
            if "query" in str(tool.args):
                result = tool.invoke({"query": user_query})
            else:
                result = tool.invoke(user_query)

            logger.success(f"Tool '{tool_name}' completed")

            # Return tool result as a message
            return {"messages": [AIMessage(content=str(result))]}

        except Exception as e:
            error_msg = f"Tool '{tool_name}' failed: {str(e)}"
            logger.error(error_msg)
            return {"messages": [AIMessage(content=error_msg)]}

    # Add nodes
    graph.add_node("router", router)
    graph.add_node("tools", execute_tools)
    graph.add_node("answer", answer)

    # Add edges
    graph.add_edge(START, "router")

    # Conditional routing based on router decision
    graph.add_conditional_edges(
        "router",
        lambda state: state.get("next", "answer"),
        {"tools": "tools", "answer": "answer"}
    )

    graph.add_edge("tools", "answer")
    graph.add_edge("answer", END)

    # Compile and return
    return graph.compile()
