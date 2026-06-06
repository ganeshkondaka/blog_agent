# 🚀 Testing Blog Agent with Postman

Complete guide to test the two-step blog publishing flow using Postman.

---

## Prerequisites

1. ✅ Server running: `uvicorn main:app --reload --port 8000`
2. ✅ Your `.env` file has valid API keys (OpenAI, Tavily, Dev.to)

---

## Step 1: Test Health Check (Optional)

### Request Setup
- **Method**: `GET`
- **URL**: `http://localhost:8000/`
- **Headers**: None needed

### Expected Response
```json
{
  "status": "running",
  "message": "Blog Agent API (Publishing to Dev.to) - Step 1: POST /blog/generate, Step 2: POST /blog/publish/{draft_id}"
}
```

---

## Step 2: Generate Blog Draft

### Request Setup

#### Method & URL
- **Method**: `POST`
- **URL**: `http://localhost:8000/blog/generate`

#### Headers
Click **Headers** tab and add:
- **Key**: `Content-Type`
- **Value**: `application/json`

#### Body
1. Click **Body** tab
2. Select **raw** radio button
3. From the dropdown (right side), select **JSON**
4. Paste this:

```json
{
  "topic": "The future of AI in healthcare"
}
```

**Other topic examples:**
```json
{"topic": "Getting started with FastAPI"}
{"topic": "Top Python libraries in 2026"}
{"topic": "Understanding LangChain agents"}
{"topic": "Web scraping best practices"}
```

#### Send the Request
Click **Send** button (blue button on the right)

### Expected Response (200 OK)

```json
{
  "draft_id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "The Future of AI in Healthcare: Transforming Patient Care",
  "content": "# The Future of AI in Healthcare\n\n## Introduction\n\nArtificial intelligence is revolutionizing...\n\n## Key Trends\n\n1. **Predictive Diagnostics**...",
  "topic": "The future of AI in healthcare",
  "message": "Blog draft generated! Review the content and call POST /blog/publish/{draft_id} to publish to Dev.to."
}
```

