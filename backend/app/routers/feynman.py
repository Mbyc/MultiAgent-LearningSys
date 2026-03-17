"""费曼对话路由

POST /api/feynman/start    — 启动费曼对话会话
POST /api/feynman/message  — 发送消息（触发 Agent 单轮）
POST /api/feynman/end      — 结束会话（触发总结 + 评估）
WS   /ws/feynman/{thread_id} — 流式对话推送（见 websocket.py）

实现细节：Phase 3 (T3.3, T3.6)
"""

from fastapi import APIRouter

router = APIRouter()


@router.post("/start")
async def start_feynman():
    """启动费曼对话会话 — Phase 3 (T3.3) 实现"""
    # TODO: Phase 3 (T3.3)
    raise NotImplementedError


@router.post("/message")
async def send_feynman_message():
    """发送消息 — Phase 3 (T3.3) 实现"""
    # TODO: Phase 3 (T3.3)
    raise NotImplementedError


@router.post("/end")
async def end_feynman_session():
    """结束会话，触发总结 + 评估 — Phase 3 (T3.3, T3.4, T3.5) 实现"""
    # TODO: Phase 3
    raise NotImplementedError
