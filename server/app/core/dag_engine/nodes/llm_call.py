"""LLM Call node — invoke LLM via gateway."""

from __future__ import annotations

import json
from typing import Any

from jinja2 import Template

from app.core.llm_gateway.gateway import llm_complete
from app.core.llm_gateway.router import resolve_model


async def handle_llm_call(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    model = resolve_model(config.get("model", ""))
    temperature = config.get("temperature", 0)
    max_tokens = config.get("max_tokens", 2000)

    # Render prompt template if provided inline
    prompt_template = config.get("prompt_template", "")
    if prompt_template:
        tpl = Template(prompt_template)
        prompt = tpl.render(**inputs, **context.get("global", {}))
    else:
        prompt = inputs.get("query", "")

    messages = [{"role": "user", "content": prompt}]

    system_prompt = config.get("system_prompt")
    if system_prompt:
        messages.insert(0, {"role": "system", "content": system_prompt})

    response_format = config.get("structured_output")

    result = await llm_complete(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        response_format=response_format,
        tenant_id=context.get("tenant_id"),
        user_id=context.get("user_id"),
    )

    content = result["content"]

    # Try to parse JSON output if structured_output is expected
    if response_format:
        try:
            parsed = json.loads(content)
            return parsed
        except json.JSONDecodeError:
            pass

    return {"content": content, "usage": result.get("usage", {})}
