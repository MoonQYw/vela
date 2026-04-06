import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel, Column
from sqlalchemy import Text
from sqlalchemy.dialects.postgresql import JSONB


class EvaluationSet(SQLModel, table=True):
    __tablename__ = "evaluation_sets"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    name: str = Field(max_length=100)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class EvaluationCase(SQLModel, table=True):
    __tablename__ = "evaluation_cases"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    eval_set_id: uuid.UUID = Field(foreign_key="evaluation_sets.id", index=True)
    question: str = Field(sa_column=Column(Text))
    gold_canonical_text: dict | None = Field(default=None, sa_column=Column(JSONB))
    gold_sql: str = Field(sa_column=Column(Text))
    gold_result: dict | None = Field(default=None, sa_column=Column(JSONB))
    tags: list = Field(default_factory=list, sa_column=Column(JSONB, default="[]"))


class EvaluationRun(SQLModel, table=True):
    __tablename__ = "evaluation_runs"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    eval_set_id: uuid.UUID = Field(foreign_key="evaluation_sets.id", index=True)
    agent_id: uuid.UUID = Field(foreign_key="agents.id")
    agent_version: int | None = Field(default=None)
    status: str | None = Field(default=None, max_length=20)
    metrics: dict | None = Field(default=None, sa_column=Column(JSONB))
    started_at: datetime | None = Field(default=None)
    finished_at: datetime | None = Field(default=None)
