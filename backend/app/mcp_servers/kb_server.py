"""Knowledge-base MCP server."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from app.services.vector_service import (
    check_knowledge_empty as check_knowledge_empty_service,
    search_knowledge as search_knowledge_service,
    store_knowledge_idempotent,
)

mcp = FastMCP("knowledge-base")


@mcp.tool()
async def search_knowledge(
    query: str,
    user_id: str,
    top_k: int = 5,
    include_public: bool = True,
) -> list[dict]:
    """Search user-specific knowledge chunks."""
    return await search_knowledge_service(
        query=query,
        user_id=user_id,
        top_k=top_k,
        include_public=include_public,
    )


@mcp.tool()
async def store_knowledge(
    content: str,
    user_id: str,
    metadata: dict,
    document_id: str,
) -> str:
    """Store a knowledge chunk with idempotent document id handling."""
    return await store_knowledge_idempotent(
        content=content,
        document_id=document_id,
        user_id=user_id,
        metadata=metadata,
    )


@mcp.tool()
async def check_knowledge_empty(user_id: str) -> bool:
    """Check whether the user has indexed any knowledge yet."""
    return await check_knowledge_empty_service(user_id=user_id)


if __name__ == "__main__":
    mcp.run()
