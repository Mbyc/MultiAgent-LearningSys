"""知识库 MCP Server

使用 FastMCP 框架，transport 为 stdio。
由 Celery Worker 以子进程方式启动。

工具列表（见 specs/0002-design.md §6.2）：
  - search_knowledge    语义搜索用户知识库
  - store_knowledge     幂等写入知识库
  - check_knowledge_empty  冷启动检测

实现阶段：Phase 2 (T2.1)
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("knowledge-base")


@mcp.tool()
async def search_knowledge(
    query: str,
    user_id: str,
    top_k: int = 5,
    include_public: bool = True,
) -> list[dict]:
    """在用户私有知识库（及公共知识库）中执行语义搜索

    Args:
        query: 查询文本
        user_id: 用户 ID（强制数据隔离）
        top_k: 返回结果数量
        include_public: 是否同时查询公共知识库
    """
    # TODO: Phase 2 (T2.1) — 调用 vector_service.search_knowledge()
    return []


@mcp.tool()
async def store_knowledge(
    content: str,
    user_id: str,
    metadata: dict,
    document_id: str,
) -> str:
    """将文本内容向量化后写入用户知识库，返回向量 ID

    Args:
        content: 要存储的文本内容
        user_id: 用户 ID
        metadata: 附加元数据（session_id, chunk_type, topic 等）
        document_id: 调用方生成的稳定哈希，用于幂等性检查
    """
    # TODO: Phase 2 (T2.1) — 调用 vector_service.store_knowledge_idempotent()
    return ""


@mcp.tool()
async def check_knowledge_empty(user_id: str) -> bool:
    """检查用户知识库是否为空（冷启动检测）"""
    # TODO: Phase 2 (T2.1) — 调用 vector_service.check_knowledge_empty()
    return True


if __name__ == "__main__":
    mcp.run()
