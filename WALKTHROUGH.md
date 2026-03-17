# Project Walkthrough: AI Agent with MCP + RAG + Memory

---

## 1. Project Overview

This project implements a **conversational AI agent** built with **LangGraph** that can:

- Answer general questions using a local LLM (Ollama / llama3)
- Search uploaded PDF documents via a **RAG pipeline** (ChromaDB + embeddings)
- Fetch live weather, news, and web search results
- **Remember user facts** across conversations (persistent memory)
- **Manage long conversations** by summarising old messages (context management)
- Expose document search as a **MCP Server** and consume it via a **MCP Client**

The project was developed in two phases:

| Phase | Focus |
|-------|-------|
| **Fase 1** | Basic agent with keyword-based routing and local tools |
| **Fase 2** | MCP architecture, RAG pipeline, persistent memory, context management |

---

## 2. Technology Stack

| Component | Technology |
|-----------|-----------|
| Agent orchestration | LangGraph (StateGraph) |
| LLM | Ollama — `llama3` |
| Embeddings | Ollama — `nomic-embed-text` |
| Vector store | ChromaDB (persistent) |
| PDF loading | pypdf + LangChain RecursiveCharacterTextSplitter |
| MCP protocol | FastMCP (server + client) |
| Web search | DuckDuckGo (`ddgs`) |
| Message types | LangChain Core (HumanMessage, AIMessage, SystemMessage) |
| Persistence | JSON files (memory + summaries) |
| Language | Python 3.11+ |

---

## 3. Project Structure

```
agente2_demo/
├── src/
│   ├── .env                          # Environment configuration
│   └── app/
│       ├── main.py                   # Interactive CLI entry point
│       ├── config/
│       │   └── model.py              # LLM configuration (ChatOllama)
│       ├── agent/
│       │   ├── state.py              # AgentState TypedDict
│       │   ├── graph.py              # LangGraph agent (5 nodes)
│       │   ├── router.py             # Keyword-based tool selection
│       │   ├── answer.py             # Final answer generation
│       │   └── tool_execute.py       # (Legacy, unused)
│       ├── tools/
│       │   ├── __init__.py           # TOOLS list export
│       │   ├── rag/
│       │   │   ├── document_loader.py  # PDF loading + chunking
│       │   │   ├── embeddings.py       # Ollama embeddings
│       │   │   └── vector_store.py     # ChromaDB singleton manager
│       │   └── services/
│       │       ├── knowledge_base.py   # Static knowledge tool
│       │       ├── search_service.py   # DuckDuckGo web search
│       │       ├── api_weather.py      # Weather API tool
│       │       ├── get_news.py         # News API tool
│       │       └── rag_search.py       # LangChain tool wrapper for RAG
│       ├── memory/
│       │   ├── persistent_memory.py    # User fact extraction & storage
│       │   ├── context_manager.py      # Conversation summarisation
│       │   └── chat_memory.py          # (Basic chat history)
│       ├── mcp_server.py               # FastMCP server (RAG endpoint)
│       ├── mcp_client.py               # MCP client wrapper
│       └── utils/
│           ├── debug_logger.py         # Debug logging utility
│           └── prompts/
│               └── agent_prompt.txt    # System prompt template
├── data/
│   ├── documents/                    # PDF files for RAG
│   ├── memory/                       # JSON storage (facts + summaries)
│   └── chromadb/                     # ChromaDB persistent storage
├── tests/                            # 74 tests across 8 files
│   ├── conftest.py                   # Shared test setup
│   ├── test_router.py                # Router tests (Fase 1)
│   ├── test_tools.py                 # Tool tests (Fase 1)
│   ├── test_integration.py           # Integration tests (Fase 1)
│   ├── test_persistent_memory.py     # Memory tests (Fase 2)
│   ├── test_context_manager.py       # Context mgmt tests (Fase 2)
│   ├── test_mcp.py                   # MCP server/client tests (Fase 2)
│   ├── test_rag_pipeline.py          # RAG pipeline tests (Fase 2)
│   └── test_fase2_integration.py     # Cross-component tests (Fase 2)
├── fases_desarrollo/                 # Phase documentation (read-only)
│   ├── fase1_agente_basico.md
│   └── fase2_arquitectura_avanzada.md
├── run.sh / run_agent.sh             # Agent launch scripts
├── run_mcp_server.sh                 # MCP server launch script
└── run_tests.sh                      # Test runner
```

