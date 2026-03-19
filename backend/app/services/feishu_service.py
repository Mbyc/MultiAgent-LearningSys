"""Feishu API helpers, signature verification, and card templates."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import httpx

from app.core.config import settings
from app.core.logging import log_event
from app.core.runtime_state import load_json, store_json

TOKEN_CACHE_KEY = "feishu:tenant_access_token"


def _base_card(title: str, subtitle: str, elements: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema": "2.0",
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": title},
            "subtitle": {"tag": "plain_text", "content": subtitle},
        },
        "body": {"elements": elements},
    }


def verify_feishu_signature(headers: dict[str, str], body: bytes) -> bool:
    """Verify the Feishu request signature when a verify token is configured."""
    if not settings.FEISHU_VERIFY_TOKEN:
        return True

    normalized_headers = {key.lower(): value for key, value in headers.items()}
    timestamp = normalized_headers.get("x-lark-request-timestamp", "")
    nonce = normalized_headers.get("x-lark-request-nonce", "")
    signature = normalized_headers.get("x-lark-signature", "")
    if not timestamp or not nonce or not signature:
        return False

    try:
        request_age = abs(int(time.time()) - int(timestamp))
    except ValueError:
        return False
    if request_age > settings.FEISHU_SIGNATURE_TTL_SECONDS:
        return False

    payload = f"{timestamp}{nonce}{settings.FEISHU_VERIFY_TOKEN}{body.decode('utf-8')}"
    expected = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return hmac.compare_digest(signature, expected)


def parse_feishu_callback(body: dict[str, Any]) -> dict[str, Any]:
    """Extract action payload, card token, and operator identity from a callback."""
    event = body.get("event") if isinstance(body.get("event"), dict) else body
    action = event.get("action") if isinstance(event.get("action"), dict) else {}
    operator = event.get("operator") if isinstance(event.get("operator"), dict) else {}
    return {
        "action_value": action.get("value", {}) or {},
        "token": str(event.get("token") or body.get("token") or ""),
        "message_id": str(event.get("open_message_id") or body.get("open_message_id") or ""),
        "feishu_identity": str(
            operator.get("open_id")
            or operator.get("user_id")
            or body.get("open_id")
            or body.get("user_id")
            or ""
        ),
    }


async def get_tenant_access_token() -> str:
    """Fetch and cache the Feishu tenant access token."""
    cached = await load_json(TOKEN_CACHE_KEY)
    if cached and cached.get("expires_at"):
        expires_at = datetime.fromisoformat(str(cached["expires_at"]))
        if expires_at > datetime.now(UTC):
            return str(cached["token"])

    if not settings.FEISHU_APP_ID or not settings.FEISHU_APP_SECRET:
        return "mock-tenant-access-token"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{settings.FEISHU_API_BASE}/open-apis/auth/v3/tenant_access_token/internal",
                json={
                    "app_id": settings.FEISHU_APP_ID,
                    "app_secret": settings.FEISHU_APP_SECRET,
                },
            )
            response.raise_for_status()
            payload = response.json()
            token = payload["tenant_access_token"]
    except Exception as exc:
        log_event("warning", "feishu_token_fallback", logger_name="feishu", error=str(exc))
        return "mock-tenant-access-token"

    expires_at = datetime.now(UTC) + timedelta(hours=1)
    await store_json(
        TOKEN_CACHE_KEY,
        {"token": token, "expires_at": expires_at.isoformat()},
        ttl_seconds=55 * 60,
    )
    return token


async def send_card(feishu_user_id: str, card_json: dict[str, Any]) -> str:
    """Send an interactive card to Feishu, degrading to a mock id when unavailable."""
    if not settings.FEISHU_APP_ID or not settings.FEISHU_APP_SECRET:
        return f"mock-message-{uuid4()}"

    token = await get_tenant_access_token()
    receive_id_type = "open_id" if str(feishu_user_id).startswith("ou_") else "user_id"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{settings.FEISHU_API_BASE}/open-apis/im/v1/messages",
                params={"receive_id_type": receive_id_type},
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "receive_id": feishu_user_id,
                    "msg_type": "interactive",
                    "content": json.dumps(card_json, ensure_ascii=False),
                },
            )
            response.raise_for_status()
            payload = response.json()
            return str(payload.get("data", {}).get("message_id", f"mock-message-{uuid4()}"))
    except Exception as exc:
        log_event("warning", "feishu_send_card_fallback", logger_name="feishu", error=str(exc))
        return f"mock-message-{uuid4()}"


async def update_card(token: str, card_json: dict[str, Any]) -> bool:
    """Update a previously sent interactive card."""
    if token.startswith("mock-") or not settings.FEISHU_APP_ID or not settings.FEISHU_APP_SECRET:
        return True

    tenant_token = await get_tenant_access_token()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{settings.FEISHU_API_BASE}/open-apis/interactive/v1/card/update",
                headers={"Authorization": f"Bearer {tenant_token}"},
                json={"token": token, "card": card_json},
            )
            response.raise_for_status()
            return True
    except Exception as exc:
        log_event("warning", "feishu_update_card_failed", logger_name="feishu", token=token, error=str(exc))
        return False


def build_review_reminder_card(
    *,
    node_title: str,
    p_lt: float,
    knowledge_node_id: str | None = None,
) -> dict[str, Any]:
    """Build a review reminder card."""
    action_value: dict[str, Any] = {"type": "start_review"}
    if knowledge_node_id:
        action_value["knowledge_node_id"] = knowledge_node_id

    return _base_card(
        "Review Reminder",
        "Knowledge mastery dropped below the target threshold",
        [
            {
                "tag": "markdown",
                "content": (
                    f"**Knowledge Node**: {node_title}\n"
                    f"**Current Mastery**: {p_lt:.0%}\n"
                    "A quick review session is recommended."
                ),
            },
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "Start Review"},
                        "type": "primary",
                        "value": action_value,
                    }
                ],
            },
        ],
    )


def build_research_complete_card(topic: str, summary: str, session_id: str | None = None) -> dict[str, Any]:
    """Build a research completion notification card."""
    target_url = f"{settings.FRONTEND_BASE_URL}/app/knowledge"
    if session_id:
        target_url = f"{target_url}?session_id={session_id}"

    return _base_card(
        "Research Complete",
        topic,
        [
            {"tag": "markdown", "content": summary},
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "Open Knowledge Map"},
                        "type": "primary",
                        "url": target_url,
                    }
                ],
            },
        ],
    )


def build_loading_card(message: str = "Processing request...") -> dict[str, Any]:
    """Build a generic loading card."""
    return _base_card(
        "Processing",
        "The system is working on your request",
        [{"tag": "markdown", "content": message}],
    )


def build_status_card(title: str, message: str) -> dict[str, Any]:
    """Build a generic status card for follow-up updates."""
    return _base_card(title, "Workflow update", [{"tag": "markdown", "content": message}])
