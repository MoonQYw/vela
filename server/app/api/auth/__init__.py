from fastapi import APIRouter

router = APIRouter()

from app.api.auth import routes  # noqa: E402, F401
