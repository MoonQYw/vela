"""Human Review node — pause DAG execution and await user approval via Redis queue."""

from __future__ import annotations

import json
import time
from typing import Any

from loguru import logger

from app.config.settings import settings

REVIEW_QUEUE_PREFIX = "vela:review:"
REVIEW_TIMEOUT_SECONDS = 300  # 5 minutes default


async def handle_human_review(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    """Submit review request and poll for decision.

    In auto_approve mode (testing/MVP), approves immediately.
    In production mode, pushes to Redis and polls for user decision.
    """
    auto_approve = config.get("auto_approve", settings.DEBUG)
    timeout = config.get("timeout_seconds", REVIEW_TIMEOUT_SECONDS)

    if auto_approve:
        return {
            "approved": True,
            "reviewer": "auto",
            "comment": "Auto-approved (auto_approve=True)",
        }

    review_id = context.get("node_execution_id", f"review-{int(time.time())}")
    review_payload = {
        "review_id": review_id,
        "dag_execution_id": context.get("execution_id", ""),
        "node_id": context.get("node_id", ""),
        "inputs": _serialize_inputs(inputs),
        "status": "pending",
        "created_at": time.time(),
    }

    try:
        import redis.asyncio as aioredis

        r = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        key = f"{REVIEW_QUEUE_PREFIX}{review_id}"
        await r.set(key, json.dumps(review_payload), ex=timeout + 60)

        logger.info(f"Human review requested: {review_id}, waiting up to {timeout}s")

        deadline = time.time() + timeout
        while time.time() < deadline:
            data = await r.get(key)
            if data:
                review = json.loads(data)
                if review.get("status") in ("approved", "rejected"):
                    await r.delete(key)
                    return {
                        "approved": review["status"] == "approved",
                        "reviewer": review.get("reviewer", "unknown"),
                        "comment": review.get("comment", ""),
                    }
            await _async_sleep(2)

        await r.delete(key)
        logger.warning(f"Human review timed out: {review_id}")
        return {
            "approved": False,
            "reviewer": "system",
            "comment": f"Review timed out after {timeout}s",
        }

    except Exception as e:
        logger.error(f"Human review error: {e}")
        if settings.DEBUG:
            return {"approved": True, "reviewer": "auto-fallback", "comment": f"Error fallback: {e}"}
        return {"approved": False, "reviewer": "system", "comment": f"Review system error: {e}"}


def _serialize_inputs(inputs: dict) -> dict:
    """Ensure inputs are JSON-serializable for Redis storage."""
    try:
        json.dumps(inputs)
        return inputs
    except (TypeError, ValueError):
        return {"summary": str(inputs)[:2000]}


async def _async_sleep(seconds: float) -> None:
    import asyncio
    await asyncio.sleep(seconds)
