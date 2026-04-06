"""Admin Audit Logs API — query audit logs with filters."""

from sqlalchemy import func
from sqlmodel import select, col

from app.api.admin import router
from app.core.auth.deps import CurrentUser, DBSession
from app.models.audit import AuditLog


@router.get("/audit-logs")
async def list_audit_logs(
    user: CurrentUser, session: DBSession,
    action: str | None = None,
    resource_type: str | None = None,
    page: int = 1, page_size: int = 50,
):
    stmt = select(AuditLog).where(AuditLog.tenant_id == user.tenant_id)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if resource_type:
        stmt = stmt.where(AuditLog.resource_type == resource_type)
    stmt = stmt.order_by(col(AuditLog.created_at).desc()).offset((page-1)*page_size).limit(page_size)

    items = (await session.execute(stmt)).scalars().all()
    total = (await session.execute(
        select(func.count()).select_from(AuditLog).where(AuditLog.tenant_id == user.tenant_id)
    )).scalar() or 0

    return {
        "items": [
            {"id": str(a.id), "user_id": str(a.user_id) if a.user_id else None,
             "action": a.action, "resource_type": a.resource_type,
             "detail": a.detail, "created_at": a.created_at.isoformat()}
            for a in items
        ],
        "total": total, "page": page, "page_size": page_size,
    }
