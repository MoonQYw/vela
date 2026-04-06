"""Builder Prompt API — CRUD prompt templates + version management."""

import uuid
from pydantic import BaseModel
from sqlalchemy import func
from sqlmodel import select, col

from app.api.builder import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.prompt import PromptTemplate, PromptVersion


class PromptCreate(BaseModel):
    name: str
    template: str
    variables: dict | None = None


class PromptUpdate(BaseModel):
    name: str | None = None
    template: str | None = None
    variables: dict | None = None


@router.get("/prompts")
async def list_prompts(user: CurrentUser, session: DBSession, page: int = 1, page_size: int = 20):
    stmt = select(PromptTemplate).where(PromptTemplate.tenant_id == user.tenant_id).order_by(PromptTemplate.name).offset((page-1)*page_size).limit(page_size)
    items = (await session.execute(stmt)).scalars().all()
    total = (await session.execute(select(func.count()).select_from(PromptTemplate).where(PromptTemplate.tenant_id == user.tenant_id))).scalar() or 0
    return {
        "items": [{"id": str(p.id), "name": p.name, "current_version": p.current_version, "created_at": p.created_at.isoformat()} for p in items],
        "total": total, "page": page, "page_size": page_size,
    }


@router.post("/prompts")
async def create_prompt(body: PromptCreate, user: CurrentUser, session: DBSession):
    p = PromptTemplate(tenant_id=user.tenant_id, name=body.name, template=body.template, variables=body.variables)
    session.add(p)
    await session.flush()
    session.add(PromptVersion(prompt_template_id=p.id, version=1, template=body.template, created_by=user.id))
    await session.commit()
    return {"id": str(p.id), "name": p.name}


@router.get("/prompts/{prompt_id}")
async def get_prompt(prompt_id: str, user: CurrentUser, session: DBSession):
    p = (await session.execute(select(PromptTemplate).where(PromptTemplate.id == uuid.UUID(prompt_id), PromptTemplate.tenant_id == user.tenant_id))).scalar_one_or_none()
    if not p:
        return {"error": "Not found"}
    return {"id": str(p.id), "name": p.name, "template": p.template, "variables": p.variables, "current_version": p.current_version}


@router.put("/prompts/{prompt_id}")
async def update_prompt(prompt_id: str, body: PromptUpdate, user: CurrentUser, session: DBSession):
    p = (await session.execute(select(PromptTemplate).where(PromptTemplate.id == uuid.UUID(prompt_id), PromptTemplate.tenant_id == user.tenant_id))).scalar_one_or_none()
    if not p:
        return {"error": "Not found"}
    if body.name is not None:
        p.name = body.name
    if body.template is not None:
        p.template = body.template
        p.current_version += 1
        session.add(PromptVersion(prompt_template_id=p.id, version=p.current_version, template=body.template, created_by=user.id))
    if body.variables is not None:
        p.variables = body.variables
    session.add(p)
    await session.commit()
    return {"status": "updated", "current_version": p.current_version}
