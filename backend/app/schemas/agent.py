from pydantic import BaseModel


class RunRequest(BaseModel):
    topic: str
    session_id: str | None = None  # None → create new session


class RunResponse(BaseModel):
    run_id: str
    session_id: str


class StreamEvent(BaseModel):
    type: str  # "chunk" | "node" | "done" | "error"
    content: str
    metadata: dict = {}
