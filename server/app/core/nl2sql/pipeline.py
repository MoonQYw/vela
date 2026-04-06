"""Complete NL2SQL pipeline — orchestrates all steps with self-repair and chart recommendation."""

from __future__ import annotations

import json
import uuid
from typing import Any
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.core.nl2sql.intent import classify_intent
from app.core.nl2sql.rewrite import rewrite_query
from app.core.nl2sql.canonical import generate_canonical_text
from app.core.nl2sql.schema_linking import schema_linking
from app.core.nl2sql.sql_gen import generate_sql, repair_sql
from app.core.nl2sql.sql_validate import validate_sql, format_sql
from app.middleware.output_guardrail import check_sql_safety
from app.core.nl2sql.summarize import summarize_result
from app.core.semantic_engine.engine import SemanticEngine
from app.core.permission.sql_rewriter import inject_row_filters, apply_column_masks

MAX_REPAIR_ATTEMPTS = 2


def _recommend_chart(columns: list[str], rows: list, canonical: dict) -> dict | None:
    """Heuristic chart type recommendation based on query result shape."""
    if not columns or not rows or len(rows) < 2:
        return None

    metrics = canonical.get("metrics", [])
    dimensions = canonical.get("dimensions", [])

    numeric_cols = []
    categorical_cols = []
    for col_name in columns:
        sample_values = [r.get(col_name) if isinstance(r, dict) else None for r in rows[:5]]
        if any(isinstance(v, (int, float)) for v in sample_values if v is not None):
            numeric_cols.append(col_name)
        else:
            categorical_cols.append(col_name)

    if not numeric_cols:
        return None

    x_field = categorical_cols[0] if categorical_cols else columns[0]
    y_field = numeric_cols[0]

    if len(rows) <= 6 and len(numeric_cols) == 1:
        chart_type = "pie"
    elif any(kw in " ".join(dimensions + metrics) for kw in ("月", "日", "周", "时间", "date", "month", "time", "trend")):
        chart_type = "line"
    else:
        chart_type = "bar"

    return {
        "chartType": chart_type,
        "xField": x_field,
        "yField": y_field,
        "title": " / ".join(metrics[:2]) if metrics else y_field,
    }


