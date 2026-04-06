"""Builder Semantic Layer API — CRUD for semantic models, metrics, relationships."""

import uuid
from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import func
from sqlmodel import select, col

from app.api.builder import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.semantic import SemanticModel, SemanticModelVersion


class SemanticModelCreate(BaseModel):
    name: str
    description: str | None = None
    datasource_id: str
    model_json: dict


class SemanticModelUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    model_json: dict | None = None
    changelog: str | None = None


@router.get("/semantic-layer")
async def list_semantic_models(user: CurrentUser, session: DBSession, page: int = 1, page_size: int = 20):
    stmt = (
        select(SemanticModel).where(SemanticModel.tenant_id == user.tenant_id)
        .order_by(col(SemanticModel.updated_at).desc())
        .offset((page - 1) * page_size).limit(page_size)
    )
    items = (await session.execute(stmt)).scalars().all()
    total = (await session.execute(
        select(func.count()).select_from(SemanticModel).where(SemanticModel.tenant_id == user.tenant_id)
    )).scalar() or 0

    return {
        "items": [
            {
                "id": str(s.id), "name": s.name, "description": s.description,
                "datasource_id": str(s.datasource_id), "current_version": s.current_version,
                "status": s.status, "updated_at": s.updated_at.isoformat(),
            }
            for s in items
        ],
        "total": total, "page": page, "page_size": page_size,
    }


@router.post("/semantic-layer")
async def create_semantic_model(body: SemanticModelCreate, user: CurrentUser, session: DBSession):
    sm = SemanticModel(
        tenant_id=user.tenant_id, datasource_id=uuid.UUID(body.datasource_id),
        name=body.name, description=body.description, model_json=body.model_json,
        created_by=user.id,
    )
    session.add(sm)
    await session.flush()

    # Create version 1
    v = SemanticModelVersion(
        semantic_model_id=sm.id, version=1, model_json=body.model_json,
        changelog="Initial version", created_by=user.id,
    )
    session.add(v)
    await session.commit()
    await session.refresh(sm)
    return {"id": str(sm.id), "name": sm.name, "current_version": sm.current_version}


@router.get("/semantic-layer/{sm_id}")
async def get_semantic_model(sm_id: str, user: CurrentUser, session: DBSession):
    sm = (await session.execute(
        select(SemanticModel).where(SemanticModel.id == uuid.UUID(sm_id), SemanticModel.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not sm:
        return {"error": "Not found"}
    return {
        "id": str(sm.id), "name": sm.name, "description": sm.description,
        "datasource_id": str(sm.datasource_id), "model_json": sm.model_json,
        "current_version": sm.current_version, "status": sm.status,
        "created_at": sm.created_at.isoformat(), "updated_at": sm.updated_at.isoformat(),
    }


@router.put("/semantic-layer/{sm_id}")
async def update_semantic_model(sm_id: str, body: SemanticModelUpdate, user: CurrentUser, session: DBSession):
    sm = (await session.execute(
        select(SemanticModel).where(SemanticModel.id == uuid.UUID(sm_id), SemanticModel.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not sm:
        return {"error": "Not found"}

    if body.name is not None:
        sm.name = body.name
    if body.description is not None:
        sm.description = body.description
    if body.model_json is not None:
        sm.model_json = body.model_json
        sm.current_version += 1
        sm.updated_at = datetime.utcnow()
        v = SemanticModelVersion(
            semantic_model_id=sm.id, version=sm.current_version,
            model_json=body.model_json, changelog=body.changelog or "",
            created_by=user.id,
        )
        session.add(v)

    session.add(sm)
    await session.commit()
    return {"status": "updated", "current_version": sm.current_version}


@router.get("/semantic-layer/{sm_id}/versions")
async def list_versions(sm_id: str, user: CurrentUser, session: DBSession):
    versions = (await session.execute(
        select(SemanticModelVersion)
        .where(SemanticModelVersion.semantic_model_id == uuid.UUID(sm_id))
        .order_by(col(SemanticModelVersion.version).desc())
    )).scalars().all()
    return [
        {"id": str(v.id), "version": v.version, "changelog": v.changelog, "created_at": v.created_at.isoformat()}
        for v in versions
    ]


@router.delete("/semantic-layer/{sm_id}")
async def delete_semantic_model(sm_id: str, user: CurrentUser, session: DBSession):
    sm = (await session.execute(
        select(SemanticModel).where(SemanticModel.id == uuid.UUID(sm_id), SemanticModel.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not sm:
        return {"error": "Not found"}
    await session.delete(sm)
    await session.commit()
    return {"status": "deleted"}
