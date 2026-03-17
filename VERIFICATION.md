# Refactoring Verification Guide

Quick guide to verify the refactored code works correctly.

## Pre-flight Checks

### 1. Unit Tests (No Ollama Required)

```bash
# Router tests
.venv/bin/python tests/test_router.py

# Tool tests
.venv/bin/python tests/test_tools.py
```

**Expected**: All tests pass (6/6)

### 2. Code Quality Checks

```bash
# Check for syntax errors
.venv/bin/python -m py_compile src/app/agent/*.py
.venv/bin/python -m py_compile src/app/tools/services/*.py
.venv/bin/python -m py_compile src/app/main.py

# Check imports
cd src/app && python -c "from agent.graph import create_graph; print('✓ Imports OK')"
```

**Expected**: No errors

## Live Testing (Requires Ollama)

### 1. Start Ollama

```bash
# In separate terminal
ollama serve
```

### 2. Test Basic Functionality

```bash
./run_agent_debug.sh
```

#### Test 1: Knowledge Base
```
YOU: What is LangChain?
```

**Expected**:
- 🔧 [ROUTER] indicates `search_knowledge` tool
- Response mentions "LangChain" and "framework"

#### Test 2: Direct Answer
```
YOU: Hello, how are you?
```

**Expected**:
- 💬 [ROUTER] indicates no tool needed
- Friendly response

#### Test 3: Weather (if API configured)
```
YOU: What's the weather in London?
```

**Expected**:
- 🔧 [ROUTER] indicates `get_weather` tool
- Weather information or error if API key missing

#### Test 4: RAG Documents
```
YOU: What documents do I have?
```

**Expected**:
- 🔧 [ROUTER] indicates `search_documents` tool
- Lists PDF files or "No documents found" if none present

### 3. Test Error Handling

```
YOU: [type gibberish]
```

**Expected**: Agent handles gracefully, doesn't crash

### 4. Test Exit

```
YOU: exit
```

**Expected**: Clean exit with "Goodbye" message

## Debug Output Validation

With `DEBUG=true`, you should see:

### Router Messages
```
🔧 [ROUTER] Query: '...'
🔧 [ROUTER] Matched keywords: [...]
🔧 [ROUTER] Selected tool: ...
```

### Tool Execution Messages
```
⚙️  [TOOL] Executing: ...
⚙️  [TOOL] Query: ...
✅ [SUCCESS] Tool '...' completed
```

### RAG Messages (if using documents)
```
🔍 [RAG] Searching documents for: '...'
🔍 [RAG] Found N relevant chunks
```

## Performance Validation

Expected response times:

| Operation | Time |
|-----------|------|
| Router decision | < 50ms |
| Knowledge base query | < 2s |
| RAG search (first) | < 3s |
| RAG search (subsequent) | < 500ms |
| Direct answer | < 2s |

## Common Issues and Fixes

### Issue: "No module named 'agent'"
**Fix**: Run from project root or check PYTHONPATH

### Issue: "Model 'llama3' not found"
**Fix**: `ollama pull llama3`

### Issue: "Embedding model not available"
**Fix**: `ollama pull nomic-embed-text`

### Issue: Tests fail with "connection refused"
**Fix**: Ensure Ollama is running (`ollama serve`)

### Issue: No debug output
**Fix**: Check `DEBUG=true` in .env or `export DEBUG=true`

## Code Structure Validation

### Check File Organization

```bash
# Core agent files should exist
ls src/app/agent/*.py

# Utils should exist
ls src/app/utils/*.py

# Tools should exist
ls src/app/tools/services/*.py

# RAG should exist
ls src/app/tools/rag/*.py

# Tests should exist
ls tests/*.py
```

**Expected**: All files present

### Check Clean Code

```bash
# No debug prints in code (should be 0)
grep -r "^print(" src/app/agent/ | wc -l

# Using DebugLogger (should be > 0)
grep -r "logger\." src/app/agent/ | wc -l
```

**Expected**: 0 raw prints, multiple logger calls

## Regression Testing

Ensure old functionality still works:

- ✅ All 5 tools registered
- ✅ State management works
- ✅ Message handling works
- ✅ Router selects correct tools
- ✅ Tool execution works
- ✅ Answer generation works
- ✅ Debug mode toggles correctly

## Final Checklist

Before considering refactoring complete:

- [ ] All unit tests pass
- [ ] Integration tests pass (or documented why skipped)
- [ ] No syntax errors
- [ ] No import errors
- [ ] Agent starts successfully
- [ ] Can answer basic queries
- [ ] Knowledge base tool works
- [ ] RAG tool works (if documents present)
- [ ] Debug mode works
- [ ] Can cleanly exit
- [ ] No scattered print statements
- [ ] All files have docstrings
- [ ] Code follows style guide
- [ ] Documentation updated

## Success Criteria

✅ **Refactoring is successful if**:

1. All tests pass
2. Agent runs without errors
3. Routing works correctly
4. Tools execute successfully
5. Output is clean and user-friendly
6. Debug mode provides useful information
7. Code is cleaner and more maintainable
8. No regressions in functionality

## Rollback Plan

If issues arise:

```bash
# Restore from git (if committed)
git checkout <previous-commit>

# Or manually restore backups if needed
```

## Sign-off

Once verified:
- Document any issues found
- Update REFACTORING.md if needed
- Commit changes with descriptive message
- Tag release if appropriate

---

**Verification Date**: _____________
**Verified By**: _____________
**Status**: [ ] PASS / [ ] FAIL
**Notes**: _____________
