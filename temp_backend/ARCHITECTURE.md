# Agent Flow Architecture 🏗️

Visual representation of the two-step approval flow.

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        USER INTERACTION                              │
└─────────────────────────────────────────────────────────────────────┘
                                 │
                                 │ 1. POST /blog/generate
                                 │    {"topic": "AI trends"}
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     FASTAPI SERVER (main.py)                         │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────┐       │
│  │  Endpoint: POST /blog/generate                           │       │
│  │  1. Validate topic                                       │       │
│  │  2. Call researcher.research()                           │       │
│  │  3. Call writer.write_blog()                             │       │
│  │  4. Store draft in memory with UUID                      │       │
│  │  5. Return {draft_id, title, content, message}           │       │
│  └─────────────────────────────────────────────────────────┘       │
│                                                                       │
└─────────────────────────────────────────────────────────────────────┘
                                 │
                                 │ Response: draft_id + content
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        USER REVIEW                                   │
│  • Reads the blog content                                            │
│  • Reviews title and quality                                         │
│  • Decides: Publish or Cancel                                        │
└─────────────────────────────────────────────────────────────────────┘
                                 │
                                 │ 2. POST /blog/publish/{draft_id}
                                 │    (only if approved)
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     FASTAPI SERVER (main.py)                         │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────┐       │
│  │  Endpoint: POST /blog/publish/{draft_id}                 │       │
│  │  1. Lookup draft by draft_id                             │       │
│  │  2. Call publisher.publish_to_medium()                   │       │
│  │  3. Delete draft from memory                             │       │
│  │  4. Return {medium_url, title, message}                  │       │
│  └─────────────────────────────────────────────────────────┘       │
│                                                                       │
└─────────────────────────────────────────────────────────────────────┘
                                 │
                                 │ Response: medium_url
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     MEDIUM PLATFORM                                  │
│  Blog published at: https://medium.com/@user/post-slug               │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Agent Nodes Flow

```
┌──────────────────────────────────────────────────────────────────────┐
│                         NODE EXECUTION                                │
└──────────────────────────────────────────────────────────────────────┘

📍 STEP 1: POST /blog/generate

    [Topic Input]
         │
         ▼
    ┌─────────────────┐
    │  RESEARCHER     │  • Searches web with Tavily (5 results)
    │  (researcher.py)│  • Feeds results to GPT-4o
    │                 │  • Returns research summary (300-500 words)
    └─────────────────┘
         │
         │ research_summary
         ▼
    ┌─────────────────┐
    │  WRITER         │  • Takes research summary
    │  (writer.py)    │  • Asks GPT-4o to write 800-1000 word blog
    │                 │  • Returns {title, content}
    └─────────────────┘
         │
         │ {title, content}
         ▼
    ┌─────────────────┐
    │  STORE DRAFT    │  • Generate UUID draft_id
    │  (in-memory)    │  • drafts[draft_id] = {title, content, topic}
    │                 │  • Return draft to user for approval
    └─────────────────┘

⏸️  PAUSE - USER REVIEWS CONTENT

📍 STEP 2: POST /blog/publish/{draft_id}

    [Draft ID]
         │
         ▼
    ┌─────────────────┐
    │  LOOKUP DRAFT   │  • drafts.get(draft_id)
    │  (in-memory)    │  • If not found → 404 error
    │                 │  • If found → proceed
    └─────────────────┘
         │
         │ {title, content}
         ▼
    ┌─────────────────┐
    │  PUBLISHER      │  • POST to Medium API
    │  (publisher.py) │  • /v1/users/{authorId}/posts
    │                 │  • Returns Medium blog URL
    └─────────────────┘
         │
         │ medium_url
         ▼
    [Published!]
```

---

## Data Flow

### Request 1: Generate Draft

```json
INPUT (User):
{
  "topic": "AI trends in 2026"
}

↓

NODE 1: Researcher
→ Searches Tavily for "AI trends in 2026"
→ Gets 5 web results
→ GPT-4o synthesizes into research_summary

↓

NODE 2: Writer
→ Takes research_summary + topic
→ GPT-4o writes blog post
→ Returns {title, content}

↓

STORE: In-memory dict
drafts["abc-123"] = {
  "title": "AI Trends in 2026: What to Expect",
  "content": "# AI Trends in 2026\n\n...",
  "topic": "AI trends in 2026"
}

↓

OUTPUT (Response):
{
  "draft_id": "abc-123",
  "title": "AI Trends in 2026: What to Expect",
  "content": "# AI Trends in 2026\n\n...(full markdown)...",
  "topic": "AI trends in 2026",
  "message": "Review and approve to publish"
}
```

### Request 2: Publish Draft

```json
INPUT (User):
POST /blog/publish/abc-123
(no body)

↓

LOOKUP: drafts["abc-123"]
{
  "title": "AI Trends in 2026: What to Expect",
  "content": "# AI Trends in 2026\n\n..."
}

↓

NODE 3: Publisher
→ POST to Medium API with title + content
→ Medium returns blog URL

↓

CLEANUP: del drafts["abc-123"]

↓

OUTPUT (Response):
{
  "medium_url": "https://medium.com/@user/ai-trends-in-2026-abc123",
  "title": "AI Trends in 2026: What to Expect",
  "message": "Blog successfully published to Medium!"
}
```

---

## Key Design Decisions

### Why Two Endpoints?

| Decision | Rationale |
|----------|-----------|
| **Split into 2 steps** | User needs to review content before publishing |
| **In-memory storage** | Simple for demo; no DB needed for temporary drafts |
| **UUID draft_id** | Unique identifier to retrieve draft later |
| **Separate publish endpoint** | RESTful pattern; explicit user approval |

### Why Not Background Tasks?

- This is a **learning project** focused on agent flow
- Background tasks add complexity (task queues, status polling)
- Synchronous flow is easier to understand
- Each step completes before moving to next (clear separation)

### Why In-Memory Storage?

- ✅ Simple: No database setup required
- ✅ Fast: Instant read/write
- ✅ Sufficient: Drafts are temporary (reviewed quickly)
- ⚠️  Limitation: Drafts lost if server restarts
- ⚠️  Limitation: Not suitable for production (use Redis/PostgreSQL)

---

## Comparison: With vs Without Approval

### Without Approval (Old Flow)

```
POST /blog → [Research → Write → Publish] → Done
```

- **Pros**: Single API call, fast, automated
- **Cons**: No control, might publish bad content

### With Approval (New Flow)

```
POST /blog/generate → [Research → Write] → Return draft
    ↓ (user reviews)
POST /blog/publish/{draft_id} → [Publish] → Done
```

- **Pros**: User control, review before publishing, safer
- **Cons**: Two API calls, requires user interaction

---

## Next Steps for Learning

After understanding this flow, explore:

1. **Add persistence**: Store drafts in PostgreSQL/SQLite
2. **Add frontend**: Build a UI to show drafts + approve button
3. **Add streaming**: SSE to show progress in real-time
4. **Add retry logic**: If research quality is low, re-research
5. **Add editing**: Allow user to modify draft before publishing
6. **Add multi-platform**: Publish to Hashnode + Medium simultaneously

These are all present in the full `blog_agent` project! 🚀
