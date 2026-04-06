"""Cross-encoder reranking — stub with simple score-based sorting for MVP."""

from __future__ import annotations

from typing import Any


async def rerank(
    query: str,
    candidates: list[dict[str, Any]],
    top_k: int = 5,
    score_key: str = "score",
) -> list[dict[str, Any]]:
    """Rerank candidates by their score. Production: use BGE-Reranker cross-encoder."""
    sorted_candidates = sorted(candidates, key=lambda c: c.get(score_key, 0), reverse=True)
    return sorted_candidates[:top_k]
