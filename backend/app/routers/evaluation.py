"""评估路由

GET /api/eval/bkt/{node_id} — 获取 BKT 状态

实现细节：Phase 3 (T3.5)
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/bkt/{node_id}")
async def get_bkt_state(node_id: str):
    """获取 BKT 掌握概率状态 — Phase 3 (T3.5) 实现"""
    # TODO: Phase 3 (T3.5)
    return {}
