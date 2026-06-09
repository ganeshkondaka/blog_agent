# Blog Agent

An autonomous AI agent that researches any topic, evaluates the quality of its own research,
retries if needed, writes a 4-minute blog post, and publishes it automatically to both
**Hashnode** and **Medium** — all from a single Streamlit chat interface with live streaming output.

---

## Features

- **Research loop with self-evaluation** — LangGraph agent runs Tavily searches, scores the
  results (0–10) with an LLM judge, and retries up to `MAX_RESEARCH_ATTEMPTS` times if quality
  is below threshold, with a configurable delay between retries.
- **Auto-publishing** — publishes to Hashnode (GraphQL API) and Medium (REST API) simultaneously.
- **Streaming UI** — Streamlit shows every agent step in real time via Server-Sent Events (SSE).
- **Session history** — every conversation is persisted in PostgreSQL; load any past session from
  the sidebar.
- **Blog management** — view all published blogs, their Hashnode/Medium URLs, and update + republish
  from the UI.
- **Semantic memory** — Qdrant stores embeddings of past research; similar prior sessions are
  injected as context for new runs.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Agent framework | **LangGraph** + LangChain |
| LLM | OpenAI GPT-4o (configurable) |
| Web research | **Tavily API** |
| Backend API | **FastAPI** + `sse-starlette` |
| Frontend | **Streamlit** |
| Relational DB | **PostgreSQL** + SQLAlchemy (asyncpg) |
| Vector store | **Qdrant** |
| Rate limiting | In-process token-bucket (swap for Redis in multi-process deployments) |
| Config | `pydantic-settings` (.env) |
| HTTP client | `httpx` (async) |
| Hashnode | GraphQL wrapped in httpx (`POST https://gql.hashnode.com`) |
| Medium | REST wrapped in httpx (`https://api.medium.com/v1`) |

---

## Project Structure

```
blog_agent/
├── backend/
│   ├── app/
│   │   ├── main.py                      ← FastAPI app, CORS, lifespan
│   │   ├── api/routes/
│   │   │   ├── agent.py                 ← POST /agent/run | GET /agent/stream/{run_id}
│   │   │   ├── blogs.py                 ← GET /blogs | GET /blogs/{id} | PUT /blogs/{id}
│   │   │   └── sessions.py              ← GET /sessions | GET /sessions/{id}/messages
│   │   ├── agent/
│   │   │   ├── state.py                 ← AgentState TypedDict
│   │   │   ├── graph.py                 ← LangGraph StateGraph + conditional retry edge
│   │   │   ├── nodes/
│   │   │   │   ├── researcher.py        ← Tavily multi-query + LLM synthesis
│   │   │   │   ├── evaluator.py         ← LLM research quality scorer (0–10)
│   │   │   │   ├── writer.py            ← 800–1000 word blog generator
│   │   │   │   └── publisher.py         ← Hashnode + Medium publish/retry
│   │   │   ├── tools/
│   │   │   │   ├── hashnode.py          ← GraphQL: publishPost / updatePost
│   │   │   │   └── medium.py            ← REST: POST /posts | update workaround
│   │   │   └── prompts/
│   │   │       ├── research.py          ← Query generation + synthesis prompts
│   │   │       ├── evaluate.py          ← Scoring rubric prompt
│   │   │       └── writer.py            ← Blog writing prompt
│   │   ├── core/
│   │   │   ├── config.py               ← pydantic-settings (all keys + agent params)
│   │   │   ├── streaming.py            ← Global SSE queue registry (run_id → Queue)
│   │   │   └── rate_limiter.py         ← Token-bucket limiter for /run endpoint
│   │   ├── db/
│   │   │   ├── database.py             ← SQLAlchemy async engine + get_db
│   │   │   ├── models.py               ← Session | Message | Blog ORM models
│   │   │   └── crud.py                 ← Async CRUD helpers
│   │   ├── memory/
│   │   │   ├── vector_store.py         ← Qdrant: init, upsert, cosine search
│   │   │   └── session_memory.py       ← Retrieve top-3 similar past sessions
│   │   └── schemas/
│   │       ├── agent.py                ← RunRequest, RunResponse, StreamEvent
│   │       ├── blog.py                 ← BlogOut, UpdateBlogRequest
│   │       └── session.py              ← SessionOut, MessageOut
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── app.py                          ← Streamlit entry point (3-column layout)
│   ├── components/
│   │   ├── chat.py                     ← Streaming chat display
│   │   ├── sidebar.py                  ← Session history selector
│   │   └── blog_panel.py               ← Blog links + update form
│   └── utils/
│       ├── api_client.py               ← Sync wrappers around httpx backend calls
│       └── sse_consumer.py             ← SSE stream reader → yield event dicts
├── docker-compose.yml                  ← PostgreSQL + Qdrant services
└── README.md
```

