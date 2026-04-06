"""⑤ Token budget management — estimate and check token quota before LLM call."""

import tiktoken

_enc: tiktoken.Encoding | None = None


def _get_encoder() -> tiktoken.Encoding:
    global _enc
    if _enc is None:
        try:
            _enc = tiktoken.encoding_for_model("gpt-4o")
        except Exception:
            _enc = tiktoken.get_encoding("cl100k_base")
    return _enc


def estimate_tokens(text: str) -> int:
    return len(_get_encoder().encode(text))


async def check_token_budget(
    user_id: str,
    tenant_id: str,
    estimated_tokens: int,
) -> tuple[bool, str | None]:
    """Check if user has enough token budget. Returns (allowed, reason)."""
    # MVP: always allow — real quota checking integrates with QuotaUsage table
    return True, None
