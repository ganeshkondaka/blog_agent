# =============================================================================
# frontend/app.py
#
# PURPOSE:
#   Streamlit application entry point. Sets up the page, initialises session
#   state defaults, and composes the three UI regions.
#
# LAYOUT:
#   ┌────────────────────────────────────────────────────────┐
#   │  SIDEBAR (session history)   │  CHAT (6/10)  │  BLOGS (4/10)  │
#   │  render_sidebar()            │  render_chat()│  render_blog_  │
#   │  • session list              │  • messages   │  panel()       │
#   │  • Refresh / New buttons    │  • chat input │  • blog links  │
#   │  • click to restore session │  • SSE stream  │  • update form │
#   └────────────────────────────────────────────────────────┘
#
# SESSION STATE DEFAULTS (initialised here once per browser session):
#   messages          — [] on first load; populated by chat.py
#   active_session_id — None on first load; set by chat.py on first run
#
# SYS.PATH FIX:
#   Inserts the blog_agent/ root directory so that "frontend.utils.api_client"
#   imports work regardless of the working directory Streamlit is launched from.
#
# HOW TO RUN:
#   cd blog_agent/               # the workspace root, NOT frontend/
#   streamlit run frontend/app.py
#   Opens at http://localhost:8501
# =============================================================================

import sys
from pathlib import Path

# Ensure the workspace root (blog_agent/) is on sys.path so that
# `frontend.*` imports resolve correctly regardless of how Streamlit is launched.
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

from frontend.components.blog_panel import render_blog_panel
from frontend.components.chat import render_chat
from frontend.components.sidebar import render_sidebar

st.set_page_config(
    page_title="Blog Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Session-state defaults ────────────────────────────────────────────────────
st.session_state.setdefault("messages", [])
st.session_state.setdefault("active_session_id", None)

# ── Layout ────────────────────────────────────────────────────────────────────
render_sidebar()

col_chat, col_blog = st.columns([6, 4], gap="large")

with col_chat:
    render_chat(session_id=st.session_state.get("active_session_id"))

with col_blog:
    render_blog_panel()
