"""Celery task implementations for research, Feynman, Feishu, and review scheduling."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from celery import Task
from langgraph.types import Command
from sqlalchemy import select

from app.agents.feynman_agent import build_feynman_graph
from app.agents.research_agent import build_research_graph
from app.agents.shared_state import generate_thread_id
from app.core.database import AsyncSessionLocal
from app.core.llm import (
    LLMRuntimeConfig,
    deserialize_llm_config,
    get_llm,
    resolve_llm_config,
    serialize_llm_config,
)
from app.core.logging import log_event
from app.core.mcp_client import get_mcp_client
from app.core.runtime_state import (
    feynman_state_key,
    load_json,
    publish,
    push_list_sync,
    research_status_key,
    store_json,
)
from app.core.tracing import build_graph_run_config
from app.models.orm import BKTState, KnowledgeNode, LearningSession, ReviewQueue, User
from app.services.bkt_service import check_needs_review_all_users, initialize_bkt_state
from app.services.feishu_service import (
    build_loading_card,
    build_research_complete_card,
    build_review_reminder_card,
    build_status_card,
)
from app.workers.celery_app import celery_app

DEAD_LETTER_KEY = "dead_letter"


def _retry_countdown(retries: int) -> int:
    """Return an exponential retry delay capped at five minutes."""
    return min(300, 5 * (2 ** max(retries, 0)))


def _record_dead_letter(
    task_name: str,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    exc: Exception,
    retries: int,
) -> None:
    payload = {
        "task_name": task_name,
        "args": [str(arg) for arg in args],
        "kwargs": {key: str(value) for key, value in kwargs.items()},
        "error": str(exc),
        "retries": retries,
        "failed_at": datetime.now(UTC).isoformat(),
    }
    push_list_sync(DEAD_LETTER_KEY, payload, maxlen=200)
    log_event(
        "error",
        "celery_task_dead_lettered",
        logger_name="worker",
        task_name=task_name,
        retries=retries,
        error=str(exc),
    )


def _task_args(task: Task) -> tuple[tuple[Any, ...], dict[str, Any]]:
    request = getattr(task, "request", None)
    args = tuple(getattr(request, "args", ()) or ())
    kwargs = dict(getattr(request, "kwargs", {}) or {})
    return args, kwargs


def _task_retries(task: Task) -> int:
    request = getattr(task, "request", None)
    return int(getattr(request, "retries", 0) or 0)


def _task_max_retries(task: Task) -> int:
    value = getattr(task, "max_retries", 0)
    if value in (None, ""):
        return 0
    return int(value)


def _extract_summary_excerpt(markdown: str, limit: int = 360) -> str:
    lines = [line.strip() for line in markdown.splitlines() if line.strip()]
    summary = " ".join(lines)
    if len(summary) <= limit:
        return summary
    return f"{summary[: limit - 3].rstrip()}..."


async def _send_feishu_update(token: str, card_json: dict[str, Any]) -> None:
    if not token:
        return
    try:
        await get_mcp_client().call_tool(
            "feishu",
            "update_feishu_card",
            {"token": token, "card_json": card_json},
        )
    except Exception as exc:
        log_event(
            "warning",
            "feishu_card_update_failed",
            logger_name="worker.feishu",
            token=token,
            error=str(exc),
        )


async def _send_feishu_card(feishu_identity: str, card_json: dict[str, Any]) -> str | None:
    if not feishu_identity:
        return None
    try:
        return str(
            await get_mcp_client().call_tool(
                "feishu",
                "send_feishu_card",
                {"feishu_user_id": feishu_identity, "card_json": card_json},
            )
        )
    except Exception as exc:
        log_event(
            "warning",
            "feishu_card_send_failed",
            logger_name="worker.feishu",
            feishu_identity=feishu_identity,
            error=str(exc),
        )
        return None


async def _ensure_research_nodes(
    *,
    db,
    user_id: str,
    session_id: str,
    topic: str,
    research_plan: list[dict[str, Any]],
    researcher_outputs: dict[str, str],
) -> list[str]:
    session_uuid = UUID(session_id)
    user_uuid = UUID(user_id)

    existing_nodes_result = await db.execute(
        select(KnowledgeNode).where(
            KnowledgeNode.session_id == session_uuid,
            KnowledgeNode.user_id == user_uuid,
        )
    )
    existing_nodes = existing_nodes_result.scalars().all()
    existing_by_plan_id = {
        str((node.node_metadata or {}).get("plan_node_id")): node
        for node in existing_nodes
        if (node.node_metadata or {}).get("plan_node_id")
    }
    plan_id_to_node_id = {
        str((node.node_metadata or {}).get("plan_node_id")): str(node.id)
        for node in existing_nodes
        if (node.node_metadata or {}).get("plan_node_id")
    }
    touched_node_ids: list[str] = []

    for index, plan_node in enumerate(research_plan):
        plan_node_id = str(plan_node.get("id") or f"node-{index + 1}")
        deps = [str(item) for item in plan_node.get("deps", []) if item]
        parent_id = next((plan_id_to_node_id.get(dep) for dep in deps if plan_id_to_node_id.get(dep)), None)
        metadata = {
            "plan_node_id": plan_node_id,
            "deps": deps,
            "topic": topic,
            "summary": researcher_outputs.get(plan_node_id, ""),
        }

        node = existing_by_plan_id.get(plan_node_id)
        if node is None:
            node = KnowledgeNode(
                session_id=session_uuid,
                user_id=user_uuid,
                title=str(plan_node.get("title") or plan_node_id),
                level=str(plan_node.get("level") or "foundation"),
                parent_id=parent_id,
                node_metadata=metadata,
            )
            db.add(node)
            await db.flush()
            existing_by_plan_id[plan_node_id] = node
        else:
            node.title = str(plan_node.get("title") or node.title)
            node.level = str(plan_node.get("level") or node.level)
            node.parent_id = parent_id
            current_metadata = dict(node.node_metadata or {})
            current_metadata.update(metadata)
            node.node_metadata = current_metadata

        node_id = str(node.id)
        plan_id_to_node_id[plan_node_id] = node_id
        touched_node_ids.append(node_id)

    await db.commit()

    for node_id in touched_node_ids:
        node = await db.get(KnowledgeNode, UUID(node_id))
        if node is None:
            continue
        await initialize_bkt_state(user_id, node_id, node.level, db)

    return touched_node_ids


async def _start_feynman_session(
    *,
    user_id: str,
    knowledge_node_id: str,
    llm: Any,
    mcp_client: Any,
    db,
) -> dict[str, str]:
    node = await db.get(KnowledgeNode, UUID(knowledge_node_id))
    if node is None or str(node.user_id) != user_id:
        raise ValueError("未找到知识节点")

    thread_id = generate_thread_id(user_id, "feynman")
    initial_state = {
        "user_id": user_id,
        "thread_id": thread_id,
        "topic": node.title,
        "knowledge_node_id": str(node.id),
        "llm_config": serialize_llm_config(resolve_llm_config()),
        "knowledge_context": "",
        "messages": [],
        "current_speaker": "student_agent",
        "dialog_depth": 0,
        "max_depth": 20,
        "last_user_explanation": "",
        "fact_check_triggered": False,
        "session_complete": False,
        "session_summary": None,
    }
    await store_json(feynman_state_key(thread_id), initial_state)

    graph = build_feynman_graph(llm=llm, mcp_client=mcp_client)
    await graph.ainvoke(
        initial_state,
        config=build_graph_run_config(
            thread_id=thread_id,
            run_name="feishu-review-start",
            user_id=user_id,
            session_type="feynman",
            extra_tags=["feishu"],
            metadata={"knowledge_node_id": str(node.id)},
        ),
    )

    return {
        "thread_id": thread_id,
        "topic": node.title,
        "knowledge_node_id": str(node.id),
    }


async def execute_research_agent(
    user_id: str,
    topic: str,
    session_id: str,
    thread_id: str | None = None,
    llm_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run the research workflow and persist the resulting session artifacts."""
    llm = get_llm(resolve_llm_config(deserialize_llm_config(llm_config)))
    mcp_client = get_mcp_client()
    await mcp_client.initialize()

    resolved_thread_id = thread_id or generate_thread_id(user_id, "research")
    async with AsyncSessionLocal() as db:
        session = await db.get(LearningSession, UUID(session_id))
        if session is None:
            raise ValueError("未找到学习会话")
        if str(session.user_id) != user_id:
            raise PermissionError("该学习会话不属于当前用户")

        if session.status == "completed" and session.final_report:
            payload = await load_json(research_status_key(session_id)) or {
                "session_id": session_id,
                "thread_id": resolved_thread_id,
                "status": "completed",
                "progress_pct": 100,
                "current_node": "notify_complete",
            }
            return {
                "session_id": session_id,
                "thread_id": str(payload.get("thread_id", resolved_thread_id)),
                "status": "completed",
                "report_excerpt": _extract_summary_excerpt(session.final_report),
                "progress": payload,
            }

        session.status = "running"
        await db.commit()

        await store_json(
            research_status_key(session_id),
            {
                "session_id": session_id,
                "thread_id": resolved_thread_id,
                "status": "running",
                "progress_pct": 1,
                "current_node": "queued",
            },
        )

        initial_state = {
            "user_id": user_id,
            "session_id": session_id,
            "thread_id": resolved_thread_id,
            "topic": topic,
            "is_cold_start": False,
            "research_plan": [],
            "current_node_index": 0,
            "search_results": {},
            "researcher_outputs": {},
            "final_report": "",
            "stored_vector_ids": [],
            "error": None,
            "progress_pct": 0,
        }

        log_event(
            "info",
            "research_task_started",
            logger_name="worker.research",
            user_id=user_id,
            session_id=session_id,
            thread_id=resolved_thread_id,
            topic=topic,
        )

        graph = build_research_graph(llm=llm, mcp_client=mcp_client)
        try:
            result = await graph.ainvoke(
                initial_state,
                config=build_graph_run_config(
                    thread_id=resolved_thread_id,
                    run_name="research-agent",
                    user_id=user_id,
                    session_type="research",
                    metadata={"session_id": session_id, "topic": topic},
                ),
            )
            session.final_report = str(result.get("final_report", ""))
            session.status = "completed"
            session.completed_at = datetime.now(UTC)
            await db.commit()

            created_node_ids = await _ensure_research_nodes(
                db=db,
                user_id=user_id,
                session_id=session_id,
                topic=topic,
                research_plan=list(result.get("research_plan", [])),
                researcher_outputs=dict(result.get("researcher_outputs", {})),
            )

            user = await db.get(User, UUID(user_id))
            feishu_identity = ""
            if user is not None:
                feishu_identity = str(user.feishu_open_id or user.feishu_user_id or "")
            if feishu_identity:
                await _send_feishu_card(
                    feishu_identity,
                    build_research_complete_card(
                        topic=topic,
                        summary=_extract_summary_excerpt(session.final_report or ""),
                        session_id=session_id,
                    ),
                )

            log_event(
                "info",
                "research_task_completed",
                logger_name="worker.research",
                user_id=user_id,
                session_id=session_id,
                thread_id=resolved_thread_id,
                created_nodes=len(created_node_ids),
            )
            return {
                "session_id": session_id,
                "thread_id": resolved_thread_id,
                "report_excerpt": _extract_summary_excerpt(session.final_report or ""),
                "stored_vector_ids": list(result.get("stored_vector_ids", [])),
                "knowledge_node_ids": created_node_ids,
            }
        except Exception as exc:
            session.status = "failed"
            await db.commit()
            await store_json(
                research_status_key(session_id),
                {
                    "session_id": session_id,
                    "thread_id": resolved_thread_id,
                    "status": "failed",
                    "progress_pct": 100,
                    "current_node": "handle_error",
                    "error": str(exc),
                },
            )
            log_event(
                "error",
                "research_task_failed",
                logger_name="worker.research",
                user_id=user_id,
                session_id=session_id,
                thread_id=resolved_thread_id,
                error=str(exc),
            )
            raise


