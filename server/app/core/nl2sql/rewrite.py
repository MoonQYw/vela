"""② Query rewrite — coreference resolution for multi-turn conversations."""

from __future__ import annotations

from app.core.llm_gateway.gateway import llm_complete

REWRITE_SYSTEM_PROMPT = """You are a query rewriter for a BI system.
Given the conversation history and the latest user message, rewrite the message into a
self-contained query that does not rely on any prior context.

If the message is already self-contained, return it unchanged.
Respond with ONLY the rewritten query, no explanation."""


async def rewrite_query(query: str, history: list[dict] | None = None) -> str:
    if not history:
        return query

    messages = [{"role": "system", "content": REWRITE_SYSTEM_PROMPT}]
    for h in history[-6:]:
        messages.append({"role": h.get("role", "user"), "content": h.get("content", "")})
    messages.append({"role": "user", "content": f"Rewrite this query: {query}"})

    result = await llm_complete(messages=messages, temperature=0, max_tokens=300)
    content = result.get("content") or ""
    return content.strip() or query
