"""Interactive agent execution"""

import os
import sys
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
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
            # Skip tool result messages - these start with the tool result format
            content = msg.content
            if not content.startswith("**Result") and "from " not in content[:50]:
                return content

    return None


def main():
    """Main interactive loop"""

    # Create agent graph
    try:
        app = create_graph()
    except Exception as e:
        print(f"❌ Failed to initialize agent: {e}", file=sys.stderr)
        sys.exit(1)

    # Display welcome message
    print("\n" + "="*60)
    print("  🤖 Agent Ready")
    print("="*60)
    print("\nType your question or 'exit' to quit")

    if logger.enabled:
        print("Debug mode: ON (set DEBUG=false in .env to disable)")
    print()

    # Main interaction loop
    while True:
        try:
            # Get user input
            query = input("\n💬 YOU: ").strip()

            if not query:
                continue

            if query.lower() in ["exit", "quit", "q"]:
                print("\n👋 Goodbye!\n")
                break

            # Create input message
            input_message = {"messages": [{"role": "user", "content": query}]}

            # Execute agent graph
            final_state = None
            for chunk in app.stream(input_message, stream_mode="values"):
                final_state = chunk

            # Extract and display final answer
            answer = get_final_answer(final_state)

            if answer:
                print(f"\n🤖 AGENT: {answer}\n")
            else:
                print(f"\n⚠️  No response generated\n", file=sys.stderr)

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!\n")
            break

        except Exception as e:
            print(f"\n❌ Error: {e}\n", file=sys.stderr)
            logger.error(f"Execution error: {str(e)}")


if __name__ == "__main__":
    main()
