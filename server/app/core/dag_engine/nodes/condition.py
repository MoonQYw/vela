"""Condition node — multi-branch routing based on expressions."""

from __future__ import annotations

from typing import Any

from loguru import logger

from app.core.dag_engine.executor import _safe_eval


async def handle_condition(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    """Evaluate multiple branch conditions in order, return first match.

    Config:
        branches: list of {"name": str, "condition": str}
            Evaluated top-to-bottom; first truthy condition wins.
            The last branch can use condition "true" as a catch-all default.

    Returns:
        branch: name of the matched branch
        matched_index: index of the matched branch (-1 if default)
    """
    branches = config.get("branches", [])

    # Legacy single-expression mode
    if not branches:
        expr = config.get("condition_expr", "true")
        try:
            result = bool(_safe_eval(expr, inputs))
        except Exception:
            result = True
        return {"branch": "true" if result else "false", "matched_index": 0 if result else -1}

    for i, branch in enumerate(branches):
        name = branch.get("name", f"branch_{i}")
        condition = branch.get("condition", "true")
        try:
            if bool(_safe_eval(condition, inputs)):
                return {"branch": name, "matched_index": i}
        except Exception as e:
            logger.warning(f"Condition branch '{name}' eval error: {e}")
            continue

    return {"branch": "default", "matched_index": -1}
