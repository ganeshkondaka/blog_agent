# =============================================================================
# agent/graph.py
#
# PURPOSE:
#   Wires all agent nodes into a LangGraph StateGraph and compiles it into
#   the `compiled_graph` object that is invoked by the FastAPI route.
#
# GRAPH TOPOLOGY:
#
#   researcher ──► evaluator ──┬──(score ≥ 6 OR attempts ≥ max)──► writer ──► publisher ──► END
#                              │
#                              └──(score < 6 AND attempts < max)──► retry_wait ──► researcher
#                                         (loop back)
#
# NODE DESCRIPTIONS:
#   researcher  — calls Tavily, synthesises results into research_summary
#   evaluator   — scores research quality 0–10 with structured LLM output
#   retry_wait  — sleeps RETRY_DELAY_SECONDS, then loops back to researcher
#   writer      — generates 800–1000 word markdown blog from research_summary
#   publisher   — POSTs to Hashnode (GraphQL) and Medium (REST), returns URLs
#
# CONDITIONAL EDGE (should_retry):
#   Runs after evaluator. Reads eval_score and research_attempts from state.
#   Returns "write" to proceed or "retry" to loop back.
#   The safety cap (attempts >= max_research_attempts) ensures the loop always
#   terminates even if quality never reaches the threshold.
#
# ENTRY POINT:  api/routes/agent.py calls compiled_graph.ainvoke(initial_state)
# =============================================================================

import asyncio

from langgraph.graph import END, StateGraph

from app.agent.nodes.evaluator import evaluator_node
from app.agent.nodes.publisher import publisher_node
from app.agent.nodes.researcher import research_node
from app.agent.nodes.writer import writer_node
from app.agent.state import AgentState
from app.core.config import settings
from app.core.streaming import emit


# ── Conditional edge ──────────────────────────────────────────────────────────

def should_retry(state: AgentState) -> str:
    """Return 'retry' to loop back to researcher, or 'write' to proceed."""
    score = state.get("eval_score", 0.0)
    attempts = state.get("research_attempts", 0)
    if score >= settings.eval_pass_score or attempts >= settings.max_research_attempts:
        return "write"
    return "retry"


# ── Retry-wait node ───────────────────────────────────────────────────────────

async def retry_wait_node(state: AgentState) -> dict:
    """Pause before retrying research to respect rate limits."""
    run_id = state["run_id"]
    attempts = state.get("research_attempts", 0)
    await emit(
        run_id,
        "chunk",
        f"🔄 Score {state.get('eval_score', 0):.1f}/10 below threshold "
        f"(attempt {attempts}/{settings.max_research_attempts}). "
        f"Retrying in {settings.retry_delay_seconds}s...\n",
    )
    await asyncio.sleep(settings.retry_delay_seconds)
    return {}


# ── Graph wiring ──────────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    graph: StateGraph = StateGraph(AgentState)

    graph.add_node("researcher", research_node)
    graph.add_node("evaluator", evaluator_node)
    graph.add_node("retry_wait", retry_wait_node)
    graph.add_node("writer", writer_node)
    graph.add_node("publisher", publisher_node)

    graph.set_entry_point("researcher")
    graph.add_edge("researcher", "evaluator")
    graph.add_conditional_edges(
        "evaluator",
        should_retry,
        {"write": "writer", "retry": "retry_wait"},
    )
    graph.add_edge("retry_wait", "researcher")
    graph.add_edge("writer", "publisher")
    graph.add_edge("publisher", END)

    return graph.compile()


compiled_graph = build_graph()
