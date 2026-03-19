"""Central application settings."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(Path(__file__).resolve().parents[2] / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_ENV: str = "development"
    API_BASE_URL: str = "http://localhost:8000"
    FRONTEND_BASE_URL: str = "http://localhost:5173"
    ALLOWED_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_learning"

    REDIS_URL: str = "redis://localhost:6379/0"

    QDRANT_URL: str = "http://localhost:6333"
    PUBLIC_KNOWLEDGE_COLLECTION: str = "public_knowledge"
    VECTOR_SIZE: int = 64

    JWT_SECRET: str = "change-me-in-production-use-a-long-random-string-with-32-bytes"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    OPENAI_API_KEY: str = ""
    OPENAI_API_BASE: str = ""
    ANTHROPIC_API_KEY: str = ""

    PLANNER_MODEL: str = "gpt-4o"
    SEARCHER_MODEL: str = "gpt-4o-mini"
    RESEARCHER_MODEL: str = "gpt-4o-mini"
    TEACHER_MODEL: str = "gpt-4o"
    JUDGE_MODEL: str = "gpt-4o"
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    FEISHU_APP_ID: str = ""
    FEISHU_APP_SECRET: str = ""
    FEISHU_VERIFY_TOKEN: str = ""
    FEISHU_API_BASE: str = "https://open.feishu.cn"
    FEISHU_SIGNATURE_TTL_SECONDS: int = 3600

    TAVILY_API_KEY: str = ""

    LANGSMITH_API_KEY: str = ""
    LANGSMITH_PROJECT: str = "ai-learning-system"
    LANGSMITH_TRACING: bool = False
    OTEL_EXPORTER_OTLP_ENDPOINT: str = ""

    BKT_DEFAULT_P_L0: float = 0.1
    BKT_DEFAULT_P_T: float = 0.3
    BKT_DEFAULT_P_G: float = 0.2
    BKT_DEFAULT_P_S: float = 0.1
    BKT_MASTERY_THRESHOLD: float = 0.75


settings = Settings()
