# =============================================================================
# app.py - Streamlit Frontend for Blog Agent
#
# PURPOSE:
#   Simple single-page UI for the temp_backend blog generation service.
#   Three-stage workflow:
#     Stage 1: Topic Input → User enters a topic
#     Stage 2: Draft Review → Shows generated blog, user can publish or regenerate
#     Stage 3: Published → Shows Dev.to URL and success message
#
# HOW TO RUN:
#   streamlit run app.py
#   Opens at http://localhost:8501
#
# REQUIREMENTS:
#   - temp_backend server running on http://localhost:8000
#   - .env file with BACKEND_URL (or uses default)
# =============================================================================

import streamlit as st
from utils.api_client import health_check, generate_draft, publish_draft
from datetime import datetime
import re

# ── Page Configuration ───────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Blog Generator",
    page_icon="🤖📝",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ── Session State Initialization ─────────────────────────────────────────────
if "draft" not in st.session_state:
    st.session_state.draft = None  # {draft_id, title, content, topic}

if "published_url" not in st.session_state:
    st.session_state.published_url = None  # Dev.to URL string

if "loading" not in st.session_state:
    st.session_state.loading = False

if "error_message" not in st.session_state:
    st.session_state.error_message = None

if "topic_history" not in st.session_state:
    st.session_state.topic_history = []  # Last 5 topics

# ── Helper Functions ─────────────────────────────────────────────────────────
def calculate_read_time(content: str) -> int:
    """Calculate estimated read time in minutes (200 words per minute)."""
    words = len(content.split())
    return max(1, round(words / 200))


def count_words(content: str) -> int:
    """Count words in content."""
    return len(content.split())


def add_to_history(topic: str):
    """Add topic to history, keep only last 5."""
    if topic not in st.session_state.topic_history:
        st.session_state.topic_history.insert(0, topic)
        st.session_state.topic_history = st.session_state.topic_history[:5]


def reset_state():
    """Reset all state to start fresh."""
    st.session_state.draft = None
    st.session_state.published_url = None
    st.session_state.error_message = None
    st.session_state.loading = False


# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🤖 AI Blog Generator")
    st.markdown("---")
    
    # Backend status
    st.subheader("Backend Status")
    success, data, error = health_check()
    if success:
        st.success("🟢 Connected")
        if data:
            st.caption(data.get("message", "Backend is running"))
    else:
        st.error("🔴 Disconnected")
        st.caption(error or "Cannot reach backend")
        st.info("💡 Start the backend:\n```bash\ncd temp_backend\nuvicorn main:app --reload\n```")
    
    st.markdown("---")
    
    # About
    st.subheader("About")
    st.markdown("""
    This app uses **LangGraph agents** to:
    1. 🔍 Research your topic (Tavily)
    2. ✍️ Write a blog post (GPT-4o)
    3. 📤 Publish to Dev.to
    
    **Features:**
    - Manual approval before publishing
    - Markdown preview
    - Dev.to integration
    """)
    
    # Topic history
    if st.session_state.topic_history:
        st.markdown("---")
        st.subheader("Recent Topics")
        for topic in st.session_state.topic_history:
            st.caption(f"• {topic}")

# ── Main Content ─────────────────────────────────────────────────────────────

# STAGE 1: TOPIC INPUT (when no draft exists)
if st.session_state.draft is None and st.session_state.published_url is None:
    st.title("🤖 AI Blog Generator")
    st.markdown("### Enter a topic and let AI research, write, and publish your blog")
    
    # Show error if any
    if st.session_state.error_message:
        st.error(st.session_state.error_message)
        st.session_state.error_message = None
    
    # Topic input
    topic = st.text_input(
        "What topic would you like to write about?",
        placeholder="e.g., AI trends in 2026, Machine Learning basics, Quantum Computing...",
        disabled=st.session_state.loading,
        key="topic_input"
    )
    
    # Example topics
    st.markdown("**💡 Try these examples:**")
    col1, col2, col3 = st.columns(3)
    
    example_topics = [
        "AI Agents in 2026",
        "Machine Learning Basics",
        "Quantum Computing Future",
        "Web3 and Blockchain",
        "Cybersecurity Trends",
        "Space Exploration Tech"
    ]
    
    for i, example in enumerate(example_topics[:3]):
        with col1 if i == 0 else (col2 if i == 1 else col3):
            if st.button(example, key=f"example_{i}", disabled=st.session_state.loading):
                topic = example
                st.session_state.topic_input = example
                st.rerun()
    
    # Generate button
    st.markdown("---")
    
    if st.button("🚀 Generate Draft", type="primary", disabled=st.session_state.loading or not topic):
        if len(topic.strip()) < 3:
            st.error("⚠️ Topic must be at least 3 characters long")
        else:
            st.session_state.loading = True
            st.session_state.error_message = None
            
            with st.spinner("🔍 Researching your topic... This may take 30-60 seconds..."):
                success, data, error = generate_draft(topic)
            
            st.session_state.loading = False
            
            if success:
                st.session_state.draft = data
                add_to_history(topic)
                st.rerun()
            else:
                st.session_state.error_message = f"❌ Failed to generate draft: {error}"
                st.rerun()
    
    if st.session_state.loading:
        st.info("⏳ Please wait... The AI is researching and writing your blog post. This typically takes 30-60 seconds.")


