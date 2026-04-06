"""RBAC — check functional permissions (role → allowed operations)."""

from __future__ import annotations

PERMISSION_MAP = {
    "super_admin": {"*"},
    "tenant_admin": {
        "manage_users", "manage_roles", "manage_datasources",
        "semantic_layer", "create_agent", "edit_prompt",
        "manage_knowledge", "manage_metadata", "manage_sql_examples",
        "publish_agent", "run_evaluation", "view_audit",
        "chat", "favorites", "dashboard", "export",
    },
    "builder": {
        "manage_datasources", "semantic_layer", "create_agent",
        "edit_prompt", "manage_knowledge", "manage_metadata",
        "manage_sql_examples", "publish_agent", "run_evaluation",
        "chat", "favorites", "dashboard", "export",
    },
    "consumer": {
        "chat", "favorites", "dashboard", "export",
    },
    "readonly": {
        "dashboard",
    },
}


def check_permission(role_name: str, permission: str, custom_permissions: dict | None = None) -> bool:
    """Check if a role has a specific permission."""
    if custom_permissions:
        return custom_permissions.get(permission, False)

    allowed = PERMISSION_MAP.get(role_name, set())
    return "*" in allowed or permission in allowed
