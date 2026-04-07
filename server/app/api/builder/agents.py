"""Builder Agent API — CRUD agents + workflow JSON, version management."""

import uuid
from datetime import datetime

from loguru import logger
from pydantic import BaseModel
from sqlalchemy import func
from sqlmodel import select, col

from app.api.builder import router
from app.core.auth.deps import CurrentUser, DBSession
from app.core.dag_engine.ir import parse_workflow_ir
from app.core.dag_engine.executor import DAGExecutor
from app.models.agent import Agent, AgentVersion
from app.models.tenant import Tenant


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


class AgentDebugRequest(BaseModel):
    workflow_json: dict
    inputs: dict = {}


@router.get("/agents")
async def list_agents(user: CurrentUser, session: DBSession, page: int = 1, page_size: int = 20):
    tenant = (await session.execute(
        select(Tenant).where(Tenant.id == user.tenant_id)
    )).scalar_one_or_none()
    default_agent_id = str(tenant.settings.get("default_agent_id", "")) if tenant else ""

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
                "is_default": str(a.id) == default_agent_id,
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


@router.put("/agents/{agent_id}/set-default")
async def set_default_agent(agent_id: str, user: CurrentUser, session: DBSession):
    a = (await session.execute(
        select(Agent).where(Agent.id == uuid.UUID(agent_id), Agent.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not a:
        return {"error": "Not found"}

    tenant = (await session.execute(
        select(Tenant).where(Tenant.id == user.tenant_id)
    )).scalar_one_or_none()
    if not tenant:
        return {"error": "Tenant not found"}

    updated_settings = {**(tenant.settings or {}), "default_agent_id": str(a.id)}
    tenant.settings = updated_settings
    session.add(tenant)
    await session.commit()
    return {"status": "ok", "default_agent_id": str(a.id)}


@router.post("/agents/{agent_id}/debug")
async def debug_agent(agent_id: str, body: AgentDebugRequest, user: CurrentUser, session: DBSession):
    a = (await session.execute(
        select(Agent).where(Agent.id == uuid.UUID(agent_id), Agent.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not a:
        return {"error": "Not found"}

    try:
        wf_ir = parse_workflow_ir(body.workflow_json)
    except Exception as e:
        return {"status": "error", "message": f"Workflow 解析失败: {e}"}

    executor = DAGExecutor(
        workflow=wf_ir,
        context={"user_query": body.inputs.get("query", ""), **body.inputs},
        run_id=f"debug-{agent_id}-{uuid.uuid4().hex[:8]}",
    )

    async def stub_handler(config: dict, inputs: dict, context: dict) -> dict:
        return {
            "status": "simulated",
            "config": config,
            "resolved_inputs": {k: str(v)[:200] for k, v in inputs.items()},
        }

    for node in wf_ir.nodes:
        executor.register_handler(node.type, stub_handler)

    try:
        layers = executor._topo_layers()
        results = await executor.execute()

        return {
            "status": "ok",
            "execution_plan": [
                {"layer": i, "nodes": layer_nodes}
                for i, layer_nodes in enumerate(layers)
            ],
            "node_count": len(wf_ir.nodes),
            "edge_count": len(wf_ir.edges),
            "results": {
                node_id: node_result
                for node_id, node_result in results.items()
            },
        }
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        logger.exception(f"Debug execution failed for agent {agent_id}")
        return {"status": "error", "message": f"执行失败: {e}"}


@router.get("/agents/{agent_id}/versions")
async def list_agent_versions(agent_id: str, user: CurrentUser, session: DBSession):
    a = (await session.execute(
        select(Agent).where(Agent.id == uuid.UUID(agent_id), Agent.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not a:
        return {"error": "Not found"}

    versions = (await session.execute(
        select(AgentVersion)
        .where(AgentVersion.agent_id == a.id)
        .order_by(col(AgentVersion.version).desc())
    )).scalars().all()

    return {
        "items": [
            {
                "id": str(v.id),
                "agent_id": str(v.agent_id),
                "version": v.version,
                "changelog": v.changelog,
                "created_by": str(v.created_by) if v.created_by else None,
                "created_at": v.created_at.isoformat(),
            }
            for v in versions
        ],
        "published_version": a.published_version,
    }


@router.post("/agents/{agent_id}/publish")
async def publish_agent(agent_id: str, user: CurrentUser, session: DBSession):
    a = (await session.execute(
        select(Agent).where(Agent.id == uuid.UUID(agent_id), Agent.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not a:
        return {"error": "Not found"}

    latest_version = (await session.execute(
        select(func.max(AgentVersion.version)).where(AgentVersion.agent_id == a.id)
    )).scalar()
    if not latest_version:
        return {"error": "No version available to publish"}

    a.status = "published"
    a.published_version = latest_version
    a.updated_at = datetime.utcnow()
    session.add(a)
    await session.commit()
    return {"status": "published", "published_version": latest_version}


@router.post("/agents/{agent_id}/versions/{version}/rollback")
async def rollback_agent_version(agent_id: str, version: int, user: CurrentUser, session: DBSession):
    a = (await session.execute(
        select(Agent).where(Agent.id == uuid.UUID(agent_id), Agent.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not a:
        return {"error": "Agent not found"}

    target = (await session.execute(
        select(AgentVersion).where(
            AgentVersion.agent_id == a.id,
            AgentVersion.version == version,
        )
    )).scalar_one_or_none()
    if not target:
        return {"error": f"Version {version} not found"}

    # Create a new version based on the rollback target
    latest_version = (await session.execute(
        select(func.max(AgentVersion.version)).where(AgentVersion.agent_id == a.id)
    )).scalar() or 0

    new_version = latest_version + 1
    session.add(AgentVersion(
        agent_id=a.id,
        version=new_version,
        workflow_json=target.workflow_json,
        changelog=f"Rollback to v{version}",
        created_by=user.id,
    ))

    a.workflow_json = target.workflow_json
    a.updated_at = datetime.utcnow()
    session.add(a)
    await session.commit()
    return {"status": "rolled_back", "new_version": new_version}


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
