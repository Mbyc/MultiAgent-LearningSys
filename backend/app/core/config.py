"""环境变量配置

通过 Pydantic BaseSettings 统一读取所有环境变量。
禁止在其他模块中直接使用 os.getenv()。
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─── App ─────────────────────────────────────────────────────────────────
    APP_ENV: str = "development"
    ALLOWED_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # ─── Database ────────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_learning"

    # ─── Redis ───────────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ─── Qdrant ──────────────────────────────────────────────────────────────
    QDRANT_URL: str = "http://localhost:6333"

    # ─── Security ────────────────────────────────────────────────────────────
    JWT_SECRET: str = "change-me-in-production-use-a-long-random-string"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ─── LLM APIs ────────────────────────────────────────────────────────────
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    # ─── Model Configuration ─────────────────────────────────────────────────
    PLANNER_MODEL: str = "gpt-4o"
    SEARCHER_MODEL: str = "gpt-4o-mini"
    RESEARCHER_MODEL: str = "gpt-4o-mini"
    TEACHER_MODEL: str = "gpt-4o"
    JUDGE_MODEL: str = "gpt-4o"
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    # ─── Feishu (飞书) ───────────────────────────────────────────────────────
    FEISHU_APP_ID: str = ""
    FEISHU_APP_SECRET: str = ""
    FEISHU_VERIFY_TOKEN: str = ""

    # ─── Search ──────────────────────────────────────────────────────────────
    TAVILY_API_KEY: str = ""

    # ─── Observability ───────────────────────────────────────────────────────
    LANGSMITH_API_KEY: str = ""
    LANGSMITH_PROJECT: str = "ai-learning-system"
    LANGSMITH_TRACING: bool = False
    OTEL_EXPORTER_OTLP_ENDPOINT: str = ""

    # ─── BKT Defaults ────────────────────────────────────────────────────────
    BKT_DEFAULT_P_L0: float = 0.1   # 先验知识概率
    BKT_DEFAULT_P_T: float = 0.3    # 学习转换概率
    BKT_DEFAULT_P_G: float = 0.2    # 猜测概率
    BKT_DEFAULT_P_S: float = 0.1    # 失误概率
    BKT_MASTERY_THRESHOLD: float = 0.75  # 掌握阈值


settings = Settings()
