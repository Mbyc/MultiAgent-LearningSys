"""Unified in-process MCP client adapter.

The server modules remain executable via FastMCP/stdio, while the application runtime
uses direct in-process dispatch for lower overhead and simpler local development.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

ToolCallable = Callable[..., Awaitable[Any]]


class MCPClient:
    """Route tool calls to the local MCP server implementations."""

    def __init__(self) -> None:
        self._tool_map: dict[str, dict[str, ToolCallable]] = {}
        self._initialized = False

    async def initialize(self) -> None:
        if self._initialized:
            return

        from app.mcp_servers.feishu_server import send_feishu_card, update_feishu_card
        from app.mcp_servers.kb_server import (
            check_knowledge_empty,
            search_knowledge,
            store_knowledge,
        )
        from app.mcp_servers.search_server import fetch_and_parse, web_search

        self._tool_map = {
            "kb": {
                "search_knowledge": search_knowledge,
                "store_knowledge": store_knowledge,
                "check_knowledge_empty": check_knowledge_empty,
            },
            "search": {
                "web_search": web_search,
                "fetch_and_parse": fetch_and_parse,
            },
            "feishu": {
                "send_feishu_card": send_feishu_card,
                "update_feishu_card": update_feishu_card,
            },
        }
        self._initialized = True

    async def call_tool(self, server: str, tool_name: str, args: dict[str, Any]) -> Any:
        await self.initialize()
        try:
            tool = self._tool_map[server][tool_name]
        except KeyError as exc:
            raise ValueError(f"Unknown MCP tool: {server}.{tool_name}") from exc
        return await tool(**args)

    async def shutdown(self) -> None:
        self._initialized = False


_MCP_CLIENT: MCPClient | None = None


def get_mcp_client() -> MCPClient:
    global _MCP_CLIENT
    if _MCP_CLIENT is None:
        _MCP_CLIENT = MCPClient()
    return _MCP_CLIENT
