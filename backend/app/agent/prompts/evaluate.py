EVALUATE_SYSTEM = """You are a strict research quality evaluator. \
Score research summaries objectively using the rubric below."""

EVALUATE_TEMPLATE = """\
Evaluate this research summary for the topic "{topic}" and return a JSON quality score.

Research Summary:
{research_summary}

Scoring rubric (each criterion is worth 0–2 points, total 0–10):
1. Depth & Completeness  — Does it cover the topic thoroughly?
2. Factual Quality       — Are facts specific, not vague generalities?
3. Source Diversity      — Does it draw from multiple angles/viewpoints?
4. Relevance             — Is content directly on-topic?
5. Recency               — Does it include current/up-to-date information?

Respond with ONLY valid JSON (no markdown fences):
{{
  "score": <float 0-10>,
  "feedback": "<one paragraph: what is good, what is missing, what would improve it>",
  "pass": <true if score >= 6.0, else false>
}}"""
