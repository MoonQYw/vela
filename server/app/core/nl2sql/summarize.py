"""⑨ Result summarization — natural language summary of query results."""

from __future__ import annotations

import json

from app.core.llm_gateway.gateway import llm_complete

SUMMARIZE_SYSTEM_PROMPT = """You are a data analyst assistant. Given a user query and its query results,
provide a concise natural language summary of the findings in Chinese.
Focus on key insights, trends, and notable values.
Keep it under 200 characters."""


async def summarize_result(query: str, columns: list[str], rows: list[dict], row_count: int) -> str:
    if not rows:
        return "查询未返回任何数据。"

    # Send only first few rows to save tokens
    sample = rows[:10]
    data_summary = json.dumps(
        {"columns": columns, "sample_rows": sample, "total_rows": row_count},
        ensure_ascii=False,
    )

    result = await llm_complete(
        messages=[
            {"role": "system", "content": SUMMARIZE_SYSTEM_PROMPT},
            {"role": "user", "content": f"用户问题: {query}\n\n查询结果:\n{data_summary}"},
        ],
        temperature=0.3,
        max_tokens=300,
    )
    return (result.get("content") or "").strip() or "暂无摘要。"
