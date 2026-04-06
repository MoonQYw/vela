"""Sandbox manager — route script execution to appropriate sandbox."""

from __future__ import annotations

from typing import Any

from app.core.dag_engine.nodes.script import handle_script


async def execute_in_sandbox(code: str, inputs: dict, sandbox_type: str = "restricted") -> dict[str, Any]:
    return await handle_script(
        config={"code": code, "sandbox_type": sandbox_type},
        inputs=inputs,
        context={},
    )
