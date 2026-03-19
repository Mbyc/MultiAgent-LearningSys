"""Celery application configuration."""

from __future__ import annotations

from celery import Celery

from app.core.config import settings
from app.core.logging import configure_logging
from app.core.tracing import configure_tracing

configure_logging()
configure_tracing()

celery_app = Celery(
    "ai_learning",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
    task_routes={
        "app.workers.tasks.run_research_agent": {"queue": "research"},
        "app.workers.tasks.run_feynman_turn": {"queue": "feynman"},
        "app.workers.tasks.process_feishu_action": {"queue": "default"},
        "app.workers.tasks.scan_and_schedule_reviews": {"queue": "default"},
    },
    task_default_queue="default",
    beat_schedule={
        "scan-review-queue-hourly": {
            "task": "app.workers.tasks.scan_and_schedule_reviews",
            "schedule": 3600.0,
        }
    },
    result_expires=86400,
)
