"""Web search tool"""

from langchain_community.tools import DuckDuckGoSearchRun
from langchain_community.tools import tool
from utils.logger import get_logger

search_tool = DuckDuckGoSearchRun()

@tool
def web_search(query: str) -> str:
    """Search for information on the internet"""

    try:
        result = search_tool.run(query)
        return result[:500]

    except Exception as e:
        return f"Web search error: {str(e)}"