async def run_nl2sql_pipeline(
    query: str,
    *,
    session: AsyncSession,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    semantic_model_json: dict,
    datasource_url: str,
    history: list[dict] | None = None,
    row_filters: dict | None = None,
    column_masks: dict | None = None,
    canonical_override: dict | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Run the full NL2SQL pipeline with SSE-friendly streaming updates."""

    # ① Intent classification
    yield {"event": "step", "step": "intent", "status": "running"}
    intent_result = await classify_intent(query)
    intent = intent_result.get("intent", "data_query")
    confidence = intent_result.get("confidence", 0.5)
    yield {"event": "step", "step": "intent", "status": "done", "data": intent_result}

    if intent == "chitchat":
        yield {"event": "chitchat", "message": "这是一个闲聊类问题，请直接向我提问数据相关的问题。"}
        return

    if intent == "clarification" and confidence > 0.7:
        yield {
            "event": "clarification",
            "message": "您的问题可能需要更多信息。能否补充以下细节？",
            "data": {"original_query": query, "suggestions": [
                "请指定具体的时间范围",
                "请明确您关注的指标",
                "请说明具体的维度（如区域、部门）",
            ]},
        }
        return

    # ② Query rewrite (multi-turn)
    yield {"event": "step", "step": "rewrite", "status": "running"}
    rewritten = await rewrite_query(query, history)
    yield {"event": "step", "step": "rewrite", "status": "done", "data": {"rewritten": rewritten}}

    engine = SemanticEngine(semantic_model_json)

    # ③ Canonical text generation (or use override from user edit)
    if canonical_override:
        canonical = canonical_override
        yield {"event": "canonical_text", "data": canonical}
    else:
        yield {"event": "step", "step": "canonical", "status": "running"}
        canonical = await generate_canonical_text(rewritten, engine.get_model_summary())
        yield {"event": "canonical_text", "data": canonical}

    # ④ Schema linking
    yield {"event": "step", "step": "schema_linking", "status": "running"}
    linked = await schema_linking(rewritten, engine, session, tenant_id)
    yield {"event": "step", "step": "schema_linking", "status": "done"}

    # Resolve metrics and JOINs from semantic layer
    metric_names = canonical.get("metrics", [])
    metric_expressions = engine.resolve_metrics(metric_names)

    required_models = set()
    for expr in metric_expressions.values():
        for m in engine.model.models:
            if m.name in expr:
                required_models.add(m.name)
    join_clauses = engine.resolve_joins(list(required_models))

    # ⑤ SQL generation with self-repair loop
    yield {"event": "step", "step": "sql_gen", "status": "running"}
    sql = await generate_sql(
        query=rewritten,
        canonical_text=canonical,
        schema_context=engine.get_model_summary(),
        metric_expressions=metric_expressions,
        join_clauses=join_clauses,
        sql_examples=linked.get("sql_examples", []),
    )
    yield {"event": "step", "step": "sql_gen", "status": "done"}

    # ⑥ SQL validation with repair loop
    for attempt in range(MAX_REPAIR_ATTEMPTS + 1):
        is_valid, error = validate_sql(sql)
        if is_valid:
            safe, reason = check_sql_safety(sql)
            if safe:
                break
            error = reason

        if attempt < MAX_REPAIR_ATTEMPTS:
            logger.warning(f"SQL validation failed (attempt {attempt + 1}): {error}")
            yield {"event": "step", "step": "sql_repair", "status": "running", "data": {"attempt": attempt + 1, "error": error}}
            sql = await repair_sql(
                original_sql=sql,
                error_message=error or "Validation failed",
                query=rewritten,
                schema_context=engine.get_model_summary(),
            )
            yield {"event": "step", "step": "sql_repair", "status": "done", "data": {"attempt": attempt + 1}}
        else:
            yield {"event": "error", "message": f"SQL 校验失败（已尝试修复 {MAX_REPAIR_ATTEMPTS} 次）: {error}"}
            return

    # ⑦ Permission rewrite
    if row_filters:
        sql = inject_row_filters(sql, row_filters)
    if column_masks:
        sql = apply_column_masks(sql, column_masks)

    formatted_sql = format_sql(sql)
    yield {"event": "sql", "data": formatted_sql}

    # ⑧ SQL execution with self-repair on execution errors
    yield {"event": "step", "step": "sql_exec", "status": "running"}
    from app.core.dag_engine.nodes.sql_exec import handle_sql_exec

    exec_result = await handle_sql_exec(
        config={"datasource_url": datasource_url, "timeout": 30, "max_rows": 10000},
        inputs={"sql": sql},
        context={},
    )

    if exec_result.get("error"):
        exec_error = exec_result["error"]
        repaired = False
        for attempt in range(MAX_REPAIR_ATTEMPTS):
            logger.warning(f"SQL execution failed (attempt {attempt + 1}): {exec_error}")
            yield {"event": "step", "step": "sql_repair", "status": "running", "data": {"attempt": attempt + 1, "error": exec_error}}
            sql = await repair_sql(
                original_sql=sql,
                error_message=exec_error,
                query=rewritten,
                schema_context=engine.get_model_summary(),
            )
            is_valid, val_error = validate_sql(sql)
            if not is_valid:
                exec_error = val_error or "Validation failed"
                continue
            safe, safety_reason = check_sql_safety(sql)
            if not safe:
                exec_error = safety_reason or "Safety check failed"
                continue

            if row_filters:
                sql = inject_row_filters(sql, row_filters)
            if column_masks:
                sql = apply_column_masks(sql, column_masks)

            formatted_sql = format_sql(sql)
            yield {"event": "sql", "data": formatted_sql}

            exec_result = await handle_sql_exec(
                config={"datasource_url": datasource_url, "timeout": 30, "max_rows": 10000},
                inputs={"sql": sql},
                context={},
            )
            yield {"event": "step", "step": "sql_repair", "status": "done", "data": {"attempt": attempt + 1}}
            if not exec_result.get("error"):
                repaired = True
                break
            exec_error = exec_result["error"]

        if not repaired and exec_result.get("error"):
            yield {"event": "error", "message": f"SQL 执行失败（已尝试修复 {MAX_REPAIR_ATTEMPTS} 次）: {exec_result['error']}"}
            return

    columns = exec_result["columns"]
    rows = exec_result["rows"]
    row_count = exec_result["row_count"]

    yield {
        "event": "query_result",
        "data": {"columns": columns, "rows": rows, "row_count": row_count},
    }

    # Chart recommendation
    chart_config = _recommend_chart(columns, rows, canonical)
    if chart_config:
        yield {"event": "chart_config", "data": chart_config}

    # ⑨ Result summarization
    yield {"event": "step", "step": "summarize", "status": "running"}
    summary = await summarize_result(query, columns, rows, row_count)
    yield {"event": "summary", "data": summary}
    yield {"event": "done"}
