"""⑩ Audit logging & metering."""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.models.audit import AuditLog


async def log_audit(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID | None,
    action: str,
    resource_type: str | None = None,
    resource_id: uuid.UUID | None = None,
    detail: dict | None = None,
    ip_address: str | None = None,
) -> None:
    entry = AuditLog(
        tenant_id=tenant_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        detail=detail,
        ip_address=ip_address,
    )
    session.add(entry)
    await session.flush()
    logger.debug(f"Audit: {action} on {resource_type}/{resource_id} by user {user_id}")
