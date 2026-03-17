"""深度研究工作流路由

POST /api/research/start        — 触发深度研究 Agent
GET  /api/research/{id}/status  — 轮询研究进度
GET  /api/research/{id}/report  — 获取研究报告

实现细节：Phase 3 (T3.2, T3.6)
"""

from fastapi import APIRouter

router = APIRouter()


@router.post("/start")
async def start_research():
    """触发深度研究 Agent — Phase 3 (T3.2) 实现"""
    # TODO: Phase 3 (T3.6)
    raise NotImplementedError


@router.get("/{session_id}/status")
async def get_research_status(session_id: str):
    """获取研究进度 — Phase 3 实现"""
    # TODO: Phase 3
    raise NotImplementedError


@router.get("/{session_id}/report")
async def get_research_report(session_id: str):
    """获取研究报告 — Phase 3 实现"""
    # TODO: Phase 3
    raise NotImplementedError
