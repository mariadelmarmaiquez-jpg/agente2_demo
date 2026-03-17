# Debug Mode Guide

## Overview

Debug mode adds colorful console indicators to show exactly which tool the agent is using at each step.

## Running with Debug Mode

### Option 1: Use the debug script
```bash
./run_agent_debug.sh
```

### Option 2: Set environment variable
```bash
export DEBUG=true
.venv/bin/python src/app/main.py
```

### Option 3: Edit .env file
Set `DEBUG = true` in `src/.env`

## Debug Indicators

| Icon | Meaning | Description |
|------|---------|-------------|
| 🔧 | **Router** | Shows which tool was selected by the router |
| ⚙️  | **Executing** | Tool execution is starting |
| 🔍 | **RAG Search** | RAG system is searching documents |
| 📚 | **RAG Results** | Number of document chunks found |
| 📝 | **Query** | The query being sent to the tool |
| 💬 | **Direct Answer** | No tool needed, agent answering directly |
| ✅ | **Success** | Tool completed successfully |
| ❌ | **Error** | Something went wrong |

## Example Output

### RAG Tool Being Used
```
YOU: Tell me about git branches

🔧 [ROUTER] Selected tool: search_documents
⚙️  [EXECUTING] Running tool: search_documents
📝 [QUERY] Tell me about git branches
🔍 [RAG] Searching documents for: 'Tell me about git branches'
📚 [RAG] Found 3 relevant chunks
✅ [SUCCESS] Tool completed successfully

Agent: [Response with git branch information from PDF]
```

### Knowledge Base Tool Being Used
```
YOU: What is LangChain?

🔧 [ROUTER] Selected tool: search_knowledge
⚙️  [EXECUTING] Running tool: search_knowledge
📝 [QUERY] What is LangChain?
✅ [SUCCESS] Tool completed successfully

Agent: LangChain is a framework for building applications with LLMs
```

### Web Search Tool Being Used
```
YOU: Search for Python tutorials

🔧 [ROUTER] Selected tool: web_search
⚙️  [EXECUTING] Running tool: web_search
📝 [QUERY] Search for Python tutorials
✅ [SUCCESS] Tool completed successfully

Agent: [Web search results]
```

### Direct Answer (No Tool)
```
YOU: Hello!

💬 [ROUTER] No tool needed, direct answer

Agent: Hello! How can I help you today?
```

## Disabling Debug Mode

### Option 1: Use normal run script
```bash
./run_agent.sh
```

### Option 2: Set environment variable
```bash
export DEBUG=false
.venv/bin/python src/app/main.py
```

### Option 3: Edit .env file
Set `DEBUG = false` in `src/.env`

## Troubleshooting

### Debug messages not showing
1. Make sure `DEBUG=true` is set in `.env` or as environment variable
2. Restart the agent after changing the setting

### Colors not displaying correctly
- WSL/Linux: Colors should work by default
- Windows CMD: Install Windows Terminal for better color support
- If colors still don't work, the logic still shows with emoji indicators

## Tool Selection Keywords

The router uses these keywords to decide which tool to use:

| Tool | Keywords |
|------|----------|
| **search_documents** (RAG) | document, pdf, file, uploaded, policy, manual, documentation |
| **search_knowledge** | what is, tell me about, langchain, langgraph, ollama, knowledge |
| **web_search** | search, find, web, internet, look up |
| **get_weather** | weather, temperature, forecast, climate |
| **get_news** | news, headlines, articles |

## Testing Different Tools

Try these queries to see different tools in action:

```bash
# Test RAG tool
YOU: What documents do I have?
YOU: Tell me about git commands

# Test knowledge base
YOU: What is LangChain?
YOU: Tell me about Ollama

# Test web search
YOU: Search for Python tutorials
YOU: Find information about AI

# Test weather
YOU: What's the weather in New York?

# Test news
YOU: Get me the latest news

# Test direct answer
YOU: Hello
YOU: Thank you
```

## Understanding the Flow

1. **User Input** → You type a question
2. **Router** 🔧 → Analyzes the question and selects appropriate tool
3. **Tool Execution** ⚙️ → Runs the selected tool with your query
4. **Tool Processing** 🔍📚 → Tool-specific processing (e.g., RAG searches documents)
5. **Result** ✅ → Tool returns results
6. **Answer** → Agent formats and presents the response

## Notes

- Debug mode only affects console output, not functionality
- All tools still work the same with debug on or off
- Debug mode helps understand and troubleshoot tool selection
- Use debug mode during development and testing
- Disable debug mode for production or cleaner output
