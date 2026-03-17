"""Feishu API helpers and card templates."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx

from app.core.config import settings
from app.core.runtime_state import load_json, store_json

TOKEN_CACHE_KEY = "feishu:tenant_access_token"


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
    except Exception:
        return "mock-tenant-access-token"

    expires_at = datetime.now(UTC) + timedelta(hours=1)
    await store_json(
        TOKEN_CACHE_KEY,
        {"token": token, "expires_at": expires_at.isoformat()},
        ttl_seconds=55 * 60,
    )
    return token


async def send_card(feishu_user_id: str, card_json: dict) -> str:
    """Send an interactive card to Feishu, degrading to a mock id when unavailable."""
    if not settings.FEISHU_APP_ID or not settings.FEISHU_APP_SECRET:
        return f"mock-message-{uuid4()}"

    token = await get_tenant_access_token()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{settings.FEISHU_API_BASE}/open-apis/im/v1/messages",
                params={"receive_id_type": "open_id"},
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
    except Exception:
        return f"mock-message-{uuid4()}"


async def update_card(token: str, card_json: dict) -> bool:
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
    except Exception:
        return False


def _base_card(title: str, subtitle: str, elements: list[dict]) -> dict:
    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": title},
            "subtitle": {"tag": "plain_text", "content": subtitle},
        },
        "elements": elements,
    }


def build_review_reminder_card(node_title: str, p_lt: float) -> dict:
    """Build a review reminder card."""
    return _base_card(
        "Review Reminder",
        "Knowledge mastery dropped below the target threshold",
        [
            {"tag": "markdown", "content": f"**Node**: {node_title}\n**Mastery**: {p_lt:.0%}"},
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "Start Review"},
                        "type": "primary",
                        "value": {"type": "start_review", "knowledge_node_title": node_title},
                    }
                ],
            },
        ],
    )


def build_research_complete_card(topic: str, summary: str) -> dict:
    """Build a research completion notification card."""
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
                        "url": f"{settings.API_BASE_URL}/app/knowledge",
                    }
                ],
            },
        ],
    )


def build_loading_card(message: str = "Processing request...") -> dict:
    """Build a generic loading card."""
    return _base_card(
        "Processing",
        "The system is working on your request",
        [{"tag": "markdown", "content": message}],
    )
