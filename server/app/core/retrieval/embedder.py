"""Embedding service — generate vectors via BGE-M3 or API."""

from __future__ import annotations

from typing import Any

from loguru import logger

from app.config.settings import settings


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for a list of texts.

    MVP: Use LiteLLM embedding API. Production: local BGE-M3 model.
    """
    if not texts:
        return []

    try:
        import litellm
        response = await litellm.aembedding(
            model=settings.EMBEDDING_MODEL,
            input=texts,
        )
        return [d["embedding"] for d in response.data]
    except Exception as e:
        logger.error(f"Embedding failed: {e}")
        # Fallback: return zero vectors
        dim = settings.EMBEDDING_DIMENSION
        return [[0.0] * dim for _ in texts]


async def embed_text(text: str) -> list[float]:
    results = await embed_texts([text])
    return results[0] if results else [0.0] * settings.EMBEDDING_DIMENSION
