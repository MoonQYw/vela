"""Builder Metadata API — CRUD for table/column descriptions, enum values."""

import uuid

from pydantic import BaseModel
from sqlalchemy import func
from sqlmodel import select, col

from app.api.builder import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.datasource import TableMetadata, ColumnMetadata, Synonym


class TableMetadataUpdate(BaseModel):
    description: str | None = None
    tags: list[str] | None = None


class ColumnMetadataUpdate(BaseModel):
    description: str | None = None
    enum_values: dict | None = None


class SynonymCreate(BaseModel):
    term: str
    synonyms: list[str]
    target_column_id: str | None = None


@router.get("/metadata/tables")
async def list_tables(
    user: CurrentUser, session: DBSession,
    datasource_id: str | None = None, page: int = 1, page_size: int = 50,
):
    stmt = select(TableMetadata).where(TableMetadata.tenant_id == user.tenant_id)
    if datasource_id:
        stmt = stmt.where(TableMetadata.datasource_id == uuid.UUID(datasource_id))
    stmt = stmt.order_by(TableMetadata.table_name).offset((page - 1) * page_size).limit(page_size)
    items = (await session.execute(stmt)).scalars().all()

    count_stmt = select(func.count()).select_from(TableMetadata).where(TableMetadata.tenant_id == user.tenant_id)
    total = (await session.execute(count_stmt)).scalar() or 0

    return {
        "items": [
            {"id": str(t.id), "datasource_id": str(t.datasource_id), "table_name": t.table_name,
             "description": t.description, "tags": t.tags}
            for t in items
        ],
        "total": total, "page": page, "page_size": page_size,
    }


@router.put("/metadata/tables/{table_id}")
async def update_table(table_id: str, body: TableMetadataUpdate, user: CurrentUser, session: DBSession):
    t = (await session.execute(
        select(TableMetadata).where(TableMetadata.id == uuid.UUID(table_id), TableMetadata.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not t:
        return {"error": "Not found"}
    if body.description is not None:
        t.description = body.description
    if body.tags is not None:
        t.tags = body.tags
    session.add(t)
    await session.commit()
    return {"status": "updated"}


@router.get("/metadata/tables/{table_id}/columns")
async def list_columns(table_id: str, user: CurrentUser, session: DBSession):
    cols = (await session.execute(
        select(ColumnMetadata).where(ColumnMetadata.table_metadata_id == uuid.UUID(table_id))
        .order_by(ColumnMetadata.column_name)
    )).scalars().all()
    return [
        {"id": str(c.id), "column_name": c.column_name, "data_type": c.data_type,
         "description": c.description, "enum_values": c.enum_values, "is_primary_key": c.is_primary_key}
        for c in cols
    ]


@router.put("/metadata/columns/{col_id}")
async def update_column(col_id: str, body: ColumnMetadataUpdate, user: CurrentUser, session: DBSession):
    c = (await session.execute(select(ColumnMetadata).where(ColumnMetadata.id == uuid.UUID(col_id)))).scalar_one_or_none()
    if not c:
        return {"error": "Not found"}
    if body.description is not None:
        c.description = body.description
    if body.enum_values is not None:
        c.enum_values = body.enum_values
    session.add(c)
    await session.commit()
    return {"status": "updated"}


@router.get("/metadata/synonyms")
async def list_synonyms(user: CurrentUser, session: DBSession):
    items = (await session.execute(
        select(Synonym).where(Synonym.tenant_id == user.tenant_id)
    )).scalars().all()
    return [{"id": str(s.id), "term": s.term, "synonyms": s.synonyms} for s in items]


@router.post("/metadata/synonyms")
async def create_synonym(body: SynonymCreate, user: CurrentUser, session: DBSession):
    s = Synonym(
        tenant_id=user.tenant_id, term=body.term, synonyms=body.synonyms,
        target_column_id=uuid.UUID(body.target_column_id) if body.target_column_id else None,
    )
    session.add(s)
    await session.commit()
    return {"id": str(s.id), "status": "created"}
