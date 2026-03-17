"""Celery 应用配置

Redis Broker + Redis Result Backend，JSON 序列化。
任务路由：research 任务使用高优先级队列。
"""

from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "ai_learning",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    # 序列化
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # 时区
    timezone="UTC",
    enable_utc=True,
    # 可靠性
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
    # 任务路由
    task_routes={
        "app.workers.tasks.run_research_agent": {"queue": "research"},
        "app.workers.tasks.run_feynman_turn": {"queue": "feynman"},
        "app.workers.tasks.process_feishu_action": {"queue": "default"},
    },
    task_default_queue="default",
    # 结果过期时间（24 小时）
    result_expires=86400,
)
