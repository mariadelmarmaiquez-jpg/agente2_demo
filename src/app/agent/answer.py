"""Answer node: generates final response to user"""

from pathlib import Path
from langchain_core.messages import SystemMessage
from config.model import get_llm
from memory.persistent_memory import format_memory_context
from utils.debug_logger import get_debug_logger
from .state import AgentState

logger = get_debug_logger()

# Load answer prompt
BASE_DIR = Path(__file__).resolve().parent.parent
PROMPT_PATH = BASE_DIR / "utils" / "prompts" / "agent_prompt.txt"

with open(PROMPT_PATH, 'r', encoding='utf-8') as f:
    ANSWER_PROMPT = f.read()


def answer(state: AgentState) -> dict:
    """
    Generate final answer to user based on conversation history,
    persistent memory, and (optional) conversation summary.

    Args:
        state: Current agent state with messages

    Returns:
        Updated state with final answer
    """
    logger.log("Generating final answer...")

    llm = get_llm()
    user_id = state.get("user_id", "default")

    # Build system prompt with memory context
    system_parts = [ANSWER_PROMPT]

    # Inject persistent memory (user facts)
    memory_ctx = format_memory_context(user_id)
    if memory_ctx:
        system_parts.append(memory_ctx)
        logger.log(f"Injected persistent memory for user '{user_id}'")

    # Inject conversation summary if available
    summary = state.get("summary")
    if summary:
        system_parts.append(f"[Summary of earlier conversation]\n{summary}")
        logger.log("Injected conversation summary into context")

    system_prompt = "\n\n".join(system_parts)

    # Prepare messages with enriched system prompt
    messages = [SystemMessage(content=system_prompt)] + state["messages"]

    # Generate response
    response = llm.invoke(messages)

    logger.log(f"Answer generated: {len(response.content)} chars")

    return {"messages": [response]}
