# ============================================================================
# graph/nodes.py - LangGraph node implementations
#
# Each node:
#   1. Receives the full AgentState
#   2. Performs its task
#   3. Updates relevant state fields
#   4. Returns the updated state
#
# Nodes are composable and can be added/removed without changing main.py
# ============================================================================

from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
import json
import config
from graph.state import AgentState


def researcher_node(state: AgentState) -> AgentState:
    """
    NODE 1: Research the topic and synthesize findings
    
    INPUT: state.topic
    OUTPUT: state.research_summary
    """
    
    topic = state.get("topic", "")
    print(f"\n[RESEARCHER] Searching for: {topic}")
    
    try:
        # Step 1: Search the web with Tavily
        search_tool = TavilySearchResults(max_results=5)
        results = search_tool.invoke({"query": topic})
        
        # Format results as text for the LLM
        results_text = "\n\n".join([
            f"Title: {r.get('title', '')}\nURL: {r.get('url', '')}\n{r.get('content', '')}"
            for r in results[:5]
        ])
        
        print(f"[RESEARCHER] Found {len(results)} results. Synthesizing...")
        
        # Step 2: Ask GPT-4o to synthesize the findings
        llm = ChatOpenAI(model=config.OPENAI_MODEL, temperature=0)
        
        prompt = f"""You are a research assistant. The user asked about: {topic}

Here are the top web search results:

{results_text}

Write a comprehensive research summary (300-500 words) that:
- Covers the most important findings
- Cites sources when relevant
- Is well-structured with clear points
- Uses markdown formatting"""

        response = llm.invoke([HumanMessage(content=prompt)])
        
        summary = response.content
        print(f"[RESEARCHER] Research complete. {len(summary)} characters.")
        
        # Update state with research
        state["research_summary"] = summary
        return state
        
    except Exception as e:
        print(f"[RESEARCHER] ERROR: {str(e)}")
        state["error"] = f"Research failed: {str(e)}"
        return state


def writer_node(state: AgentState) -> AgentState:
    """
    NODE 2: Write the blog post from research summary
    
    INPUT: state.topic, state.research_summary
    OUTPUT: state.blog_title, state.blog_content
    """
    
    topic = state.get("topic", "")
    research_summary = state.get("research_summary", "")
    
    print(f"\n[WRITER] Writing blog about: {topic}")
    
    try:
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
            content = response.content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            
            blog_data = json.loads(content)
            title = blog_data.get("title", f"Blog Post: {topic}")
            blog_content = blog_data.get("content", response.content)
            
        except json.JSONDecodeError:
            title = f"Blog Post: {topic}"
            blog_content = response.content
        
        print(f"[WRITER] Blog complete. Title: {title}")
        
        # Update state with blog
        state["blog_title"] = title
        state["blog_content"] = blog_content
        return state
        
    except Exception as e:
        print(f"[WRITER] ERROR: {str(e)}")
        state["error"] = f"Writing failed: {str(e)}"
        return state


def publisher_node(state: AgentState) -> AgentState:
    """
    NODE 3: Publish the blog post to Dev.to
    
    INPUT: state.blog_title, state.blog_content
    OUTPUT: state.devto_url
    """
    
    title = state.get("blog_title", "")
    content = state.get("blog_content", "")
    
    print(f"\n[PUBLISHER] Publishing to Dev.to: {title}")
    
    try:
        import httpx
        
        url = "https://dev.to/api/articles"
        
        headers = {
            "api-key": config.DEVTO_API_KEY,
            "Content-Type": "application/json"
        }
        
        # Extract tags from content
        tags = extract_tags_from_content(content)
        
        payload = {
            "article": {
                "title": title,
                "body_markdown": content,
                "tags": tags,
                "published": True,
            }
        }
        
        response = httpx.post(url, json=payload, headers=headers, timeout=30.0)
        
        if response.status_code == 201:
            data = response.json()
            blog_url = data.get("url", "")
            print(f"[PUBLISHER] ✓ Published to Dev.to: {blog_url}")
            state["devto_url"] = blog_url
            return state
        else:
            # Handle specific error codes with helpful messages
            error_detail = response.text
            
            if response.status_code == 422:
                # Check if it's the duplicate title error
                if "already been used" in error_detail.lower() or "title" in error_detail.lower():
                    error_msg = (
                        f"Dev.to rejected the article (422): Title was recently published. "
                        f"Please wait 5 minutes before publishing the same title again, "
                        f"or modify the title slightly."
                    )
                else:
                    error_msg = f"Dev.to rejected the article (422): {error_detail}"
            else:
                error_msg = f"Dev.to API error: {response.status_code} - {error_detail}"
            
            print(f"[PUBLISHER] ✗ {error_msg}")
            state["error"] = error_msg
            return state
            
    except Exception as e:
        print(f"[PUBLISHER] ERROR: {str(e)}")
        state["error"] = f"Publishing failed: {str(e)}"
        return state


def extract_tags_from_content(content: str) -> list:
    """Extract relevant tags from blog content (up to 4)."""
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
    
    return detected_tags[:4] if detected_tags else ['technology']