---

## 4. Agent Architecture (LangGraph)

The agent is a **StateGraph** with 5 nodes connected in a linear-conditional flow:

```
┌───────┐    ┌────────────────┐    ┌────────┐    ┌───────┐    ┌─────────────┐    ┌─────┐
│ START │───>│ manage_context │───>│ router │───>│ tools │───>│   answer    │───>│     │
└───────┘    └────────────────┘    └────────┘    └───────┘    └─────────────┘    │save │
                                       │                            ▲            │memory│──> END
                                       │                            │            └─────────┘
                                       └────────────────────────────┘
                                         (if no tool needed)
```

### 4.1 Shared State (`agent/state.py`)

All nodes read from and write to a single `AgentState`:

```python
class AgentState(TypedDict, total=False):
    messages: Annotated[list, add_messages]   # Conversation history
    next: str                                  # Routing decision ("tools" | "answer")
    tool_name: str                             # Selected tool name
    user_id: str                               # Session/user identifier
    summary: str                               # Conversation summary
```

### 4.2 Node 1: `manage_context`

**Purpose:** Keep the conversation within the LLM's context window.

1. Loads any existing summary from disk (first turn)
2. Checks if `len(user+AI messages) > 20`
3. If yes: splits messages into old (to summarise) and recent (to keep, last 10)
4. Invokes the LLM to produce a summary of old messages
5. Persists the summary to `data/memory/conversation_summaries.json`
6. Replaces state messages with: `[SystemMessage(summary)] + recent_messages`

### 4.3 Node 2: `router`

**Purpose:** Decide which tool (if any) the user's query needs.

Uses keyword matching against `TOOL_KEYWORDS`:

| Tool | Keywords |
|------|----------|
| `search_documents` | document, pdf, file, uploaded, policy, manual, documentation |
| `get_weather` | weather, temperature, forecast, climate |
| `get_news` | news, headlines, articles |
| `web_search` | search for, find information, look up, web, internet |
| `search_knowledge` | what is, tell me about, langchain, langgraph, ollama, knowledge |

Sets `state["next"]` to `"tools"` or `"answer"` and `state["tool_name"]` accordingly.

### 4.4 Node 3: `execute_tools`

**Purpose:** Execute the selected tool via the appropriate channel.

Two execution paths:

- **MCP path** — if `tool_name in MCP_TOOLS` (`{"search_documents"}`):
  Calls `mcp_client.call_tool("search_documents", {"query": ...})`

- **Local path** — for all other tools:
  Invokes the tool directly from `_local_tool_map`

Returns the tool result as an `AIMessage`.

### 4.5 Node 4: `answer`

**Purpose:** Generate the final natural-language response.

1. Loads the base system prompt from `agent_prompt.txt`
2. Appends **persistent memory** context (user facts) if available
3. Appends **conversation summary** if available
4. Prepends the enriched system prompt as a `SystemMessage`
5. Invokes the LLM with the full message list

### 4.6 Node 5: `save_memory`

**Purpose:** Extract and persist personal facts from the user's message.

1. Finds the latest `HumanMessage` in the conversation
2. Runs `extract_facts()` using regex patterns
3. Saves any extracted facts to `data/memory/user_memory.json`

---

## 5. MCP Architecture (Model Context Protocol)

The RAG search is decoupled from the agent via MCP, enabling a client-server architecture:

```
┌──────────────┐         HTTP/SSE          ┌──────────────┐
│  Agent        │  ──── MCP Protocol ────>  │  MCP Server  │
│  (mcp_client) │                           │  (FastMCP)   │
└──────────────┘                            └──────┬───────┘
                                                   │
                                            ┌──────▼───────┐
                                            │  ChromaDB     │
                                            │  Vector Store │
                                            └──────────────┘
```

### 5.1 MCP Server (`mcp_server.py`)

Built with **FastMCP**, exposes:

- **Tool: `search_documents(query)`** — Performs similarity search against ChromaDB, returns top-3 results with source citations (filename, page)
- **Resource: `documents://list`** — Lists all PDF files available in `data/documents/`

Runs on port defined by `MCP_SERVER_PORT` (default 8000).

