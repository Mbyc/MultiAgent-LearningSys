"""SQLAlchemy ORM 表定义

6 张核心表（见 specs/0002-design.md §9.1）：
  users              — 用户账号
  learning_sessions  — 学习会话
  knowledge_nodes    — 知识节点
  bkt_states         — BKT 掌握概率状态
  review_queue       — 待复习队列
  feishu_tokens      — 飞书卡片一次性 token
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    feishu_user_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    feishu_open_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    sessions: Mapped[list[LearningSession]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    bkt_states: Mapped[list[BKTState]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    review_queue: Mapped[list[ReviewQueue]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    feishu_tokens: Mapped[list[FeishuToken]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class LearningSession(Base):
    __tablename__ = "learning_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    topic: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="pending"
    )  # pending | running | completed | failed
    final_report: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    user: Mapped[User] = relationship(back_populates="sessions")
    knowledge_nodes: Mapped[list[KnowledgeNode]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class KnowledgeNode(Base):
    __tablename__ = "knowledge_nodes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("learning_sessions.id"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    level: Mapped[str] = mapped_column(
        String(50), nullable=False, default="foundation"
    )  # core | foundation | application
    parent_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    node_metadata: Mapped[Optional[dict]] = mapped_column(
        "metadata", JSONB, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    session: Mapped[LearningSession] = relationship(back_populates="knowledge_nodes")
    bkt_state: Mapped[Optional[BKTState]] = relationship(
        back_populates="knowledge_node", uselist=False
    )
    review_entries: Mapped[list[ReviewQueue]] = relationship(
        back_populates="knowledge_node"
    )


class BKTState(Base):
    __tablename__ = "bkt_states"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    knowledge_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("knowledge_nodes.id"),
        nullable=False,
        unique=True,
        index=True,
    )
    # BKT 参数（默认初始值，见 specs/0001-spec.md）
    p_l0: Mapped[float] = mapped_column(Float, nullable=False, default=0.1)
    p_t: Mapped[float] = mapped_column(Float, nullable=False, default=0.3)
    p_g: Mapped[float] = mapped_column(Float, nullable=False, default=0.2)
    p_s: Mapped[float] = mapped_column(Float, nullable=False, default=0.1)
    p_lt: Mapped[float] = mapped_column(Float, nullable=False, default=0.1)
    interaction_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_interaction: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    # 乐观锁版本号（防止并发 BKT 更新冲突）
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Relationships
    user: Mapped[User] = relationship(back_populates="bkt_states")
    knowledge_node: Mapped[KnowledgeNode] = relationship(back_populates="bkt_state")


class ReviewQueue(Base):
    __tablename__ = "review_queue"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    knowledge_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("knowledge_nodes.id"), nullable=False, index=True
    )
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="pending"
    )  # pending | notified | completed | skipped
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    user: Mapped[User] = relationship(back_populates="review_queue")
    knowledge_node: Mapped[KnowledgeNode] = relationship(back_populates="review_entries")


class FeishuToken(Base):
    __tablename__ = "feishu_tokens"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    message_id: Mapped[str] = mapped_column(String(255), nullable=False)
    token: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    user: Mapped[User] = relationship(back_populates="feishu_tokens")
