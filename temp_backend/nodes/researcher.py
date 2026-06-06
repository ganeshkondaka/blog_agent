# ============================================================================
# nodes/researcher.py - Search the web and summarize findings
#
# WHAT IT DOES:
#   1. Takes a topic string (e.g. "AI trends in 2026")
#   2. Runs a Tavily web search (returns top 5 results)
#   3. Feeds the results to GPT-4o to write a research summary
#   4. Returns the summary as a string
#
# INPUT:  topic (str)
# OUTPUT: research_summary (str) - ~300-500 words of synthesized research
# ============================================================================

from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import config


def research(topic: str) -> str:
    """Run web search and return a synthesized research summary."""
    
    print(f"[RESEARCHER] Searching for: {topic}")
    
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
    
    return summary
