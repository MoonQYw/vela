"""SQL Execution node — execute SQL on target datasource (read-only)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from loguru import logger


async def handle_sql_exec(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    sql = inputs.get("sql", "")
    if not sql:
        return {"error": "No SQL provided"}

    datasource_url = config.get("datasource_url") or context.get("datasource_url")
    if not datasource_url:
        return {"error": "No datasource URL configured"}

    timeout = config.get("timeout", 30)
    max_rows = config.get("max_rows", 10000)

    engine = create_async_engine(datasource_url, pool_pre_ping=True)
    try:
        async with engine.connect() as conn:
            result = await conn.execute(
                text(sql).execution_options(timeout=timeout)
            )
            columns = list(result.keys())
            rows = result.fetchmany(max_rows)
            data = [dict(zip(columns, row)) for row in rows]

        return {
            "columns": columns,
            "rows": data,
            "row_count": len(data),
            "truncated": len(data) >= max_rows,
        }
    except Exception as e:
        logger.error(f"SQL execution failed: {e}")
        return {"error": str(e), "columns": [], "rows": [], "row_count": 0}
    finally:
        await engine.dispose()
