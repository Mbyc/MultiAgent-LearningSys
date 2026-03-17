"""Web search MCP server."""

from __future__ import annotations

import re

import httpx
from mcp.server.fastmcp import FastMCP

from app.core.config import settings

mcp = FastMCP("web-search")


def _strip_html(content: str) -> str:
    text = re.sub(r"<script.*?>.*?</script>", " ", content, flags=re.I | re.S)
    text = re.sub(r"<style.*?>.*?</style>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


@mcp.tool()
async def web_search(query: str, num_results: int = 10) -> list[dict]:
    """Search the web via Tavily when configured, otherwise return deterministic mock results."""
    capped_results = max(1, min(num_results, 10))
    if not settings.TAVILY_API_KEY:
        return [
            {
                "title": f"{query} - result {index + 1}",
                "url": f"https://example.com/search/{index + 1}",
                "snippet": f"Placeholder search result for '{query}' generated locally.",
            }
            for index in range(capped_results)
        ]

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": settings.TAVILY_API_KEY,
                    "query": query,
                    "max_results": capped_results,
                },
            )
            response.raise_for_status()
            payload = response.json()
            return [
                {
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "snippet": item.get("content", ""),
                }
                for item in payload.get("results", [])
            ]
    except Exception:
        return []


@mcp.tool()
async def fetch_and_parse(url: str) -> str:
    """Fetch a URL and return cleaned text."""
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()
            return _strip_html(response.text)
    except Exception:
        return ""


if __name__ == "__main__":
    mcp.run()
