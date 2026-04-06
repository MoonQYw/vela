"""Model → provider routing with load balancing."""

from __future__ import annotations

from app.config.settings import settings

MODEL_PROVIDER_MAP: dict[str, str] = {
    "deepseek-chat": "deepseek/deepseek-chat",
    "deepseek-r1": "deepseek/deepseek-reasoner",
    "gpt-4o": "openai/gpt-4o",
    "gpt-4o-mini": "openai/gpt-4o-mini",
    "claude-sonnet": "anthropic/claude-sonnet-4-20250514",
    "qwen-turbo": "openai/qwen-turbo",  # via DashScope OpenAI-compatible endpoint
}


def resolve_model(model_alias: str) -> str:
    """Resolve a short alias to the full LiteLLM model identifier."""
    if "/" in model_alias:
        return model_alias
    return MODEL_PROVIDER_MAP.get(model_alias, settings.DEFAULT_LLM_MODEL)
