# =============================================================================
# memory/session_memory.py
#
# PURPOSE:
#   Retrieves semantically similar past sessions from Qdrant and formats them
#   as context to inject into the researcher node for a new topic.
#   This gives the agent a form of long-term memory across runs.
#
# HOW IT WORKS:
#   1. get_context_for_topic(topic) is called by api/routes/agent.py
#      before building the initial AgentState.
#   2. It calls vector_store.query_similar_sessions() → top-3 cosine matches.
#   3. Results with score ≥ _SIMILARITY_THRESHOLD (0.75) are formatted as a
#      markdown block and prepended to the topic string in AgentState.
#   4. The researcher node sees the enriched topic and can use the prior
#      research snippets to generate better, more targeted search queries.
#
# EXAMPLE OUTPUT (injected into topic field of AgentState):
#   "## Relevant prior research context:
#    - **Topic**: WebAssembly performance (similarity: 0.87)
#      WebAssembly achieves near-native speed by..."
#
# _SIMILARITY_THRESHOLD = 0.75 — conservative; only inject highly-relevant
#   prior context. Lower this to 0.5 for broader topic associations.
#
# CALLED BY:  api/routes/agent.py → run_agent() before graph.ainvoke()
# =============================================================================

from app.memory.vector_store import query_similar_sessions

_SIMILARITY_THRESHOLD = 0.75  # only inject highly-relevant past context


async def get_context_for_topic(topic: str) -> str:
    """
    Query Qdrant for past sessions similar to `topic`.
    Returns a markdown-formatted context block to prepend to the research prompt,
    or an empty string if no relevant sessions are found.
    """
    similar = await query_similar_sessions(topic, limit=3)
    if not similar:
        return ""

    lines: list[str] = ["## Relevant prior research context:\n"]
    for item in similar:
        if item["score"] >= _SIMILARITY_THRESHOLD:
            lines.append(
                f"- **Topic**: {item['topic']} (similarity: {item['score']:.2f})\n"
                f"  {item['content_snippet']}\n"
            )

    return "\n".join(lines) if len(lines) > 1 else ""
