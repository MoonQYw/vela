"""Builder Evaluation API — CRUD evaluation sets/cases, run evaluation."""

import uuid

from pydantic import BaseModel
from sqlalchemy import func
from sqlmodel import select

from app.api.builder import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.evaluation import EvaluationSet, EvaluationCase, EvaluationRun


class EvalSetCreate(BaseModel):
    name: str


class EvalCaseCreate(BaseModel):
    question: str
    gold_sql: str
    gold_result: dict | None = None
    tags: list[str] = []


@router.get("/evaluation/sets")
async def list_eval_sets(user: CurrentUser, session: DBSession):
    items = (await session.execute(select(EvaluationSet).where(EvaluationSet.tenant_id == user.tenant_id))).scalars().all()
    return {"items": [{"id": str(s.id), "name": s.name, "created_at": s.created_at.isoformat()} for s in items], "total": len(items), "page": 1, "page_size": 100}


@router.post("/evaluation/sets")
async def create_eval_set(body: EvalSetCreate, user: CurrentUser, session: DBSession):
    s = EvaluationSet(tenant_id=user.tenant_id, name=body.name)
    session.add(s)
    await session.commit()
    return {"id": str(s.id)}


@router.get("/evaluation/sets/{set_id}/cases")
async def list_cases(set_id: str, user: CurrentUser, session: DBSession):
    cases = (await session.execute(select(EvaluationCase).where(EvaluationCase.eval_set_id == uuid.UUID(set_id)))).scalars().all()
    return [{"id": str(c.id), "question": c.question, "gold_sql": c.gold_sql, "tags": c.tags} for c in cases]


@router.post("/evaluation/sets/{set_id}/cases")
async def add_case(set_id: str, body: EvalCaseCreate, user: CurrentUser, session: DBSession):
    c = EvaluationCase(eval_set_id=uuid.UUID(set_id), question=body.question, gold_sql=body.gold_sql, gold_result=body.gold_result, tags=body.tags)
    session.add(c)
    await session.commit()
    return {"id": str(c.id)}


@router.get("/evaluation/sets/{set_id}/runs")
async def list_runs(set_id: str, user: CurrentUser, session: DBSession):
    runs = (await session.execute(select(EvaluationRun).where(EvaluationRun.eval_set_id == uuid.UUID(set_id)))).scalars().all()
    return {
        "items": [{"id": str(r.id), "agent_id": str(r.agent_id), "status": r.status, "metrics": r.metrics, "started_at": r.started_at.isoformat() if r.started_at else None} for r in runs],
        "total": len(runs), "page": 1, "page_size": 100,
    }
