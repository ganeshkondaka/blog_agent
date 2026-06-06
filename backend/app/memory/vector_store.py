# =============================================================================
# memory/vector_store.py
#
# PURPOSE:
#   Qdrant client wrapper. Stores and retrieves semantic embeddings of
#   completed blog sessions so the agent can learn from past research.
#
# HOW IT WORKS:
#   1. init_collection()  — called at app startup (main.py lifespan).
#                            Creates the "blog_sessions" collection in Qdrant
#                            if it does not already exist.
#
#   2. upsert_session()   — called by api/routes/agent.py after each run.
#                            Embeds the blog title + content with OpenAI
#                            text-embedding-3-small (1536-dim), then upserts
#                            the point with topic/session/URL metadata.
#
#   3. query_similar_sessions() — called by memory/session_memory.py.
#                            Embeds the new topic and runs a cosine similarity
#                            search. Returns top-N similar past sessions.
#
# VECTOR SPACE:
#   Model:    text-embedding-3-small (1536 dimensions)
#   Distance: COSINE (values 0.0 – 1.0, higher = more similar)
#
# POINT STRUCTURE:
#   id:      abs(hash(session_id)) % 2^31  (deterministic int from UUID)
#   vector:  1536-dim float array
#   payload: { session_id, topic, content_snippet, hashnode_url, medium_url }
#
# CALLED BY:  api/routes/agent.py (upsert) and memory/session_memory.py (query)
# =============================================================================

from langchain_openai import OpenAIEmbeddings
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.core.config import settings

_VECTOR_SIZE = 1536  # text-embedding-3-small output dimensions

_client = AsyncQdrantClient(url=settings.qdrant_url)
_embeddings = OpenAIEmbeddings(
    model=settings.embedding_model,
    api_key=settings.openai_api_key,
)


async def init_collection() -> None:
    """Create the Qdrant collection on startup if it does not exist."""
    collections = await _client.get_collections()
    existing = {c.name for c in collections.collections}
    if settings.qdrant_collection not in existing:
        await _client.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=VectorParams(size=_VECTOR_SIZE, distance=Distance.COSINE),
        )


async def upsert_session(
    session_id: str,
    topic: str,
    content: str,
    hashnode_url: str = "",
    medium_url: str = "",
) -> None:
    """Embed blog content + research and store in Qdrant."""
    vector = await _embeddings.aembed_query(content[:4000])  # stay within token limit
    # Derive a deterministic integer ID from the session UUID
    point_id = abs(hash(session_id)) % (2**31)
    await _client.upsert(
        collection_name=settings.qdrant_collection,
        points=[
            PointStruct(
                id=point_id,
                vector=vector,
                payload={
                    "session_id": session_id,
                    "topic": topic,
                    "content_snippet": content[:500],
                    "hashnode_url": hashnode_url,
                    "medium_url": medium_url,
                },
            )
        ],
    )


async def query_similar_sessions(topic: str, limit: int = 3) -> list[dict]:
    """Return past sessions whose topic is semantically similar to the query."""
    vector = await _embeddings.aembed_query(topic)
    results = await _client.search(
        collection_name=settings.qdrant_collection,
        query_vector=vector,
        limit=limit,
        with_payload=True,
    )
    return [
        {
            "score": r.score,
            "topic": r.payload.get("topic", ""),
            "session_id": r.payload.get("session_id", ""),
            "hashnode_url": r.payload.get("hashnode_url", ""),
            "medium_url": r.payload.get("medium_url", ""),
            "content_snippet": r.payload.get("content_snippet", ""),
        }
        for r in results
    ]
