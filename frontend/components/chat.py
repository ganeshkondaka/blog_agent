# =============================================================================
# frontend/components/chat.py
#
# PURPOSE:
#   The main interactive panel. Displays message history, accepts new topic
#   input, triggers the agent, and streams the response live in the UI.
#
# HOW IT WORKS:
#   1. Renders all messages in st.session_state["messages"] as chat bubbles.
#   2. st.chat_input() blocks until the user submits a topic.
#   3. Calls api_client.run_agent() → POST /agent/run → gets {run_id, session_id}.
#   4. Subscribes to the SSE stream via sse_consumer.stream_run(run_id).
#   5. For each event:
#      • "chunk" / "node" → appends text to full_response,
#                            re-renders placeholder with a ▮ cursor.
#      • "done"           → appends final text, stores published URLs in
#                            st.session_state["last_published"] for blog_panel.
#      • "error"          → shows st.error(), stops streaming.
#   6. After streaming ends, appends the full assistant message to
#      st.session_state["messages"] and calls st.rerun() to refresh
#      the sidebar (new session) and blog panel (new blog).
#
# SESSION STATE KEYS USED:
#   messages           — list of {role, content} dicts (chat history display)
#   active_session_id  — UUID of the current PostgreSQL session row
#   last_published     — {hashnode_url, medium_url} for blog_panel highlight
#   sessions_cache     — invalidated on rerun so sidebar refreshes
#   blogs_cache        — invalidated on rerun so blog panel refreshes
#
# CALLED BY:  frontend/app.py
# =============================================================================

import streamlit as st

from frontend.utils.api_client import run_agent
from frontend.utils.sse_consumer import stream_run


def render_chat(session_id: str | None) -> None:
    """Main chat panel: message history + streaming agent response."""
    st.subheader("💬 Blog Agent")

    # ── Display existing messages ─────────────────────────────────────────────
    for msg in st.session_state.get("messages", []):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # ── Chat input ────────────────────────────────────────────────────────────
    topic = st.chat_input("Enter a topic to research and publish as a blog…")
    if not topic:
        return

    # Append & render user message
    st.session_state.setdefault("messages", []).append(
        {"role": "user", "content": topic}
    )
    with st.chat_message("user"):
        st.markdown(topic)

    # ── Trigger agent run ─────────────────────────────────────────────────────
    with st.spinner("Launching agent…"):
        try:
            run_data = run_agent(topic, session_id=st.session_state.get("active_session_id"))
        except Exception as exc:
            st.error(f"Failed to start agent: {exc}")
            return

    run_id = run_data["run_id"]
    st.session_state["active_session_id"] = run_data["session_id"]

    # ── Stream response ───────────────────────────────────────────────────────
    full_response = ""
    with st.chat_message("assistant"):
        placeholder = st.empty()
        try:
            for event in stream_run(run_id):
                etype = event.get("type", "")
                content = event.get("content", "")

                if etype in ("chunk", "node"):
                    full_response += content
                    placeholder.markdown(full_response + " ▌")

                elif etype == "done":
                    full_response += f"\n\n{content}"
                    placeholder.markdown(full_response)
                    meta = event.get("metadata", {})
                    if meta:
                        st.session_state["last_published"] = meta
                    break

                elif etype == "error":
                    st.error(f"Agent error: {content}")
                    break

        except Exception as exc:
            st.error(f"Stream error: {exc}")

        placeholder.markdown(full_response)

    st.session_state["messages"].append(
        {"role": "assistant", "content": full_response}
    )
    # Invalidate caches so sidebar + blog panel refresh
    st.session_state.pop("sessions_cache", None)
    st.session_state.pop("blogs_cache", None)
    st.rerun()
