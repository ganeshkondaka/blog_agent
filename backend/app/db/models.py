# =============================================================================
# db/models.py
#
# PURPOSE:
#   SQLAlchemy ORM models defining the three PostgreSQL tables used by the app.
#
# TABLE RELATIONSHIPS:
#
#   sessions (1) ──── (many) messages
#   sessions (1) ──── (many) blogs
#
# TABLES:
#
#   Session   — one row per user conversation.
#               title = the first topic entered in that session (shown in sidebar).
#
#   Message   — every chat turn: role is "user" for the original topic prompt
#               and "assistant" for the final summary the agent emits.
#               Loaded by the sidebar when restoring a past session.
#
#   Blog      — one row per successfully completed agent run.
#               Stores the full markdown content, both platform IDs/URLs,
#               the research quality score, and retry count.
#               Used by /blogs routes and the blog panel update form.
#
# cascade="all, delete-orphan" — deleting a Session automatically deletes all
#   its child Messages and Blogs (safe for cleanup; not exposed via UI yet).
# =============================================================================

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    title: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    messages: Mapped[list["Message"]] = relationship(
        "Message", back_populates="session", cascade="all, delete-orphan"
    )
    blogs: Mapped[list["Blog"]] = relationship(
        "Blog", back_populates="session", cascade="all, delete-orphan"
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    session_id: Mapped[str] = mapped_column(String(36), ForeignKey("sessions.id"))
    role: Mapped[str] = mapped_column(String(20))  # user | assistant | system
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    session: Mapped["Session"] = relationship("Session", back_populates="messages")


class Blog(Base):
    __tablename__ = "blogs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    session_id: Mapped[str] = mapped_column(String(36), ForeignKey("sessions.id"))
    topic: Mapped[str] = mapped_column(String(255))
    title: Mapped[str] = mapped_column(String(500))
    content: Mapped[str] = mapped_column(Text)

    hashnode_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    hashnode_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    medium_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    medium_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    eval_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    research_attempts: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    session: Mapped["Session"] = relationship("Session", back_populates="blogs")
