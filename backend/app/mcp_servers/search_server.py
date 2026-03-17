"""搜索 MCP Server

使用 FastMCP 框架，transport 为 stdio。

工具列表（见 specs/0002-design.md §6.3）：
  - web_search      调用 Tavily API 执行网络搜索
  - fetch_and_parse 抓取网页并清洗为纯文本

实现阶段：Phase 2 (T2.2)
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("web-search")


@mcp.tool()
async def web_search(query: str, num_results: int = 10) -> list[dict]:
    """调用 Tavily Search API 执行网络搜索，返回标题+摘要+URL

    Args:
        query: 搜索查询
        num_results: 返回结果数量（最多 10）
    """
    # TODO: Phase 2 (T2.2) — 调用 Tavily API
    return []


@mcp.tool()
async def fetch_and_parse(url: str) -> str:
    """抓取网页内容并使用 httpx + BeautifulSoup 清洗为纯文本

    Args:
        url: 要抓取的网页 URL
    """
    # TODO: Phase 2 (T2.2) — httpx 抓取 + BeautifulSoup 清洗
    return ""


if __name__ == "__main__":
    mcp.run()
