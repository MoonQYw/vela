import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel, Column
from sqlalchemy import Text


class PublishRequest(SQLModel, table=True):
    __tablename__ = "publish_requests"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    agent_id: uuid.UUID = Field(foreign_key="agents.id")
    agent_version: int
    status: str = Field(default="pending", max_length=20)
    submitted_by: uuid.UUID | None = Field(default=None, foreign_key="users.id")
    reviewed_by: uuid.UUID | None = Field(default=None, foreign_key="users.id")
    review_comment: str | None = Field(default=None, sa_column=Column(Text))
    canary_percentage: int = Field(default=0)
    submitted_at: datetime = Field(default_factory=datetime.utcnow)
    reviewed_at: datetime | None = Field(default=None)
