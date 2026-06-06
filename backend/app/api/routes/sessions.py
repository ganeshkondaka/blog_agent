# =============================================================================
# api/routes/sessions.py
#
# PURPOSE:
#   Read-only routes for chat session history. Used by the Streamlit sidebar
#   to list past sessions and reload their message history when selected.
#
# ROUTES:
#   GET /sessions                        — list all sessions (newest first)
#   GET /sessions/{id}                   — single session metadata
#   GET /sessions/{id}/messages          — all chat messages for a session
#                                          (ordered by created_at ascending)
#
# HOW THE SIDEBAR USES THESE:
#   1. On load → GET /sessions → render list of session titles in sidebar.
#   2. User clicks a session → GET /sessions/{id}/messages → restore chat.
#   3. The restored messages are rendered in chat.py as st.chat_message() bubbles.
#
# CALLED BY:  frontend/components/sidebar.py via frontend/utils/api_client.py
# =============================================================================

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.schemas.session import MessageOut, SessionOut

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("", response_model=list[SessionOut])
async def get_all_sessions(db: AsyncSession = Depends(get_db)):
    return await list_sessions(db)


@router.get("/{session_id}", response_model=SessionOut)
async def get_one_session(session_id: str, db: AsyncSession = Depends(get_db)):
    session = await get_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return session


@router.get("/{session_id}/messages", response_model=list[MessageOut])
async def get_session_messages(session_id: str, db: AsyncSession = Depends(get_db)):
    return await get_messages(db, session_id)
