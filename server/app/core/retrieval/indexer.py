"""Vector index management — upsert and delete embeddings in pgvector."""

from __future__ import annotations

import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.core.retrieval.embedder import embed_text


async def upsert_table_embedding(session: AsyncSession, table_meta_id: uuid.UUID, description: str) -> None:
    if not description:
        return
    embedding = await embed_text(description)
    await session.execute(
        text("UPDATE table_metadata SET description_embedding = :emb WHERE id = :id"),
        {"emb": str(embedding), "id": str(table_meta_id)},
    )


async def upsert_column_embedding(session: AsyncSession, col_id: uuid.UUID, description: str) -> None:
    if not description:
        return
    embedding = await embed_text(description)
    await session.execute(
        text("UPDATE column_metadata SET description_embedding = :emb WHERE id = :id"),
        {"emb": str(embedding), "id": str(col_id)},
    )


async def upsert_sql_example_embedding(session: AsyncSession, example_id: uuid.UUID, question: str) -> None:
    if not question:
        return
    embedding = await embed_text(question)
    await session.execute(
        text("UPDATE sql_examples SET question_embedding = :emb WHERE id = :id"),
        {"emb": str(embedding), "id": str(example_id)},
    )
