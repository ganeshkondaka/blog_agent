# =============================================================================
# agent/tools/hashnode.py
#
# PURPOSE:
#   HTTP client for the Hashnode GraphQL API.
#   Hashnode exposes NO REST API — all operations go through GraphQL.
#   But GraphQL is just a POST request with a JSON body, so this is a
#   thin httpx wrapper that feels identical to the Medium REST client.
#
# ENDPOINT:  https://gql.hashnode.com  (single URL for all operations)
#
# AUTH:  "Authorization: <token>" header (no "Bearer" prefix for Hashnode)
#
# OPERATIONS:
#   publish_to_hashnode()    — runs the PublishPost mutation
#                              required: title, contentMarkdown, publicationId
#                              returns: { id, url }
#
#   update_hashnode_post()   — runs the UpdatePost mutation
#                              required: post id, title, contentMarkdown
#                              returns: { id, url }
#                              Called by api/routes/blogs.py PUT /blogs/{id}
#
# TAGS:  Hashnode tags require both a name and a slug. We derive the slug
#   automatically from the name (lowercase, spaces → hyphens). Max 5 tags.
#
# CALLED BY:  agent/nodes/publisher.py  and  api/routes/blogs.py
# =============================================================================

import httpx

from app.core.config import settings

_HASHNODE_GQL_URL = "https://gql.hashnode.com"

_PUBLISH_MUTATION = """
mutation PublishPost($input: PublishPostInput!) {
  publishPost(input: $input) {
    post {
      id
      url
      title
    }
  }
}
"""

_UPDATE_MUTATION = """
mutation UpdatePost($input: UpdatePostInput!) {
  updatePost(input: $input) {
    post {
      id
      url
      title
    }
  }
}
"""


def _headers() -> dict[str, str]:
    return {
        "Authorization": settings.hashnode_token,
        "Content-Type": "application/json",
    }


async def publish_to_hashnode(title: str, content: str, tags: list[str] | None = None) -> dict:
    """Publish a new post to Hashnode. Returns {id, url}."""
    tags = tags or []
    variables = {
        "input": {
            "title": title,
            "contentMarkdown": content,
            "publicationId": settings.hashnode_publication_id,
            "tags": [
                {"name": t, "slug": t.lower().replace(" ", "-")} for t in tags[:5]
            ],
        }
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            _HASHNODE_GQL_URL,
            json={"query": _PUBLISH_MUTATION, "variables": variables},
            headers=_headers(),
        )
        resp.raise_for_status()
        data = resp.json()
        if "errors" in data:
            raise ValueError(f"Hashnode error: {data['errors']}")
        post = data["data"]["publishPost"]["post"]
        return {"id": post["id"], "url": post["url"]}


async def update_hashnode_post(post_id: str, title: str, content: str) -> dict:
    """Update an existing Hashnode post. Returns {id, url}."""
    variables = {
        "input": {
            "id": post_id,
            "title": title,
            "contentMarkdown": content,
        }
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            _HASHNODE_GQL_URL,
            json={"query": _UPDATE_MUTATION, "variables": variables},
            headers=_headers(),
        )
        resp.raise_for_status()
        data = resp.json()
        if "errors" in data:
            raise ValueError(f"Hashnode error: {data['errors']}")
        post = data["data"]["updatePost"]["post"]
        return {"id": post["id"], "url": post["url"]}
