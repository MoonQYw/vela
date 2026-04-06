"""LLM Gateway — unified interface for calling LLM providers via LiteLLM."""

from __future__ import annotations

import time
from collections.abc import AsyncIterator
from typing import Any

import litellm
from loguru import logger

from app.config.settings import settings
from app.core.llm_gateway.metering import record_llm_call
from app.core.llm_gateway.failover import with_failover
from app.core.llm_gateway.tracing import create_trace, record_generation

litellm.set_verbose = False


async def llm_complete(
    *,
    model: str | None = None,
    messages: list[dict[str, str]],
    temperature: float = 0,
    max_tokens: int = 2000,
    response_format: dict | None = None,
    tenant_id: str | None = None,
    user_id: str | None = None,
    trace: Any = None,
    trace_name: str = "llm_complete",
) -> dict[str, Any]:
    """Non-streaming LLM completion with failover and tracing."""
    model = model or settings.DEFAULT_LLM_MODEL
    start = time.time()

    async def _call(m: str) -> Any:
        kwargs: dict[str, Any] = {
            "model": m,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format:
            kwargs["response_format"] = response_format
        return await litellm.acompletion(**kwargs)

    response = await with_failover(model, _call)
    elapsed = time.time() - start

    content = response.choices[0].message.content
    usage = response.usage
    actual_model = getattr(response, "model", model) or model

    latency_ms = int(elapsed * 1000)
    usage_dict = {
        "prompt_tokens": usage.prompt_tokens if usage else 0,
        "completion_tokens": usage.completion_tokens if usage else 0,
    }

    record_llm_call(
        model=actual_model,
        prompt_tokens=usage_dict["prompt_tokens"],
        completion_tokens=usage_dict["completion_tokens"],
        latency_ms=latency_ms,
        tenant_id=tenant_id,
        user_id=user_id,
    )

    # LangFuse tracing
    record_generation(
        trace,
        name=trace_name,
        model=actual_model,
        prompt=messages,
        completion=content or "",
        usage=usage_dict,
        latency_ms=latency_ms,
        metadata={"tenant_id": tenant_id},
    )

    return {
        "content": content,
        "model": actual_model,
        "usage": usage_dict,
    }


async def llm_stream(
    *,
    model: str | None = None,
    messages: list[dict[str, str]],
    temperature: float = 0,
    max_tokens: int = 2000,
) -> AsyncIterator[str]:
    """Streaming LLM completion — yields content chunks."""
    model = model or settings.DEFAULT_LLM_MODEL
    try:
        response = await litellm.acompletion(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        async for chunk in response:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content
    except Exception as e:
        logger.error(f"LLM stream error: {e}")
        yield f"[Error: {e}]"
