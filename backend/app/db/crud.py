# =============================================================================
# db/crud.py
#
# PURPOSE:
#   All database read/write operations for the app, grouped by table.
#   Every function is async and accepts an injected AsyncSession so they
#   are easily testable and work inside FastAPI's dependency system.
#
# PATTERN:
#   - Receive AsyncSession via FastAPI Depends(get_db) in route handlers.
#   - Call these helpers instead of writing raw SQLAlchemy queries in routes.
#   - All writes commit immediately (no explicit transaction management needed
#     at the route level for single-statement operations).
#
# CALLERS:
#   api/routes/agent.py    → create_session, append_message, create_blog
#   api/routes/blogs.py    → list_blogs, get_blog, update_blog
#   api/routes/sessions.py → list_sessions, get_session, get_messages
# =============================================================================

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Blog, Message, Session


# ── Sessions ──────────────────────────────────────────────────────────────────

async def create_session(db: AsyncSession, session_id: str, title: str) -> Session:
    session = Session(id=session_id, title=title[:255])
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def get_session(db: AsyncSession, session_id: str) -> Session | None:
    result = await db.execute(select(Session).where(Session.id == session_id))
    return result.scalar_one_or_none()


async def list_sessions(db: AsyncSession) -> list[Session]:
    result = await db.execute(select(Session).order_by(Session.created_at.desc()))
    return list(result.scalars().all())


# ── Messages ──────────────────────────────────────────────────────────────────

async def append_message(
    db: AsyncSession, session_id: str, role: str, content: str
) -> Message:
    msg = Message(session_id=session_id, role=role, content=content)
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return msg


async def get_messages(db: AsyncSession, session_id: str) -> list[Message]:
    result = await db.execute(
        select(Message)
        .where(Message.session_id == session_id)
        .order_by(Message.created_at)
    )
    return list(result.scalars().all())


# ── Blogs ─────────────────────────────────────────────────────────────────────

async def create_blog(db: AsyncSession, **kwargs) -> Blog:
    blog = Blog(**kwargs)
    db.add(blog)
    await db.commit()
    await db.refresh(blog)
    return blog


async def get_blog(db: AsyncSession, blog_id: str) -> Blog | None:
    result = await db.execute(select(Blog).where(Blog.id == blog_id))
    return result.scalar_one_or_none()


async def list_blogs(db: AsyncSession) -> list[Blog]:
    result = await db.execute(select(Blog).order_by(Blog.created_at.desc()))
    return list(result.scalars().all())


async def update_blog(db: AsyncSession, blog_id: str, **kwargs) -> Blog | None:
    blog = await get_blog(db, blog_id)
    if not blog:
        return None
    for key, value in kwargs.items():
        setattr(blog, key, value)
    await db.commit()
    await db.refresh(blog)
    return blog
