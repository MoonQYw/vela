"""Admin Users API — CRUD users, assign roles."""

import uuid

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from app.api.admin import router
from app.core.auth.deps import CurrentUser, DBSession, require_permission
from app.core.auth.auth import hash_password
from app.models.user import User, UserRole, Role


class UserCreate(BaseModel):
    email: str
    name: str
    password: str = Field(min_length=8)


class UserUpdate(BaseModel):
    name: str | None = None
    status: str | None = None


class AssignRole(BaseModel):
    role_id: str


@router.get("/users", dependencies=[Depends(require_permission("manage_users"))])
async def list_users(user: CurrentUser, session: DBSession, page: int = 1, page_size: int = 20):
    stmt = select(User).where(User.tenant_id == user.tenant_id).order_by(User.name).offset((page-1)*page_size).limit(page_size)
    items = (await session.execute(stmt)).scalars().all()
    total = (await session.execute(select(func.count()).select_from(User).where(User.tenant_id == user.tenant_id))).scalar() or 0
    return {
        "items": [{"id": str(u.id), "email": u.email, "name": u.name, "status": u.status, "created_at": u.created_at.isoformat()} for u in items],
        "total": total, "page": page, "page_size": page_size,
    }


@router.post("/users", status_code=201, dependencies=[Depends(require_permission("manage_users"))])
async def create_user(body: UserCreate, user: CurrentUser, session: DBSession):
    u = User(tenant_id=user.tenant_id, email=body.email, name=body.name, password_hash=hash_password(body.password))
    session.add(u)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="User with this email already exists")
    return {"id": str(u.id), "email": u.email}


@router.put("/users/{user_id}")
async def update_user(user_id: str, body: UserUpdate, user: CurrentUser, session: DBSession):
    u = (await session.execute(select(User).where(User.id == uuid.UUID(user_id), User.tenant_id == user.tenant_id))).scalar_one_or_none()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    if body.name is not None:
        u.name = body.name
    if body.status is not None:
        u.status = body.status
    session.add(u)
    await session.commit()
    return {"status": "updated"}


@router.post("/users/{user_id}/roles")
async def assign_role(user_id: str, body: AssignRole, user: CurrentUser, session: DBSession):
    target = (await session.execute(select(User).where(User.id == uuid.UUID(user_id), User.tenant_id == user.tenant_id))).scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    ur = UserRole(user_id=uuid.UUID(user_id), role_id=uuid.UUID(body.role_id))
    session.add(ur)
    await session.commit()
    return {"status": "assigned"}
