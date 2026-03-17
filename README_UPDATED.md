# Agente2 Demo - LangGraph Agent with RAG

A production-ready conversational agent built with LangGraph, featuring:
- 🔧 Multiple specialized tools (weather, news, web search, knowledge base, RAG)
- 📚 RAG (Retrieval-Augmented Generation) for PDF document search
- 🎯 Smart keyword-based routing
- 🧪 Comprehensive test suite
- 🔍 Debug mode for development

## Features

### Tools

1. **Weather** (`get_weather`) - Get weather forecasts
2. **News** (`get_news`) - Fetch latest news headlines
3. **Web Search** (`web_search`) - Search the internet
4. **Knowledge Base** (`search_knowledge`) - Hardcoded knowledge about LangChain, LangGraph, Ollama
5. **Document Search** (`search_documents`) - RAG-powered search through uploaded PDFs

### RAG System

- **Vector Store**: FAISS (in-memory)
- **Embeddings**: Ollama nomic-embed-text
- **Document Format**: PDF
- **Features**: Semantic search, source citations, metadata preservation

## Project Structure

```
agente2_demo/
├── data/
│   └── documents/              # PDF files for RAG
│       ├── Git_Cheat_Sheet.pdf
│       ├── Machine_Learning_Intro.pdf
│       └── Python_Basics_Guide.pdf
├── src/
│   ├── .env                    # Configuration
│   ├── requirements.txt        # Dependencies
│   └── app/
│       ├── agent/              # Agent core
│       │   ├── answer.py       # Final answer generation
│       │   ├── graph.py        # Graph construction
│       │   ├── router.py       # Tool routing logic
│       │   └── state.py        # State definition
│       ├── config/             # Configuration
│       │   └── model.py        # LLM configuration
│       ├── tools/              # All tools
│       │   ├── rag/            # RAG utilities
│       │   │   ├── embeddings.py
│       │   │   ├── document_loader.py
│       │   │   └── vector_store.py
│       │   └── services/       # Tool implementations
│       │       ├── api_weather.py
│       │       ├── get_news.py
│       │       ├── knowledge_base.py
│       │       ├── rag_search.py
│       │       └── search_service.py
│       ├── utils/              # Utilities
│       │   ├── debug_logger.py # Debug logging
│       │   └── prompts/        # System prompts
│       └── main.py             # Entry point
├── tests/                      # Test suite
│   ├── test_router.py          # Router tests
│   ├── test_tools.py           # Tool tests
│   └── test_integration.py     # Integration tests
├── run_agent.sh                # Run in normal mode
├── run_agent_debug.sh          # Run in debug mode
└── run_tests.sh                # Run test suite
```

## Quick Start

### 1. Prerequisites

- Python 3.12+
- Ollama running locally

### 2. Install Dependencies

```bash
cd src
pip install -r requirements.txt
```

### 3. Download Models

```bash
# Chat model
ollama pull llama3

# Embedding model (for RAG)
ollama pull nomic-embed-text
```

### 4. Configuration

Edit `src/.env`:
```env
OLLAMA_BASE_URL = http://localhost:11434
MODEL_NAME = llama3
EMBEDDING_MODEL = nomic-embed-text
DEBUG = false
```

### 5. Run

```bash
# Normal mode
./run_agent.sh

# Debug mode (shows routing decisions)
./run_agent_debug.sh
```

## Usage Examples

### Weather Query
```
YOU: What's the weather in London?
AGENT: [Calls get_weather tool and returns forecast]
```

### Knowledge Base Query
```
YOU: What is LangChain?
AGENT: LangChain is a framework for building applications with LLMs
```

### Document Search (RAG)
```
YOU: Tell me about git commands from the uploaded documents
AGENT: [Searches PDFs and returns relevant information with citations]
```

### Direct Answer
```
YOU: Hello, how are you?
AGENT: [Responds directly without using tools]
```

## Adding PDF Documents

1. Place PDF files in `data/documents/`
2. Restart the agent
3. PDFs will be automatically loaded and indexed
4. Query using: "What's in my documents?", "Search the PDFs for...", etc.

