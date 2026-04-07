"""Sandbox manager — route script execution to appropriate isolation level.

Supports two modes:
- 'restricted': In-process execution with restricted builtins (fast, for simple transforms)
- 'subprocess': Out-of-process execution with resource limits (safer, for untrusted code)
"""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
import tempfile
import textwrap
from typing import Any

from loguru import logger

SUBPROCESS_TIMEOUT = 30
SUBPROCESS_MEMORY_LIMIT_MB = 256


async def execute_in_sandbox(code: str, inputs: dict, sandbox_type: str = "restricted") -> dict[str, Any]:
    if sandbox_type == "subprocess":
        return await _run_subprocess(code, inputs)
    return await _run_restricted(code, inputs)


async def _run_restricted(code: str, inputs: dict) -> dict[str, Any]:
    """In-process execution with restricted builtins."""
    from app.core.dag_engine.nodes.script import handle_script
    return await handle_script(
        config={"code": code, "sandbox_type": "restricted"},
        inputs=inputs,
        context={},
    )


async def _run_subprocess(code: str, inputs: dict) -> dict[str, Any]:
    """Execute code in a separate subprocess with resource limits."""
    wrapper = textwrap.dedent("""\
        import json, sys, resource

        resource.setrlimit(resource.RLIMIT_AS, ({mem_bytes}, {mem_bytes}))

        inputs = json.loads(sys.stdin.read())
        result = {{}}

        {code}

        print(json.dumps(result if isinstance(result, dict) else {{"value": result}}))
    """).format(
        code=textwrap.indent(code, "        ").strip(),
        mem_bytes=SUBPROCESS_MEMORY_LIMIT_MB * 1024 * 1024,
    )

    try:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(wrapper)
            script_path = f.name

        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-u", script_path,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        input_data = json.dumps(inputs).encode()
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(input=input_data),
            timeout=SUBPROCESS_TIMEOUT,
        )

        if proc.returncode != 0:
            error_msg = stderr.decode().strip()[-500:]
            logger.error(f"Subprocess sandbox error (rc={proc.returncode}): {error_msg}")
            return {"error": f"Script execution failed: {error_msg}"}

        output = stdout.decode().strip()
        if not output:
            return {"error": "Script produced no output"}

        return json.loads(output)

    except asyncio.TimeoutError:
        if proc and proc.returncode is None:
            proc.kill()
        return {"error": f"Script timed out after {SUBPROCESS_TIMEOUT}s"}
    except json.JSONDecodeError:
        return {"error": f"Script output is not valid JSON: {stdout.decode()[:200]}"}
    except Exception as e:
        logger.error(f"Subprocess sandbox error: {e}")
        return {"error": str(e)}
    finally:
        import os
        try:
            os.unlink(script_path)
        except OSError:
            pass
