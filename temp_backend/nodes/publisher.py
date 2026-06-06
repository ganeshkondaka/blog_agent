# ============================================================================
# nodes/publisher.py - Publish blog to Dev.to (free blogging platform)
#
# WHAT IT DOES:
#   1. Takes blog title and content
#   2. POSTs to Dev.to API: POST https://dev.to/api/articles
#   3. Returns the published blog URL
#
# INPUT:  title (str), content (str, markdown)
# OUTPUT: url (str) - the live Dev.to post URL
#
# Why Dev.to?
#   - FREE (no paid subscription required)
#   - Simple REST API (just api-key in header)
#   - Markdown support (same format as we write)
#   - Good community for tech blogs
# ============================================================================

import httpx
import config


def publish_to_devto(title: str, content: str) -> str:
    """Publish a blog post to Dev.to."""
    
    print(f"[PUBLISHER] Publishing to Dev.to: {title}")
    
    url = "https://dev.to/api/articles"
    
    headers = {
        "api-key": config.DEVTO_API_KEY,
        "Content-Type": "application/json"
    }
    
    # Extract tags from content (looking for common tech tags)
    tags = extract_tags_from_content(content)
    
    payload = {
        "article": {
            "title": title,
            "body_markdown": content,
            "tags": tags,
            "published": True,  # Set to False to save as draft
        }
    }
    
    response = httpx.post(url, json=payload, headers=headers, timeout=30.0)
    
    if response.status_code == 201:
        data = response.json()
        blog_url = data.get("url", "")
        print(f"[PUBLISHER] ✓ Published to Dev.to: {blog_url}")
        return blog_url
    else:
        error_msg = f"Dev.to API error: {response.status_code} - {response.text}"
        print(f"[PUBLISHER] ✗ {error_msg}")
        raise Exception(error_msg)


def extract_tags_from_content(content: str) -> list:
    """
    Extract relevant tags from the blog content.
    Dev.to supports up to 4 tags.
    
    Common tech tags: ai, python, javascript, web, devops, etc.
    """
    # Simple tag extraction - look for common keywords
    content_lower = content.lower()
    
    tag_keywords = {
        'ai': ['artificial intelligence', 'ai ', ' ai', 'machine learning', 'llm'],
        'machinelearning': ['machine learning', 'ml ', ' ml'],
        'python': ['python', 'pytest', 'flask', 'django'],
        'webdev': ['web development', 'frontend', 'backend', 'api', 'rest'],
        'javascript': ['javascript', 'js ', 'react', 'nodejs', 'node.js'],
        'devops': ['devops', 'docker', 'kubernetes', 'ci/cd', 'deployment'],
        'database': ['database', 'sql', 'mongodb', 'postgres'],
        'cloud': ['aws', 'azure', 'gcp', 'cloud', 'serverless'],
        'security': ['security', 'encryption', 'authentication', 'jwt'],
        'tutorial': ['tutorial', 'guide', 'how to', 'getting started'],
        'productivity': ['productivity', 'tools', 'tips', 'best practices'],
    }
    
    detected_tags = []
    for tag, keywords in tag_keywords.items():
        for keyword in keywords:
            if keyword in content_lower:
                detected_tags.append(tag)
                break
    
    # Return up to 4 tags (Dev.to limit)
    return detected_tags[:4] if detected_tags else ['technology']
