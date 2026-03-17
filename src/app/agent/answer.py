"""Answer node: generates final response to user"""

from pathlib import Path
from langchain_core.messages import SystemMessage
from config.model import get_llm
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
    Generate final answer to user based on conversation history.

    Args:
        state: Current agent state with messages

    Returns:
        Updated state with final answer
    """
    logger.log("Generating final answer...")

    llm = get_llm()

    # Prepare messages with system prompt
    messages = [SystemMessage(content=ANSWER_PROMPT)] + state["messages"]

    # Generate response
    response = llm.invoke(messages)

    logger.log(f"Answer generated: {len(response.content)} chars")

    return {"messages": [response]}
