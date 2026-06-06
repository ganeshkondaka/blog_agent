# ============================================================================
# nodes/writer.py - Turn research into a polished blog post
#
# WHAT IT DOES:
#   1. Takes research summary and topic
#   2. Asks GPT-4o to write a 800-1000 word blog post in markdown
#   3. Returns the blog title and content
#
# INPUT:  topic (str), research_summary (str)
# OUTPUT: dict with keys "title" (str) and "content" (str, markdown)
# ============================================================================

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
import json
import config


def write_blog(topic: str, research_summary: str) -> dict:
    """Generate a blog post from research."""
    
    print(f"[WRITER] Writing blog about: {topic}")
    
    llm = ChatOpenAI(model=config.OPENAI_MODEL, temperature=0.7)
    
    prompt = f"""You are a professional blog writer. Write a compelling blog post based on this research.

TOPIC: {topic}

RESEARCH SUMMARY:
{research_summary}

Write an 800-1000 word blog post in markdown format. Include:
- A catchy title
- Clear sections with headings
- Engaging introduction and conclusion
- Properly formatted markdown

Return your response as JSON with this structure:
{{
  "title": "Your Blog Title Here",
  "content": "Full markdown content here..."
}}"""

    response = llm.invoke([HumanMessage(content=prompt)])
    
    # Try to parse JSON response
    try:
        # Sometimes the LLM wraps JSON in markdown code blocks
        content = response.content.strip()
        if content.startswith("```"):
            # Extract JSON from markdown code block
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        
        blog_data = json.loads(content)
        title = blog_data.get("title", f"Blog Post: {topic}")
        blog_content = blog_data.get("content", response.content)
        
    except json.JSONDecodeError:
        # Fallback: treat whole response as content
        title = f"Blog Post: {topic}"
        blog_content = response.content
    
    print(f"[WRITER] Blog complete. Title: {title}")
    
    return {
        "title": title,
        "content": blog_content
    }
