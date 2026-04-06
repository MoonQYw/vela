"""Admin Roles API — CRUD roles + permissions."""

import uuid

from pydantic import BaseModel
from sqlmodel import select

from app.api.admin import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.user import Role


class RoleCreate(BaseModel):
    name: str
    permissions: dict


class RoleUpdate(BaseModel):
    name: str | None = None
    permissions: dict | None = None


@router.get("/roles")
async def list_roles(user: CurrentUser, session: DBSession):
    items = (await session.execute(select(Role).where(Role.tenant_id == user.tenant_id))).scalars().all()
    return {"items": [{"id": str(r.id), "name": r.name, "permissions": r.permissions} for r in items], "total": len(items), "page": 1, "page_size": 100}


@router.post("/roles")
async def create_role(body: RoleCreate, user: CurrentUser, session: DBSession):
    r = Role(tenant_id=user.tenant_id, name=body.name, permissions=body.permissions)
    session.add(r)
    await session.commit()
    return {"id": str(r.id), "name": r.name}


@router.put("/roles/{role_id}")
async def update_role(role_id: str, body: RoleUpdate, user: CurrentUser, session: DBSession):
    r = (await session.execute(select(Role).where(Role.id == uuid.UUID(role_id), Role.tenant_id == user.tenant_id))).scalar_one_or_none()
    if not r:
        return {"error": "Not found"}
    if body.name is not None:
        r.name = body.name
    if body.permissions is not None:
        r.permissions = body.permissions
    session.add(r)
    await session.commit()
    return {"status": "updated"}


@router.delete("/roles/{role_id}")
async def delete_role(role_id: str, user: CurrentUser, session: DBSession):
    r = (await session.execute(select(Role).where(Role.id == uuid.UUID(role_id), Role.tenant_id == user.tenant_id))).scalar_one_or_none()
    if not r:
        return {"error": "Not found"}
    await session.delete(r)
    await session.commit()
    return {"status": "deleted"}
