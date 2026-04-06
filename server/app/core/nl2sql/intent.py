"""① Intent classification — LLM-based for MVP (BERT fine-tuned later)."""

from __future__ import annotations

from app.core.llm_gateway.gateway import llm_complete

INTENT_SYSTEM_PROMPT = """You are an intent classifier for a Business Intelligence system.
Classify the user query into one of:
- data_query: User wants to query data, get metrics, or generate reports
- chitchat: General conversation unrelated to data
- clarification: User is asking for clarification about a previous result
- modification: User wants to modify a previous query

Respond with ONLY a JSON: {"intent": "...", "confidence": 0.0-1.0}"""


async def classify_intent(query: str) -> dict:
    result = await llm_complete(
        messages=[
            {"role": "system", "content": INTENT_SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ],
        temperature=0,
        max_tokens=100,
    )

    import json
    content = result.get("content") or ""
    try:
        return json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return {"intent": "data_query", "confidence": 0.5}