async def execute_feynman_turn(
    thread_id: str,
    user_message: str,
    user_id: str,
    llm_config: LLMRuntimeConfig | None = None,
) -> dict[str, Any]:
    """Resume an existing Feynman thread with one user message."""
    state = await load_json(feynman_state_key(thread_id))
    if not state:
        raise ValueError("未找到费曼会话")
    if str(state.get("user_id")) != user_id:
        raise PermissionError("该费曼会话不属于当前用户")

    effective_llm_config = resolve_llm_config(
        deserialize_llm_config(state.get("llm_config")),
        llm_config,
    )
    state["llm_config"] = serialize_llm_config(effective_llm_config)
    await store_json(feynman_state_key(thread_id), state)

    llm = get_llm(effective_llm_config)
    mcp_client = get_mcp_client()
    await mcp_client.initialize()
    graph = build_feynman_graph(llm=llm, mcp_client=mcp_client)

    log_event(
        "info",
        "feynman_turn_started",
        logger_name="worker.feynman",
        user_id=user_id,
        thread_id=thread_id,
    )
    result = await graph.ainvoke(
        Command(resume=user_message),
        config=build_graph_run_config(
            thread_id=thread_id,
            run_name="feynman-turn",
            user_id=user_id,
            session_type="feynman",
        ),
    )

    latest_state = await load_json(feynman_state_key(thread_id)) or result or state
    messages = list(latest_state.get("messages", []))
    reply = next((message for message in reversed(messages) if message.get("speaker") != "user"), None)
    if reply is None:
        reply = {
            "speaker": str(latest_state.get("current_speaker", "student_agent")),
            "content": "",
            "timestamp": datetime.now(UTC).isoformat(),
        }

    event = {
        "kind": "feynman_reply",
        "thread_id": thread_id,
        "speaker": str(reply.get("speaker", "student_agent")),
        "content": str(reply.get("content", "")),
        "dialog_depth": int(latest_state.get("dialog_depth", 0)),
        "timestamp": str(reply.get("timestamp", datetime.now(UTC).isoformat())),
    }
    await publish(f"progress:{thread_id}", event)

    log_event(
        "info",
        "feynman_turn_completed",
        logger_name="worker.feynman",
        user_id=user_id,
        thread_id=thread_id,
        dialog_depth=event["dialog_depth"],
        speaker=event["speaker"],
    )
    return {
        "thread_id": thread_id,
        "reply": reply,
        "dialog_depth": event["dialog_depth"],
        "state": latest_state,
    }


