# =============================================================================
# main.py
#
# PURPOSE:
#   FastAPI application entry point. Assembles all routers, configures CORS,
#   and wires the startup/shutdown lifecycle.
#
# STARTUP SEQUENCE (lifespan context manager):
#   1. init_db()         — CREATE TABLE IF NOT EXISTS for all SQLAlchemy models
#   2. init_collection() — create Qdrant "blog_sessions" collection if missing
#   3. yield            — app is now live and serving requests
#   (shutdown is implicit: SQLAlchemy connection pool and Qdrant client close)
#
# ROUTERS MOUNTED:
#   /agent/*    — agent.py   (POST /run, GET /stream/{run_id})
#   /blogs/*    — blogs.py   (GET, PUT)
#   /sessions/* — sessions.py (GET)
#
# CORS:
#   allow_origins=["*"] — open for local dev. Restrict to your Streamlit
#   origin (e.g. http://localhost:8501) in production.
#
# HOW TO RUN:
#   cd backend
#   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
#   Interactive docs: http://localhost:8000/docs
# =============================================================================

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.agent import router as agent_router
from app.api.routes.blogs import router as blogs_router
from app.api.routes.sessions import router as sessions_router
from app.db.database import init_db
from app.memory.vector_store import init_collection


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await init_collection()
    yield


app = FastAPI(
    title="Blog Agent API",
    description="Autonomous research → evaluate → write → publish blog agent",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agent_router)
app.include_router(blogs_router)
app.include_router(sessions_router)


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok"}
