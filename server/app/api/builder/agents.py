"""Builder Agent API — CRUD agents + workflow JSON, version management."""

import uuid
from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import func
from sqlmodel import select, col

from app.api.builder import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.agent import Agent, AgentVersion


class AgentCreate(BaseModel):
    name: str
    description: str | None = None
    agent_type: str = "pipeline"
    workflow_json: dict


class AgentUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    workflow_json: dict | None = None
    changelog: str | None = None


@router.get("/agents")
async def list_agents(user: CurrentUser, session: DBSession, page: int = 1, page_size: int = 20):
    stmt = (
        select(Agent).where(Agent.tenant_id == user.tenant_id)
        .order_by(col(Agent.updated_at).desc())
        .offset((page - 1) * page_size).limit(page_size)
    )
    items = (await session.execute(stmt)).scalars().all()
    total = (await session.execute(
        select(func.count()).select_from(Agent).where(Agent.tenant_id == user.tenant_id)
    )).scalar() or 0

    return {
        "items": [
            {
                "id": str(a.id), "name": a.name, "description": a.description,
                "agent_type": a.agent_type, "status": a.status,
                "published_version": a.published_version, "updated_at": a.updated_at.isoformat(),
            }
            for a in items
        ],
        "total": total, "page": page, "page_size": page_size,
    }


@router.post("/agents")
async def create_agent(body: AgentCreate, user: CurrentUser, session: DBSession):
    agent = Agent(
        tenant_id=user.tenant_id, name=body.name, description=body.description,
        agent_type=body.agent_type, workflow_json=body.workflow_json, created_by=user.id,
    )
    session.add(agent)
    await session.flush()
    v = AgentVersion(agent_id=agent.id, version=1, workflow_json=body.workflow_json, changelog="Initial", created_by=user.id)
    session.add(v)
    await session.commit()
    await session.refresh(agent)
    return {"id": str(agent.id), "name": agent.name}


@router.get("/agents/{agent_id}")
async def get_agent(agent_id: str, user: CurrentUser, session: DBSession):
    a = (await session.execute(
        select(Agent).where(Agent.id == uuid.UUID(agent_id), Agent.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not a:
        return {"error": "Not found"}
    return {
        "id": str(a.id), "name": a.name, "description": a.description,
        "agent_type": a.agent_type, "workflow_json": a.workflow_json,
        "status": a.status, "published_version": a.published_version,
        "created_at": a.created_at.isoformat(), "updated_at": a.updated_at.isoformat(),
    }


@router.put("/agents/{agent_id}")
async def update_agent(agent_id: str, body: AgentUpdate, user: CurrentUser, session: DBSession):
    a = (await session.execute(
        select(Agent).where(Agent.id == uuid.UUID(agent_id), Agent.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not a:
        return {"error": "Not found"}

    if body.name is not None:
        a.name = body.name
    if body.description is not None:
        a.description = body.description
    if body.workflow_json is not None:
        a.workflow_json = body.workflow_json
        a.updated_at = datetime.utcnow()
        # Auto-version
        latest = (await session.execute(
            select(func.max(AgentVersion.version)).where(AgentVersion.agent_id == a.id)
        )).scalar() or 0
        session.add(AgentVersion(
            agent_id=a.id, version=latest + 1, workflow_json=body.workflow_json,
            changelog=body.changelog or "", created_by=user.id,
        ))

    session.add(a)
    await session.commit()
    return {"status": "updated"}


@router.delete("/agents/{agent_id}")
async def delete_agent(agent_id: str, user: CurrentUser, session: DBSession):
    a = (await session.execute(
        select(Agent).where(Agent.id == uuid.UUID(agent_id), Agent.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not a:
        return {"error": "Not found"}
    await session.delete(a)
    await session.commit()
    return {"status": "deleted"}
