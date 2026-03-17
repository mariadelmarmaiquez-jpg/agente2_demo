"""All available tools"""

from tools.services.knowledge_base import search_knowledge
from tools.services.search_service import web_search
from tools.services.api_weather import get_weather
from tools.services.get_news import get_news
from tools.services.rag_search import search_documents

TOOLS = [search_knowledge, web_search, get_weather, get_news, search_documents]