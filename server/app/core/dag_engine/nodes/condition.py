"""Condition node — evaluate boolean expression for branching."""

from __future__ import annotations

from typing import Any

from app.core.dag_engine.executor import _safe_eval


async def handle_condition(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    expr = config.get("condition_expr", "true")

    try:
        result = bool(_safe_eval(expr, inputs))
    except Exception:
        result = True

    return {"result": result, "branch": "true" if result else "false"}
