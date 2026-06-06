# =============================================================================
# core/streaming.py
#
# PURPOSE:
#   In-process SSE event bus. Bridges agent nodes → FastAPI → Streamlit UI.
#
# HOW IT WORKS:
#   Each agent run gets a unique `run_id` and its own asyncio.Queue entry in
#   the global `_streams` dict. Agent nodes call `emit()` to push events;
#   the FastAPI SSE route drains the queue and forwards each event as a
#   "data: ..." line to the Streamlit frontend.
#
# EVENT LIFECYCLE FOR ONE RUN:
#   1. POST /agent/run          → create_stream(run_id)   allocates the queue
#   2. Agent node executes      → emit(run_id, "chunk", "some text")
#   3. GET /agent/stream/{id}   → drains queue → sends SSE to browser
#   4. publisher_node finishes  → emit(run_id, "done", ...) + put(None)
#   5. SSE generator sees None  → yields "data: [DONE]" → connection closes
#   6. Cleanup                  → remove_stream(run_id) frees the queue
#
# EVENT TYPES (the "type" key in each dict):
#   "node"  — agent entered a new graph node (e.g. researcher, evaluator)
#   "chunk" — incremental text output from the current node
#   "done"  — run finished; metadata dict contains {hashnode_url, medium_url}
#   "error" — unhandled exception; content holds the error message
#
# SCALING NOTE:
#   _streams is in-process memory — works fine for a single Uvicorn worker.
#   For multi-worker deployments, replace with Redis pub/sub keyed by run_id.
# =============================================================================

import asyncio
from typing import Optional

# Global registry: run_id (str) → asyncio.Queue
# Each queue carries typed event dicts for exactly one agent run.
_streams: dict[str, asyncio.Queue] = {}


def create_stream(run_id: str) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue()
    _streams[run_id] = q
    return q


def get_stream(run_id: str) -> Optional[asyncio.Queue]:
    return _streams.get(run_id)


def remove_stream(run_id: str) -> None:
    _streams.pop(run_id, None)


async def emit(
    run_id: str,
    event_type: str,
    content: str,
    metadata: dict | None = None,
) -> None:
    """Push a typed event onto the run's SSE queue."""
    q = _streams.get(run_id)
    if q:
        await q.put(
            {"type": event_type, "content": content, "metadata": metadata or {}}
        )
