# temp_frontend 🎨

**A simple Streamlit UI for the temp_backend blog generation service.**

User enters a topic → AI researches & writes → User reviews draft → Click publish → Blog appears on Dev.to ✨

---

## 🎯 What This Does

This is a **minimal Streamlit frontend** that connects to the temp_backend FastAPI server:

```
User Input → Draft Preview → Publish Approval → Dev.to URL
```

**Three-stage workflow:**
1. **Stage 1: Topic Input** → Enter a blog topic
2. **Stage 2: Draft Review** → Review generated content, publish or regenerate
3. **Stage 3: Published** → See Dev.to URL and share options

---

## 📁 Project Structure

```
temp_frontend/
├── app.py              # Main Streamlit app (single-page, 3-stage flow)
├── utils/
│   ├── __init__.py
│   └── api_client.py   # HTTP client for temp_backend API
├── requirements.txt    # Dependencies
├── .env.example        # Configuration template
└── README.md           # This file
```

---

## 🚀 Setup

### Prerequisites

1. **Python 3.10+** installed
2. **temp_backend running** on http://localhost:8000
   ```bash
   cd ../temp_backend
   uvicorn main:app --reload --port 8000
   ```

### Installation

1. **Navigate to temp_frontend:**
   ```bash
   cd temp_frontend
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure backend URL (optional):**
   ```bash
   cp .env.example .env
   # Edit .env if backend is not on localhost:8000
   ```

4. **Run the app:**
   ```bash
   streamlit run app.py
   ```

5. **Open your browser:**
   - Streamlit will automatically open http://localhost:8501
   - If not, navigate to http://localhost:8501 manually

---

## 📡 Usage

### Step 1: Enter a Topic
- Type a topic in the input field (e.g., "AI trends in 2026")
- Or click one of the example topics
- Click "Generate Draft"

### Step 2: Review the Draft
- Wait 30-60 seconds while AI researches and writes
- Review the generated blog post
- Check word count, read time, and preview the markdown
- Choose to:
  - **Edit Topic & Regenerate** → Go back and try a different topic
  - **Publish to Dev.to** → Publish the blog

### Step 3: View Published Blog
- See the Dev.to URL
- Click to view your live blog
- Share on Twitter/LinkedIn
- Click "Write Another Blog" to start over

---

## ⚙️ Configuration

### Environment Variables (.env)

```env
# Backend API URL (default: http://localhost:8000)
BACKEND_URL=http://localhost:8000
```

If your temp_backend is running on a different host/port, update this value.

---

## 🔧 Troubleshooting

### "🔴 Backend Disconnected"

**Problem:** Streamlit cannot connect to temp_backend

**Solutions:**
1. Make sure temp_backend is running:
   ```bash
   cd ../temp_backend
   uvicorn main:app --reload --port 8000
   ```

2. Check the backend URL in `.env` (should be `http://localhost:8000`)

3. Verify backend is responding:
   ```bash
   curl http://localhost:8000/
   # Should return: {"status": "running", "message": "..."}
   ```

### "Publishing failed: Title was recently published"

**Problem:** Dev.to prevents duplicate titles within 5 minutes

**Solutions:**
- Wait 5 minutes before publishing the same title again
- Generate a new draft with a slightly different topic
- The title will be different due to GPT-4o's temperature setting

### "Request timed out"

**Problem:** Backend took too long to generate the draft

**Causes:**
- Complex topic requiring extensive research
- Backend server overloaded
- OpenAI or Tavily API slowness

**Solutions:**
- Try a simpler topic
- Restart the backend server
- Check backend logs for errors

### "Cannot connect to backend"

**Problem:** Network connection issue

**Solutions:**
1. Ensure backend is running on the correct port (8000)
2. Check firewall settings
3. Try accessing http://localhost:8000 in your browser

---

## 🎨 Features

### Stage 1: Topic Input
- Text input with example topics
- Clickable topic suggestions
- Real-time backend status indicator
- Input validation (minimum 3 characters)

### Stage 2: Draft Review
- Markdown preview of the blog
- Word count and read time estimation
- Draft ID for reference
- Two-button choice: Regenerate or Publish

### Stage 3: Published Success
- Dev.to URL (clickable)
- Social sharing buttons (Twitter, LinkedIn)
- Confetti animation 🎉
- "Write Another Blog" button

### Sidebar
- Backend connection status
- About section
- Recent topics history (last 5)
- Setup instructions if backend is down

---

## 🧪 Testing

### Happy Path Test
```
1. Run: streamlit run app.py
2. Enter topic: "AI trends in 2026"
3. Wait for draft generation
4. Review content
5. Click "Publish to Dev.to"
6. Verify Dev.to URL appears
7. Click "Write Another Blog"
8. Verify app returns to Stage 1
```

### Error Handling Tests

**Backend Down:**
```
1. Stop temp_backend server
2. Open Streamlit app
3. Verify: "🔴 Disconnected" in sidebar
4. Verify: Setup instructions shown
```

**Duplicate Title:**
```
1. Generate and publish a blog
2. Immediately generate same topic again
3. Try to publish
4. Verify: 422 error with helpful message
5. Verify: Tip about 5-minute constraint shown
```

**Invalid Topic:**
```
1. Enter "AI" (2 characters)
2. Click Generate
3. Verify: Error message about minimum length
```

---

## 📚 API Reference

The app uses three backend endpoints:

### GET /
Health check to verify backend is running.

### POST /blog/generate
Generate a blog draft.
- **Input:** `{"topic": "string"}`
- **Output:** `{"draft_id": "uuid", "title": "string", "content": "markdown", ...}`

### POST /blog/publish/{draft_id}
Publish an approved draft to Dev.to.
- **Input:** None (draft_id in URL)
- **Output:** `{"devto_url": "string", "title": "string", ...}`

See [temp_backend/README.md](../temp_backend/README.md) for full API documentation.

---

## 🔮 Future Enhancements

**Potential features (not yet implemented):**
- ✏️ Inline draft editing (modify title/content before publishing)
- 📊 Blog analytics (view count, reactions)
- 🔄 Multi-platform publishing (Medium, Hashnode)
- 💾 Draft persistence (save/load drafts)
- 📸 Cover image upload
- 🏷️ Custom tag selection
- 🌊 Streaming progress updates (if backend adds SSE)

---

## 🤝 Related Projects

- **[temp_backend](../temp_backend/)** — FastAPI server with LangGraph agent
- **[blog_agent](../)** — Full-featured version with database, vector memory, and more

---

## 📄 License

Part of the blog_agent project. See main repository for license details.

---

**Happy Blogging! 🎉**

If you encounter issues, check the troubleshooting section above or open an issue in the repository.
