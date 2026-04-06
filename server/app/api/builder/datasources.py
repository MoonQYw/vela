"""Builder Datasource API — CRUD, connection test, schema sync."""

import re
import uuid

from fastapi import Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlmodel import select, col

from app.api.builder import router
from app.core.auth.deps import CurrentUser, DBSession, require_permission
from app.models.datasource import Datasource, TableMetadata, ColumnMetadata


_SENSITIVE_KEYS = {"password", "secret", "token", "api_key", "private_key"}
_URL_PASSWORD_RE = re.compile(r"(://[^:]+:)([^@]+)(@)")


def _mask_connection_config(config: dict) -> dict:
    """Redact sensitive fields from connection config for API responses."""
    masked = {}
    for key, val in config.items():
        if key.lower() in _SENSITIVE_KEYS:
            masked[key] = "******"
        elif key == "url" and isinstance(val, str):
            masked[key] = _URL_PASSWORD_RE.sub(r"\1******\3", val)
        else:
            masked[key] = val
    return masked


class DatasourceCreate(BaseModel):
    name: str
    db_type: str
    connection_config: dict


class DatasourceUpdate(BaseModel):
    name: str | None = None
    connection_config: dict | None = None
    status: str | None = None


@router.get("/datasources")
async def list_datasources(user: CurrentUser, session: DBSession, page: int = 1, page_size: int = 20):
    offset = (page - 1) * page_size
    stmt = (
        select(Datasource)
        .where(Datasource.tenant_id == user.tenant_id)
        .order_by(col(Datasource.created_at).desc())
        .offset(offset).limit(page_size)
    )
    items = (await session.execute(stmt)).scalars().all()
    total = (await session.execute(
        select(func.count()).select_from(Datasource).where(Datasource.tenant_id == user.tenant_id)
    )).scalar() or 0

    return {
        "items": [
            {
                "id": str(d.id), "name": d.name, "db_type": d.db_type,
                "status": d.status, "created_at": d.created_at.isoformat(),
            }
            for d in items
        ],
        "total": total, "page": page, "page_size": page_size,
    }


@router.post("/datasources", dependencies=[Depends(require_permission("manage_datasources"))])
async def create_datasource(body: DatasourceCreate, user: CurrentUser, session: DBSession):
    ds = Datasource(tenant_id=user.tenant_id, name=body.name, db_type=body.db_type, connection_config=body.connection_config)
    session.add(ds)
    await session.commit()
    await session.refresh(ds)
    return {"id": str(ds.id), "name": ds.name, "db_type": ds.db_type, "status": ds.status}


@router.get("/datasources/{ds_id}")
async def get_datasource(ds_id: str, user: CurrentUser, session: DBSession):
    ds = (await session.execute(
        select(Datasource).where(Datasource.id == uuid.UUID(ds_id), Datasource.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not ds:
        raise HTTPException(status_code=404, detail="Not found")
    return {
        "id": str(ds.id), "name": ds.name, "db_type": ds.db_type,
        "connection_config": _mask_connection_config(ds.connection_config),
        "status": ds.status,
    }


@router.put("/datasources/{ds_id}")
async def update_datasource(ds_id: str, body: DatasourceUpdate, user: CurrentUser, session: DBSession):
    ds = (await session.execute(
        select(Datasource).where(Datasource.id == uuid.UUID(ds_id), Datasource.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not ds:
        return {"error": "Not found"}
    if body.name is not None:
        ds.name = body.name
    if body.connection_config is not None:
        ds.connection_config = body.connection_config
    if body.status is not None:
        ds.status = body.status
    session.add(ds)
    await session.commit()
    return {"status": "updated"}


@router.delete("/datasources/{ds_id}")
async def delete_datasource(ds_id: str, user: CurrentUser, session: DBSession):
    ds = (await session.execute(
        select(Datasource).where(Datasource.id == uuid.UUID(ds_id), Datasource.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not ds:
        return {"error": "Not found"}
    await session.delete(ds)
    await session.commit()
    return {"status": "deleted"}


@router.post("/datasources/{ds_id}/test")
async def test_connection(ds_id: str, user: CurrentUser, session: DBSession):
    ds = (await session.execute(
        select(Datasource).where(Datasource.id == uuid.UUID(ds_id), Datasource.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not ds:
        return {"error": "Not found"}

    try:
        from sqlalchemy.ext.asyncio import create_async_engine
        url = ds.connection_config.get("url", "")
        engine = create_async_engine(url)
        async with engine.connect() as conn:
            await conn.execute(select(1))
        await engine.dispose()
        return {"status": "success", "message": "Connection successful"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@router.post("/datasources/{ds_id}/sync-schema")
async def sync_schema(ds_id: str, user: CurrentUser, session: DBSession):
    """Sync table/column metadata from the target database."""
    ds = (await session.execute(
        select(Datasource).where(Datasource.id == uuid.UUID(ds_id), Datasource.tenant_id == user.tenant_id)
    )).scalar_one_or_none()
    if not ds:
        return {"error": "Not found"}

    try:
        from sqlalchemy import inspect, create_engine
        url = ds.connection_config.get("url", "").replace("+asyncpg", "")
        sync_engine = create_engine(url)
        inspector = inspect(sync_engine)

        synced_tables = 0
        for table_name in inspector.get_table_names():
            existing = (await session.execute(
                select(TableMetadata).where(
                    TableMetadata.datasource_id == ds.id,
                    TableMetadata.table_name == table_name,
                )
            )).scalar_one_or_none()

            if not existing:
                existing = TableMetadata(
                    tenant_id=user.tenant_id,
                    datasource_id=ds.id,
                    table_name=table_name,
                )
                session.add(existing)
                await session.flush()

            for col_info in inspector.get_columns(table_name):
                col_exists = (await session.execute(
                    select(ColumnMetadata).where(
                        ColumnMetadata.table_metadata_id == existing.id,
                        ColumnMetadata.column_name == col_info["name"],
                    )
                )).scalar_one_or_none()

                if not col_exists:
                    session.add(ColumnMetadata(
                        table_metadata_id=existing.id,
                        column_name=col_info["name"],
                        data_type=str(col_info["type"]),
                    ))

            synced_tables += 1

        await session.commit()
        sync_engine.dispose()
        return {"status": "success", "synced_tables": synced_tables}
    except Exception as e:
        return {"status": "error", "message": str(e)}
