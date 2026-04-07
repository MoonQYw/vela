"""Retrieval node — vector search over metadata, columns, SQL examples, and knowledge chunks."""

from __future__ import annotations

from typing import Any

from loguru import logger


async def handle_retrieval(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    query = inputs.get("query", "")
    top_k = config.get("vector_top_k", 20)
    reranker_top_k = config.get("reranker_top_k", 5)
    sources = config.get("sources", ["tables", "columns", "examples"])

    empty = {
        "relevant_tables": [], "relevant_columns": [],
        "examples": [], "knowledge_chunks": [], "query": query,
    }

    if not query:
        return empty

    tenant_id = context.get("tenant_id")
    db_session = context.get("db_session")

    if not tenant_id or not db_session:
        logger.warning("Retrieval node missing tenant_id or db_session in context")
        return empty

    import uuid as _uuid
    tid = _uuid.UUID(str(tenant_id)) if not isinstance(tenant_id, _uuid.UUID) else tenant_id

    relevant_tables: list[dict[str, Any]] = []
    relevant_columns: list[dict[str, Any]] = []
    examples: list[dict[str, Any]] = []
    knowledge_chunks: list[dict[str, Any]] = []

    try:
        from app.core.retrieval.reranker import rerank

        if "tables" in sources:
            from app.core.retrieval.searcher import search_tables
            raw_tables = await search_tables(db_session, query, tid, top_k=top_k)
            relevant_tables = await rerank(query, raw_tables, top_k=reranker_top_k)

        if "columns" in sources:
            from app.core.retrieval.searcher import search_columns
            table_ids = [t["id"] for t in relevant_tables] if relevant_tables else None
            raw_columns = await search_columns(
                db_session, query, tid, table_ids=table_ids, top_k=top_k,
            )
            relevant_columns = await rerank(query, raw_columns, top_k=reranker_top_k * 3)

        if "examples" in sources:
            from app.core.retrieval.searcher import search_sql_examples
            raw_examples = await search_sql_examples(db_session, query, tid, top_k=top_k)
            examples = await rerank(query, raw_examples, top_k=reranker_top_k)

        if "knowledge" in sources:
            from app.core.retrieval.searcher import search_knowledge_chunks
            raw_chunks = await search_knowledge_chunks(db_session, query, tid, top_k=top_k)
            knowledge_chunks = await rerank(query, raw_chunks, top_k=reranker_top_k)

    except Exception as e:
        logger.error(f"Retrieval node error: {e}")

    return {
        "relevant_tables": relevant_tables,
        "relevant_columns": relevant_columns,
        "examples": examples,
        "knowledge_chunks": knowledge_chunks,
        "query": query,
        "top_k": reranker_top_k,
    }
