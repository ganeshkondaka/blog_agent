from datetime import datetime

from pydantic import BaseModel


class BlogOut(BaseModel):
    id: str
    session_id: str
    topic: str
    title: str
    content: str
    hashnode_id: str | None
    hashnode_url: str | None
    medium_id: str | None
    medium_url: str | None
    eval_score: float | None
    research_attempts: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UpdateBlogRequest(BaseModel):
    title: str | None = None
    content: str
