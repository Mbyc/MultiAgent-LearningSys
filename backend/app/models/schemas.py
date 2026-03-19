"""Pydantic request and response models."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class RefreshRequest(BaseModel):
    refresh_token: str


class StartResearchRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=200)


class StartResearchResponse(BaseModel):
    session_id: str
    thread_id: str
    is_cold_start: bool
    message: str


class ResearchStatusResponse(BaseModel):
    session_id: str
    status: str
    progress_pct: int
    current_node: Optional[str] = None
    thread_id: Optional[str] = None


class ResearchReportResponse(BaseModel):
    session_id: str
    topic: str
    final_report: str
    completed_at: Optional[datetime]


class StartFeynmanRequest(BaseModel):
    knowledge_node_id: str


class StartFeynmanResponse(BaseModel):
    thread_id: str
    topic: str
    knowledge_node_id: str
    opening_speaker: str
    opening_message: str
    dialog_depth: int


class FeynmanMessageRequest(BaseModel):
    thread_id: str
    content: str = Field(min_length=1, max_length=5000)


class FeynmanMessageResponse(BaseModel):
    speaker: str
    content: str
    dialog_depth: int


class EndFeynmanRequest(BaseModel):
    thread_id: str


class EndFeynmanResponse(BaseModel):
    thread_id: str
    summary_id: Optional[str]
    message: str


class TestLLMConnectionResponse(BaseModel):
    success: bool
    model: str
    resolved_api_base: str
    message: str


class KnowledgeNodeDTO(BaseModel):
    id: str
    title: str
    level: str
    mastery: float
    needs_review: bool
    position: dict[str, float]
    parent_id: Optional[str] = None


class KnowledgeEdgeDTO(BaseModel):
    id: str
    source: str
    target: str
    edge_type: str = "dependency"


class KnowledgeMapResponse(BaseModel):
    nodes: list[KnowledgeNodeDTO]
    edges: list[KnowledgeEdgeDTO]


class BKTStateResponse(BaseModel):
    knowledge_node_id: str
    p_lt: float
    p_l0: float
    p_t: float
    p_g: float
    p_s: float
    interaction_count: int
    last_interaction: Optional[datetime]
    needs_review: bool


class KnowledgeNodeDetailResponse(BaseModel):
    node: KnowledgeNodeDTO
    bkt_state: Optional[BKTStateResponse] = None
    summary: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReviewQueueItemResponse(BaseModel):
    id: str
    knowledge_node_id: str
    title: str
    scheduled_at: datetime
    status: str


class ReviewQueueResponse(BaseModel):
    items: list[ReviewQueueItemResponse]


class MessageResponse(BaseModel):
    message: str
