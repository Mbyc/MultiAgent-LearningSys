"""Knowledge management routes."""

from __future__ import annotations

from collections import defaultdict
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.models.orm import BKTState, KnowledgeNode, ReviewQueue
from app.models.schemas import (
    BKTStateResponse,
    KnowledgeEdgeDTO,
    KnowledgeMapResponse,
    KnowledgeNodeDTO,
    KnowledgeNodeDetailResponse,
    ReviewQueueItemResponse,
    ReviewQueueResponse,
)
from app.services.bkt_service import serialize_bkt_state

router = APIRouter()


def _layout_nodes(nodes: list[KnowledgeNode]) -> dict[str, dict[str, float]]:
    lanes = defaultdict(int)
    level_x = {"core": 0, "foundation": 320, "application": 640}
    positions: dict[str, dict[str, float]] = {}
    for node in nodes:
        index = lanes[node.level]
        positions[str(node.id)] = {"x": float(level_x.get(node.level, 320)), "y": float(index * 180)}
        lanes[node.level] += 1
    return positions


@router.get("/map", response_model=KnowledgeMapResponse)
async def get_knowledge_map(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> KnowledgeMapResponse:
    nodes_result = await db.execute(select(KnowledgeNode).where(KnowledgeNode.user_id == current_user.id))
    nodes = nodes_result.scalars().all()
    bkt_result = await db.execute(select(BKTState).where(BKTState.user_id == current_user.id))
    bkt_by_node = {str(state.knowledge_node_id): state for state in bkt_result.scalars().all()}
    positions = _layout_nodes(nodes)

    response_nodes = []
    response_edges = []
    for node in nodes:
        node_id = str(node.id)
        bkt_state = bkt_by_node.get(node_id)
        mastery = bkt_state.p_lt if bkt_state else 0.0
        response_nodes.append(
            KnowledgeNodeDTO(
                id=node_id,
                title=node.title,
                level=node.level,
                mastery=mastery,
                needs_review=bool(bkt_state and bkt_state.p_lt < 0.75),
                position=positions[node_id],
                parent_id=node.parent_id,
            )
        )
        if node.parent_id:
            response_edges.append(
                KnowledgeEdgeDTO(
                    id=f"{node.parent_id}->{node_id}",
                    source=node.parent_id,
                    target=node_id,
                )
            )

    return KnowledgeMapResponse(nodes=response_nodes, edges=response_edges)


@router.get("/nodes/{node_id}", response_model=KnowledgeNodeDetailResponse)
async def get_knowledge_node(
    node_id: str,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> KnowledgeNodeDetailResponse:
    node = await db.get(KnowledgeNode, UUID(node_id))
    if node is None or node.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge node not found")

    result = await db.execute(
        select(BKTState).where(BKTState.user_id == current_user.id, BKTState.knowledge_node_id == node.id)
    )
    bkt_state = result.scalar_one_or_none()
    node_dto = KnowledgeNodeDTO(
        id=str(node.id),
        title=node.title,
        level=node.level,
        mastery=bkt_state.p_lt if bkt_state else 0.0,
        needs_review=bool(bkt_state and bkt_state.p_lt < 0.75),
        position={"x": 0.0, "y": 0.0},
        parent_id=node.parent_id,
    )
    return KnowledgeNodeDetailResponse(
        node=node_dto,
        bkt_state=serialize_bkt_state(bkt_state) if bkt_state else None,
        summary=(node.node_metadata or {}).get("summary"),
        metadata=node.node_metadata or {},
    )


@router.get("/review-queue", response_model=ReviewQueueResponse)
async def get_review_queue(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ReviewQueueResponse:
    result = await db.execute(
        select(ReviewQueue, KnowledgeNode)
        .join(KnowledgeNode, KnowledgeNode.id == ReviewQueue.knowledge_node_id)
        .where(ReviewQueue.user_id == current_user.id)
        .order_by(ReviewQueue.scheduled_at.desc())
    )
    items = [
        ReviewQueueItemResponse(
            id=str(review.id),
            knowledge_node_id=str(review.knowledge_node_id),
            title=node.title,
            scheduled_at=review.scheduled_at,
            status=review.status,
        )
        for review, node in result.all()
    ]
    return ReviewQueueResponse(items=items)
