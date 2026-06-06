# ============================================================================
# main.py - FastAPI app with TWO-STEP approval flow
#
# THE FLOW:
#   Step 1: POST /blog/generate {"topic": "AI trends"}
#           → researcher.research(topic) → research_summary
#           → writer.write_blog(topic, research_summary) → {title, content}
#           → Return draft for user review (with draft_id)
#
#   Step 2: POST /blog/publish/{draft_id}
#           → User approves → publisher.publish_to_devto()
#           → Return {devto_url}
#
# PUBLISHING TARGET: Dev.to (free alternative)
#   - No Medium API (discontinued for many users)
#   - No paid Hashnode required
#   - Simple REST API + markdown support
#
# RUN:
#   uvicorn main:app --reload --port 8000
# ============================================================================

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import config  # Load environment variables
import uuid
from typing import Dict

# Import our 3 agent nodes
from nodes.researcher import research
from nodes.writer import write_blog
from nodes.publisher import publish_to_devto


app = FastAPI(title="Simple Blog Agent with Dev.to Publishing", version="1.0")

# Enable CORS for all origins (allow HTTPscoth/HTTPie/browsers to call the API)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods (GET, POST, OPTIONS, etc.)
    allow_headers=["*"],  # Allow all headers
)

# In-memory storage for draft blogs (draft_id -> {title, content, topic})
drafts: Dict[str, dict] = {}


class BlogRequest(BaseModel):
    topic: str


class DraftResponse(BaseModel):
    draft_id: str
    title: str
    content: str
    topic: str
    message: str


class PublishResponse(BaseModel):
    devto_url: str
    title: str
    message: str


@app.get("/")
def home():
    """Health check endpoint."""
    return {
        "status": "running",
        "message": "Blog Agent API (Publishing to Dev.to) - Step 1: POST /blog/generate, Step 2: POST /blog/publish/{draft_id}"
    }


@app.post("/blog/generate", response_model=DraftResponse)
def generate_blog(request: BlogRequest):
    """
    Step 1: Research → Write → Return draft for user approval
    
    This runs the first 2 nodes:
    1. Researcher: Searches web and synthesizes findings
    2. Writer: Turns research into a blog post
    
    Returns the blog content as a DRAFT for user review.
    User must then call POST /blog/publish/{draft_id} to publish.
    """
    
    topic = request.topic
    
    if not topic or len(topic.strip()) < 3:
        raise HTTPException(status_code=400, detail="Topic must be at least 3 characters")
    
    try:
        # STEP 1: Research
        print(f"\n{'='*60}")
        print(f"Starting agent flow for topic: {topic}")
        print(f"{'='*60}\n")
        
        research_summary = research(topic)
        
        # STEP 2: Write
        blog_data = write_blog(topic, research_summary)
        title = blog_data["title"]
        content = blog_data["content"]
        
        # Store draft for approval
        draft_id = str(uuid.uuid4())
        drafts[draft_id] = {
            "title": title,
            "content": content,
            "topic": topic
        }
        
        print(f"\n{'='*60}")
        print(f"✓ DRAFT READY! Draft ID: {draft_id}")
        print(f"Title: {title}")
        print(f"Waiting for user approval...")
        print(f"{'='*60}\n")
        
        return DraftResponse(
            draft_id=draft_id,
            title=title,
            content=content,
            topic=topic,
            message="Blog draft generated! Review the content and call POST /blog/publish/{draft_id} to publish to Dev.to."
        )
        
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}\n")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/blog/publish/{draft_id}", response_model=PublishResponse)
def publish_blog(draft_id: str):
    """
    Step 2: Publish approved draft to Dev.to
    
    After user reviews the draft from /blog/generate, they call this endpoint
    to publish it to Dev.to (free blogging platform).
    
    This runs the final node:
    3. Publisher: Posts to Dev.to
    
    Returns the published Dev.to URL.
    """
    
    # Check if draft exists
    if draft_id not in drafts:
        raise HTTPException(
            status_code=404, 
            detail=f"Draft {draft_id} not found. Generate a draft first with POST /blog/generate"
        )
    
    try:
        draft = drafts[draft_id]
        title = draft["title"]
        content = draft["content"]
        
        print(f"\n{'='*60}")
        print(f"User approved draft: {draft_id}")
        print(f"Publishing to Dev.to...")
        print(f"{'='*60}\n")
        
        # STEP 3: Publish to Dev.to
        devto_url = publish_to_devto(title, content)
        
        # Clean up the draft after publishing
        del drafts[draft_id]
        
        print(f"\n{'='*60}")
        print(f"✓ DONE! Published to: {devto_url}")
        print(f"{'='*60}\n")
        
        return PublishResponse(
            devto_url=devto_url,
            title=title,
            message="Blog successfully published to Dev.to!"
        )
        
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}\n")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/blog/drafts")
def list_drafts():
    """List all pending drafts (for debugging)."""
    return {
        "total_drafts": len(drafts),
        "drafts": [
            {"draft_id": draft_id, "title": data["title"]}
            for draft_id, data in drafts.items()
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
