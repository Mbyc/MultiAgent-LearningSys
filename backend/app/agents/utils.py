"""Shared agent helper utilities."""

from __future__ import annotations

import json
import re
from typing import Any

from app.core.logging import log_event


async def call_llm_text(llm: Any, prompt: str, node_name: str, fallback: str) -> str:
    """Call an async-capable LLM with a primary/fallback/local degradation chain."""

    def _normalize_content(response: Any) -> str:
        content = getattr(response, "content", response)
        if isinstance(content, list):
            return " ".join(str(item) for item in content)
        return str(content)

    if llm is not None:
        for tier, extra_kwargs in (
            ("primary", {}),
            ("secondary", {"fallback_tier": "secondary"}),
        ):
            try:
                response = await llm.ainvoke(prompt, node_name=node_name, **extra_kwargs)
                return _normalize_content(response)
            except Exception as exc:
                log_event(
                    "warning",
                    "llm_call_failed",
                    logger_name="agent.llm",
                    node_name=node_name,
                    fallback_tier=tier,
                    error=str(exc),
                )

    log_event(
        "warning",
        "llm_call_local_fallback",
        logger_name="agent.llm",
        node_name=node_name,
        fallback_tier="local_gguf_placeholder",
    )
    return fallback


def coerce_json_object(raw_text: str, fallback: dict[str, Any]) -> dict[str, Any]:
    """Parse a JSON object from free text."""
    try:
        return json.loads(raw_text)
    except Exception:
        match = re.search(r"\{.*\}", raw_text, flags=re.S)
        if not match:
            return fallback
        try:
            return json.loads(match.group(0))
        except Exception:
            return fallback


def split_sentences(text: str) -> list[str]:
    """Split text into short sentences for summaries and heuristics."""
    parts = re.split(r"[.!?\n]+", text)
    return [part.strip() for part in parts if part.strip()]


def normalize_score(value: float) -> float:
    """Clamp a score into the 0-1 range."""
    return max(0.0, min(1.0, value))
