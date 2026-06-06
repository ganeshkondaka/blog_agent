# =============================================================================
# agent/nodes/evaluator.py
#
# PURPOSE:
#   LangGraph node #2. Scores the research summary produced by researcher.py
#   and decides (via the should_retry conditional edge in graph.py) whether
#   to retry research or proceed to writing.
#
# HOW IT WORKS:
#   Sends the research summary to the LLM with a 5-criterion rubric prompt
#   (see agent/prompts/evaluate.py). The LLM must return a JSON object:
#     { "score": <float 0-10>, "feedback": "...", "pass": <bool> }
#   The score and feedback are stored in state. The conditional edge in
#   graph.py reads eval_score to decide whether to retry or write.
#
# SCORING RUBRIC (2 points each, 10 total):
#   1. Depth & Completeness   2. Factual Quality
#   3. Source Diversity       4. Relevance
#   5. Recency
#
# temperature=0 — deterministic scoring; same research should get same score.
#
# STATE READS:   run_id, topic, research_summary
# STATE WRITES:  eval_score, eval_feedback
#
# CALLED BY:   graph.py — immediately after researcher node
# =============================================================================

import json

from langchain_core.messages import HumanMessage, SystemMessage
from app.agent.state import AgentState
from app.core.config import settings
from app.core.streaming import emit


async def evaluator_node(state: AgentState) -> dict:
    """Score research quality with structured LLM output."""
    run_id = state["run_id"]
    topic = state["topic"]

    await emit(run_id, "node", "📊 Evaluating research quality...")

    llm = ChatOpenAI(model=settings.openai_model, temperature=0)

    resp = await llm.ainvoke(
        [
            SystemMessage(content=EVALUATE_SYSTEM),
            HumanMessage(
                content=EVALUATE_TEMPLATE.format(
                    topic=topic,
                    research_summary=state.get("research_summary", ""),
                )
            ),
        ]
    )

    try:
        result = json.loads(resp.content)
        score = float(result.get("score", 0))
        feedback = result.get("feedback", "No feedback.")
    except (json.JSONDecodeError, KeyError, ValueError):
        score = 0.0
        feedback = "Evaluation response could not be parsed."

    await emit(
        run_id,
        "chunk",
        f"Research score: **{score:.1f}/10** — {feedback}\n",
    )

    return {"eval_score": score, "eval_feedback": feedback}
