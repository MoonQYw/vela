from fastapi import APIRouter

router = APIRouter()

from app.api.builder import (  # noqa: E402, F401
    agents,
    semantic_layer,
    prompts,
    datasources,
    metadata,
    sql_examples,
    evaluation,
    publish,
)
