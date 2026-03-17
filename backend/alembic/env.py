"""Alembic 数据库迁移环境配置

配置为支持 SQLAlchemy 异步引擎（asyncpg）。
在 env.py 中覆盖 sqlalchemy.url 为 settings.DATABASE_URL。
"""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# 导入 Settings 和 Base（触发所有 ORM 模型注册）
from app.core.config import settings
from app.core.database import Base
import app.models.orm  # noqa: F401 — 确保所有 ORM 模型被注册到 Base.metadata

# Alembic Config 对象
config = context.config

# 用 settings 中的 DATABASE_URL 覆盖 alembic.ini 中的占位 URL
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# 配置 Python 日志
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 设置目标 metadata，使 autogenerate 能检测到模型变更
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """离线模式：直接使用 URL 生成 SQL，不建立数据库连接"""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """在线模式：使用异步引擎执行迁移"""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
