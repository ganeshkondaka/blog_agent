# =============================================================================
# frontend/components/sidebar.py
#
# PURPOSE:
#   Left sidebar showing the full session history and controls to load a past
#   session or start a new one.
#
# HOW IT WORKS:
#   1. "Refresh" button clears sessions_cache → forces a reload from the API.
#   2. "New" button clears messages + active_session_id so chat starts fresh.
#   3. Sessions are fetched from GET /sessions and cached in session_state
#      (sessions_cache). Cache survives Streamlit reruns; cleared manually.
#   4. Each session renders as a button with its title (truncated to 38 chars)
#      and creation date. The active session gets a ► prefix.
#   5. Clicking a session calls _load_session() which:
#      • Fetches messages from GET /sessions/{id}/messages
#      • Overwrites st.session_state["messages"] with the restored history
#      • Sets active_session_id so subsequent runs continue the same session
#      • Calls st.rerun() to re-render the chat panel with restored messages
#
# SESSION STATE KEYS USED:
#   sessions_cache     — list of session dicts from API (avoid re-fetching)
#   active_session_id  — UUID of the currently displayed session
#   messages           — list of {role, content} restored from DB
#
# CALLED BY:  frontend/app.py (before column layout)
# =============================================================================

import streamlit as st

from frontend.utils.api_client import get_session_messages, get_sessions


def render_sidebar() -> None:
    """Left sidebar: session history list with load capability."""
    with st.sidebar:
        st.title("🗂️ Session History")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Refresh", use_container_width=True):
                st.session_state.pop("sessions_cache", None)
        with col2:
            if st.button("➕ New", use_container_width=True):
                st.session_state["messages"] = []
                st.session_state["active_session_id"] = None
                st.session_state.pop("last_published", None)
                st.rerun()

        st.divider()

        # Load sessions (cached per Streamlit run)
        if "sessions_cache" not in st.session_state:
            with st.spinner("Loading…"):
                try:
                    st.session_state["sessions_cache"] = get_sessions()
                except Exception:
                    st.session_state["sessions_cache"] = []

        sessions: list[dict] = st.session_state.get("sessions_cache", [])

        if not sessions:
            st.info("No sessions yet.")
            return

        st.caption(f"{len(sessions)} session(s)")

        active_id = st.session_state.get("active_session_id")
        for session in sessions:
            title = session["title"]
            display = title[:38] + "…" if len(title) > 38 else title
            date = session["created_at"][:10]
            is_active = session["id"] == active_id

            btn_label = f"{'▶ ' if is_active else ''}{display}"
            if st.button(btn_label, key=f"sess_{session['id']}", use_container_width=True):
                _load_session(session["id"])
            st.caption(f"  {date}")


def _load_session(session_id: str) -> None:
    """Restore chat messages from a past session."""
    try:
        msgs = get_session_messages(session_id)
        st.session_state["messages"] = [
            {"role": m["role"], "content": m["content"]} for m in msgs
        ]
        st.session_state["active_session_id"] = session_id
        st.session_state.pop("sessions_cache", None)
        st.rerun()
    except Exception as exc:
        st.error(f"Could not load session: {exc}")
