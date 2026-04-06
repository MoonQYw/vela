from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.config.settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("ChatBI server starting up...")
    if settings.DEBUG:
        try:
            from app.services.seed import seed_database
            await seed_database()
            logger.info("Seed data applied.")
        except Exception as e:
            logger.warning(f"Seed skipped: {e}")
    yield
    logger.info("ChatBI server shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from app.middleware.chain import ChatBIMiddlewareChain  # noqa: E402

app.add_middleware(ChatBIMiddlewareChain)

# --- API Routers ---
from app.api.auth import router as auth_router  # noqa: E402
from app.api.consumer import router as consumer_router  # noqa: E402
from app.api.builder import router as builder_router  # noqa: E402
from app.api.admin import router as admin_router  # noqa: E402

app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(consumer_router, prefix="/api/consumer", tags=["consumer"])
app.include_router(builder_router, prefix="/api/builder", tags=["builder"])
app.include_router(admin_router, prefix="/api/admin", tags=["admin"])


@app.get("/health")
async def health_check():
    return {"status": "ok"}
