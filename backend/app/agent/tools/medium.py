# =============================================================================
# agent/tools/medium.py
#
# PURPOSE:
#   HTTP client for the Medium REST API.
#   Mirrors the interface of hashnode.py so both tools look the same to
#   publisher.py — both accept (title, content, tags) and return {id, url}.
#
# ENDPOINT:  https://api.medium.com/v1
#
# AUTH:  "Authorization: Bearer <token>" header
#
# OPERATIONS:
#   publish_to_medium()    — POST /users/{author_id}/posts
#                            publishStatus: "public" → goes live immediately
#                            returns: { id, url }
#
#   update_medium_post()   — Medium's public API does NOT support editing
#                            published posts. Workaround: creates a new DRAFT
#                            with "[Updated]" prefix in the title.
#                            The original post remains live unchanged.
#                            Called by api/routes/blogs.py PUT /blogs/{id}
#
# TAGS:  Medium accepts a flat list of strings. Max 5 tags enforced.
#
# CALLED BY:  agent/nodes/publisher.py  and  api/routes/blogs.py
# =============================================================================

import httpx

from app.core.config import settings

_MEDIUM_BASE = "https://api.medium.com/v1"


def _headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {settings.medium_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


async def publish_to_medium(title: str, content: str, tags: list[str] | None = None) -> dict:
    """Publish a new post to Medium as 'public'. Returns {id, url}."""
    tags = tags or []
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{_MEDIUM_BASE}/users/{settings.medium_author_id}/posts",
            json={
                "title": title,
                "contentFormat": "markdown",
                "content": content,
                "tags": tags[:5],  # Medium allows max 5 tags
                "publishStatus": "public",
            },
            headers=_headers(),
        )
        resp.raise_for_status()
        data = resp.json()["data"]
        return {"id": data["id"], "url": data["url"]}


async def update_medium_post(post_id: str, title: str, content: str) -> dict:
    """
    Medium's public API does not support editing published posts.
    This creates an updated draft as a workaround and returns its {id, url}.
    """
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{_MEDIUM_BASE}/users/{settings.medium_author_id}/posts",
            json={
                "title": f"[Updated] {title}",
                "contentFormat": "markdown",
                "content": content,
                "publishStatus": "draft",
            },
            headers=_headers(),
        )
        resp.raise_for_status()
        data = resp.json()["data"]
        return {"id": data["id"], "url": data["url"]}
