"""Shared LangGraph state definitions."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, TypedDict


def generate_thread_id(user_id: str, session_type: str) -> str:
    """Generate a stable thread id."""
    ts = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"{user_id}_{session_type}_{ts}"


def checkpoint_config(thread_id: str) -> dict[str, dict[str, str]]:
    """Build the standard LangGraph configurable context."""
    return {"configurable": {"thread_id": thread_id}}


class ResearchState(TypedDict):
    user_id: str
    session_id: str
    thread_id: str
    topic: str
    is_cold_start: bool
    research_plan: list[dict[str, Any]]
    current_node_index: int
    search_results: dict[str, list[dict[str, Any]]]
    researcher_outputs: dict[str, str]
    final_report: str
    stored_vector_ids: list[str]
    error: str | None
    progress_pct: int


class FeynmanState(TypedDict):
    user_id: str
    thread_id: str
    topic: str
    knowledge_node_id: str
    llm_config: dict[str, str]
    knowledge_context: str
    messages: list[dict[str, Any]]
    current_speaker: str
    dialog_depth: int
    max_depth: int
    last_user_explanation: str
    fact_check_triggered: bool
    session_complete: bool
    session_summary: str | None


class SummaryState(TypedDict):
    user_id: str
    thread_id: str
    topic: str
    knowledge_node_id: str
    messages: list[dict[str, Any]]
    key_insights: list[str]
    teaching_note: str
    stored_vector_ids: list[str]


class EvalState(TypedDict):
    user_id: str
    thread_id: str
    knowledge_node_id: str
    user_explanation: str
    reference_chunks: list[dict[str, Any]]
    scores: dict[str, float]
    aggregate_score: float
    updated_bkt: dict[str, Any]
    needs_review: bool