### 5.2 MCP Client (`mcp_client.py`)

`MCPClientWrapper` provides a synchronous interface:

| Method | Description |
|--------|-------------|
| `discover_tools()` | Lists tools available on the MCP server |
| `call_tool(tool_name, args)` | Invokes a tool on the MCP server |
| `is_server_reachable()` | Health check (returns True/False) |

Reads `MCP_SERVER_URL` from environment (default `http://localhost:8000/mcp`).

---

## 6. RAG Pipeline

Documents are ingested and searched in a 4-stage pipeline:

```
PDF Files  ──>  Document Loader  ──>  Embeddings  ──>  ChromaDB  ──>  Search Results
              (load + chunk)       (nomic-embed-text)  (persist)     (top-k similarity)
```

### 6.1 Document Loader (`tools/rag/document_loader.py`)

- Reads all PDFs from `data/documents/` using `pypdf`
- Splits into chunks: `chunk_size=1000`, `chunk_overlap=200`
- Attaches metadata: `source`, `filename`, `page`, `total_pages`

### 6.2 Embeddings (`tools/rag/embeddings.py`)

- Uses `OllamaEmbeddings` with model `nomic-embed-text`
- Reads `EMBEDDING_MODEL` and `OLLAMA_BASE_URL` from environment

### 6.3 Vector Store (`tools/rag/vector_store.py`)

- **Singleton** `VectorStoreManager` with thread-safe lazy initialization
- Uses `chromadb.PersistentClient` at `data/chromadb/`
- `search(query, k=3)` — returns top-k most similar documents

### 6.4 RAG Search Tool (`tools/services/rag_search.py`)

- LangChain `@tool` named `search_documents`
- Exported in the `TOOLS` list for schema generation
- Actual execution goes through MCP, not direct local invocation

---

## 7. Persistent Memory (`memory/persistent_memory.py`)

Remembers personal facts about the user across conversation turns.

### Extraction Patterns

| Pattern | Fact Type | Example |
|---------|-----------|---------|
| "My name is ..." / "Me llamo ..." | `name` | "My name is Maria" -> `{name: "Maria"}` |
| "I live in ..." / "Vivo en ..." | `location` | "I live in Madrid" -> `{location: "Madrid"}` |
| "I work as ..." / "Soy ..." | `profession` | "I work as a developer" -> `{profession: "developer"}` |
| "I like ..." / "Me gusta ..." | `preference` | "I like Python" -> `{preference: "Python"}` |
| "My favourite ... is ..." | `favourite` | "My favourite color is blue" -> `{favourite: "color blue"}` |

### Storage

- JSON file: `data/memory/user_memory.json`
- Keyed by `user_id` (session UUID)
- Thread-safe with `threading.Lock`
- Newer facts of the same type overwrite older ones

### Injection

`format_memory_context(user_id)` produces a block like:

```
Known information about this user:
  - name: Maria
  - location: Madrid
  - preference: Python
```

This is appended to the system prompt in the `answer` node.

---

## 8. Context Management (`memory/context_manager.py`)

Prevents the conversation from exceeding the LLM's context window.

### Configuration

| Constant | Value | Purpose |
|----------|-------|---------|
| `MAX_RECENT_MESSAGES` | 20 | Threshold to trigger summarisation |
| `KEEP_RECENT` | 10 | Number of recent messages to preserve |

### Flow

```
Conversation > 20 messages?
    │
    ├── NO  → Continue normally
    │
    └── YES → Split messages:
              ├── Old messages (before last 10) → LLM summarises
              └── Recent 10 messages → Keep as-is
              │
              Persist summary to JSON
              │
              Replace messages: [SystemMessage(summary)] + [recent 10]
```

### Key Functions

| Function | Description |
|----------|-------------|
| `needs_summarisation(msgs)` | Returns True if user+AI messages > 20 |
| `split_messages(msgs)` | Splits into (to_summarise, to_keep); preserves SystemMessages |
| `build_summary_prompt(msgs)` | Formats messages for LLM summarisation |
| `save_summary(session_id, text)` | Persists to `conversation_summaries.json` |
| `load_summary(session_id)` | Loads persisted summary (or None) |
| `inject_summary(msgs, summary)` | Prepends SystemMessage with summary text |

---

## 9. Data Flow — Complete Example

