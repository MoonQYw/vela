"""Persist intermediate state to Redis for crash recovery."""

from __future__ import annotations

import json
from typing import Any

from loguru import logger


class CheckpointManager:
    def __init__(self, redis_client: Any | None = None):
        self._redis = redis_client

    async def save(self, workflow_id: str, run_id: str, node_id: str, data: dict) -> None:
        if not self._redis:
            return
        key = f"checkpoint:{workflow_id}:{run_id}:{node_id}"
        await self._redis.set(key, json.dumps(data, default=str), ex=3600)

    async def load(self, workflow_id: str, run_id: str, node_id: str) -> dict | None:
        if not self._redis:
            return None
        key = f"checkpoint:{workflow_id}:{run_id}:{node_id}"
        val = await self._redis.get(key)
        return json.loads(val) if val else None

    async def clear(self, workflow_id: str, run_id: str) -> None:
        if not self._redis:
            return
        pattern = f"checkpoint:{workflow_id}:{run_id}:*"
        keys = []
        async for key in self._redis.scan_iter(pattern):
            keys.append(key)
        if keys:
            await self._redis.delete(*keys)