---

## Agent Flow

```
START
  └─► Research Node  ← Tavily 3-query search + LLM synthesis
        └─► Evaluate Node  ← LLM scores quality 0–10
              │
              ├─ score < 6.0 AND attempts < MAX_RESEARCH_ATTEMPTS
              │     └─► Retry-Wait Node (sleep RETRY_DELAY_SECONDS)
              │               └─► Research Node  [loop]
              │
              └─ score ≥ 6.0 OR attempts == MAX_RESEARCH_ATTEMPTS
                    └─► Write Blog Node  ← 800–1000 words, markdown
                          └─► Publish Node  ← Hashnode + Medium
                                └─► END
```

### AgentState fields

| Field | Type | Description |
|---|---|---|
| `topic` | str | Original topic + injected prior context |
| `session_id` | str | DB session row ID |
| `run_id` | str | SSE queue key |
| `research_results` | list[dict] | Raw Tavily results |
| `research_summary` | str | LLM-synthesised research text |
| `research_attempts` | int | Retry counter |
| `eval_score` | float | Quality score 0–10 |
| `eval_feedback` | str | LLM explanation |
| `blog_title` | str | Generated title |
| `blog_content` | str | Full markdown body |
| `published_links` | dict | hashnode_id/url, medium_id/url |
| `error` | str \| None | Any caught error |

---

## Streaming Architecture

```
LangGraph node
    │  await emit(run_id, type, content)
    ▼
asyncio.Queue  ← core/streaming.py global registry
    │
    ▼
FastAPI GET /agent/stream/{run_id}
    │  StreamingResponse  (text/event-stream)
    ▼
frontend/utils/sse_consumer.py
    │  requests.get(stream=True)  → yield parsed dicts
    ▼
frontend/components/chat.py
    │  placeholder.markdown(accumulated_text + " ▌")
    ▼
Streamlit UI  ← live character-by-character display
```

---

## Database Schema

```
sessions   id(PK) | title | created_at
messages   id(PK) | session_id(FK) | role | content | created_at
blogs      id(PK) | session_id(FK) | topic | title | content
                  | hashnode_id | hashnode_url
                  | medium_id   | medium_url
                  | eval_score  | research_attempts
                  | created_at  | updated_at
```

---

## Qdrant Collection

- **Collection**: `blog_sessions`
- **Vector**: OpenAI `text-embedding-3-small` (1536-dim, cosine)
- **Payload per point**:
  ```json
  {
    "session_id": "uuid",
    "topic": "string",
    "content_snippet": "first 500 chars of blog",
    "hashnode_url": "string",
    "medium_url": "string"
  }
  ```
- **Usage**: on each new run, top-3 semantically similar past sessions (score ≥ 0.75)
  are injected as context to improve research relevance.

---

## Quick Start

### 1. Prerequisites

- Docker Desktop running
- Python 3.11+
- API keys: OpenAI, Tavily, Hashnode, Medium

### 2. Start infrastructure

