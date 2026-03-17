"""飞书 Webhook 路由

POST /webhooks/feishu — 接收飞书卡片回调事件
  - 验证签名
  - 处理 URL verification challenge
  - 立即返回 200
  - 异步入队 Celery 任务

实现细节：Phase 6 (T6.1)
"""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter()


@router.post("/feishu")
async def feishu_webhook(request: Request):
    """飞书卡片回调 — Phase 6 (T6.1) 完整实现

    Phase 0: 仅做 URL verification challenge 处理，其余返回 200
    """
    body = await request.json()

    # 处理飞书 URL 验证 challenge
    if body.get("type") == "url_verification":
        return JSONResponse({"challenge": body.get("challenge", "")})

    # TODO: Phase 6 (T6.1) — 签名验证 + 事件解析 + Celery 入队
    return JSONResponse({"code": 0, "msg": "ok"})
