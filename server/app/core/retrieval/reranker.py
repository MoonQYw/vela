"""Cross-encoder reranking with optional model-based reranker."""

from __future__ import annotations

from typing import Any

from loguru import logger

from app.config.settings import settings


async def rerank(
    query: str,
    candidates: list[dict[str, Any]],
    top_k: int = 5,
    score_key: str = "score",
) -> list[dict[str, Any]]:
    """Rerank candidates using cross-encoder model with score-based fallback.

    Attempts model-based reranking via LiteLLM. Falls back to score sorting
    if no reranker model is configured or the API call fails.
    """
    if not candidates:
        return []

    if len(candidates) <= top_k:
        return sorted(candidates, key=lambda c: c.get(score_key, 0), reverse=True)

    reranker_model = getattr(settings, "RERANKER_MODEL", "")
    if reranker_model:
        try:
            return await _rerank_with_model(query, candidates, top_k, reranker_model)
        except Exception as e:
            logger.warning(f"Model reranking failed, falling back to score sort: {e}")

    return _rerank_by_score(candidates, top_k, score_key)


async def _rerank_with_model(
    query: str,
    candidates: list[dict[str, Any]],
    top_k: int,
    model: str,
) -> list[dict[str, Any]]:
    """Cross-encoder reranking via LiteLLM rerank API (e.g. Cohere, Jina)."""
    import litellm

    documents = [
        c.get("description") or c.get("question") or c.get("text", "")
        for c in candidates
    ]

    response = await litellm.arerank(model=model, query=query, documents=documents, top_n=top_k)

    reranked = []
    for result in response.results:
        idx = result.index
        candidate = candidates[idx].copy()
        candidate["rerank_score"] = result.relevance_score
        reranked.append(candidate)

    return reranked


def _rerank_by_score(
    candidates: list[dict[str, Any]],
    top_k: int,
    score_key: str,
) -> list[dict[str, Any]]:
    """Fallback: simple score-based sorting."""
    sorted_candidates = sorted(candidates, key=lambda c: c.get(score_key, 0), reverse=True)
    return sorted_candidates[:top_k]
