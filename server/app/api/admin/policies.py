"""Admin Data Policies API — CRUD data policies."""

import uuid

from pydantic import BaseModel
from sqlmodel import select

from app.api.admin import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.policy import DataPolicy


class PolicyCreate(BaseModel):
    name: str
    rules: dict
    semantic_scope: dict | None = None


class PolicyUpdate(BaseModel):
    name: str | None = None
    rules: dict | None = None
    semantic_scope: dict | None = None


@router.get("/policies")
async def list_policies(user: CurrentUser, session: DBSession):
    items = (await session.execute(select(DataPolicy).where(DataPolicy.tenant_id == user.tenant_id))).scalars().all()
    return {"items": [{"id": str(p.id), "name": p.name, "rules": p.rules, "semantic_scope": p.semantic_scope} for p in items], "total": len(items), "page": 1, "page_size": 100}


@router.post("/policies")
async def create_policy(body: PolicyCreate, user: CurrentUser, session: DBSession):
    p = DataPolicy(tenant_id=user.tenant_id, name=body.name, rules=body.rules, semantic_scope=body.semantic_scope)
    session.add(p)
    await session.commit()
    return {"id": str(p.id)}


@router.put("/policies/{policy_id}")
async def update_policy(policy_id: str, body: PolicyUpdate, user: CurrentUser, session: DBSession):
    p = (await session.execute(select(DataPolicy).where(DataPolicy.id == uuid.UUID(policy_id), DataPolicy.tenant_id == user.tenant_id))).scalar_one_or_none()
    if not p:
        return {"error": "Not found"}
    if body.name is not None:
        p.name = body.name
    if body.rules is not None:
        p.rules = body.rules
    if body.semantic_scope is not None:
        p.semantic_scope = body.semantic_scope
    session.add(p)
    await session.commit()
    return {"status": "updated"}