#### What to Do Next
1. **Copy the `draft_id`** from the response (you'll need it for Step 3)
2. **Read the `content`** field to review the blog
3. **Decide** if you want to publish it

⏱️ **Note**: This request takes 30-60 seconds (AI is researching and writing)

---

## Step 3: Publish the Draft

### Request Setup

#### Method & URL
- **Method**: `POST`
- **URL**: `http://localhost:8000/blog/publish/{draft_id}`

**Replace `{draft_id}` with the actual ID from Step 2**

Example:
```
http://localhost:8000/blog/publish/550e8400-e29b-41d4-a716-446655440000
```

#### Headers
- No special headers needed (but won't hurt to keep `Content-Type: application/json`)

#### Body
- **No body needed** for this request
- Select **none** in the Body tab

#### Send the Request
Click **Send**

### Expected Response (200 OK)

```json
{
  "devto_url": "https://dev.to/yourusername/the-future-of-ai-in-healthcare-abc123",
  "title": "The Future of AI in Healthcare: Transforming Patient Care",
  "message": "Blog successfully published to Dev.to!"
}
```

#### What to Do Next
1. **Copy the `devto_url`**
2. **Open it in your browser** to see your published blog!
3. Share it on social media 🎉

---

## Bonus: List All Drafts

Useful if you forgot your draft_id or want to see pending drafts.

### Request Setup
- **Method**: `GET`
- **URL**: `http://localhost:8000/blog/drafts`
- **Headers**: None needed

### Expected Response
```json
{
  "total_drafts": 2,
  "drafts": [
    {
      "draft_id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "The Future of AI in Healthcare"
    },
    {
      "draft_id": "661f9511-f39c-52e5-b827-557766551111",
      "title": "Getting Started with FastAPI"
    }
  ]
}
```

---

## 🎯 Complete Postman Collection Setup

### Create a Collection

1. In Postman, click **Collections** (left sidebar)
2. Click **New Collection**
3. Name it: `Blog Agent API`

### Add Requests to Collection

#### Request 1: Health Check
- Name: `Health Check`
- Method: `GET`
- URL: `http://localhost:8000/`

#### Request 2: Generate Draft
- Name: `Generate Blog Draft`
- Method: `POST`
- URL: `http://localhost:8000/blog/generate`
- Headers: `Content-Type: application/json`
- Body (raw JSON):
  ```json
  {
    "topic": "{{topic}}"
  }
  ```

#### Request 3: Publish Draft
- Name: `Publish Draft`
- Method: `POST`
- URL: `http://localhost:8000/blog/publish/{{draft_id}}`

#### Request 4: List Drafts
- Name: `List Drafts`
- Method: `GET`
- URL: `http://localhost:8000/blog/drafts`

---

## 💡 Using Postman Variables

### Set Collection Variables

1. Click on your collection name
2. Go to **Variables** tab
3. Add these variables:

| Variable | Initial Value | Current Value |
|----------|--------------|---------------|
| `base_url` | `http://localhost:8000` | `http://localhost:8000` |
| `topic` | `AI trends in 2026` | `AI trends in 2026` |
| `draft_id` | (leave empty) | (leave empty) |

### Update Request URLs

Now you can use:
- `{{base_url}}/blog/generate`
- `{{base_url}}/blog/publish/{{draft_id}}`

### Auto-Save draft_id with Tests

In the **Generate Blog Draft** request:
1. Click **Tests** tab (below Send button)
2. Paste this script:

```javascript
// Save draft_id to collection variable
const response = pm.response.json();
pm.collectionVariables.set("draft_id", response.draft_id);

console.log("Draft ID saved:", response.draft_id);
console.log("Title:", response.title);
```

Now when you run "Generate Draft", it automatically saves the `draft_id` for the next request!

---

## 🐛 Troubleshooting

### Error: "Connection refused"
**Problem**: Server isn't running

**Solution**: 
```bash
cd temp_backend
uvicorn main:app --reload --port 8000
```

---

### Error: 400 - "Topic must be at least 3 characters"
**Problem**: Empty or too short topic

**Solution**: Use a longer topic in the request body:
```json
{
  "topic": "Python web development"
}
```

---

### Error: 404 - "Draft not found"
**Problem**: Wrong draft_id or draft already published

**Solutions**:
1. Run `GET /blog/drafts` to see available drafts
2. Generate a new draft with `POST /blog/generate`
3. Check you copied the full UUID (36 characters)

---

### Error: 500 - "OPENAI_API_KEY not found"
**Problem**: Missing or invalid API keys in `.env`

**Solution**: 
1. Check your `.env` file exists
2. Verify all three keys are set:
   ```env
   OPENAI_API_KEY=sk-proj-...
   TAVILY_API_KEY=tvly-...
   DEVTO_API_KEY=...
   ```
3. Restart the server

---

### Error: 500 - "Dev.to API error: 401"
**Problem**: Invalid Dev.to API key

**Solution**:
1. Go to https://dev.to/settings/account
2. Generate a new API key
3. Update `DEVTO_API_KEY` in `.env`
4. Restart server

---

## 📊 Sample Postman Collection (JSON)

Save this as `BlogAgent.postman_collection.json`:

```json
{
  "info": {
    "name": "Blog Agent API",
    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
  },
  "item": [
    {
      "name": "Health Check",
      "request": {
        "method": "GET",
        "header": [],
        "url": {
          "raw": "{{base_url}}/",
          "host": ["{{base_url}}"],
          "path": [""]
        }
      }
    },
    {
      "name": "Generate Blog Draft",
      "event": [
        {
          "listen": "test",
          "script": {
            "exec": [
              "const response = pm.response.json();",
              "pm.collectionVariables.set('draft_id', response.draft_id);",
              "console.log('Draft ID:', response.draft_id);"
            ]
          }
        }
      ],
      "request": {
        "method": "POST",
        "header": [
          {
            "key": "Content-Type",
            "value": "application/json"
          }
        ],
        "body": {
          "mode": "raw",
          "raw": "{\n  \"topic\": \"{{topic}}\"\n}"
        },
        "url": {
          "raw": "{{base_url}}/blog/generate",
          "host": ["{{base_url}}"],
          "path": ["blog", "generate"]
        }
      }
    },
    {
      "name": "Publish Draft",
      "request": {
        "method": "POST",
        "header": [],
        "url": {
          "raw": "{{base_url}}/blog/publish/{{draft_id}}",
          "host": ["{{base_url}}"],
          "path": ["blog", "publish", "{{draft_id}}"]
        }
      }
    },
    {
      "name": "List Drafts",
      "request": {
        "method": "GET",
        "header": [],
        "url": {
          "raw": "{{base_url}}/blog/drafts",
          "host": ["{{base_url}}"],
          "path": ["blog", "drafts"]
        }
      }
    }
  ],
  "variable": [
    {
      "key": "base_url",
      "value": "http://localhost:8000"
    },
    {
      "key": "topic",
      "value": "AI trends in 2026"
    },
    {
      "key": "draft_id",
      "value": ""
    }
  ]
}
```

**To import:**
1. Open Postman
2. Click **Import** (top left)
3. Drop this file or paste the JSON
4. Done! All requests ready to use

---

## 🎬 Quick Start Flow in Postman

```
1. Click "Generate Blog Draft"
2. Click Send (wait 30-60 seconds)
3. Review the "content" in the response
4. If good → Click "Publish Draft" 
5. Click Send
6. Copy the "devto_url" from response
7. Open URL in browser → See your blog live! 🎉
```

---

## 📸 Visual Guide

### Generate Draft Request
```
POST http://localhost:8000/blog/generate

Headers:
  Content-Type: application/json

Body (JSON):
{
  "topic": "Your topic here"
}

[Send Button] → Wait 30-60 seconds
```

### Publish Draft Request
```
POST http://localhost:8000/blog/publish/550e8400-e29b-41d4-a716-446655440000
                                       ↑
                                Copy from previous response

[Send Button] → Get Dev.to URL!
```

---

**Happy testing! 🚀** Now you can generate and publish blogs to Dev.to with just two clicks in Postman!