async def execute_feishu_action(action_value: dict[str, Any], token: str, user_id: str) -> dict[str, Any]:
    """Dispatch a Feishu card action to the correct workflow."""
    await get_mcp_client().initialize()
    await _send_feishu_update(token, build_loading_card("Processing Feishu action..."))

    action_type = str(action_value.get("type", "")).strip()
    log_event(
        "info",
        "feishu_action_started",
        logger_name="worker.feishu",
        user_id=user_id,
        token=token,
        action_type=action_type,
    )

    if action_type == "start_review" and action_value.get("knowledge_node_id"):
        async with AsyncSessionLocal() as db:
            result = await _start_feynman_session(
                user_id=user_id,
                knowledge_node_id=str(action_value["knowledge_node_id"]),
                llm=get_llm(),
                mcp_client=get_mcp_client(),
                db=db,
            )
            review_result = await db.execute(
                select(ReviewQueue).where(
                    ReviewQueue.user_id == UUID(user_id),
                    ReviewQueue.knowledge_node_id == UUID(result["knowledge_node_id"]),
                    ReviewQueue.status.in_(("pending", "notified")),
                )
            )
            review_entry = review_result.scalars().first()
            if review_entry is not None:
                review_entry.status = "notified"
                await db.commit()

        await _send_feishu_update(
            token,
            build_status_card(
                "Review Started",
                (
                    f"Thread `{result['thread_id']}` is ready for **{result['topic']}**. "
                    f"Open {result['thread_id']} in the web app to continue the dialogue."
                ),
            ),
        )
        return result

    if action_type == "start_review" and action_value.get("thread_id") and action_value.get("message"):
        result = await execute_feynman_turn(
            thread_id=str(action_value["thread_id"]),
            user_message=str(action_value["message"]),
            user_id=user_id,
        )
        await _send_feishu_update(
            token,
            build_status_card(
                "Review Updated",
                str(result["reply"].get("content", "Review step completed.")),
            ),
        )
        return result

    if action_type == "start_research" and action_value.get("topic"):
        session_id = str(action_value.get("session_id") or "")
        thread_id = str(action_value.get("thread_id") or "") or None

        if not session_id:
            async with AsyncSessionLocal() as db:
                session = LearningSession(user_id=UUID(user_id), topic=str(action_value["topic"]), status="pending")
                db.add(session)
                await db.commit()
                await db.refresh(session)
                session_id = str(session.id)

        result = await execute_research_agent(
            user_id=user_id,
            topic=str(action_value["topic"]),
            session_id=session_id,
            thread_id=thread_id,
        )
        await _send_feishu_update(
            token,
            build_research_complete_card(
                topic=str(action_value["topic"]),
                summary=str(result.get("report_excerpt", "")),
                session_id=session_id,
            ),
        )
        return result

    await _send_feishu_update(token, build_status_card("Request Ignored", "Unsupported Feishu action."))
    return {"ignored": True, "action_value": action_value}


