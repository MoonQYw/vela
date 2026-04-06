"""Admin Tenants API — CRUD tenants."""

import uuid

from pydantic import BaseModel
from sqlmodel import select

from app.api.admin import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.tenant import Tenant


class TenantCreate(BaseModel):
    name: str
    slug: str
    settings: dict = {}


@router.get("/tenants")
async def list_tenants(user: CurrentUser, session: DBSession):
    items = (await session.execute(select(Tenant))).scalars().all()
    return {"items": [{"id": str(t.id), "name": t.name, "slug": t.slug, "created_at": t.created_at.isoformat()} for t in items], "total": len(items), "page": 1, "page_size": 100}


@router.post("/tenants")
async def create_tenant(body: TenantCreate, user: CurrentUser, session: DBSession):
    t = Tenant(name=body.name, slug=body.slug, settings=body.settings)
    session.add(t)
    await session.commit()
    await session.refresh(t)
    return {"id": str(t.id), "name": t.name, "slug": t.slug}


@router.get("/tenants/{tenant_id}")
async def get_tenant(tenant_id: str, user: CurrentUser, session: DBSession):
    t = (await session.execute(select(Tenant).where(Tenant.id == uuid.UUID(tenant_id)))).scalar_one_or_none()
    if not t:
        return {"error": "Not found"}
    return {"id": str(t.id), "name": t.name, "slug": t.slug, "settings": t.settings}
