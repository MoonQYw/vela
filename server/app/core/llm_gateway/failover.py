"""Automatic failover with exponential backoff."""

from __future__ import annotations

import asyncio
from typing import Any, Callable, Awaitable

from loguru import logger

FALLBACK_MAP: dict[str, list[str]] = {
    "deepseek/deepseek-chat": ["openai/gpt-4o-mini", "anthropic/claude-sonnet-4-20250514"],
    "openai/gpt-4o": ["anthropic/claude-sonnet-4-20250514", "deepseek/deepseek-chat"],
    "anthropic/claude-sonnet-4-20250514": ["openai/gpt-4o", "deepseek/deepseek-chat"],
}

MAX_RETRIES = 3
BASE_DELAY = 1.0


async def with_failover(model: str, call_fn: Callable[[str], Awaitable[Any]]) -> Any:
    """Try the primary model, then fallbacks with exponential backoff."""
    models_to_try = [model] + FALLBACK_MAP.get(model, [])

    last_error: Exception | None = None
    for i, m in enumerate(models_to_try):
        for attempt in range(MAX_RETRIES):
            try:
                return await call_fn(m)
            except Exception as e:
                last_error = e
                delay = BASE_DELAY * (2 ** attempt)
                logger.warning(f"LLM call failed (model={m}, attempt={attempt+1}): {e}, retrying in {delay}s")
                await asyncio.sleep(delay)
        logger.error(f"All retries exhausted for model {m}")

    raise last_error or RuntimeError("All LLM providers failed")