Here's what happens when a user asks: **"What does the uploaded PDF say about Python?"**

```
1. User input received in main.py
   └── Message appended to all_messages
   └── Graph invoked with {messages: [...], user_id: "a1b2c3d4"}

2. manage_context node
   ├── Loads summary from disk (if first turn)
   ├── Checks message count (e.g., 8 messages → no summarisation needed)
   └── Returns {} (no changes)

3. router node
   ├── Extracts query: "What does the uploaded PDF say about Python?"
   ├── Keyword match: "pdf" → search_documents
   ├── search_documents ∈ MCP_TOOLS → routed via MCP
   └── Returns {next: "tools", tool_name: "search_documents"}

4. execute_tools node
   ├── tool_name = "search_documents" ∈ MCP_TOOLS
   ├── Calls mcp_client.call_tool("search_documents", {query: "..."})
   │   └── HTTP request to MCP Server (localhost:8000)
   │       └── MCP Server calls search_vector_store(query, k=3)
   │           └── ChromaDB similarity search with nomic-embed-text
   │           └── Returns top 3 chunks with source citations
   └── Returns {messages: [AIMessage(content="[RAG results]")]}

5. answer node
   ├── Loads agent_prompt.txt
   ├── Appends persistent memory: "Known info: name=Maria, location=Madrid"
   ├── Appends conversation summary (if exists)
   ├── Builds enriched system prompt
   ├── Invokes LLM with [SystemMessage(prompt)] + all messages
   └── Returns {messages: [AIMessage(content="Based on the document...")]}

6. save_memory node
   ├── Finds latest HumanMessage
   ├── Runs extract_facts("What does the uploaded PDF say about Python?")
   ├── No personal facts found → no save
   └── Returns {}

7. Final answer displayed to user
```

---

## 10. Running the Project

### Prerequisites

- Python 3.11+
- Ollama running locally with `llama3` and `nomic-embed-text` models
- PDF documents placed in `data/documents/`

### Start the MCP Server

```bash
./run_mcp_server.sh
```

### Start the Agent

```bash
./run_agent.sh
```

### Run Tests (74 tests)

```bash
./run_tests.sh
```

### Environment Configuration (`.env`)

```env
OLLAMA_BASE_URL=http://localhost:11434
MODEL_NAME=llama3
EMBEDDING_MODEL=nomic-embed-text
DEBUG=true
MCP_SERVER_PORT=8000
MCP_SERVER_URL=http://localhost:8000/mcp
```

---

## 11. Test Coverage

| Test File | Tests | Covers |
|-----------|-------|--------|
| `test_router.py` | 3 | Query extraction, tool selection, keyword coverage |
| `test_tools.py` | 3 | Tool imports, descriptions, knowledge base |
| `test_integration.py` | 3 | End-to-end with Ollama (knowledge, direct answer, routing) |
| `test_persistent_memory.py` | 13 | Fact extraction (EN/ES), save/load, overwrite, multi-user, thread safety |
| `test_context_manager.py` | 17 | Summarisation trigger, split logic, prompt building, save/load, injection |
| `test_mcp.py` | 12 | Server tools/resources, client structure, routing integration |
| `test_rag_pipeline.py` | 21 | Document loader, embeddings, vector store, search tool, config |
| `test_fase2_integration.py` | 11 | Cross-component: state, graph structure, memory+context, answer node |
| **Total** | **74** | |

All tests use temporary storage directories to avoid side effects on production data.

---

## 12. Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Keyword-based routing** (not LLM) | Fast, predictable, zero-cost routing; LLM only used for answer generation |
| **MCP for RAG only** | Decouples document search from agent; local tools stay fast and direct |
| **Singleton VectorStoreManager** | Avoids repeated ChromaDB initialization; thread-safe for concurrent access |
| **JSON persistence** (not DB) | Simple, portable, sufficient for single-user demo; easy to inspect and debug |
| **Regex fact extraction** (not LLM) | Instant, deterministic, no extra LLM calls; supports English and Spanish |
| **Summary injection as SystemMessage** | Invisible to the user but available to the LLM; doesn't break message flow |
| **Thread locks on file I/O** | Prevents corruption from concurrent reads/writes in multi-threaded scenarios |

---

*Generated for the agente2_demo project walkthrough.*
