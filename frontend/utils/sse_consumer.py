# =============================================================================
# frontend/utils/sse_consumer.py
#
# PURPOSE:
#   Reads the Server-Sent Events stream from FastAPI and yields parsed event
#   dicts to the Streamlit chat component one at a time.
#
# HOW IT WORKS:
#   1. Opens an HTTP GET to /agent/stream/{run_id} with stream=True.
#      This keeps the connection open while the server sends events.
#   2. Iterates over lines from the response body:
#      • Blank lines are SSE field separators — skip.
#      • Lines not starting with "data: " are SSE comments/headers — skip.
#      • "data: [DONE]" or "data: [TIMEOUT]" → stop iteration (return).
#      • Otherwise, JSON-parse the payload and yield the event dict.
#   3. The caller (chat.py) inspects event["type"] to decide what to render.
#
# EVENT DICT SHAPE:
#   { "type": "chunk"|"node"|"done"|"error", "content": str, "metadata": dict }
#
# WHY requests instead of httpx here:
#   Streamlit's main thread is synchronous. requests.get(stream=True) with
#   iter_lines() is the simplest synchronous streaming approach. httpx async
#   would require a separate thread + asyncio.run() for each SSE chunk.
#
# CALLED BY:  frontend/components/chat.py → render_chat()
# =============================================================================

import json
from typing import Generator

import requests

_BACKEND_BASE = "http://localhost:8000"


def stream_run(run_id: str) -> Generator[dict, None, None]:
    """
    Connect to the FastAPI SSE endpoint for `run_id` and yield parsed event dicts.
    Stops when it receives [DONE] or [TIMEOUT], or the connection closes.
    """
    url = f"{_BACKEND_BASE}/agent/stream/{run_id}"
    with requests.get(url, stream=True, timeout=300) as resp:
        resp.raise_for_status()
        for raw_line in resp.iter_lines():
            if not raw_line:
                continue
            line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line
            if not line.startswith("data: "):
                continue
            payload = line[6:]
            if payload in ("[DONE]", "[TIMEOUT]"):
                return
            try:
                yield json.loads(payload)
            except json.JSONDecodeError:
                continue
