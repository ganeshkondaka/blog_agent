# Simple Blog Agent 🤖📝

**A minimal FastAPI + LangChain agent that researches, writes, and publishes blogs to Medium — with manual approval before publishing.**

---

## 🎯 What This Does

This is a **simplified version** of the full `blog_agent` project — built for learning the core agent flow:

```
User Query → Research (Tavily) → Write (GPT-4o) → [USER APPROVAL] → Publish (Medium)
```

**Two-step flow with approval:**
1. **POST /blog/generate** → Research + Write → Returns draft for review
2. **POST /blog/publish/{draft_id}** → User approves → Publishes to Medium

**No complexity:**
- ❌ No database (PostgreSQL)
- ❌ No vector memory (Qdrant)
- ❌ No session tracking
- ❌ No streaming (SSE)
- ❌ No frontend (Streamlit)
- ❌ No retry logic
- ❌ No Hashnode publishing
- ✅ **Just the pure agent flow + manual approval**

---

## 📁 Project Structure

```
temp_backend/
├── nodes/
│   ├── researcher.py    # Step 1: Search web with Tavily + synthesize
│   ├── writer.py        # Step 2: Turn research into blog post
│   └── publisher.py     # Step 3: Publish to Medium
├── config.py            # Load API keys from .env
├── main.py              # FastAPI app with POST /blog endpoint
├── requirements.txt     # Dependencies
├── .env.example         # Template for your .env file
└── README.md            # This file
```

---

## 🚀 Setup

### 1. Install Dependencies

```bash
cd temp_backend
pip install -r requirements.txt
```

### 2. Configure API Keys

Copy `.env.example` to `.env` and fill in your keys:

```bash
cp .env.example .env
```

Edit `.env`:

```env
OPENAI_API_KEY=sk-proj-...
TAVILY_API_KEY=tvly-...
MEDIUM_TOKEN=your-medium-integration-token
MEDIUM_AUTHOR_ID=your-medium-user-id
```

**How to get these keys:**

- **OpenAI**: https://platform.openai.com/api-keys
- **Tavily**: https://tavily.com/ (sign up, get API key)
- **Medium**:
  1. Go to https://medium.com/me/settings/security
  2. Scroll to "Integration tokens" → Create one
  3. Get your author ID: `GET https://api.medium.com/v1/me` with your token

### 3. Run the Server

```bash
uvicorn main:app --reload --port 8000
```

Server runs at: **http://localhost:8000**

---

## 📡 API Usage

### Step 1: Generate Draft - `POST /blog/generate`

Generate a blog draft for review (Research + Write nodes):

**Request:**

```json
{
  "topic": "The future of AI in healthcare"
}
```

**Response:**

```json
{
  "draft_id": "abc123-def456-...",
  "title": "The Future of AI in Healthcare: Transforming Patient Care",
  "content": "# The Future of AI in Healthcare\n\n...(full markdown content)...",
  "topic": "The future of AI in healthcare",
  "message": "Blog draft generated! Review the content and call POST /blog/publish/{draft_id} to publish."
}
```

### Step 2: Publish Draft - `POST /blog/publish/{draft_id}`

After reviewing the draft, publish it to Medium:

**Request:**

```bash
POST /blog/publish/abc123-def456-...
# No body required
```

**Response:**

```json
{
  "medium_url": "https://medium.com/@yourname/the-future-of-ai-in-healthcare-abc123",
  "title": "The Future of AI in Healthcare: Transforming Patient Care",
  "message": "Blog successfully published to Medium!"
}
```

### Test with cURL

```bash
# Step 1: Generate draft
curl -X POST http://localhost:8000/blog/generate \
  -H "Content-Type: application/json" \
  -d '{"topic": "AI trends in 2026"}'

# Step 2: Publish (use draft_id from step 1)
curl -X POST http://localhost:8000/blog/publish/{draft_id}
```

### Test with Python (Interactive)

```python
import requests

# Step 1: Generate draft
response = requests.post(
    "http://localhost:8000/blog/generate",
    json={"topic": "The rise of quantum computing"}
)

draft = response.json()
draft_id = draft["draft_id"]
title = draft["title"]
content = draft["content"]

print(f"Title: {title}")
print(f"\nContent:\n{content}")

# Review the content...
approval = input("\nPublish to Medium? (yes/no): ")

if approval.lower() == 'yes':
    # Step 2: Publish
    publish_response = requests.post(
        f"http://localhost:8000/blog/publish/{draft_id}"
    )
    result = publish_response.json()
    print(f"\n✓ Published: {result['medium_url']}")
else:
    print("\n❌ Publishing cancelled")
```

### Bonus: List Pending Drafts

```bash
GET /blog/drafts
```

Returns all drafts waiting for approval (useful for debugging).

---

## 🔍 How It Works

### The Flow (3 Nodes + Manual Approval)

#### **1. Researcher Node** (`nodes/researcher.py`)

- Takes your topic (e.g., "AI trends")
- Calls **Tavily API** to search the web (top 5 results)
- Feeds results to **GPT-4o** to synthesize a research summary
- **Output**: ~300-500 word research summary

#### **2. Writer Node** (`nodes/writer.py`)

- Takes topic + research summary
- Asks **GPT-4o** to write an 800-1000 word blog post in markdown
- Uses `temperature=0.7` for creative writing
- **Output**: `{title: str, content: str}`

