# =============================================================================
# frontend/components/blog_panel.py
#
# PURPOSE:
#   Right-side panel showing all published blogs, their live URLs, quality
#   metadata, and an inline form to edit and republish any blog.
#
# SECTIONS:
#   1. Just-published highlight
#      Shows immediately after a new run completes. Reads
#      st.session_state["last_published"] (set by chat.py from the SSE
#      "done" event metadata) and displays clickable Hashnode/Medium links.
#
#   2. Blog list
#      Fetched from GET /blogs (cached in blogs_cache). Each blog renders
#      as a collapsible expander showing:
#        • Topic, research quality score (0–10), number of research attempts
#        • Clickable Hashnode and Medium links
#        • Update & Republish form (title + markdown content textarea)
#
#   3. Update & Republish form
#      On submit: calls api_client.update_blog() → PUT /blogs/{id}.
#      The backend updates the content in PostgreSQL and pushes the new
#      version to Hashnode (in-place) and Medium (new draft).
#      On success: clears blogs_cache and st.rerun() to refresh the list.
#
# SESSION STATE KEYS USED:
#   last_published  — {hashnode_url, medium_url} from the most recent run
#   blogs_cache     — list of blog dicts from GET /blogs
#
# CALLED BY:  frontend/app.py (right column)
# =============================================================================

import streamlit as st

from frontend.utils.api_client import get_blogs, update_blog


def render_blog_panel() -> None:
    """Right panel: published blog links + inline update form."""
    st.subheader("📝 Published Blogs")

    # ── Just-published highlight ──────────────────────────────────────────────
    last = st.session_state.get("last_published")
    if last:
        st.success("🎉 Latest publish:")
        if last.get("hashnode_url"):
            st.markdown(f"[🟢 View on Hashnode]({last['hashnode_url']})")
        if last.get("medium_url"):
            st.markdown(f"[⚫ View on Medium]({last['medium_url']})")
        st.divider()

    # ── Blog list ─────────────────────────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Refresh List", use_container_width=True):
            st.session_state.pop("blogs_cache", None)

    if "blogs_cache" not in st.session_state:
        with st.spinner("Loading blogs…"):
            try:
                st.session_state["blogs_cache"] = get_blogs()
            except Exception:
                st.session_state["blogs_cache"] = []

    blogs: list[dict] = st.session_state.get("blogs_cache", [])

    if not blogs:
        st.info("No blogs published yet.")
        return

    for blog in blogs:
        score = blog.get("eval_score")
        score_str = f"{score:.1f}/10" if score is not None else "N/A"
        with st.expander(f"📄 {blog['title'][:55]}", expanded=False):
            st.caption(
                f"Topic: {blog['topic']}  |  Research score: {score_str}  "
                f"|  Attempts: {blog.get('research_attempts', 0)}"
            )
            if blog.get("hashnode_url"):
                st.markdown(f"[🟢 Hashnode]({blog['hashnode_url']})")
            if blog.get("medium_url"):
                st.markdown(f"[⚫ Medium]({blog['medium_url']})")

            st.divider()
            st.write("**Update & Republish:**")
            with st.form(key=f"update_form_{blog['id']}"):
                new_title = st.text_input("Title", value=blog["title"])
                new_content = st.text_area(
                    "Content (Markdown)", value=blog["content"], height=250
                )
                if st.form_submit_button("💾 Save & Republish"):
                    with st.spinner("Updating on all platforms…"):
                        try:
                            update_blog(blog["id"], new_title, new_content)
                            st.success("✅ Updated successfully!")
                            st.session_state.pop("blogs_cache", None)
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Update failed: {exc}")
