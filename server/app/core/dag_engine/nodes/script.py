"""Script node — RestrictedPython sandbox execution for MVP."""

from __future__ import annotations

import json
from typing import Any

from loguru import logger


async def handle_script(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    code = config.get("code", "")
    if not code:
        return {"error": "No code provided"}

    sandbox_type = config.get("sandbox_type", "restricted")

    if sandbox_type == "restricted":
        return await _run_restricted(code, inputs)
    else:
        return {"error": f"Sandbox type '{sandbox_type}' not implemented in MVP"}


async def _run_restricted(code: str, inputs: dict) -> dict[str, Any]:
    """Execute code with restricted builtins (simplified for MVP)."""
    try:
        safe_globals = {
            "__builtins__": {
                "len": len, "range": range, "str": str, "int": int, "float": float,
                "list": list, "dict": dict, "bool": bool, "sum": sum, "min": min,
                "max": max, "sorted": sorted, "enumerate": enumerate, "zip": zip,
                "round": round, "abs": abs,
                "print": lambda *a: None,
                "True": True, "False": False, "None": None,
            },
            "json": json,
            "inputs": inputs,
            "result": {},
        }

        exec(code, safe_globals)  # noqa: S102
        result = safe_globals.get("result", {})
        if not isinstance(result, dict):
            return {"value": result}
        return result
    except Exception as e:
        logger.error(f"Script execution error: {e}")
        return {"error": str(e)}
