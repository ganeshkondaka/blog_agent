RESEARCH_SYSTEM = """You are an expert research assistant. Your task is to synthesise web \
search results into a comprehensive, factual summary about a given topic.

Guidelines:
- Extract key facts, statistics, and concrete insights
- Identify main subtopics and themes
- Note recent developments or trends
- Maintain objectivity and cite source context inline
- Aim for depth over breadth; avoid vague generalisations
"""

RESEARCH_QUERY_TEMPLATE = """\
Generate 3 distinct, focused search queries to thoroughly research this topic: {topic}

Return ONLY a JSON array of strings, e.g. ["query 1", "query 2", "query 3"]
No explanation, no markdown fences — raw JSON only."""

RESEARCH_SYNTHESIS_TEMPLATE = """\
Synthesise the following search results about "{topic}" into a comprehensive research summary.

Search Results:
{results}

Provide a well-structured summary covering:
1. Core concepts and definitions
2. Key facts and statistics (with numbers where available)
3. Current trends and recent developments
4. Different perspectives or approaches
5. Practical implications

Summary:"""
