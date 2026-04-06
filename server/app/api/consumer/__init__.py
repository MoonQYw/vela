from fastapi import APIRouter

router = APIRouter()

from app.api.consumer import chat, history, favorites, export, feedback  # noqa: E402, F401
