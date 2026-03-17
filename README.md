# Agent2 Demo - LangGraph Agent

A conversational agent built with LangGraph and Ollama that can answer questions, search for information, and use tools.

## Features

- **Interactive chat** with conversation history
- **4 integrated tools:**
  - 🌤️ Weather - Get weather information for any city
  - 📰 News - Search for news on specific topics
  - 🔍 Web Search - Search for information on the internet
  - 📚 Knowledge Base - Information about LangChain, LangGraph, and Ollama

## Requirements

- Python 3.12+
- Ollama installed and running locally
- llama3 model downloaded in Ollama

## Installation

1. Activate the virtual environment:
```bash
source .venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r src/requirements.txt
```

## Usage

### Option 1: Quick scripts (recommended)

**Interactive chat:**
```bash
./run.sh
```

**Automatic demo:**
```bash
./run_demo.sh
```

### Option 2: Manual

**Interactive chat:**
```bash
cd src
source ../.venv/bin/activate
PYTHONPATH=app:$PYTHONPATH python3 app/main.py
```

**Demo:**
```bash
cd src
source ../.venv/bin/activate
PYTHONPATH=app:$PYTHONPATH python3 app/demo.py
```

## Usage Examples

```
YOU: Hello, how are you?
Agent: Hello! How can I help you today?

YOU: What is LangGraph?
Agent: LangGraph allows you to create flows and agents using graphs

YOU: What's the weather in Madrid?
Agent: Madrid: 25°C, sunny

YOU: Give me news about AI
Agent: Breaking news on artificial intelligence: Revolutionary breakthrough announced

YOU: exit
```

## Architecture

```
START → Router → [Tools/Answer] → Answer → END
              ↓
         (decide if tool is needed)
```

- **Router:** Analyzes the query and decides whether to use tools
- **Tools:** Executes the appropriate tool
- **Answer:** Generates the final response

## Configuration

`.env` file:
```
OLLAMA_BASE_URL=http://localhost:11434
MODEL_NAME=llama3
```

## Project Structure

```
agente2_demo/
├── run.sh              # Script to run chat
├── run_demo.sh         # Script to run demo
├── src/
│   ├── app/
│   │   ├── agent/      # Agent logic (router, graph, answer)
│   │   ├── tools/      # Available tools
│   │   ├── config/     # Model configuration
│   │   ├── utils/      # Logger and prompts
│   │   ├── main.py     # Interactive chat
│   │   ├── demo.py     # Automatic demo
│   │   └── quick_test.py  # Quick tests
│   └── .env            # Environment variables
└── .venv/              # Virtual environment
```

## Notes

- The agent uses Ollama locally, no API keys required
- HTTP logs are disabled to keep output clean
- The llama3 model doesn't support native tool calling, so it uses keyword-based routing
