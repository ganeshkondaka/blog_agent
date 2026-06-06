# =============================================================================
# api/routes/blogs.py
#
# PURPOSE:
#   CRUD routes for published blog records stored in PostgreSQL.
#   Also handles the update+republish flow when the user edits a blog
#   from the Streamlit blog panel.
#
# ROUTES:
#   GET  /blogs          — list all blogs (newest first)
#   GET  /blogs/{id}     — single blog details (title, content, URLs, score)
#   PUT  /blogs/{id}     — update content and republish to both platforms
#
# UPDATE FLOW (PUT /blogs/{id}):
#   1. Fetch existing blog from DB to get platform IDs.
#   2. If hashnode_id exists → call update_hashnode_post() (in-place edit).
#   3. If medium_id exists   → call update_medium_post()   (new draft workaround).
#   4. Save updated title/content/URLs to PostgreSQL.
#   Note: Medium does not support editing published posts via its public API,
#   so update_medium_post() creates a new draft instead.
#
# CALLED BY:  frontend/components/blog_panel.py update form
# =============================================================================

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.crud import get_blog, list_blogs, update_blog
from app.db.database import get_db
from app.schemas.blog import BlogOut, UpdateBlogRequest

router = APIRouter(prefix="/blogs", tags=["blogs"])


@router.get("", response_model=list[BlogOut])
async def get_all_blogs(db: AsyncSession = Depends(get_db)):
    return await list_blogs(db)


@router.get("/{blog_id}", response_model=BlogOut)
async def get_one_blog(blog_id: str, db: AsyncSession = Depends(get_db)):
    blog = await get_blog(db, blog_id)
    if not blog:
        raise HTTPException(status_code=404, detail="Blog not found.")
    return blog


@router.put("/{blog_id}", response_model=BlogOut)
async def update_one_blog(
    blog_id: str,
    body: UpdateBlogRequest,
    db: AsyncSession = Depends(get_db),
):
    """Update blog content and re-publish to Hashnode / Medium."""
    blog = await get_blog(db, blog_id)
    if not blog:
        raise HTTPException(status_code=404, detail="Blog not found.")

    title = body.title or blog.title
    content = body.content
    updates: dict = {"title": title, "content": content}

    if blog.hashnode_id:
        try:
            hn = await update_hashnode_post(blog.hashnode_id, title, content)
            updates["hashnode_url"] = hn["url"]
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Hashnode update failed: {exc}")

    if blog.medium_id:
        try:
            med = await update_medium_post(blog.medium_id, title, content)
            updates["medium_id"] = med["id"]
            updates["medium_url"] = med["url"]
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Medium update failed: {exc}")

    updated = await update_blog(db, blog_id, **updates)
    return updated
