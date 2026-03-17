"""Qdrant 向量数据库服务

所有向量操作的封装层。强制带 user_id 过滤，禁止裸查询。

API 设计（见 specs/0002-design.md §9.2 + §14.3）：
  ensure_user_collection()          幂等创建用户 Collection
  search_knowledge()                语义搜索（强制 user_id 过滤）
  store_knowledge_idempotent()      幂等写入（document_id 去重）
  check_knowledge_empty()           冷启动检测

实现阶段：Phase 1 (T1.2)
"""

# TODO: Phase 1 (T1.2) — 实现向量服务
#
# from qdrant_client import AsyncQdrantClient
# from qdrant_client.models import Distance, VectorParams, Filter, FieldCondition, MatchValue
# from app.core.config import settings
#
# client = AsyncQdrantClient(url=settings.QDRANT_URL)
#
# async def ensure_user_collection(user_id: str) -> None:
#     """幂等创建用户专属 Collection"""
#     collection_name = f"user_{user_id}_knowledge"
#     ...
#
# async def search_knowledge(
#     query: str,
#     user_id: str,
#     top_k: int = 5,
#     include_public: bool = True,
# ) -> list[dict]:
#     """带强制 user_id 过滤的语义搜索"""
#     # 必须携带 user_id filter，禁止裸查询
#     ...
#
# async def store_knowledge_idempotent(
#     content: str,
#     document_id: str,
#     user_id: str,
#     metadata: dict,
# ) -> str:
#     """幂等写入：先检查 document_id 是否已存在"""
#     ...
#
# async def check_knowledge_empty(user_id: str) -> bool:
#     """检查用户知识库是否为空"""
#     ...
