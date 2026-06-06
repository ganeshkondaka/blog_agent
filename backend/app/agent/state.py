# =============================================================================
# agent/state.py
#
# PURPOSE:
#   Defines AgentState — the single shared data envelope that LangGraph passes
#   from node to node throughout one complete agent run.
#
# HOW LANGGRAPH USES IT:
#   - Every node receives the current AgentState dict.
#   - Each node returns a *partial* dict containing only the keys it changed.
#   - LangGraph merges those changes into the state before calling the next node.
#   - Think of it as the "baton" in a relay race.
#
# FULL STATE LIFECYCLE (one run, left to right):
#
#   POST /agent/run
#     ↓  topic, session_id, run_id set; everything else empty/zero
#   researcher_node
#     ↓  fills: research_results, research_summary, research_attempts += 1
#   evaluator_node
#     ↓  fills: eval_score, eval_feedback
#   should_retry() decides:
#     → "retry"  → retry_wait_node (sleep) → researcher_node (loop)
#     → "write"  → writer_node
#   writer_node
#     ↓  fills: blog_title, blog_content
#   publisher_node
#     ↓  fills: published_links, error
#   END — api/routes/agent.py saves final state to PostgreSQL + Qdrant
# =============================================================================

from typing import Any, TypedDict


class AgentState(TypedDict):
    topic: str           # original user topic (may include injected prior context)
    session_id: str
    run_id: str          # links to the SSE stream queue in streaming.py
    research_results: list[dict[str, Any]]  # raw Tavily results
    research_summary: str                   # synthesised research text
    research_attempts: int
    eval_score: float       # 0.0 – 10.0
    eval_feedback: str      # LLM explanation of score
    blog_title: str
    blog_content: str       # full markdown body
    published_links: dict[str, str]  # {hashnode_id, hashnode_url, medium_id, medium_url}
    error: str | None
