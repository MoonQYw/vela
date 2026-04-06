import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel, Column
from sqlalchemy import Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector


class SemanticModel(SQLModel, table=True):
    __tablename__ = "semantic_models"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    datasource_id: uuid.UUID = Field(foreign_key="datasources.id")
    name: str = Field(max_length=100)
    description: str | None = Field(default=None, sa_column=Column(Text))
    model_json: dict = Field(sa_column=Column(JSONB))
    current_version: int = Field(default=1)
    status: str = Field(default="draft", max_length=20)
    created_by: uuid.UUID | None = Field(default=None, foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class SemanticModelVersion(SQLModel, table=True):
    __tablename__ = "semantic_model_versions"
    __table_args__ = (UniqueConstraint("semantic_model_id", "version"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    semantic_model_id: uuid.UUID = Field(foreign_key="semantic_models.id", index=True)
    version: int
    model_json: dict = Field(sa_column=Column(JSONB))
    changelog: str | None = Field(default=None, sa_column=Column(Text))
    created_by: uuid.UUID | None = Field(default=None, foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SemanticMetric(SQLModel, table=True):
    __tablename__ = "semantic_metrics"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    semantic_model_id: uuid.UUID = Field(foreign_key="semantic_models.id", index=True)
    name: str = Field(max_length=100)
    display_name: str | None = Field(default=None, max_length=200)
    expression: str = Field(sa_column=Column(Text))
    description: str | None = Field(default=None, sa_column=Column(Text))
    description_embedding: list[float] | None = Field(
        default=None, sa_column=Column(Vector(1024))
    )
    synonyms: list = Field(default_factory=list, sa_column=Column(JSONB, default="[]"))
    time_grain_column: str | None = Field(default=None, max_length=200)
    filters: list = Field(default_factory=list, sa_column=Column(JSONB, default="[]"))
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SemanticRelationship(SQLModel, table=True):
    __tablename__ = "semantic_relationships"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    semantic_model_id: uuid.UUID = Field(foreign_key="semantic_models.id", index=True)
    name: str | None = Field(default=None, max_length=100)
    from_model: str = Field(max_length=200)
    from_column: str = Field(max_length=200)
    to_model: str = Field(max_length=200)
    to_column: str = Field(max_length=200)
    relationship_type: str = Field(max_length=20)
    join_type: str = Field(default="LEFT JOIN", max_length=20)


class SemanticCalculatedField(SQLModel, table=True):
    __tablename__ = "semantic_calculated_fields"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    semantic_model_id: uuid.UUID = Field(foreign_key="semantic_models.id", index=True)
    model_name: str = Field(max_length=200)
    name: str = Field(max_length=200)
    expression: str = Field(sa_column=Column(Text))
    type: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, sa_column=Column(Text))
    description_embedding: list[float] | None = Field(
        default=None, sa_column=Column(Vector(1024))
    )
