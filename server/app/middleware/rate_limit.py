"""⑦ Request rate limiting — token bucket per user/tenant."""

import time
from collections import defaultdict

from app.config.settings import settings


class TokenBucket:
    def __init__(self, rate: float, capacity: int):
        self.rate = rate
        self.capacity = capacity
        self._tokens: dict[str, float] = defaultdict(lambda: float(capacity))
        self._last: dict[str, float] = defaultdict(time.time)

    def allow(self, key: str) -> bool:
        now = time.time()
        elapsed = now - self._last[key]
        self._last[key] = now
        self._tokens[key] = min(self.capacity, self._tokens[key] + elapsed * self.rate)
        if self._tokens[key] >= 1:
            self._tokens[key] -= 1
            return True
        return False


# Global rate limiter: settings.RATE_LIMIT_RPM requests per minute per user
rate_limiter = TokenBucket(rate=settings.RATE_LIMIT_RPM / 60.0, capacity=settings.RATE_LIMIT_RPM)


def check_rate_limit(user_id: str) -> bool:
    return rate_limiter.allow(user_id)