async def execute_review_scan() -> dict[str, int]:
    """Scan low-mastery BKT rows and enqueue review reminders."""
    await get_mcp_client().initialize()

    scheduled = 0
    notified = 0
    async with AsyncSessionLocal() as db:
        pending_pairs = await check_needs_review_all_users(db)
        for user_id, knowledge_node_id in pending_pairs:
            existing = await db.execute(
                select(ReviewQueue).where(
                    ReviewQueue.user_id == UUID(user_id),
                    ReviewQueue.knowledge_node_id == UUID(knowledge_node_id),
                    ReviewQueue.status.in_(("pending", "notified")),
                )
            )
            if existing.scalars().first() is not None:
                continue

            review_entry = ReviewQueue(
                user_id=UUID(user_id),
                knowledge_node_id=UUID(knowledge_node_id),
                scheduled_at=datetime.now(UTC),
                status="pending",
            )
            db.add(review_entry)
            await db.commit()
            scheduled += 1

            user = await db.get(User, UUID(user_id))
            node = await db.get(KnowledgeNode, UUID(knowledge_node_id))
            bkt_result = await db.execute(
                select(BKTState).where(
                    BKTState.user_id == UUID(user_id),
                    BKTState.knowledge_node_id == UUID(knowledge_node_id),
                )
            )
            bkt_state = bkt_result.scalar_one_or_none()
            feishu_identity = ""
            if user is not None:
                feishu_identity = str(user.feishu_open_id or user.feishu_user_id or "")

            if user is None or node is None or not feishu_identity:
                continue

            message_id = await _send_feishu_card(
                feishu_identity,
                build_review_reminder_card(
                    node_title=node.title,
                    p_lt=float(bkt_state.p_lt if bkt_state is not None else 0.0),
                    knowledge_node_id=knowledge_node_id,
                ),
            )
            if message_id is None:
                continue

            review_entry.status = "notified"
            await db.commit()
            notified += 1

    log_event(
        "info",
        "review_scan_completed",
        logger_name="worker.review",
        scheduled=scheduled,
        notified=notified,
    )
    return {"scheduled": scheduled, "notified": notified}


