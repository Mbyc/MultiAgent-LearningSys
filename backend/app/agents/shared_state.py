"""共享 Agent 状态定义

所有 LangGraph StateGraph 使用的 TypedDict 类型在此定义，
确保跨 Agent 的状态结构一致性。

见 specs/0002-design.md §8
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, TypedDict


def generate_thread_id(user_id: str, session_type: str) -> str:
    """生成唯一的 thread_id

    格式：{user_id}_{session_type}_{timestamp}
    例如：u42_research_20260317T103000Z
    """
    ts = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"{user_id}_{session_type}_{ts}"


# ─── 深度研究 Agent 状态 ───────────────────────────────────────────────────────

class ResearchState(TypedDict):
    """深度研究 Agent 的完整状态，见 §8.1"""
    user_id: str
    thread_id: str
    topic: str
    is_cold_start: bool                     # 知识库为空标志
    research_plan: list[dict]               # DAG 节点列表 [{id, title, deps:[]}]
    current_node_index: int
    search_results: dict[str, list]         # node_id -> chunks
    researcher_outputs: dict[str, str]      # node_id -> report
    final_report: str
    stored_vector_ids: list[str]
    error: str | None
    progress_pct: int                       # 0-100，推送至前端


# ─── 费曼对话 Agent 状态 ───────────────────────────────────────────────────────

class FeynmanState(TypedDict):
    """费曼对话 Agent 的完整状态，见 §8.2"""
    user_id: str
    thread_id: str
    topic: str
    knowledge_node_id: str
    knowledge_context: str                  # 从向量库检索的权威内容
    messages: list[dict]                    # [{role, content, speaker, timestamp}]
    current_speaker: str                    # "user" | "student_agent" | "teacher_agent"
    dialog_depth: int
    max_depth: int                          # 默认 20 轮
    last_user_explanation: str
    fact_check_triggered: bool              # 老师 Agent 是否介入
    session_complete: bool
    session_summary: str | None


# ─── 总结 Agent 状态 ──────────────────────────────────────────────────────────

class SummaryState(TypedDict):
    """总结 Agent 的完整状态，见 §8"""
    user_id: str
    thread_id: str
    topic: str
    knowledge_node_id: str
    messages: list[dict]                    # 费曼对话历史
    key_insights: list[str]
    teaching_note: str
    stored_vector_ids: list[str]


# ─── 评估 Agent 状态 ──────────────────────────────────────────────────────────

class EvalState(TypedDict):
    """评估 Agent + BKT 的完整状态，见 §8.3"""
    user_id: str
    thread_id: str
    knowledge_node_id: str
    user_explanation: str
    reference_chunks: list[dict]
    scores: dict[str, float]                # {factual, clarity, completeness}
    aggregate_score: float
    updated_bkt: dict[str, Any]
    needs_review: bool
