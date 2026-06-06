# =============================================================================
# agent/nodes/writer.py
#
# PURPOSE:
#   LangGraph node #3 (reached only when research quality is acceptable).
#   Generates a complete 800–1000 word blog post in Markdown from the
#   research_summary produced by researcher.py.
#
# HOW IT WORKS:
#   Sends the research summary + topic to the LLM with the WRITER prompt
#   (see agent/prompts/writer.py). The LLM must return JSON:
#     { "title": "...", "content": "<full markdown>" }
#   Fallback: if JSON parsing fails, uses raw LLM text as content and the
#   topic string as the title — so the pipeline never hard-fails here.
#
# BLOG STRUCTURE (enforced via prompt):
#   Title (SEO-friendly) → Introduction → 3-4 H2 sections
#   → Conclusion → Key Takeaways (3-5 bullet points)
#
# temperature=0.7 — slightly creative output for more engaging prose
#   (vs. temperature=0 used in evaluator for determinism).
#
# STATE READS:   run_id, topic, research_summary
# STATE WRITES:  blog_title, blog_content
#
# CALLED BY:   graph.py — when should_retry() returns "write"
# =============================================================================

import json

from langchain_core.messages import HumanMessage, SystemMessage
from app.agent.state import AgentState
from app.core.config import settings
from app.core.streaming import emit


async def writer_node(state: AgentState) -> dict:
    """Generate an 800–1000 word blog post from the research summary."""
    run_id = state["run_id"]

    await emit(run_id, "node", "✍️ Writing the blog post...")

    llm = ChatOpenAI(model=settings.openai_model, temperature=0.7)

    resp = await llm.ainvoke(
        [
            SystemMessage(content=WRITER_SYSTEM),
            HumanMessage(
                content=WRITER_TEMPLATE.format(
                    topic=state["topic"],
                    research_summary=state.get("research_summary", ""),
                )
            ),
        ]
    )

    try:
        result = json.loads(resp.content)
        title: str = result["title"]
        content: str = result["content"]
    except (json.JSONDecodeError, KeyError):
        # Graceful fallback: use raw response as content
        title = state["topic"]
        content = resp.content

    await emit(run_id, "chunk", f"✅ Blog written: **{title}**\n")

    return {"blog_title": title, "blog_content": content}
