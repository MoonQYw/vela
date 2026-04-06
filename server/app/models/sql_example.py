import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel, Column
from sqlalchemy import Text
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector


class SQLExample(SQLModel, table=True):
    __tablename__ = "sql_examples"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    question: str = Field(sa_column=Column(Text))
    sql: str = Field(sa_column=Column(Text))
    explanation: str | None = Field(default=None, sa_column=Column(Text))
    canonical_text: dict | None = Field(default=None, sa_column=Column(JSONB))
    question_embedding: list[float] | None = Field(
        default=None, sa_column=Column(Vector(1024))
    )
    datasource_id: uuid.UUID | None = Field(default=None, foreign_key="datasources.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
