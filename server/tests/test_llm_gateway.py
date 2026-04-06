"""Tests for LLM gateway utilities — failover, rate limiter, metering."""

import pytest
import asyncio
from unittest.mock import AsyncMock

from app.core.llm_gateway.failover import with_failover
from app.core.llm_gateway.rate_limiter import ProviderRateLimiter


class TestFailover:
    @pytest.mark.asyncio
    async def test_success_on_first_try(self):
        mock_fn = AsyncMock(return_value="ok")
        result = await with_failover("deepseek/deepseek-chat", mock_fn)
        assert result == "ok"
        mock_fn.assert_called_once_with("deepseek/deepseek-chat")

    @pytest.mark.asyncio
    async def test_retries_on_failure(self):
        call_count = 0

        async def flaky_fn(model):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RuntimeError("transient error")
            return "success"

        result = await with_failover("deepseek/deepseek-chat", flaky_fn)
        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_all_fail_raises(self):
        async def always_fail(model):
            raise RuntimeError("permanent failure")

        with pytest.raises(RuntimeError, match="permanent failure"):
            await with_failover("unknown-model", always_fail)


class TestProviderRateLimiter:
    @pytest.mark.asyncio
    async def test_allows_under_limit(self):
        limiter = ProviderRateLimiter(rpm=10, tpm=1000)
        result = await limiter.acquire("test-provider")
        assert result is True

    @pytest.mark.asyncio
    async def test_blocks_over_rpm(self):
        limiter = ProviderRateLimiter(rpm=3, tpm=100000)
        results = [await limiter.acquire("p") for _ in range(5)]
        assert results.count(False) >= 2

    @pytest.mark.asyncio
    async def test_blocks_over_tpm(self):
        limiter = ProviderRateLimiter(rpm=1000, tpm=100)
        await limiter.acquire("p")
        await limiter.record_tokens("p", 200)
        result = await limiter.acquire("p")
        assert result is False

    @pytest.mark.asyncio
    async def test_different_providers_independent(self):
        limiter = ProviderRateLimiter(rpm=2, tpm=100000)
        await limiter.acquire("a")
        await limiter.acquire("a")
        result_a = await limiter.acquire("a")
        result_b = await limiter.acquire("b")
        assert result_a is False
        assert result_b is True
