"""Builder SQL Examples API — CRUD + recall test."""

import uuid

from pydantic import BaseModel
from sqlalchemy import func
from sqlmodel import select

from app.api.builder import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.sql_example import SQLExample
from app.core.retrieval.searcher import search_sql_examples


class SQLExampleCreate(BaseModel):
    question: str
    sql: str
    explanation: str | None = None
    datasource_id: str | None = None


@router.get("/sql-examples")
async def list_examples(user: CurrentUser, session: DBSession, page: int = 1, page_size: int = 20):
    stmt = select(SQLExample).where(SQLExample.tenant_id == user.tenant_id).offset((page-1)*page_size).limit(page_size)
    items = (await session.execute(stmt)).scalars().all()
    total = (await session.execute(select(func.count()).select_from(SQLExample).where(SQLExample.tenant_id == user.tenant_id))).scalar() or 0
    return {
        "items": [{"id": str(e.id), "question": e.question, "sql": e.sql, "explanation": e.explanation} for e in items],
        "total": total, "page": page, "page_size": page_size,
    }


@router.post("/sql-examples")
async def create_example(body: SQLExampleCreate, user: CurrentUser, session: DBSession):
    ex = SQLExample(
        tenant_id=user.tenant_id, question=body.question, sql=body.sql,
        explanation=body.explanation,
        datasource_id=uuid.UUID(body.datasource_id) if body.datasource_id else None,
    )
    session.add(ex)
    await session.commit()
    await session.refresh(ex)
    return {"id": str(ex.id), "status": "created"}


@router.delete("/sql-examples/{example_id}")
async def delete_example(example_id: str, user: CurrentUser, session: DBSession):
    ex = (await session.execute(select(SQLExample).where(SQLExample.id == uuid.UUID(example_id), SQLExample.tenant_id == user.tenant_id))).scalar_one_or_none()
    if not ex:
        return {"error": "Not found"}
    await session.delete(ex)
    await session.commit()
    return {"status": "deleted"}


@router.post("/sql-examples/recall-test")
async def recall_test(user: CurrentUser, session: DBSession, query: str = ""):
    results = await search_sql_examples(session, query, user.tenant_id, top_k=5)
    return {"results": results}
