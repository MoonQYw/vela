from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.config.settings import settings
from app.core.observability.logging import setup_logging
from app.core.observability.metrics import metrics_endpoint

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("Vela server starting up...")
    if settings.DEBUG:
        try:
            from app.services.seed import seed_database
            await seed_database()
            logger.info("Seed data applied.")
        except Exception as e:
            logger.warning(f"Seed skipped: {e}")
    yield
    logger.info("Vela server shutting down...")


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

from app.middleware.chain import VelaMiddlewareChain  # noqa: E402

app.add_middleware(VelaMiddlewareChain)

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
    """Deep health check — probes Postgres and Redis connectivity."""
    checks: dict = {"status": "ok", "version": "0.1.0"}
    overall_ok = True

    # Postgres
    try:
        from sqlalchemy import text as sa_text
        from app.database import engine as async_engine
        async with async_engine.connect() as conn:
            await conn.execute(sa_text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception as e:
        checks["postgres"] = f"error: {e}"
        overall_ok = False

    # Redis
    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        await r.ping()
        await r.aclose()
        checks["redis"] = "ok"
    except Exception as e:
        checks["redis"] = f"error: {e}"
        overall_ok = False

    if not overall_ok:
        checks["status"] = "degraded"

    return checks


app.add_route("/metrics", metrics_endpoint)
