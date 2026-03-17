"""Shared agent helper utilities."""

from __future__ import annotations

import json
import re
from typing import Any


async def call_llm_text(llm: Any, prompt: str, node_name: str, fallback: str) -> str:
    """Call an async-capable LLM object and normalize the return content."""
    if llm is None:
        return fallback
    try:
        response = await llm.ainvoke(prompt, node_name=node_name)
        content = getattr(response, "content", response)
        if isinstance(content, list):
            return " ".join(str(item) for item in content)
        return str(content)
    except Exception:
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
