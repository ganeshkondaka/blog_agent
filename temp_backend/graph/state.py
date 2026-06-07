# ============================================================================
# graph/state.py - Shared state schema for the LangGraph
#
# AgentState represents the complete state of the blog generation/publishing flow.
# All nodes read from and write to this state.
# ============================================================================

from typing import TypedDict


class AgentState(TypedDict, total=False):
    """
    Shared state for the blog agent workflow.
    
    Fields:
    - topic (str): User's blog topic (input from API)
    - action (str): "generate" or "publish" (determines workflow)
    - draft_id (str): UUID for the draft (for publishing step)
    - research_summary (str): Output from researcher node
    - blog_title (str): Output from writer node
    - blog_content (str): Markdown blog content from writer node
    - devto_url (str): Final published URL from publisher node
    - error (str): Error message if workflow fails
    """
    topic: str
    action: str
    draft_id: str
    research_summary: str
    blog_title: str
    blog_content: str
    devto_url: str
    error: str
