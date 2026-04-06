"""Per-provider RPM/TPM rate limiting."""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict


class ProviderRateLimiter:
    def __init__(self, rpm: int = 60, tpm: int = 100_000):
        self._rpm = rpm
        self._tpm = tpm
        self._request_times: dict[str, list[float]] = defaultdict(list)
        self._token_counts: dict[str, list[tuple[float, int]]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def acquire(self, provider: str) -> bool:
        async with self._lock:
            now = time.time()
            cutoff = now - 60

            # Clean old entries
            self._request_times[provider] = [
                t for t in self._request_times[provider] if t > cutoff
            ]
            self._token_counts[provider] = [
                (t, c) for t, c in self._token_counts[provider] if t > cutoff
            ]

            if len(self._request_times[provider]) >= self._rpm:
                return False

            total_tokens = sum(c for _, c in self._token_counts[provider])
            if total_tokens >= self._tpm:
                return False

            self._request_times[provider].append(now)
            return True

    async def record_tokens(self, provider: str, tokens: int) -> None:
        async with self._lock:
            self._token_counts[provider].append((time.time(), tokens))


provider_rate_limiter = ProviderRateLimiter()
