import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel, Column
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB


class DataPolicy(SQLModel, table=True):
    __tablename__ = "data_policies"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    name: str = Field(max_length=100)
    rules: dict = Field(default_factory=dict, sa_column=Column(JSONB))
    semantic_scope: dict | None = Field(default=None, sa_column=Column(JSONB))
    created_at: datetime = Field(default_factory=datetime.utcnow)


class RolePolicy(SQLModel, table=True):
    __tablename__ = "role_policies"

    role_id: uuid.UUID = Field(foreign_key="roles.id", primary_key=True)
    policy_id: uuid.UUID = Field(foreign_key="data_policies.id", primary_key=True)


class Quota(SQLModel, table=True):
    __tablename__ = "quotas"
    __table_args__ = (UniqueConstraint("tenant_id", "role_id", "quota_type"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    role_id: uuid.UUID = Field(foreign_key="roles.id")
    quota_type: str = Field(max_length=50)
    max_value: int
    period: str = Field(default="daily", max_length=20)


class QuotaUsage(SQLModel, table=True):
    __tablename__ = "quota_usage"
    __table_args__ = (UniqueConstraint("user_id", "quota_type", "period_start"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    user_id: uuid.UUID = Field(foreign_key="users.id")
    quota_type: str = Field(max_length=50)
    used_value: int = Field(default=0)
    period_start: datetime
    period_end: datetime
