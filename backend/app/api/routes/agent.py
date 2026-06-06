# =============================================================================
# api/routes/agent.py
#
# PURPOSE:
#   The two most important routes in the system. Together they form the
#   fire-and-subscribe pattern that drives the streaming UI.
#
# ROUTES:
#
#   POST /agent/run
#     • Rate-checks the client IP (10 calls / 60 s).
#     • Creates or reuses a PostgreSQL session row.
#     • Appends the user message to the session.
#     • Queries Qdrant for similar past sessions → enriches the topic.
#     • Allocates an asyncio.Queue for SSE events (core/streaming.py).
#     • Fires asyncio.create_task(_run()) so the response returns immediately.
#     • Returns { run_id, session_id } to the caller.
#     The client MUST then subscribe to GET /agent/stream/{run_id}.
#
#   GET /agent/stream/{run_id}   (Server-Sent Events)
#     • Attaches to the asyncio.Queue created by POST /run.
#     • Yields "data: <json>\n\n" for every event pushed by agent nodes.
#     • Terminates when it receives the None sentinel (end of run).
#     • Has a 180-second timeout to guard against hung runs.
#
# _run() BACKGROUND TASK (executes the agent):
#   • Calls compiled_graph.ainvoke(initial_state) → runs all nodes.
#   • On completion: saves Blog to PostgreSQL, appends assistant message,
#     upserts embedding to Qdrant.
#   • On exception: puts an error event on the queue.
#   • Always puts None sentinel to signal stream end.
#
# FLOW:  Streamlit → POST /run → {run_id} → GET /stream/{run_id} → SSE
# =============================================================================

import asyncio
import json
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.graph import compiled_graph
from app.agent.state import AgentState
from app.core.rate_limiter import api_rate_limiter
from app.core.streaming import create_stream, get_stream, remove_stream
from app.db.crud import append_message, create_blog, create_session, get_session
from app.db.database import get_db
from app.memory.session_memory import get_context_for_topic
from app.memory.vector_store import upsert_session
from app.schemas.agent import RunRequest, RunResponse

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/run", response_model=RunResponse)
async def run_agent(
    request: Request,
    body: RunRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Kick off a new agent run.
    Returns {run_id, session_id}; the client then subscribes to GET /agent/stream/{run_id}.
    """
    client_ip = request.client.host if request.client else "unknown"
    if not api_rate_limiter.is_allowed(client_ip):
        raise HTTPException(status_code=429, detail="Too many requests. Please wait.")

    run_id = str(uuid.uuid4())
    session_id = body.session_id or str(uuid.uuid4())

    # Ensure DB session row exists
    if not await get_session(db, session_id):
        await create_session(db, session_id, title=body.topic[:80])

    await append_message(db, session_id, role="user", content=body.topic)

    # Inject relevant prior-session context from Qdrant
    prior_context = await get_context_for_topic(body.topic)
    enriched_topic = (
        f"{body.topic}\n\n{prior_context}" if prior_context else body.topic
    )

    queue = create_stream(run_id)

    initial_state = AgentState(
        topic=enriched_topic,
        session_id=session_id,
        run_id=run_id,
        research_results=[],
        research_summary="",
        research_attempts=0,
        eval_score=0.0,
        eval_feedback="",
        blog_title="",
        blog_content="",
        published_links={},
        error=None,
    )

    async def _run() -> None:
        try:
            final: AgentState = await compiled_graph.ainvoke(initial_state)

            blog_id = str(uuid.uuid4())
            await create_blog(
                db,
                id=blog_id,
                session_id=session_id,
                topic=body.topic,
                title=final.get("blog_title", ""),
                content=final.get("blog_content", ""),
                hashnode_id=final["published_links"].get("hashnode_id"),
                hashnode_url=final["published_links"].get("hashnode_url"),
                medium_id=final["published_links"].get("medium_id"),
                medium_url=final["published_links"].get("medium_url"),
                eval_score=final.get("eval_score"),
                research_attempts=final.get("research_attempts", 0),
            )

            summary = (
                f"Blog published!\n"
                f"Hashnode: {final['published_links'].get('hashnode_url', 'N/A')}\n"
                f"Medium: {final['published_links'].get('medium_url', 'N/A')}"
            )
            await append_message(db, session_id, role="assistant", content=summary)

            await upsert_session(
                session_id=session_id,
                topic=body.topic,
                content=f"{final.get('blog_title', '')} {final.get('blog_content', '')}",
                hashnode_url=final["published_links"].get("hashnode_url", ""),
                medium_url=final["published_links"].get("medium_url", ""),
            )
        except Exception as exc:
            await queue.put({"type": "error", "content": str(exc), "metadata": {}})
        finally:
            await queue.put(None)  # sentinel → close SSE stream

    asyncio.create_task(_run())

    return RunResponse(run_id=run_id, session_id=session_id)


@router.get("/stream/{run_id}")
async def stream_run(run_id: str):
    """SSE endpoint — subscribe to agent run events."""
    queue = get_stream(run_id)
    if not queue:
        raise HTTPException(status_code=404, detail="Run not found or already completed.")

    async def _generator() -> AsyncGenerator[str, None]:
        try:
            while True:
                item = await asyncio.wait_for(queue.get(), timeout=180)
                if item is None:
                    yield "data: [DONE]\n\n"
                    break
                yield f"data: {json.dumps(item)}\n\n"
        except asyncio.TimeoutError:
            yield "data: [TIMEOUT]\n\n"
        finally:
            remove_stream(run_id)

    return StreamingResponse(
        _generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
