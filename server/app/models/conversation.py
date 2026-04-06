import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel, Column
from sqlalchemy import Text
from sqlalchemy.dialects.postgresql import JSONB


class Conversation(SQLModel, table=True):
    __tablename__ = "conversations"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    agent_id: uuid.UUID | None = Field(default=None, foreign_key="agents.id")
    title: str | None = Field(default=None, max_length=200)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Message(SQLModel, table=True):
    __tablename__ = "messages"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    conversation_id: uuid.UUID = Field(foreign_key="conversations.id", index=True)
    role: str = Field(max_length=20)
    content: str = Field(sa_column=Column(Text))
    canonical_text: dict | None = Field(default=None, sa_column=Column(JSONB))
    generated_sql: str | None = Field(default=None, sa_column=Column(Text))
    query_result: dict | None = Field(default=None, sa_column=Column(JSONB))
    chart_config: dict | None = Field(default=None, sa_column=Column(JSONB))
    feedback: str | None = Field(default=None, max_length=10)
    feedback_comment: str | None = Field(default=None, sa_column=Column(Text))
    execution_trace: dict | None = Field(default=None, sa_column=Column(JSONB))
    created_at: datetime = Field(default_factory=datetime.utcnow)
