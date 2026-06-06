# Quick Testing Guide 🧪

This shows exactly how to test the two-step approval flow.

---

## Prerequisites

1. Server is running: `uvicorn main:app --reload --port 8000`
2. Your `.env` file has valid API keys

---

## Method 1: Interactive Python Script (Recommended)

```bash
python test_api.py
```

This will:
1. Generate a blog draft
2. Show you the content
3. Ask: "Do you want to publish this blog to Medium? (yes/no)"
4. If you type `yes`, it publishes to Medium
5. If you type `no`, it cancels

---

## Method 2: Manual cURL Commands

### Step 1: Generate Draft

```bash
curl -X POST http://localhost:8000/blog/generate \
  -H "Content-Type: application/json" \
  -d "{\"topic\": \"AI trends in 2026\"}"
```

**Response:** Copy the `draft_id` from the response

```json
{
  "draft_id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "AI Trends in 2026: What to Expect",
  "content": "# AI Trends in 2026\n\n...(full blog content)...",
  "topic": "AI trends in 2026",
  "message": "Blog draft generated! Review and call POST /blog/publish/{draft_id}"
}
```

### Step 2: Review the Content

Read the `content` field in the response above. Decide if you want to publish it.

### Step 3: Publish (If Approved)

```bash
# Replace {draft_id} with the actual draft_id from step 1
curl -X POST http://localhost:8000/blog/publish/550e8400-e29b-41d4-a716-446655440000
```

**Response:**

```json
{
  "medium_url": "https://medium.com/@yourname/ai-trends-in-2026-abc123",
  "title": "AI Trends in 2026: What to Expect",
  "message": "Blog successfully published to Medium!"
}
```

---

## Method 3: FastAPI Swagger UI (Browser)

1. Open http://localhost:8000/docs
2. Try the **POST /blog/generate** endpoint
   - Click "Try it out"
   - Enter a topic
   - Click "Execute"
   - Copy the `draft_id` from the response
3. Try the **POST /blog/publish/{draft_id}** endpoint
   - Click "Try it out"
   - Paste the `draft_id`
   - Click "Execute"
   - See the Medium URL in the response

---

## Method 4: Python Requests (Copy-Paste)

```python
import requests

# Step 1: Generate
response = requests.post(
    "http://localhost:8000/blog/generate",
    json={"topic": "The future of quantum computing"}
)

draft = response.json()
print(f"Title: {draft['title']}")
print(f"\nContent Preview:\n{draft['content'][:500]}...")
print(f"\nDraft ID: {draft['draft_id']}")

# Review the content...
input("\nPress Enter to publish to Medium...")

# Step 2: Publish
publish_response = requests.post(
    f"http://localhost:8000/blog/publish/{draft['draft_id']}"
)

result = publish_response.json()
print(f"\n✓ Published: {result['medium_url']}")
```

---

## Debugging: List All Drafts

```bash
curl http://localhost:8000/blog/drafts
```

Shows all drafts waiting for approval (helpful if you lost the draft_id).

---

## Tips

- **Testing without wasting Medium posts?** 
  - In `nodes/publisher.py`, change `"publishStatus": "public"` to `"draft"`
  - Drafts won't appear on your profile but will still get a URL

- **Want to skip approval for testing?**
  - Just call both endpoints in sequence without reviewing
  - Or modify `main.py` to auto-approve (but defeats the purpose!)

- **Lost your draft_id?**
  - Call `GET /blog/drafts` to see all pending drafts
  - Or just generate a new draft

---

**That's it!** The two-step flow gives you control before publishing. 🚀
