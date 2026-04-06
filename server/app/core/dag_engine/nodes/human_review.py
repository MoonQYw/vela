"""Human Review node — pause execution for human approval (stub for MVP)."""

from __future__ import annotations

from typing import Any


async def handle_human_review(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    """In MVP, auto-approve. Production version would pause and await user action."""
    return {
        "approved": True,
        "reviewer": "auto",
        "comment": "Auto-approved (MVP mode)",
    }
