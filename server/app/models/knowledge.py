import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel, Column
from sqlalchemy import Text
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector


class KnowledgeDocument(SQLModel, table=True):
    __tablename__ = "knowledge_documents"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    title: str | None = Field(default=None, max_length=200)
    source_url: str | None = Field(default=None, sa_column=Column(Text))
    file_path: str | None = Field(default=None, sa_column=Column(Text))
    status: str = Field(default="pending", max_length=20)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class KnowledgeChunk(SQLModel, table=True):
    __tablename__ = "knowledge_chunks"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    document_id: uuid.UUID = Field(foreign_key="knowledge_documents.id", index=True)
    content: str = Field(sa_column=Column(Text))
    content_embedding: list[float] | None = Field(
        default=None, sa_column=Column(Vector(1024))
    )
    chunk_index: int | None = Field(default=None)
    metadata_: dict | None = Field(default=None, sa_column=Column("metadata", JSONB))
