import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel, Column
from sqlalchemy import Text
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector


class Datasource(SQLModel, table=True):
    __tablename__ = "datasources"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    name: str = Field(max_length=100)
    db_type: str = Field(max_length=20)
    connection_config: dict = Field(sa_column=Column(JSONB))
    status: str = Field(default="active", max_length=20)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TableMetadata(SQLModel, table=True):
    __tablename__ = "table_metadata"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    datasource_id: uuid.UUID = Field(foreign_key="datasources.id", index=True)
    table_name: str = Field(max_length=200)
    description: str | None = Field(default=None, sa_column=Column(Text))
    description_embedding: list[float] | None = Field(
        default=None, sa_column=Column(Vector(1024))
    )
    tags: list = Field(default_factory=list, sa_column=Column(JSONB, default="[]"))
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ColumnMetadata(SQLModel, table=True):
    __tablename__ = "column_metadata"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    table_metadata_id: uuid.UUID = Field(foreign_key="table_metadata.id", index=True)
    column_name: str = Field(max_length=200)
    data_type: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, sa_column=Column(Text))
    description_embedding: list[float] | None = Field(
        default=None, sa_column=Column(Vector(1024))
    )
    enum_values: dict | None = Field(default=None, sa_column=Column(JSONB))
    is_primary_key: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TableRelation(SQLModel, table=True):
    __tablename__ = "table_relations"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    from_table_id: uuid.UUID = Field(foreign_key="table_metadata.id")
    from_column: str = Field(max_length=200)
    to_table_id: uuid.UUID = Field(foreign_key="table_metadata.id")
    to_column: str = Field(max_length=200)
    relation_type: str | None = Field(default=None, max_length=20)
    join_hint: str | None = Field(default=None, sa_column=Column(Text))


class Synonym(SQLModel, table=True):
    __tablename__ = "synonyms"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    term: str = Field(max_length=200)
    synonyms: list = Field(sa_column=Column(JSONB))
    target_column_id: uuid.UUID | None = Field(default=None, foreign_key="column_metadata.id")
