# =============================================================================
# db/database.py
#
# PURPOSE:
#   Sets up the async SQLAlchemy engine and session factory that the entire
#   backend uses to talk to PostgreSQL.
#
# KEY OBJECTS:
#   engine            — the async connection pool (asyncpg driver under the hood)
#   AsyncSessionLocal — factory that creates a new AsyncSession per request
#   Base              — declarative base class; all ORM models inherit from it
#
# IMPORTANT PATTERNS:
#   get_db()  — FastAPI dependency-injected generator; yields one session per
#               HTTP request and automatically closes it when the request ends.
#               Usage: db: AsyncSession = Depends(get_db)
#
#   init_db() — called once at app startup (lifespan in main.py);
#               issues CREATE TABLE IF NOT EXISTS for all models derived from Base.
#               In production, replace with Alembic migrations.
#
# pool_pre_ping=True → SQLAlchemy will test each pooled connection before using
#   it, automatically recovering from dropped idle connections (e.g. after a
#   Docker restart or PostgreSQL idle timeout).
# =============================================================================

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

engine = create_async_engine(settings.database_url, echo=False, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:  # type: ignore[return]
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    """Create all tables on startup (idempotent)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
