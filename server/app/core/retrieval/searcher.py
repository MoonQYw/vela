"""Hybrid search — vector + keyword search via pgvector."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.retrieval.embedder import embed_text


async def search_tables(
    session: AsyncSession,
    query: str,
    tenant_id: uuid.UUID,
    top_k: int = 10,
) -> list[dict[str, Any]]:
    """Vector search over table metadata descriptions."""
    query_emb = await embed_text(query)
    result = await session.execute(
        text("""
            SELECT id, table_name, description,
                   1 - (description_embedding <=> :emb::vector) AS score
            FROM table_metadata
            WHERE tenant_id = :tid AND description_embedding IS NOT NULL
            ORDER BY description_embedding <=> :emb::vector
            LIMIT :k
        """),
        {"emb": str(query_emb), "tid": str(tenant_id), "k": top_k},
    )
    return [dict(row._mapping) for row in result.fetchall()]


async def search_columns(
    session: AsyncSession,
    query: str,
    tenant_id: uuid.UUID,
    table_ids: list[uuid.UUID] | None = None,
    top_k: int = 20,
) -> list[dict[str, Any]]:
    """Vector search over column metadata descriptions."""
    query_emb = await embed_text(query)
    sql = """
        SELECT cm.id, cm.column_name, cm.description, cm.data_type, cm.table_metadata_id,
               1 - (cm.description_embedding <=> :emb::vector) AS score
        FROM column_metadata cm
        JOIN table_metadata tm ON cm.table_metadata_id = tm.id
        WHERE tm.tenant_id = :tid AND cm.description_embedding IS NOT NULL
    """
    params: dict[str, Any] = {"emb": str(query_emb), "tid": str(tenant_id), "k": top_k}

    if table_ids:
        sql += " AND cm.table_metadata_id = ANY(:table_ids)"
        params["table_ids"] = [str(t) for t in table_ids]

    sql += " ORDER BY cm.description_embedding <=> :emb::vector LIMIT :k"
    result = await session.execute(text(sql), params)
    return [dict(row._mapping) for row in result.fetchall()]


async def search_sql_examples(
    session: AsyncSession,
    query: str,
    tenant_id: uuid.UUID,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Vector search over SQL examples."""
    query_emb = await embed_text(query)
    result = await session.execute(
        text("""
            SELECT id, question, sql, explanation,
                   1 - (question_embedding <=> :emb::vector) AS score
            FROM sql_examples
            WHERE tenant_id = :tid AND question_embedding IS NOT NULL
            ORDER BY question_embedding <=> :emb::vector
            LIMIT :k
        """),
        {"emb": str(query_emb), "tid": str(tenant_id), "k": top_k},
    )
    return [dict(row._mapping) for row in result.fetchall()]


async def search_knowledge_chunks(
    session: AsyncSession,
    query: str,
    tenant_id: uuid.UUID,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Vector search over knowledge document chunks."""
    query_emb = await embed_text(query)
    result = await session.execute(
        text("""
            SELECT kc.id, kc.content, kc.chunk_index,
                   kd.title AS document_title,
                   1 - (kc.content_embedding <=> :emb::vector) AS score
            FROM knowledge_chunks kc
            JOIN knowledge_documents kd ON kc.document_id = kd.id
            WHERE kd.tenant_id = :tid AND kc.content_embedding IS NOT NULL
            ORDER BY kc.content_embedding <=> :emb::vector
            LIMIT :k
        """),
        {"emb": str(query_emb), "tid": str(tenant_id), "k": top_k},
    )
    return [dict(row._mapping) for row in result.fetchall()]
