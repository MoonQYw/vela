"""Token counting, cost calculation per tenant/user."""

from __future__ import annotations

from loguru import logger

# Cost per 1K tokens (USD) — approximate
COST_TABLE: dict[str, dict[str, float]] = {
    "deepseek/deepseek-chat": {"input": 0.00014, "output": 0.00028},
    "openai/gpt-4o": {"input": 0.0025, "output": 0.01},
    "openai/gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "anthropic/claude-sonnet-4-20250514": {"input": 0.003, "output": 0.015},
}


def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    rates = COST_TABLE.get(model, {"input": 0.001, "output": 0.002})
    return (prompt_tokens / 1000) * rates["input"] + (completion_tokens / 1000) * rates["output"]


def record_llm_call(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    latency_ms: int,
    tenant_id: str | None = None,
    user_id: str | None = None,
) -> None:
    cost = calculate_cost(model, prompt_tokens, completion_tokens)
    logger.info(
        f"LLM call: model={model} prompt={prompt_tokens} completion={completion_tokens} "
        f"latency={latency_ms}ms cost=${cost:.6f} tenant={tenant_id} user={user_id}"
    )
