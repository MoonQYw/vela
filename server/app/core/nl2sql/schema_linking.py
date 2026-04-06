"""④ Schema Linking — 3-tier recall within semantic allowlist."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.semantic_engine.engine import SemanticEngine
from app.core.retrieval.searcher import search_tables, search_columns, search_sql_examples
from app.core.retrieval.reranker import rerank


async def schema_linking(
    query: str,
    engine: SemanticEngine,
    session: AsyncSession,
    tenant_id: uuid.UUID,
) -> dict[str, Any]:
    """Three-tier retrieval within semantic layer scope."""

    # Tier 1: Semantic layer exact matching (metrics, synonyms)
    exact_matches: dict[str, Any] = {"metrics": {}, "models": []}
    for m in engine.model.metrics:
        term_lower = query.lower()
        if m.name.lower() in term_lower or m.display_name.lower() in term_lower:
            exact_matches["metrics"][m.name] = m.expression
        for syn in m.synonyms:
            if syn.lower() in term_lower:
                exact_matches["metrics"][m.name] = m.expression

    # Tier 2: Vector recall (tables + columns)
    tables = await search_tables(session, query, tenant_id, top_k=20)
    columns = await search_columns(session, query, tenant_id, top_k=30)

    # Filter by allowlist
    allowed_models = set(engine.get_model_names())
    tables = [t for t in tables if t.get("table_name") in allowed_models]

    # Tier 3: SQL examples
    examples = await search_sql_examples(session, query, tenant_id, top_k=5)

    # Rerank
    all_candidates = tables + columns
    reranked = await rerank(query, all_candidates, top_k=10)

    return {
        "exact_matches": exact_matches,
        "relevant_tables": tables[:5],
        "relevant_columns": reranked,
        "sql_examples": examples,
    }