## Debug Mode

Debug mode shows detailed execution flow:

```bash
export DEBUG=true
./run_agent_debug.sh
```

Example output:
```
🔧 [ROUTER] Query: 'weather in London'
🔧 [ROUTER] Matched keywords: ['weather']
🔧 [ROUTER] Selected tool: get_weather
⚙️  [TOOL] Executing: get_weather
✅ [SUCCESS] Tool 'get_weather' completed
```

## Testing

Run the complete test suite:

```bash
./run_tests.sh
```

Run individual test files:

```bash
# Router tests
.venv/bin/python tests/test_router.py

# Tool tests
.venv/bin/python tests/test_tools.py

# Integration tests (requires Ollama running)
.venv/bin/python tests/test_integration.py
```

## Tool Routing

The router selects tools based on keyword matching:

| Tool | Keywords |
|------|----------|
| `search_documents` | document, pdf, file, uploaded, policy, manual, documentation, git |
| `get_weather` | weather, temperature, forecast, climate |
| `get_news` | news, headlines, articles |
| `web_search` | search for, find information, look up, web, internet |
| `search_knowledge` | what is, tell me about, langchain, langgraph, ollama, knowledge |

## Development

### Project Architecture

**Flow**: User Query → Router → [Tool OR Direct Answer] → Final Answer

**Components**:
1. **Router**: Analyzes query, selects appropriate tool
2. **Tool Executor**: Runs the selected tool
3. **Answer Generator**: Creates final response using LLM
4. **State**: Maintains conversation history and routing decisions

### Adding a New Tool

1. Create tool file in `src/app/tools/services/`:
```python
from langchain_core.tools import tool

@tool
def my_new_tool(query: str) -> str:
    """Description of what the tool does."""
    # Tool implementation
    return result
```

2. Register in `src/app/tools/__init__.py`:
```python
from tools.services.my_new_tool import my_new_tool
TOOLS = [..., my_new_tool]
```

3. Add keywords in `src/app/agent/router.py`:
```python
TOOL_KEYWORDS = {
    ...
    "my_new_tool": ["keyword1", "keyword2"]
}
```

4. Write tests in `tests/test_tools.py`

### Code Style

- Use type hints
- Add docstrings to all functions
- Keep functions small and focused
- Use the DebugLogger for debug output
- Write tests for new features

## Troubleshooting

### "Embedding model not available"
```bash
ollama pull nomic-embed-text
```

### "No PDF files found"
```bash
# Add PDFs to data/documents/
cp your-document.pdf data/documents/
```

### "Tool not found in tool_map"
- Check that tool is registered in `tools/__init__.py`
- Verify tool name matches router keywords

### Tests fail
```bash
# Ensure Ollama is running
ollama serve

# Check dependencies
pip install -r src/requirements.txt
```

## Performance

- **Router Decision**: ~5ms (keyword matching, no LLM call)
- **Tool Execution**: Varies by tool
- **RAG Search**: ~500ms first query (initialization), ~100ms subsequent
- **Answer Generation**: ~1-2s (LLM dependent)

## Configuration Options

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `MODEL_NAME` | `llama3` | Chat model name |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Embedding model for RAG |
| `DEBUG` | `false` | Enable debug logging |

## Documentation

- **[REFACTORING.md](./REFACTORING.md)** - Refactoring details
- **[RAG_SETUP.md](./RAG_SETUP.md)** - RAG system setup guide
- **[DEBUG_GUIDE.md](./DEBUG_GUIDE.md)** - Debug mode guide
- **[BUGFIX_SUMMARY.md](./BUGFIX_SUMMARY.md)** - Bug fix history

## License

MIT

## Contributing

1. Fork the repository
2. Create a feature branch
3. Write tests for new features
4. Ensure all tests pass: `./run_tests.sh`
5. Submit a pull request

## Support

For issues or questions, open an issue on GitHub.

---

**Built with**: LangGraph, LangChain, Ollama, FAISS, pypdf
