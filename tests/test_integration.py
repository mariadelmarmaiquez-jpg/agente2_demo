"""Integration tests for the agent"""

import sys
import os

# Add src/app to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'app'))

# Load environment
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '..', 'src', '.env'))

# Disable debug for cleaner test output
os.environ['DEBUG'] = 'false'

from agent.graph import create_graph
from langchain_core.messages import AIMessage


def run_agent_query(app, query: str) -> tuple[bool, str]:
    """
    Run a query through the agent and return result.

    Returns:
        Tuple of (success, result_message)
    """
    try:
        input_message = {"messages": [{"role": "user", "content": query}]}

        # Collect final state
        final_state = None
        for chunk in app.stream(input_message, stream_mode="values"):
            final_state = chunk

        if not final_state or "messages" not in final_state:
            return False, "No state returned"

        # Get final AI message
        for msg in reversed(final_state["messages"]):
            if isinstance(msg, AIMessage):
                return True, msg.content

        return False, "No AI response found"

    except Exception as e:
        return False, str(e)


def test_knowledge_base_query():
    """Test knowledge base tool integration"""
    print("\n🧪 Testing knowledge base query...")

    app = create_graph()
    success, result = run_agent_query(app, "What is LangChain?")

    assert success, f"Query failed: {result}"
    assert len(result) > 0, "Empty result"
    # Should mention LangChain in some form
    assert "langchain" in result.lower() or "framework" in result.lower()

    print(f"✓ Knowledge base query successful")
    print(f"  Result preview: {result[:100]}...")


def test_direct_answer_query():
    """Test direct answer (no tool needed)"""
    print("\n🧪 Testing direct answer...")

    app = create_graph()
    success, result = run_agent_query(app, "Hello, how are you?")

    assert success, f"Query failed: {result}"
    assert len(result) > 0, "Empty result"

    print(f"✓ Direct answer successful")
    print(f"  Result preview: {result[:100]}...")


def test_router_state_passing():
    """Test that router properly passes state"""
    print("\n🧪 Testing router state passing...")

    app = create_graph()

    # Query that should trigger a tool
    input_message = {"messages": [{"role": "user", "content": "What is LangChain?"}]}

    # Check that state contains routing info after router node
    found_routing_info = False

    for chunk in app.stream(input_message, stream_mode="values"):
        if "next" in chunk and "tool_name" in chunk:
            found_routing_info = True
            assert chunk["next"] in ["tools", "answer"], f"Invalid next value: {chunk['next']}"
            print(f"  Routing info found: next={chunk['next']}, tool={chunk.get('tool_name')}")
            break

    assert found_routing_info, "Router did not set routing information in state"

    print("✓ Router state passing successful")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("  INTEGRATION TESTS")
    print("="*60)

    try:
        test_knowledge_base_query()
        test_direct_answer_query()
        test_router_state_passing()

        print("\n" + "="*60)
        print("✅ ALL INTEGRATION TESTS PASSED!")
        print("="*60 + "\n")

    except AssertionError as e:
        print(f"\n❌ Test failed: {e}\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error during tests: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
