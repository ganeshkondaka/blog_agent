# =============================================================================
# frontend/utils/api_client.py
#
# PURPOSE:
#   Synchronous wrapper around every FastAPI backend call the frontend needs.
#   Streamlit runs in a synchronous context, but httpx is async-native.
#   Each public function calls _sync(coro) which spins up a fresh event loop
#   via asyncio.run() to bridge the gap.
#
# PATTERN:
#   Public (sync) function  →  _sync()  →  async function  →  httpx call
#
# FUNCTIONS:
#   run_agent(topic, session_id)
#     POST /agent/run → returns { run_id, session_id }
#     Called by chat.py when the user submits a topic.
#
#   get_sessions()
#     GET /sessions → list of { id, title, created_at }
#     Called by sidebar.py to populate the session history list.
#
#   get_session_messages(session_id)
#     GET /sessions/{id}/messages → list of { role, content, created_at }
#     Called by sidebar.py when the user clicks a past session.
#
#   get_blogs()
#     GET /blogs → list of blog records including URLs, score, attempts
#     Called by blog_panel.py to show the blog list.
#
#   update_blog(blog_id, title, content)
#     PUT /blogs/{id} → updated blog record
#     Called by blog_panel.py when the user saves an edit.
#
# NOTE: Do NOT import this module from async code — asyncio.run() will
#   raise RuntimeError if an event loop is already running.
# =============================================================================

import httpx

_BASE = "http://localhost:8000"
_TIMEOUT = httpx.Timeout(30.0)


def _sync(coro):
    """Run an async coroutine synchronously via a new event loop."""
    import asyncio
    return asyncio.run(coro)


async def _run_agent_async(topic: str, session_id: str | None) -> dict:
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        resp = await client.post(
            f"{_BASE}/agent/run",
            json={"topic": topic, "session_id": session_id},
        )
        resp.raise_for_status()
        return resp.json()


async def _get_sessions_async() -> list[dict]:
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        resp = await client.get(f"{_BASE}/sessions")
        resp.raise_for_status()
        return resp.json()


async def _get_session_messages_async(session_id: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        resp = await client.get(f"{_BASE}/sessions/{session_id}/messages")
        resp.raise_for_status()
        return resp.json()


async def _get_blogs_async() -> list[dict]:
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        resp = await client.get(f"{_BASE}/blogs")
        resp.raise_for_status()
        return resp.json()


async def _update_blog_async(blog_id: str, title: str, content: str) -> dict:
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        resp = await client.put(
            f"{_BASE}/blogs/{blog_id}",
            json={"title": title, "content": content},
        )
        resp.raise_for_status()
        return resp.json()


# ── Sync wrappers (called from Streamlit) ─────────────────────────────────────

def run_agent(topic: str, session_id: str | None = None) -> dict:
    return _sync(_run_agent_async(topic, session_id))


def get_sessions() -> list[dict]:
    return _sync(_get_sessions_async())


def get_session_messages(session_id: str) -> list[dict]:
    return _sync(_get_session_messages_async(session_id))


def get_blogs() -> list[dict]:
    return _sync(_get_blogs_async())


def update_blog(blog_id: str, title: str, content: str) -> dict:
    return _sync(_update_blog_async(blog_id, title, content))
