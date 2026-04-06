from fastapi import APIRouter

router = APIRouter()

from app.api.admin import tenants, users, roles, policies, audit_logs  # noqa: E402, F401
