# =============================================================================
# agent/nodes/publisher.py
#
# PURPOSE:
#   LangGraph node #4 (the final node). Takes the finished blog post from
#   state and publishes it to both Hashnode and Medium simultaneously.
#   Failures on either platform are caught individually — a Hashnode failure
#   does NOT prevent publishing to Medium and vice versa.
#
# HOW IT WORKS:
#   1. Extracts simple tags from the topic string (first 3 words).
#   2. Calls publish_to_hashnode() → GraphQL mutation → returns {id, url}.
#   3. Calls publish_to_medium()   → REST POST      → returns {id, url}.
#   4. Emits a "done" event with both URLs in metadata → Streamlit shows links.
#   5. Returns published_links dict and any error string to state.
#
# After this node, api/routes/agent.py:
#   • saves the blog record to PostgreSQL (blogs table)
#   • upserts the session embedding to Qdrant for future semantic memory
#   • appends a summary assistant message to the session
#
# STATE READS:   run_id, blog_title, blog_content, topic
# STATE WRITES:  published_links, error
#
# CALLED BY:   graph.py — after writer node
# =============================================================================

from app.agent.state import AgentState
from app.agent.tools.hashnode import publish_to_hashnode
from app.agent.tools.medium import publish_to_medium
from app.core.streaming import emit


def _extract_tags(topic: str) -> list[str]:
    """Derive simple tags from the topic string (first 3 words)."""
    return [w.strip(".,!?") for w in topic.split()[:3] if w.strip()]


async def publisher_node(state: AgentState) -> dict:
    """Publish the blog post to Hashnode and Medium, then emit done event."""
    run_id = state["run_id"]
    title = state["blog_title"]
    content = state["blog_content"]
    tags = _extract_tags(state["topic"])

    await emit(run_id, "node", "🚀 Publishing to Hashnode and Medium...")

    published: dict[str, str] = {}
    errors: list[str] = []

    # ── Hashnode ──────────────────────────────────────────────────────────────
    try:
        hn = await publish_to_hashnode(title, content, tags)
        published["hashnode_id"] = hn["id"]
        published["hashnode_url"] = hn["url"]
        await emit(run_id, "chunk", f"✅ Hashnode: {hn['url']}\n")
    except Exception as exc:
        errors.append(f"Hashnode: {exc}")
        await emit(run_id, "chunk", f"⚠️ Hashnode publish failed: {exc}\n")

    # ── Medium ────────────────────────────────────────────────────────────────
    try:
        med = await publish_to_medium(title, content, tags)
        published["medium_id"] = med["id"]
        published["medium_url"] = med["url"]
        await emit(run_id, "chunk", f"✅ Medium: {med['url']}\n")
    except Exception as exc:
        errors.append(f"Medium: {exc}")
        await emit(run_id, "chunk", f"⚠️ Medium publish failed: {exc}\n")

    await emit(
        run_id,
        "done",
        "🎉 Agent finished!",
        metadata=published,
    )

    return {
        "published_links": published,
        "error": "; ".join(errors) if errors else None,
    }
