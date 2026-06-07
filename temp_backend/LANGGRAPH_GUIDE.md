# LangGraph Implementation Guide 🚀

## What Changed?

The **temp_backend** now uses **LangGraph StateGraph** to orchestrate the blog generation and publishing workflow. The API endpoints and behavior remain **identical** — only the internal architecture has been refactored.

---

## Architecture Comparison

### Before (Simple Sequential)
```
main.py
├── POST /blog/generate
│   ├── research(topic)           ← Call function
│   ├── write_blog(research)       ← Call function
│   └── Store draft
│
└── POST /blog/publish
    └── publish_to_devto()         ← Call function
```

### After (LangGraph StateGraph)
```
main.py
├── POST /blog/generate
│   └── compiled_graph.invoke({topic})
│       ├── [researcher_node]  ← Node in graph
│       ├── [writer_node]      ← Node in graph
│       └── Store draft
│
└── POST /blog/publish
    └── compiled_graph.invoke({blog_title, content})
        └── [publisher_node]    ← Node in graph
```

---

## New File Structure

```
temp_backend/
├── graph/                    [NEW]
│   ├── __init__.py
│   ├── state.py             # AgentState TypedDict
│   ├── nodes.py             # 3 node implementations
│   └── graph.py             # StateGraph definition
│
├── nodes/                    [KEPT FOR REFERENCE]
│   ├── researcher.py
│   ├── writer.py
│   └── publisher.py
│
├── main.py                   [MODIFIED] - Uses compiled_graph
├── config.py                 [UNCHANGED]
├── requirements.txt          [UPDATED] - Added langgraph
└── [other files...]
```

---

## Key Components

### 1. AgentState (graph/state.py)

Defines the shared state object that flows through all nodes:

```python
class AgentState(TypedDict, total=False):
    topic: str              # User's blog topic
    action: str             # "generate" or "publish"
    draft_id: str           # UUID for the draft
    research_summary: str   # From researcher_node
    blog_title: str         # From writer_node
    blog_content: str       # Markdown from writer_node
    devto_url: str          # From publisher_node
    error: str              # Error message if workflow fails
```

### 2. Node Functions (graph/nodes.py)

Each node follows this pattern:

```python
def researcher_node(state: AgentState) -> AgentState:
    # 1. Read from state
    topic = state.get("topic", "")
    
    # 2. Do work
    research_summary = search_and_synthesize(topic)
    
    # 3. Update state
    state["research_summary"] = research_summary
    
    # 4. Return updated state
    return state
```

**All 3 nodes:** researcher_node, writer_node, publisher_node

### 3. StateGraph (graph/graph.py)

Defines the workflow topology:

```python
workflow = StateGraph(AgentState)
workflow.add_node("researcher", researcher_node)
workflow.add_node("writer", writer_node)
workflow.add_node("publisher", publisher_node)

# Flow: researcher → writer → publisher
workflow.add_edge("researcher", "writer")
workflow.add_edge("writer", "publisher")
workflow.add_edge("publisher", END)

workflow.set_entry_point("researcher")
compiled_graph = workflow.compile()
```

---

## How main.py Uses the Graph

### POST /blog/generate

```python
result = compiled_graph.invoke({
    "topic": request.topic,
    "action": "generate"
})

# result now contains:
# {
#   "topic": "...",
#   "research_summary": "...",
#   "blog_title": "...",
#   "blog_content": "...",
#   "error": "" (if any)
# }

title = result.get("blog_title")
content = result.get("blog_content")
```

### POST /blog/publish/{draft_id}

```python
result = compiled_graph.invoke({
    "blog_title": draft["title"],
    "blog_content": draft["content"],
    "action": "publish",
    "draft_id": draft_id
})

# result now contains:
# {
#   "devto_url": "https://dev.to/...",
#   "error": "" (if any)
# }

devto_url = result.get("devto_url")
```

---

## Installation

Add LangGraph to requirements:

```bash
pip install langgraph==0.1.0
```

Or run:

```bash
pip install -r requirements.txt
```

---

## Testing

All endpoints work **exactly the same** as before. Test with Postman or HTTPie:

### Generate Draft
```bash
http POST http://localhost:8000/blog/generate topic="AI trends in 2026"
```

### Publish Draft
```bash
http POST http://localhost:8000/blog/publish/{draft_id}
```

---

## Benefits of This Refactoring

| Aspect | Before | After |
|--------|--------|-------|
| **Flow Definition** | Implicit (function calls) | Explicit (graph topology) |
| **State Management** | Scattered (multiple args) | Centralized (AgentState) |
| **Extensibility** | Add new functions | Add new nodes to graph |
| **Error Handling** | Per-function try/catch | Per-node + graph level |
| **Composability** | Manual | Automatic |
| **Observability** | Print statements | Graph visualization (future) |
| **Advanced Features** | Hard to add | Easy: conditional routing, retries, loops |

---

## Next Steps (When Ready)

### Add Retry Logic
```python
# Add to graph.py
def should_retry(state):
    error = state.get("error", "")
    if "API error" in error and state.get("retry_count", 0) < 3:
        return "researcher"
    return END

workflow.add_conditional_edges("writer", should_retry)
```

### Add Streaming
```python
# In main.py
async for event in compiled_graph.astream(input_state):
    # Get real-time updates
    print(event)
```

### Add Memory/Context
```python
# Import from langgraph.checkpoint
from langgraph.checkpoint.sqlite import SqliteSaver

memory = SqliteSaver(":memory:")
compiled_graph = workflow.compile(checkpointer=memory)
```

---

## Comparison with Full blog_agent

The main **blog_agent** project uses similar LangGraph patterns but with:

- ✅ Database persistence (PostgreSQL)
- ✅ Vector memory (Qdrant for embeddings)
- ✅ Streaming SSE responses
- ✅ Multi-platform publishing (Medium + Hashnode + Dev.to)
- ✅ Evaluator node (quality checks)
- ✅ Retry logic with conditional edges
- ✅ Full-stack UI (Streamlit frontend)

This **temp_backend** is the simplified foundation that demonstrates the core LangGraph concepts!

---

## Troubleshooting

### ImportError: No module named 'langgraph'

```bash
pip install -r requirements.txt
```

### Graph compilation fails

Check that all nodes are properly added to the workflow:

```python
workflow.add_node("name", function)
```

### State not being passed correctly

Ensure each node returns the updated state:

```python
def my_node(state: AgentState) -> AgentState:
    state["field"] = value  # Update
    return state            # MUST return state
```

---

## Files Changed Summary

| File | Changes |
|------|---------|
| **graph/state.py** | ✨ NEW - AgentState schema |
| **graph/nodes.py** | ✨ NEW - Node implementations |
| **graph/graph.py** | ✨ NEW - StateGraph definition |
| **main.py** | 🔄 MODIFIED - Uses compiled_graph |
| **requirements.txt** | 🔄 UPDATED - Added langgraph |
| **nodes/*.py** | ℹ️ UNCHANGED - For reference |
| **config.py** | ℹ️ UNCHANGED |
| **API contracts** | ✅ SAME - No user-facing changes |

---

**That's it!** Same functionality, cleaner architecture, ready for advanced patterns. 🎉
