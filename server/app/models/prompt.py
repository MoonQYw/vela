import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel, Column
from sqlalchemy import Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB


class PromptTemplate(SQLModel, table=True):
    __tablename__ = "prompt_templates"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    name: str = Field(max_length=100)
    template: str = Field(sa_column=Column(Text))
    variables: dict | None = Field(default=None, sa_column=Column(JSONB))
    current_version: int = Field(default=1)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PromptVersion(SQLModel, table=True):
    __tablename__ = "prompt_versions"
    __table_args__ = (UniqueConstraint("prompt_template_id", "version"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    prompt_template_id: uuid.UUID = Field(foreign_key="prompt_templates.id", index=True)
    version: int
    template: str = Field(sa_column=Column(Text))
    created_by: uuid.UUID | None = Field(default=None, foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