@celery_app.task(
    bind=True,
    acks_late=True,
    max_retries=3,
    default_retry_delay=5,
    retry_backoff=True,
    retry_backoff_max=300,
)
def run_research_agent(
    self: Task,
    user_id: str,
    topic: str,
    session_id: str,
    thread_id: str | None = None,
    llm_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Celery wrapper for the research graph."""
    log_event(
        "info",
        "celery_task_start",
        logger_name="worker",
        task_name="run_research_agent",
        user_id=user_id,
        session_id=session_id,
        thread_id=thread_id,
    )
    try:
        return asyncio.run(execute_research_agent(user_id, topic, session_id, thread_id, llm_config))
    except Exception as exc:
        retries = _task_retries(self)
        args, kwargs = _task_args(self)
        log_event(
            "error",
            "celery_task_error",
            logger_name="worker",
            task_name="run_research_agent",
            retries=retries,
            error=str(exc),
        )
        if retries >= _task_max_retries(self):
            _record_dead_letter("run_research_agent", args, kwargs, exc, retries)
            raise
        raise self.retry(exc=exc, countdown=_retry_countdown(retries))


@celery_app.task(
    bind=True,
    acks_late=True,
    max_retries=3,
    default_retry_delay=5,
    retry_backoff=True,
    retry_backoff_max=300,
)
def run_feynman_turn(
    self: Task,
    thread_id: str,
    user_message: str,
    user_id: str,
    llm_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Celery wrapper for resuming one Feynman turn."""
    log_event(
        "info",
        "celery_task_start",
        logger_name="worker",
        task_name="run_feynman_turn",
        user_id=user_id,
        thread_id=thread_id,
    )
    try:
        return asyncio.run(
            execute_feynman_turn(
                thread_id,
                user_message,
                user_id,
                llm_config=deserialize_llm_config(llm_config),
            )
        )
    except Exception as exc:
        retries = _task_retries(self)
        args, kwargs = _task_args(self)
        log_event(
            "error",
            "celery_task_error",
            logger_name="worker",
            task_name="run_feynman_turn",
            retries=retries,
            error=str(exc),
        )
        if retries >= _task_max_retries(self):
            _record_dead_letter("run_feynman_turn", args, kwargs, exc, retries)
            raise
        raise self.retry(exc=exc, countdown=_retry_countdown(retries))


@celery_app.task(
    bind=True,
    acks_late=True,
    max_retries=3,
    default_retry_delay=5,
    retry_backoff=True,
    retry_backoff_max=300,
)
def process_feishu_action(
    self: Task,
    action_value: dict[str, Any],
    token: str,
    user_id: str,
) -> dict[str, Any]:
    """Celery wrapper for Feishu card callbacks."""
    log_event(
        "info",
        "celery_task_start",
        logger_name="worker",
        task_name="process_feishu_action",
        user_id=user_id,
        token=token,
    )
    try:
        return asyncio.run(execute_feishu_action(action_value, token, user_id))
    except Exception as exc:
        retries = _task_retries(self)
        args, kwargs = _task_args(self)
        log_event(
            "error",
            "celery_task_error",
            logger_name="worker",
            task_name="process_feishu_action",
            retries=retries,
            error=str(exc),
        )
        if retries >= _task_max_retries(self):
            _record_dead_letter("process_feishu_action", args, kwargs, exc, retries)
            raise
        raise self.retry(exc=exc, countdown=_retry_countdown(retries))


@celery_app.task(
    bind=True,
    acks_late=True,
    max_retries=3,
    default_retry_delay=10,
    retry_backoff=True,
    retry_backoff_max=300,
)
def scan_and_schedule_reviews(self: Task) -> dict[str, int]:
    """Celery Beat task that schedules reminders for low-mastery nodes."""
    log_event(
        "info",
        "celery_task_start",
        logger_name="worker",
        task_name="scan_and_schedule_reviews",
    )
    try:
        return asyncio.run(execute_review_scan())
    except Exception as exc:
        retries = _task_retries(self)
        args, kwargs = _task_args(self)
        log_event(
            "error",
            "celery_task_error",
            logger_name="worker",
            task_name="scan_and_schedule_reviews",
            retries=retries,
            error=str(exc),
        )
        if retries >= _task_max_retries(self):
            _record_dead_letter("scan_and_schedule_reviews", args, kwargs, exc, retries)
            raise
        raise self.retry(exc=exc, countdown=_retry_countdown(retries))
