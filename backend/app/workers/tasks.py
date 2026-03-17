"""Celery task wrappers and async execution helpers."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from uuid import UUID, uuid4

from langgraph.types import Command
from sqlalchemy import select

from app.agents.feynman_agent import build_feynman_graph
from app.agents.research_agent import build_research_graph
from app.agents.shared_state import checkpoint_config
from app.core.database import AsyncSessionLocal
from app.core.llm import get_llm
from app.core.mcp_client import get_mcp_client
from app.core.runtime_state import (
    feynman_state_key,
    load_json,
    research_status_key,
    store_json,
)
from app.models.orm import KnowledgeNode, LearningSession
from app.services.bkt_service import initialize_bkt_state
from app.services.feishu_service import build_loading_card
from app.workers.celery_app import celery_app


async def execute_research_agent(
    user_id: str,
    topic: str,
    session_id: str,
    thread_id: str | None = None,
) -> dict:
    """Run the research graph and persist its outputs."""
    thread_id = thread_id or f"research-{session_id}"
    mcp_client = get_mcp_client()
    await mcp_client.initialize()
    llm = get_llm()

    async with AsyncSessionLocal() as db:
        session = await db.get(LearningSession, UUID(session_id))
        if session is None:
            raise ValueError(f"Learning session not found: {session_id}")

        session.status = "running"
        await db.commit()
        await store_json(
            research_status_key(session_id),
            {
                "session_id": session_id,
                "thread_id": thread_id,
                "status": "running",
                "progress_pct": 0,
                "current_node": "queued",
            },
        )

        graph = build_research_graph(llm=llm, mcp_client=mcp_client)
        initial_state = {
            "user_id": user_id,
            "session_id": session_id,
            "thread_id": thread_id,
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

        try:
            result = await graph.ainvoke(initial_state, config=checkpoint_config(thread_id))
            session.final_report = result["final_report"]
            session.status = "completed"
            session.completed_at = datetime.now(UTC)
            await db.commit()

            existing_nodes = await db.execute(
                select(KnowledgeNode).where(KnowledgeNode.session_id == session.id)
            )
            nodes_by_title = {node.title: node for node in existing_nodes.scalars().all()}
            nodes_by_plan_id: dict[str, KnowledgeNode] = {}

            for plan_node in result["research_plan"]:
                node = nodes_by_title.get(plan_node["title"])
                metadata = {
                    "plan_id": plan_node["id"],
                    "deps": plan_node.get("deps", []),
                    "summary": result["researcher_outputs"].get(plan_node["id"], ""),
                }
                if node is None:
                    node = KnowledgeNode(
                        session_id=session.id,
                        user_id=UUID(user_id),
                        title=plan_node["title"],
                        level=plan_node.get("level", "foundation"),
                        node_metadata=metadata,
                    )
                    db.add(node)
                    await db.flush()
                else:
                    node.level = plan_node.get("level", node.level)
                    node.node_metadata = metadata
                nodes_by_plan_id[plan_node["id"]] = node

            for plan_node in result["research_plan"]:
                node = nodes_by_plan_id[plan_node["id"]]
                if plan_node.get("deps"):
                    parent = nodes_by_plan_id.get(plan_node["deps"][0])
                    node.parent_id = str(parent.id) if parent else None
                await db.flush()

            await db.commit()

            for plan_node in result["research_plan"]:
                node = nodes_by_plan_id[plan_node["id"]]
                await initialize_bkt_state(
                    user_id=user_id,
                    knowledge_node_id=str(node.id),
                    domain_level=plan_node.get("level", "foundation"),
                    db=db,
                )

            await db.commit()
            await store_json(
                research_status_key(session_id),
                {
                    "session_id": session_id,
                    "thread_id": thread_id,
                    "status": "completed",
                    "progress_pct": 100,
                    "current_node": "notify_complete",
                },
            )
            return result
        except Exception:
            session.status = "failed"
            await db.commit()
            await store_json(
                research_status_key(session_id),
                {
                    "session_id": session_id,
                    "thread_id": thread_id,
                    "status": "failed",
                    "progress_pct": 100,
                    "current_node": "failed",
                },
            )
            raise


async def execute_feynman_turn(thread_id: str, user_message: str, user_id: str) -> dict:
    """Advance a Feynman session by one user message."""
    mcp_client = get_mcp_client()
    await mcp_client.initialize()
    llm = get_llm()
    existing_state = await load_json(feynman_state_key(thread_id))
    if not existing_state:
        raise ValueError(f"Feynman state not found for thread {thread_id}")
    if existing_state.get("user_id") != user_id:
        raise PermissionError("Thread does not belong to the current user")

    graph = build_feynman_graph(llm=llm, mcp_client=mcp_client)
    await graph.ainvoke(Command(resume=user_message), config=checkpoint_config(thread_id))
    state = await load_json(feynman_state_key(thread_id))
    if not state:
        raise ValueError(f"Feynman state not found for thread {thread_id}")

    reply = next(
        (
            message
            for message in reversed(state.get("messages", []))
            if message.get("speaker") in {"student_agent", "teacher_agent"}
        ),
        {"speaker": "student_agent", "content": "", "timestamp": datetime.now(UTC).isoformat()},
    )
    return {"state": state, "reply": reply, "dialog_depth": int(state.get("dialog_depth", 0))}


async def execute_feishu_action(action_value: dict, token: str, user_id: str) -> None:
    """Dispatch a Feishu action to the appropriate workflow."""
    mcp_client = get_mcp_client()
    await mcp_client.initialize()

    await mcp_client.call_tool(
        "feishu",
        "update_feishu_card",
        {"token": token, "card_json": build_loading_card("Request accepted. Processing now.")},
    )

    action_type = str(action_value.get("type", ""))
    if action_type == "start_review" and action_value.get("thread_id") and action_value.get("message"):
        await execute_feynman_turn(
            thread_id=str(action_value["thread_id"]),
            user_message=str(action_value["message"]),
            user_id=user_id,
        )
        return

    if action_type == "start_research" and action_value.get("topic") and action_value.get("session_id"):
        await execute_research_agent(
            user_id=user_id,
            topic=str(action_value["topic"]),
            session_id=str(action_value["session_id"]),
            thread_id=str(action_value.get("thread_id", f"research-{uuid4()}")),
        )


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=10,
    retry_backoff=True,
    retry_backoff_max=300,
    acks_late=True,
)
def run_research_agent(self, user_id: str, topic: str, session_id: str, thread_id: str | None = None) -> None:
    asyncio.run(execute_research_agent(user_id=user_id, topic=topic, session_id=session_id, thread_id=thread_id))


@celery_app.task(
    bind=True,
    acks_late=True,
    max_retries=3,
    default_retry_delay=5,
)
def run_feynman_turn(self, thread_id: str, user_message: str, user_id: str) -> None:
    asyncio.run(execute_feynman_turn(thread_id=thread_id, user_message=user_message, user_id=user_id))


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=5,
)
def process_feishu_action(self, action_value: dict, token: str, user_id: str) -> None:
    asyncio.run(execute_feishu_action(action_value=action_value, token=token, user_id=user_id))
