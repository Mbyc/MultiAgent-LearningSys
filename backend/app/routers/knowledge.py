"""Knowledge management routes."""

from __future__ import annotations

from collections import defaultdict
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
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
    MessageResponse,
    ReviewQueueItemResponse,
    ReviewQueueResponse,
)
from app.services.bkt_service import serialize_bkt_state

router = APIRouter()

SUMMARY_PREVIEW_LIMIT = 1200
METADATA_VALUE_LIMIT = 180
METADATA_ITEM_LIMIT = 6
HIDDEN_METADATA_KEYS = {"summary", "final_report", "search_results", "researcher_outputs"}


def _layout_nodes(nodes: list[KnowledgeNode]) -> dict[str, dict[str, float]]:
    lanes = defaultdict(int)
    level_x = {"core": 0, "foundation": 320, "application": 640}
    positions: dict[str, dict[str, float]] = {}
    for node in nodes:
        index = lanes[node.level]
        positions[str(node.id)] = {"x": float(level_x.get(node.level, 320)), "y": float(index * 180)}
        lanes[node.level] += 1
    return positions


def _collect_descendant_ids(nodes: list[KnowledgeNode], root_id: str) -> list[str]:
    by_parent: dict[str, list[str]] = defaultdict(list)
    for node in nodes:
        if node.parent_id:
            by_parent[str(node.parent_id)].append(str(node.id))

    collected: list[str] = []
    stack = [root_id]
    while stack:
        current = stack.pop()
        if current in collected:
            continue
        collected.append(current)
        stack.extend(by_parent.get(current, []))
    return collected


def _trim_summary(summary: str | None) -> str | None:
    if not summary:
        return None
    normalized = summary.strip()
    if len(normalized) <= SUMMARY_PREVIEW_LIMIT:
        return normalized
    return f"{normalized[: SUMMARY_PREVIEW_LIMIT - 3].rstrip()}..."


def _preview_metadata(metadata: dict[str, object] | None) -> dict[str, object]:
    if not metadata:
        return {}

    preview: dict[str, object] = {}
    for key, value in metadata.items():
        if key in HIDDEN_METADATA_KEYS:
            continue
        if len(preview) >= METADATA_ITEM_LIMIT:
            break

        if isinstance(value, str):
            preview[key] = value if len(value) <= METADATA_VALUE_LIMIT else f"{value[: METADATA_VALUE_LIMIT - 3].rstrip()}..."
            continue

        if isinstance(value, (int, float, bool)) or value is None:
            preview[key] = value
            continue

        if isinstance(value, list):
            preview[key] = [str(item)[:60] for item in value[:4]]
            continue

        if isinstance(value, dict):
            preview[key] = {str(k): str(v)[:60] for k, v in list(value.items())[:4]}
            continue

        preview[key] = str(value)[:METADATA_VALUE_LIMIT]

    return preview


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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到知识节点")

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
        summary=_trim_summary((node.node_metadata or {}).get("summary")),
        metadata=_preview_metadata(node.node_metadata or {}),
    )


@router.get("/nodes/{node_id}/full", response_model=KnowledgeNodeDetailResponse)
async def get_knowledge_node_full_detail(
    node_id: str,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> KnowledgeNodeDetailResponse:
    node = await db.get(KnowledgeNode, UUID(node_id))
    if node is None or node.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到知识节点。")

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
        metadata=_preview_metadata(node.node_metadata or {}),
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


@router.delete("/nodes/{node_id}", response_model=MessageResponse)
async def delete_knowledge_node(
    node_id: str,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    node = await db.get(KnowledgeNode, UUID(node_id))
    if node is None or node.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到对应的知识节点。")

    nodes_result = await db.execute(select(KnowledgeNode).where(KnowledgeNode.user_id == current_user.id))
    all_nodes = nodes_result.scalars().all()
    delete_node_ids = _collect_descendant_ids(all_nodes, str(node.id))
    delete_node_uuids = [UUID(item) for item in delete_node_ids]

    await db.execute(
        delete(ReviewQueue).where(
            ReviewQueue.user_id == current_user.id,
            ReviewQueue.knowledge_node_id.in_(delete_node_uuids),
        )
    )
    await db.execute(
        delete(BKTState).where(
            BKTState.user_id == current_user.id,
            BKTState.knowledge_node_id.in_(delete_node_uuids),
        )
    )
    await db.execute(
        delete(KnowledgeNode).where(
            KnowledgeNode.user_id == current_user.id,
            KnowledgeNode.id.in_(delete_node_uuids),
        )
    )
    await db.commit()

    return MessageResponse(message=f"已删除 {len(delete_node_ids)} 个知识节点（包含子节点）。")
