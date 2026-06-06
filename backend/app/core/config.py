# =============================================================================
# core/config.py
#
# PURPOSE:
#   Single source of truth for every configurable value in the application.
#   All modules import the `settings` singleton from here — no raw os.getenv()
#   calls anywhere else in the codebase.
#
# HOW IT WORKS:
#   pydantic-settings reads values from the .env file at startup and validates
#   types automatically. Missing required fields (no default) crash fast at
#   startup so you never hit a missing-key error deep inside a running agent.
#
# HOW TO USE:
#   from app.core.config import settings
#   print(settings.openai_model)   # "gpt-4o"
#
# FLOW IN THE SYSTEM:
#   Loaded first → injected into every node, tool, DB engine, and Qdrant client.
# =============================================================================

import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ── LLM ──────────────────────────────────────────────────────────────────
    openai_api_key: str
    openai_model: str = "gpt-4o"
    embedding_model: str = "text-embedding-3-small"

    # ── Search ───────────────────────────────────────────────────────────────
    tavily_api_key: str

    # ── Publishing ───────────────────────────────────────────────────────────
    hashnode_token: str
    hashnode_publication_id: str
    medium_token: str
    medium_author_id: str

    # ── Database ─────────────────────────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://blog_agent:blog_agent_pass@localhost:5432/blog_agent"

    # ── Qdrant ───────────────────────────────────────────────────────────────
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "blog_sessions"

    # ── Agent behaviour ──────────────────────────────────────────────────────
    max_research_attempts: int = 3
    retry_delay_seconds: int = 10
    eval_pass_score: float = 6.0


settings = Settings()

# Expose keys as env-vars so LangChain/Tavily tools pick them up automatically
os.environ["OPENAI_API_KEY"] = settings.openai_api_key
os.environ["TAVILY_API_KEY"] = settings.tavily_api_key