```bash
docker compose up -d
# PostgreSQL on :5432  |  Qdrant on :6333  (dashboard at http://localhost:6333/dashboard)
```

### 3. Configure environment

```bash
cd backend
cp .env.example .env
# Fill in all values in .env
```

### 4. Install backend dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 5. Run the backend

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
# API docs: http://localhost:8000/docs
```

### 6. Install frontend dependencies

```bash
cd frontend
pip install -r requirements.txt
```

### 7. Run the Streamlit UI

```bash
# From the blog_agent/ root directory
streamlit run frontend/app.py
# Opens at http://localhost:8501
```

---

## API Reference

| Method | Path | Description |
|---|---|---|
| `POST` | `/agent/run` | Start agent run → returns `{run_id, session_id}` |
| `GET` | `/agent/stream/{run_id}` | SSE stream of agent events |
| `GET` | `/sessions` | List all sessions |
| `GET` | `/sessions/{id}/messages` | All messages in a session |
| `GET` | `/blogs` | List all published blogs |
| `GET` | `/blogs/{id}` | Single blog details |
| `PUT` | `/blogs/{id}` | Update blog content + republish |
| `GET` | `/health` | Health check |

### SSE Event types

| `type` | Meaning |
|---|---|
| `node` | Agent moved to a new graph node |
| `chunk` | Incremental text from the current node |
| `done` | Run completed; `metadata` contains published URLs |
| `error` | Unhandled exception; `content` has the message |

### RunRequest body

```json
{ "topic": "The future of WebAssembly", "session_id": null }
```

---

## Configuration Reference (`.env`)

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | — | OpenAI secret key |
| `OPENAI_MODEL` | `gpt-4o` | LLM model name |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model |
| `TAVILY_API_KEY` | — | Tavily search key |
| `HASHNODE_TOKEN` | — | Hashnode personal access token |
| `HASHNODE_PUBLICATION_ID` | — | Your Hashnode publication ID |
| `MEDIUM_TOKEN` | — | Medium integration token |
| `MEDIUM_AUTHOR_ID` | — | Medium user ID (from `GET /v1/me`) |
| `DATABASE_URL` | `postgresql+asyncpg://...` | Async PostgreSQL URL |
| `QDRANT_URL` | `http://localhost:6333` | Qdrant base URL |
| `QDRANT_COLLECTION` | `blog_sessions` | Collection name |
| `MAX_RESEARCH_ATTEMPTS` | `3` | Max research retries |
| `RETRY_DELAY_SECONDS` | `10` | Pause between retries |
| `EVAL_PASS_SCORE` | `6.0` | Minimum quality score to proceed |

---

## Notes

- **Medium updates**: Medium's public API does not support editing published posts.
  Clicking "Update & Republish" creates a new draft on Medium (original post unchanged)
  while Hashnode updates in-place via its GraphQL `updatePost` mutation.
- **Rate limiting**: the `/agent/run` endpoint allows 10 calls per 60 seconds per IP.
  For multi-process / load-balanced deployments, replace `APIRateLimiter` in
  `core/rate_limiter.py` with a Redis-backed implementation.
- **Qdrant in production**: swap `http://localhost:6333` for your Qdrant Cloud cluster URL.
  No code changes needed — only the `QDRANT_URL` env var.
- **Database migrations**: tables are auto-created on startup via SQLAlchemy's
  `create_all`. For production, add Alembic migrations under `backend/alembic/`.




Clone or navigate to the project directory:

cd fast-api
Create a virtual environment:

python -m venv venv
Activate the virtual environment:

On Windows:
venv\Scripts\activate
On macOS/Linux:
source venv/bin/activate
Install dependencies:

pip install -r requirements.txt
Alternatively, if starting fresh:

pip install fastapi uvicorn
(Optional) Generate requirements.txt (if not present or to update with current packages):

pip freeze > requirements.txt
This command captures all installed packages and their versions in the virtual environment, useful for sharing or reproducing the environment.

Run the application:

uvicorn main:app --reload