#### **⏸️ APPROVAL STEP** (Between Writer and Publisher)

- Draft stored in-memory with a unique `draft_id`
- API returns the full blog content to the user
- **User reviews the content and decides whether to publish**
- If approved → Call POST /blog/publish/{draft_id}

#### **3. Publisher Node** (`nodes/publisher.py`)

- Takes title + content from approved draft
- POSTs to **Medium API**: `POST /v1/users/{authorId}/posts`
- Publishes as `"public"` (change to `"draft"` for testing)
- **Output**: Medium blog URL

### The Code (main.py)

```python
# Step 1: Generate draft
@app.post("/blog/generate")
def generate_blog(request):
    # Research
    research_summary = research(topic)
    
    # Write
    blog_data = write_blog(topic, research_summary)
    
    # Store draft and return for review
    draft_id = str(uuid.uuid4())
    drafts[draft_id] = blog_data
    
    return {
        "draft_id": draft_id,
        "title": blog_data["title"],
        "content": blog_data["content"],
        "message": "Review and approve to publish"
    }

# Step 2: Publish approved draft
@app.post("/blog/publish/{draft_id}")
def publish_blog(draft_id):
    draft = drafts[draft_id]
    
    # Publish to Medium
    medium_url = publish_to_medium(
        title=draft["title"],
        content=draft["content"]
    )
    
    return {"medium_url": medium_url}
```

**Key change:** The flow is split into two API calls with user approval in between!

---

## 🧪 Example Output

When you run the two-step flow:

**Step 1: Generate Draft**
```bash
POST /blog/generate {"topic": "AI trends in 2026"}
```

Console output:
```
============================================================
Starting agent flow for topic: AI trends in 2026
============================================================

[RESEARCHER] Searching for: AI trends in 2026
[RESEARCHER] Found 5 results. Synthesizing...
[RESEARCHER] Research complete. 1247 characters.

[WRITER] Writing blog about: AI trends in 2026
[WRITER] Blog complete. Title: AI Trends in 2026: What to Expect

============================================================
✓ DRAFT READY! Draft ID: abc123-def456...
Title: AI Trends in 2026: What to Expect
Waiting for user approval...
============================================================
```

**Step 2: Review & Publish**

User reviews the returned `content` field, then:

```bash
POST /blog/publish/abc123-def456...
```

Console output:
```
============================================================
User approved draft: abc123-def456...
Publishing to Medium...
============================================================

[PUBLISHER] Publishing to Medium: AI Trends in 2026: What to Expect
[PUBLISHER] ✓ Published to Medium: https://medium.com/@you/ai-trends...

============================================================
✓ DONE! Published to: https://medium.com/@you/ai-trends...
============================================================
```

---

## 📚 What's Different from the Full Project?

The main `blog_agent` project has:

| Feature | temp_backend | Full blog_agent |
|---------|-------------|-----------------|
| **Agent flow** | ✅ 3 nodes (research → write → publish) | ✅ 4 nodes (+ evaluator + retry) |
| **Database** | ❌ None | ✅ PostgreSQL (sessions, messages, blogs) |
| **Memory** | ❌ None | ✅ Qdrant vector store (semantic memory) |
| **Streaming** | ❌ None | ✅ SSE streaming (real-time updates) |
| **Frontend** | ❌ None | ✅ Streamlit UI (chat + sidebar + blog panel) |
| **Platforms** | Medium only | Medium + Hashnode |
| **State** | Simple variables | LangGraph StateGraph |
| **Rate limiting** | ❌ None | ✅ Token bucket (10 req/min) |

---

## 🎓 Learning Path

**Start here** (temp_backend) to understand:
1. ✅ How agents chain nodes together
2. ✅ How Tavily search works
3. ✅ How LangChain ChatOpenAI works
4. ✅ How Medium publishing works
5. ✅ Basic FastAPI structure

**Then explore** the full `blog_agent` project to learn:
- LangGraph state management
- Persistent sessions with PostgreSQL
- Semantic memory with vector embeddings
- Real-time streaming with SSE
- Retry logic with conditional edges
- Multi-platform publishing
- Full-stack integration (FastAPI + Streamlit)

---

## 🐛 Troubleshooting

### Error: "Medium API error: 401"

→ Check your `MEDIUM_TOKEN` in `.env`. Make sure it's a valid integration token.

### Error: "TAVILY_API_KEY not found"

→ Run `pip install tavily-python` and add your Tavily key to `.env`

### Error: "OPENAI_API_KEY not found"

→ Add your OpenAI API key to `.env` (starts with `sk-proj-...`)

### Blog published as draft instead of public

→ In `nodes/publisher.py`, change `"publishStatus": "public"` to `"draft"` for testing, or vice versa.

---

## 📝 Next Steps

1. ✅ Run this project and see a blog publish to Medium
2. ✅ Read through each file to understand the flow
3. ✅ Try modifying the prompts in `researcher.py` and `writer.py`
4. ✅ Explore the full `blog_agent` project to see advanced patterns
5. ✅ Add your own nodes (e.g., image generation, SEO optimization)

---

## 📞 Need Help?

This is a learning project. If something's unclear:
- Read the comments in each `.py` file
- Check the console output when running the server
- Compare to the full `blog_agent` project structure

**Happy learning! 🚀**
