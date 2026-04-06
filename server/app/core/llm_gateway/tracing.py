"""LangFuse tracing integration for LLM observability."""

from __future__ import annotations

from typing import Any
from loguru import logger

from app.config.settings import settings

_langfuse = None


def get_langfuse():
    """Lazy-initialize LangFuse client."""
    global _langfuse
    if _langfuse is not None:
        return _langfuse

    if not settings.LANGFUSE_ENABLED:
        return None

    try:
        from langfuse import Langfuse
        _langfuse = Langfuse(
            public_key=settings.LANGFUSE_PUBLIC_KEY,
            secret_key=settings.LANGFUSE_SECRET_KEY,
            host=settings.LANGFUSE_HOST,
        )
        logger.info("LangFuse tracing enabled")
        return _langfuse
    except ImportError:
        logger.warning("langfuse package not installed, tracing disabled")
        return None
    except Exception as e:
        logger.warning(f"Failed to initialize LangFuse: {e}")
        return None


def create_trace(
    name: str,
    *,
    user_id: str | None = None,
    session_id: str | None = None,
    metadata: dict | None = None,
) -> Any:
    """Create a LangFuse trace. Returns None if LangFuse is disabled."""
    lf = get_langfuse()
    if lf is None:
        return None
    try:
        return lf.trace(
            name=name,
            user_id=user_id,
            session_id=session_id,
            metadata=metadata or {},
        )
    except Exception as e:
        logger.warning(f"LangFuse trace creation failed: {e}")
        return None


def record_generation(
    trace: Any,
    *,
    name: str,
    model: str,
    prompt: list[dict],
    completion: str,
    usage: dict,
    latency_ms: int,
    metadata: dict | None = None,
) -> None:
    """Record an LLM generation span in the trace."""
    if trace is None:
        return
    try:
        trace.generation(
            name=name,
            model=model,
            input=prompt,
            output=completion,
            usage={
                "input": usage.get("prompt_tokens", 0),
                "output": usage.get("completion_tokens", 0),
            },
            metadata={**(metadata or {}), "latency_ms": latency_ms},
        )
    except Exception as e:
        logger.warning(f"LangFuse generation recording failed: {e}")


def flush_traces() -> None:
    """Flush pending traces to LangFuse server."""
    lf = get_langfuse()
    if lf is not None:
        try:
            lf.flush()
        except Exception:
            pass
