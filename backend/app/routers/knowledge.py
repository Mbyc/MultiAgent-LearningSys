"""知识管理路由

GET /api/knowledge/map           — 获取知识导图（nodes + edges）
GET /api/knowledge/nodes/{id}    — 获取知识节点详情 + BKT 状态
GET /api/knowledge/review-queue  — 获取待复习队列

实现细节：Phase 1 (T1.2), Phase 3 (T3.5), Phase 5 (T5.3)
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/map")
async def get_knowledge_map():
    """获取知识导图 — Phase 5 (T5.3) 完整实现，Phase 0 返回空结构"""
    return {"nodes": [], "edges": []}


@router.get("/nodes/{node_id}")
async def get_knowledge_node(node_id: str):
    """获取知识节点详情 — Phase 5 (T5.3) 实现"""
    # TODO: Phase 5 (T5.3)
    return {}


@router.get("/review-queue")
async def get_review_queue():
    """获取待复习队列 — Phase 5 (T5.3) 实现"""
    # TODO: Phase 5 (T5.3)
    return {"items": []}
