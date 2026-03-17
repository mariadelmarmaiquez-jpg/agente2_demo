"""LLM model configuration"""

from langchain_ollama import ChatOllama
from dotenv import load_dotenv
import os

load_dotenv()

def get_llm():
    """Initialize the local model using Ollama"""

    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL")
    OLLAMA_MODEL = os.getenv("MODEL_NAME")

    llm = ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=0,
        num_predict=1000
    )

    return llm