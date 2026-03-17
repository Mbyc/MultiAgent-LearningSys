"""Celery 任务定义

各 Agent 的 Celery 任务包装器。
Phase 0: 占位实现（pass）
Phase 3 (T3.6): 接入真实 Agent StateGraph

注意：任务失败时使用指数退避重试（见 specs/0002-design.md §14.2）
"""

from __future__ import annotations

from app.workers.celery_app import celery_app


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=10,
    retry_backoff=True,
    retry_backoff_max=300,
    acks_late=True,
)
def run_research_agent(self, user_id: str, topic: str, session_id: str) -> None:
    """触发深度研究 Agent，完成后通过 Redis pub/sub 通知前端

    Args:
        user_id: 用户 ID
        topic: 研究主题
        session_id: 学习会话 ID（用于 WebSocket 进度推送频道）
    """
    # TODO: Phase 3 (T3.6) — 调用 research_agent.build_research_graph().invoke()
    pass


@celery_app.task(
    bind=True,
    acks_late=True,
    max_retries=3,
    default_retry_delay=5,
)
def run_feynman_turn(self, thread_id: str, user_message: str, user_id: str) -> None:
    """执行费曼对话单轮，流式输出通过 WebSocket 推送

    Args:
        thread_id: LangGraph 线程 ID
        user_message: 用户输入的解释内容
        user_id: 用户 ID
    """
    # TODO: Phase 3 (T3.6) — 调用 feynman_graph.invoke(Command(resume=user_message))
    pass


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=5,
)
def process_feishu_action(self, action_value: dict, token: str, user_id: str) -> None:
    """处理飞书卡片操作，完成后更新卡片

    Args:
        action_value: 飞书卡片按钮的 action.value 字典
        token: 飞书卡片 update token
        user_id: 飞书用户 ID
    """
    # TODO: Phase 3 (T3.6) — 根据 action_value.type 分发到对应 Agent
    pass
