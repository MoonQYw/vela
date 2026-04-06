"""ABAC — attribute-based data access control."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select


def _sql_escape(val: str) -> str:
    """Escape single quotes for safe SQL string interpolation."""
    return val.replace("'", "''")


def evaluate_policy(policy_rules: dict, user_attrs: dict) -> dict:
    """Evaluate a data policy against user attributes.

    Returns resolved constraints:
      - allowed_datasources: list[str]
      - row_filters: dict[table, list[str]]
      - column_masks: dict[column, mask_config]
      - semantic_scope: dict
    """
    result: dict = {
        "allowed_datasources": policy_rules.get("allowed_datasources"),
        "row_filters": {},
        "column_masks": {},
        "semantic_scope": policy_rules.get("semantic_layer_scope", {}),
    }

    for table, filters in policy_rules.get("row_filters", {}).items():
        resolved = []
        for f in filters:
            rendered = f
            for key, val in user_attrs.items():
                placeholder = f"${{{key}}}"
                if placeholder in rendered:
                    if isinstance(val, list):
                        safe_vals = ", ".join(f"'{_sql_escape(str(v))}'" for v in val)
                        rendered = rendered.replace(placeholder, safe_vals)
                    else:
                        rendered = rendered.replace(placeholder, f"'{_sql_escape(str(val))}'")
            resolved.append(rendered)
        result["row_filters"][table] = resolved

    result["column_masks"] = policy_rules.get("column_masks", {})
    return result


async def evaluate_abac_policies(
    session: AsyncSession,
    user,
) -> tuple[dict | None, dict | None]:
    """Load and merge all ABAC policies applicable to a user.

    Returns (row_filters, column_masks) ready for sql_rewriter.
    """
    from app.models.user import UserRole
    from app.models.policy import DataPolicy, RolePolicy

    role_stmt = select(UserRole.role_id).where(UserRole.user_id == user.id)
    role_ids = (await session.execute(role_stmt)).scalars().all()

    if not role_ids:
        return None, None

    policy_stmt = (
        select(DataPolicy)
        .join(RolePolicy, RolePolicy.policy_id == DataPolicy.id)
        .where(RolePolicy.role_id.in_(role_ids))
    )
    policies = (await session.execute(policy_stmt)).scalars().all()

    if not policies:
        return None, None

    merged_row_filters: dict[str, list[str]] = {}
    merged_column_masks: dict[str, dict] = {}

    user_attrs = {"user_id": str(user.id), "tenant_id": str(user.tenant_id)}

    for policy in policies:
        resolved = evaluate_policy(policy.rules or {}, user_attrs)
        for table, filters in resolved.get("row_filters", {}).items():
            merged_row_filters.setdefault(table, []).extend(filters)
        merged_column_masks.update(resolved.get("column_masks", {}))

    return (
        merged_row_filters if merged_row_filters else None,
        merged_column_masks if merged_column_masks else None,
    )
