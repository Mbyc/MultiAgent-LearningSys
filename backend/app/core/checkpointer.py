"""Persistent checkpointer with a Redis-first strategy."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from app.core.config import settings

try:
    from langgraph.checkpoint.memory import MemorySaver
except Exception:  # pragma: no cover - dependency installed later by the user
    MemorySaver = None

try:
    from langgraph.checkpoint.redis import RedisSaver
except Exception:  # pragma: no cover - optional package
    RedisSaver = None


@lru_cache(maxsize=1)
def get_checkpointer() -> Any:
    """Return a Redis-backed saver when available, otherwise fall back to memory."""
    if RedisSaver is not None:
        try:
            return RedisSaver.from_conn_string(settings.REDIS_URL)
        except Exception:
            pass
    if MemorySaver is None:
        return None
    return MemorySaver()