# STAGE 2: DRAFT REVIEW (when draft exists but not published)
elif st.session_state.draft is not None and st.session_state.published_url is None:
    draft = st.session_state.draft
    
    # Success message
    st.success("✅ Draft Generated Successfully!")
    
    # Topic badge
    st.markdown(f"**📌 Topic:** `{draft['topic']}`")
    
    # Title
    st.title(draft['title'])
    
    # Metadata
    col1, col2, col3 = st.columns(3)
    with col1:
        word_count = count_words(draft['content'])
        st.metric("Words", f"{word_count:,}")
    with col2:
        read_time = calculate_read_time(draft['content'])
        st.metric("Read Time", f"{read_time} min")
    with col3:
        st.metric("Status", "Draft")
    
    # Draft ID (collapsible)
    with st.expander("🔑 Draft Details"):
        st.code(f"Draft ID: {draft['draft_id']}", language=None)
        st.caption("This ID is used internally to track your draft.")
    
    st.markdown("---")
    
    # Content preview
    st.subheader("📝 Blog Preview")
    st.markdown(draft['content'])
    
    st.markdown("---")
    
    # Show error if any
    if st.session_state.error_message:
        st.error(st.session_state.error_message)
        st.session_state.error_message = None
    
    # Action buttons
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("✏️ Edit Topic & Regenerate", disabled=st.session_state.loading):
            reset_state()
            st.rerun()
    
    with col2:
        if st.button("🚀 Publish to Dev.to", type="primary", disabled=st.session_state.loading):
            st.session_state.loading = True
            st.session_state.error_message = None
            
            with st.spinner("📤 Publishing to Dev.to..."):
                success, data, error = publish_draft(draft['draft_id'])
            
            st.session_state.loading = False
            
            if success:
                st.session_state.published_url = data['devto_url']
                st.rerun()
            else:
                st.session_state.error_message = f"❌ Publishing failed: {error}"
                
                # Special handling for duplicate title error
                if "already been used" in error.lower() or "recently published" in error.lower():
                    st.warning("""
                    💡 **Tip:** Dev.to prevents duplicate titles within 5 minutes. You can:
                    - Wait 5 minutes and try again
                    - Edit the topic slightly to generate a different title
                    - Manually modify the title on Dev.to after publishing
                    """)
                
                st.rerun()
    
    if st.session_state.loading:
        st.info("⏳ Publishing your blog to Dev.to... This usually takes 5-10 seconds.")


# STAGE 3: PUBLISHED SUCCESS (when blog is published)
elif st.session_state.published_url is not None:
    # Success banner
    st.balloons()
    st.success("🎉 Blog Published Successfully!")
    
    # Show title if available
    if st.session_state.draft:
        st.title(st.session_state.draft['title'])
    
    st.markdown("---")
    
    # Dev.to URL (large, prominent)
    st.subheader("📍 Your Blog is Live!")
    st.markdown(f"### [{st.session_state.published_url}]({st.session_state.published_url})")
    
    # Copy button
    st.code(st.session_state.published_url, language=None)
    
    st.info("💡 Click the link above to view your published blog on Dev.to")
    
    st.markdown("---")
    
    # Published details
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Platform", "Dev.to")
    with col2:
        st.metric("Published", datetime.now().strftime("%Y-%m-%d %H:%M"))
    
    st.markdown("---")
    
    # Social sharing
    st.subheader("📢 Share Your Blog")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        twitter_url = f"https://twitter.com/intent/tweet?url={st.session_state.published_url}&text=Check+out+my+latest+blog+post!"
        st.markdown(f"[🐦 Share on Twitter]({twitter_url})")
    
    with col2:
        linkedin_url = f"https://www.linkedin.com/sharing/share-offsite/?url={st.session_state.published_url}"
        st.markdown(f"[💼 Share on LinkedIn]({linkedin_url})")
    
    with col3:
        st.markdown(f"[🔗 Copy Link](#)")
    
    st.markdown("---")
    
    # Write another blog
    if st.button("✨ Write Another Blog", type="primary"):
        reset_state()
        st.rerun()


# ── Footer ───────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption("Built with ❤️ using Streamlit + LangGraph + GPT-4o + Tavily + Dev.to")
