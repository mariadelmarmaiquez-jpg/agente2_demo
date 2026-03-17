"""News retrieval tool"""

from langchain_core.tools import tool
from utils.logger import get_logger

@tool
def get_news(topic: str) -> str:
    """Get recent news about a specific topic"""

    news = [
        f"Breaking news on {topic}: Revolutionary breakthrough announced",
        f"{topic} news: Experts predict massive impact"
    ]

    result = news[0]

    return result