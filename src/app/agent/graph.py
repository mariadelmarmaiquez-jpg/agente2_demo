"""
Agent graph construction.

Integrates:
  - MCP Client for RAG search (search_documents via MCP Server)
  - Direct invocation for local tools (weather, news, knowledge, web_search)
  - Persistent memory (extract & recall user facts)
  - Context management (summarise old messages when conversation grows)
"""

from langgraph.graph import StateGraph, START, END
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from mcp_client import MCPClientWrapper
from tools.services.knowledge_base import search_knowledge
from tools.services.search_service import web_search
from tools.services.api_weather import get_weather
from tools.services.get_news import get_news
from config.model import get_llm
from memory.persistent_memory import (
    extract_facts,
    save_user_facts,
    format_memory_context,
)
from memory.context_manager import (
    needs_summarisation,
    split_messages,
    build_summary_prompt,
    save_summary,
    load_summary,
    inject_summary,
)
from utils.debug_logger import get_debug_logger

from .state import AgentState
from .router import router, MCP_TOOLS
from .answer import answer

logger = get_debug_logger()

# Shared MCP client (only for RAG)
mcp_client = MCPClientWrapper()

# Local tool map (non-MCP tools)
_local_tool_map = {
    "search_knowledge": search_knowledge,
    "web_search": web_search,
    "get_weather": get_weather,
    "get_news": get_news,
}


def create_graph():
    """
    Create and compile the agent graph.

    Flow:
    START -> manage_context -> router -> [tools | answer] -> save_memory -> END
    """

    # Verify MCP server is reachable and discover tools
    try:
        mcp_tools = mcp_client.discover_tools()
        mcp_tool_names = [t["name"] for t in mcp_tools]
        logger.log(f"MCP tools discovered: {mcp_tool_names}")
    except Exception as e:
        logger.error(f"Could not discover MCP tools: {e}")
        mcp_tool_names = []

    graph = StateGraph(AgentState)

    # ------------------------------------------------------------------ #
    #  Node: manage_context                                                #
    #  - Load persistent memory for the user                               #
    #  - If conversation is too long, summarise older messages              #
    # ------------------------------------------------------------------ #

    def manage_context(state: AgentState) -> dict:
        user_id = state.get("user_id", "default")
        messages = list(state.get("messages", []))
        updates: dict = {}

        # 1. Load existing summary from storage (first turn of session)
        existing_summary = state.get("summary") or load_summary(user_id)

        # 2. If conversation is long, summarise old messages
        if needs_summarisation(messages):
            logger.log("Context management: summarising old messages")
            to_summarise, to_keep = split_messages(messages)

            if to_summarise:
                # Build summarisation prompt and invoke LLM
                llm = get_llm()
                prompt = build_summary_prompt(to_summarise)

                # Combine with any prior summary
                if existing_summary:
                    prompt = (
                        f"Previous conversation summary:\n{existing_summary}\n\n"
                        f"{prompt}"
                    )

                summary_response = llm.invoke([HumanMessage(content=prompt)])
                new_summary = summary_response.content.strip()

                # Persist the summary
                save_summary(user_id, new_summary)

                # Replace messages: inject summary + recent messages only
                updated_messages = inject_summary(to_keep, new_summary)
                updates["messages"] = updated_messages
                updates["summary"] = new_summary
                logger.log(f"Context compressed: {len(messages)} -> {len(updated_messages)} messages")

        elif existing_summary and not state.get("summary"):
            # First turn: just store the loaded summary in state
            updates["summary"] = existing_summary

        return updates

    # ------------------------------------------------------------------ #
    #  Node: execute_tools                                                 #
    #  - MCP for search_documents (RAG)                                    #
    #  - Direct invocation for all other tools                             #
    # ------------------------------------------------------------------ #

    def execute_tools(state: AgentState) -> dict:
        tool_name = state.get("tool_name")

        if not tool_name:
            logger.error("No tool_name in state")
            return {"messages": [AIMessage(content="Error: No tool selected")]}

        # Extract user query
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

        try:
            # ---- MCP path (RAG) ----
            if tool_name in MCP_TOOLS:
                logger.tool(f"Executing via MCP: {tool_name}")
                result = mcp_client.call_tool(tool_name, {"query": user_query})

            # ---- Local path ----
            elif tool_name in _local_tool_map:
                logger.tool(f"Executing locally: {tool_name}")
                tool = _local_tool_map[tool_name]

                if "query" in str(tool.args):
                    result = tool.invoke({"query": user_query})
                else:
                    result = tool.invoke(user_query)
            else:
                logger.error(f"Tool '{tool_name}' not found anywhere")
                return {"messages": [AIMessage(content=f"Error: Tool '{tool_name}' not found")]}

            logger.success(f"Tool '{tool_name}' completed")
            return {"messages": [AIMessage(content=str(result))]}

        except Exception as e:
            error_msg = f"Tool '{tool_name}' failed: {str(e)}"
            logger.error(error_msg)
            return {"messages": [AIMessage(content=error_msg)]}

    # ------------------------------------------------------------------ #
    #  Node: save_memory                                                   #
    #  - Extract user facts from the latest user message and persist them  #
    # ------------------------------------------------------------------ #

    def save_memory(state: AgentState) -> dict:
        user_id = state.get("user_id", "default")

        # Find the latest user message and extract facts
        for msg in reversed(state.get("messages", [])):
            if isinstance(msg, HumanMessage):
                facts = extract_facts(msg.content)
                if facts:
                    save_user_facts(user_id, facts)
                    logger.log(f"Saved {len(facts)} fact(s) for user '{user_id}'")
                break

        return {}

    # ------------------------------------------------------------------ #
    #  Build the graph                                                     #
    # ------------------------------------------------------------------ #

    graph.add_node("manage_context", manage_context)
    graph.add_node("router", router)
    graph.add_node("tools", execute_tools)
    graph.add_node("answer", answer)
    graph.add_node("save_memory", save_memory)

    # Edges
    graph.add_edge(START, "manage_context")
    graph.add_edge("manage_context", "router")

    graph.add_conditional_edges(
        "router",
        lambda state: state.get("next", "answer"),
        {"tools": "tools", "answer": "answer"},
    )

    graph.add_edge("tools", "answer")
    graph.add_edge("answer", "save_memory")
    graph.add_edge("save_memory", END)

    return graph.compile()
