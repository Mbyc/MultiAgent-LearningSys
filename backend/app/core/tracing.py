"""LangSmith tracing helpers for graph invocations."""

from __future__ import annotations

import os
from typing import Any

from app.core.config import settings


def tracing_enabled() -> bool:
    return bool(settings.LANGSMITH_TRACING and settings.LANGSMITH_API_KEY)


def configure_tracing() -> bool:
    """Populate LangSmith environment variables when tracing is enabled."""
    if not tracing_enabled():
        return False

    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
    os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT
    return True


def build_graph_run_config(
    *,
    thread_id: str,
    run_name: str,
    user_id: str,
    session_type: str,
    extra_tags: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a LangGraph/LangSmith-friendly runnable config."""
    configure_tracing()

    tags = [session_type, f"user:{user_id}"]
    if extra_tags:
        tags.extend(extra_tags)

    merged_metadata = {
        "user_id": user_id,
        "session_type": session_type,
        **(metadata or {}),
    }
    return {
        "configurable": {"thread_id": thread_id},
        "run_name": run_name,
        "tags": tags,
        "metadata": merged_metadata,
    }
