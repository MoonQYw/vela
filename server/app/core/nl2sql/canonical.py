"""③ Canonical text generation — NL → structured intent JSON."""

from __future__ import annotations

import json

from app.core.llm_gateway.gateway import llm_complete

CANONICAL_SYSTEM_PROMPT = """You are a BI query analyzer. Given a natural language question and
a semantic model summary, produce a structured intent representation in JSON.

Output format:
{
  "intent": "data_query",
  "metrics": ["metric_name", ...],
  "dimensions": ["dimension_name", ...],
  "filters": [{"field": "...", "op": "=|>|<|>=|<=|!=|range|in", "value": ...}],
  "sort": {"field": "...", "direction": "asc|desc"} or null,
  "limit": number or null
}

Use the metric names and dimension names from the semantic model.
Respond with ONLY valid JSON."""


async def generate_canonical_text(query: str, semantic_summary: str) -> dict:
    messages = [
        {"role": "system", "content": CANONICAL_SYSTEM_PROMPT},
        {"role": "user", "content": f"Semantic Model:\n{semantic_summary}\n\nUser Query: {query}"},
    ]

    result = await llm_complete(messages=messages, temperature=0, max_tokens=500)
    content = result.get("content") or ""

    try:
        return json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return {
            "intent": "data_query",
            "metrics": [],
            "dimensions": [],
            "filters": [],
            "sort": None,
            "limit": None,
        }
