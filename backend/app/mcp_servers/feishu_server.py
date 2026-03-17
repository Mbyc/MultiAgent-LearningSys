"""Feishu MCP server."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from app.services.feishu_service import send_card, update_card

mcp = FastMCP("feishu")


@mcp.tool()
async def send_feishu_card(
    feishu_user_id: str,
    card_json: dict,
) -> str:
    """Send an interactive Feishu card."""
    return await send_card(feishu_user_id=feishu_user_id, card_json=card_json)


@mcp.tool()
async def update_feishu_card(token: str, card_json: dict) -> bool:
    """Update an existing Feishu card."""
    return await update_card(token=token, card_json=card_json)


if __name__ == "__main__":
    mcp.run()
