# =============================================================================
# agent/nodes/researcher.py
#
# PURPOSE:
#   LangGraph node #1. Runs web research and synthesises it into a structured
#   summary that the evaluator node will score.
#
# WHAT IT DOES (3 steps):
#   Step 1 — Query generation
#     Asks the LLM to produce 3 focused search queries from the user's topic.
#     Falls back to generic queries if the LLM response is not valid JSON.
#
#   Step 2 — Web search
#     Calls Tavily (max 5 results per query) for each of the 3 queries.
#     Collects up to 15 raw search result dicts into all_results.
#
#   Step 3 — Synthesis
#     Feeds the top-10 raw results to the LLM with a synthesis prompt.
#     The LLM writes a structured research summary (~400-600 words).
#
# STATE READS:   topic, run_id, research_attempts
# STATE WRITES:  research_results, research_summary, research_attempts (+1)
#
# CALLED BY:   graph.py on first entry AND after retry_wait_node
# =============================================================================

import json

from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.agent.prompts.research import (
    RESEARCH_QUERY_TEMPLATE,
    RESEARCH_SYNTHESIS_TEMPLATE,
    RESEARCH_SYSTEM,
)
from app.agent.state import AgentState
from app.core.config import settings
from app.core.streaming import emit


async def research_node(state: AgentState) -> dict:
    """Run multi-query Tavily research and synthesise into a summary."""
    run_id = state["run_id"]
    topic = state["topic"]

    await emit(run_id, "node", "🔍 Starting research phase...")

    llm = ChatOpenAI(model=settings.openai_model, temperature=0)
    search_tool = TavilySearchResults(max_results=5)

    # ── Step 1: Generate focused search queries ───────────────────────────────
    query_resp = await llm.ainvoke(
        [HumanMessage(content=RESEARCH_QUERY_TEMPLATE.format(topic=topic))]
    )
    try:
        queries: list[str] = json.loads(query_resp.content)
        if not isinstance(queries, list):
            raise ValueError
    except (json.JSONDecodeError, ValueError):
        queries = [topic, f"{topic} overview", f"{topic} best practices"]

    await emit(run_id, "chunk", f"Generated {len(queries)} search queries.\n")

    # ── Step 2: Execute searches ──────────────────────────────────────────────
    all_results: list[dict] = []
    for query in queries[:3]:
        await emit(run_id, "chunk", f"Searching: {query}\n")
        results = await search_tool.ainvoke({"query": query})
        if isinstance(results, list):
            all_results.extend(results)

    # ── Step 3: Synthesise ────────────────────────────────────────────────────
    await emit(run_id, "chunk", "Synthesising research findings...\n")
    results_text = "\n\n".join(
        f"[{r.get('title', 'Source')}]({r.get('url', '')})\n{r.get('content', '')}"
        for r in all_results[:10]
    )

    synthesis_resp = await llm.ainvoke(
        [
            SystemMessage(content=RESEARCH_SYSTEM),
            HumanMessage(
                content=RESEARCH_SYNTHESIS_TEMPLATE.format(
                    topic=topic, results=results_text
                )
            ),
        ]
    )

    await emit(run_id, "chunk", "✅ Research complete.\n")

    return {
        "research_results": all_results,
        "research_summary": synthesis_resp.content,
        "research_attempts": state.get("research_attempts", 0) + 1,
    }
