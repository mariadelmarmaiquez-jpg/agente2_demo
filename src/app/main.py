"""Interactive agent execution"""

import os
import sys
import uuid
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
from mcp_client import MCPClientWrapper
from agent.graph import create_graph
from utils.debug_logger import get_debug_logger

# Load environment variables
load_dotenv()

logger = get_debug_logger()


def get_final_answer(final_state: dict) -> str | None:
    """
    Extract the final answer from the agent state.

    Args:
        final_state: The final state after graph execution

    Returns:
        The final answer string or None if not found
    """
    if not final_state or "messages" not in final_state:
        return None

    # Iterate through messages in reverse to find the final AI answer
    for msg in reversed(final_state["messages"]):
        if isinstance(msg, AIMessage):
            content = msg.content
            if not content.startswith("**Result") and "from " not in content[:50]:
                return content

    return None


def check_mcp_server() -> bool:
    """
    Check that the MCP server is reachable and print connection status.

    Returns:
        True if server is reachable, False otherwise.
    """
    mcp_url = os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp")
    print(f"\nConnecting to MCP Server at {mcp_url}...")

    client = MCPClientWrapper()

    try:
        tools = client.discover_tools()
        print(f"Connected to MCP Server")
        print(f"MCP tools available: {', '.join(t['name'] for t in tools)}")
        return True
    except Exception as e:
        print(f"WARNING: Could not connect to MCP Server: {e}", file=sys.stderr)
        print("Make sure the MCP server is running: ./run_mcp_server.sh", file=sys.stderr)
        return False


def main():
    """Main interactive loop"""

    # Check MCP server connectivity
    if not check_mcp_server():
        print("\nExiting: MCP server is not reachable.", file=sys.stderr)
        sys.exit(1)

    # Create agent graph
    try:
        app = create_graph()
    except Exception as e:
        print(f"Failed to initialize agent: {e}", file=sys.stderr)
        sys.exit(1)

    # Generate a session ID (acts as user_id for memory)
    session_id = str(uuid.uuid4())[:8]

    # Display welcome message
    print("\n" + "="*60)
    print("  Agent Ready (MCP + RAG + Memory + Context Management)")
    print("="*60)
    print(f"\nSession: {session_id}")
    print("Type your question or 'exit' to quit")

    if logger.enabled:
        print("Debug mode: ON (set DEBUG=false in .env to disable)")
    print()

    # Accumulate messages across turns for context management
    all_messages = []

    # Main interaction loop
    while True:
        try:
            query = input("\nYOU: ").strip()

            if not query:
                continue

            if query.lower() in ["exit", "quit", "q"]:
                print("\nGoodbye!\n")
                break

            # Append new user message
            all_messages.append({"role": "user", "content": query})

            # Build input state with accumulated messages and session info
            input_state = {
                "messages": list(all_messages),
                "user_id": session_id,
            }

            # Execute agent graph
            final_state = None
            for chunk in app.stream(input_state, stream_mode="values"):
                final_state = chunk

            # Extract and display final answer
            answer = get_final_answer(final_state)

            if answer:
                print(f"\nAGENT: {answer}\n")
                # Track assistant response in history
                all_messages.append({"role": "assistant", "content": answer})
            else:
                print(f"\nNo response generated\n", file=sys.stderr)

        except KeyboardInterrupt:
            print("\n\nGoodbye!\n")
            break

        except Exception as e:
            print(f"\nError: {e}\n", file=sys.stderr)
            logger.error(f"Execution error: {str(e)}")


if __name__ == "__main__":
    main()
