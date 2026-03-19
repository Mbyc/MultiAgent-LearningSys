"""Feishu webhook endpoints."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.logging import log_event
from app.models.orm import FeishuToken, User
from app.services.feishu_service import (
    build_loading_card,
    parse_feishu_callback,
    verify_feishu_signature,
)
from app.workers.tasks import process_feishu_action

router = APIRouter()


async def _resolve_feishu_user(identity: str, db: AsyncSession) -> User | None:
    if not identity:
        return None

    for field in (User.feishu_open_id, User.feishu_user_id):
        result = await db.execute(select(User).where(field == identity))
        user = result.scalar_one_or_none()
        if user is not None:
            return user

    try:
        user_id = UUID(identity)
    except ValueError:
        return None
    return await db.get(User, user_id)


@router.post("/feishu")
async def feishu_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> JSONResponse:
    """Receive Feishu card callbacks, verify them, and enqueue async work."""
    raw_body = await request.body()
    headers = {key: value for key, value in request.headers.items()}
    if not verify_feishu_signature(headers, raw_body):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Feishu signature")

    try:
        body = json.loads(raw_body.decode("utf-8") or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON payload") from exc

    if body.get("type") == "url_verification":
        return JSONResponse({"challenge": body.get("challenge", "")})

    callback = parse_feishu_callback(body)
    action_value = callback["action_value"]
    token = callback["token"]
    message_id = callback["message_id"] or f"feishu-msg-{datetime.now(UTC).timestamp()}"
    user = await _resolve_feishu_user(str(callback["feishu_identity"]), db)

    log_event(
        "info",
        "feishu_webhook_received",
        logger_name="webhook.feishu",
        action_type=str(action_value.get("type", "")),
        token=token,
        feishu_identity=str(callback["feishu_identity"]),
        resolved_user_id=str(user.id) if user is not None else None,
    )

    if user is None or not token or not isinstance(action_value, dict):
        return JSONResponse(
            {"code": 0, "msg": "ignored", "card": build_loading_card("Request ignored.")},
            status_code=status.HTTP_200_OK,
        )

    existing_result = await db.execute(select(FeishuToken).where(FeishuToken.token == token))
    token_row = existing_result.scalar_one_or_none()
    if token_row is not None and token_row.used:
        return JSONResponse(
            {"code": 0, "msg": "duplicate", "card": build_loading_card("Request already accepted.")},
            status_code=status.HTTP_200_OK,
        )

    if token_row is None:
        token_row = FeishuToken(
            user_id=user.id,
            message_id=message_id,
            token=token,
            used=True,
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        db.add(token_row)
    else:
        token_row.user_id = user.id
        token_row.message_id = message_id
        token_row.used = True
    await db.commit()

    try:
        process_feishu_action.delay(action_value, token, str(user.id))
    except Exception:
        background_tasks.add_task(process_feishu_action.run, action_value, token, str(user.id))

    return JSONResponse(
        {
            "code": 0,
            "msg": "ok",
            "card": build_loading_card("Request accepted. Processing now."),
        },
        status_code=status.HTTP_200_OK,
    )
