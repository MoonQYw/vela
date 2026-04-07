"""Retrieval node — perform vector search over metadata, columns, and SQL examples."""

from __future__ import annotations

from typing import Any

from loguru import logger


async def handle_retrieval(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    query = inputs.get("query", "")
    top_k = config.get("vector_top_k", 20)
    reranker_top_k = config.get("reranker_top_k", 5)
    sources = config.get("sources", ["tables", "columns", "examples"])

    if not query:
        return {"relevant_tables": [], "relevant_columns": [], "examples": [], "query": query}

    tenant_id = context.get("tenant_id")
    db_session = context.get("db_session")

    if not tenant_id or not db_session:
        logger.warning("Retrieval node missing tenant_id or db_session in context")
        return {"relevant_tables": [], "relevant_columns": [], "examples": [], "query": query}

    import uuid as _uuid
    tid = _uuid.UUID(str(tenant_id)) if not isinstance(tenant_id, _uuid.UUID) else tenant_id

    relevant_tables: list[dict[str, Any]] = []
    relevant_columns: list[dict[str, Any]] = []
    examples: list[dict[str, Any]] = []

    try:
        from app.core.retrieval.searcher import search_tables, search_columns, search_sql_examples
        from app.core.retrieval.reranker import rerank

        if "tables" in sources:
            raw_tables = await search_tables(db_session, query, tid, top_k=top_k)
            relevant_tables = await rerank(query, raw_tables, top_k=reranker_top_k)

        if "columns" in sources:
            table_ids = [t["id"] for t in relevant_tables] if relevant_tables else None
            raw_columns = await search_columns(
                db_session, query, tid, table_ids=table_ids, top_k=top_k,
            )
            relevant_columns = await rerank(query, raw_columns, top_k=reranker_top_k * 3)

        if "examples" in sources:
            raw_examples = await search_sql_examples(db_session, query, tid, top_k=top_k)
            examples = await rerank(query, raw_examples, top_k=reranker_top_k)

    except Exception as e:
        logger.error(f"Retrieval node error: {e}")

    return {
        "relevant_tables": relevant_tables,
        "relevant_columns": relevant_columns,
        "examples": examples,
        "query": query,
        "top_k": reranker_top_k,
    }
