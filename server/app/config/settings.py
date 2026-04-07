from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "VELA_", "env_file": ".env"}

    APP_NAME: str = "Vela"
    DEBUG: bool = True

    # PostgreSQL
    DATABASE_URL: str = "postgresql+asyncpg://vela:vela_dev@localhost:5432/vela"
    DATABASE_SYNC_URL: str = "postgresql://vela:vela_dev@localhost:5432/vela"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # MinIO / S3
    S3_ENDPOINT: str = "http://localhost:9000"
    S3_ACCESS_KEY: str = "vela"
    S3_SECRET_KEY: str = "vela_dev"
    S3_BUCKET: str = "vela"

    # JWT
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # LLM Providers
    OPENAI_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    DASHSCOPE_API_KEY: str = ""

    # Default LLM
    DEFAULT_LLM_MODEL: str = "deepseek/deepseek-chat"
    LIGHT_LLM_MODEL: str = "deepseek/deepseek-chat"

    # Embedding
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    EMBEDDING_DIMENSION: int = 1024

    # Reranker (optional cross-encoder model)
    RERANKER_MODEL: str = ""

    # Rate Limiting
    RATE_LIMIT_RPM: int = 60
    RATE_LIMIT_TPM: int = 100000

    # LangFuse (LLM Observability)
    LANGFUSE_ENABLED: bool = False
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_HOST: str = "http://localhost:3100"

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:3001"]


settings = Settings()
