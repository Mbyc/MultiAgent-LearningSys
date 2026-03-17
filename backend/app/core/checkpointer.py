"""LangGraph Checkpoint 配置

基于 Redis 的 Checkpointer，实现持久化断点恢复。
见 specs/0002-design.md §5.2
"""

# TODO: Phase 3 — 实现 Redis Checkpointer
# from langgraph.checkpoint.redis import RedisSaver
# from app.core.config import settings
#
# def get_checkpointer() -> RedisSaver:
#     return RedisSaver.from_conn_string(settings.REDIS_URL)
