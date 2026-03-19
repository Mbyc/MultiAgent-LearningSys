"""Feynman dialogue routes."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.eval_agent import build_eval_graph
from app.agents.feynman_agent import build_feynman_graph
from app.agents.shared_state import generate_thread_id
from app.agents.summary_agent import build_summary_graph
from app.core.database import get_db
from app.core.dependencies import CurrentUser, RequestLLMConfig
from app.core.llm import (
    deserialize_llm_config,
    get_llm,
    resolve_llm_config,
    serialize_llm_config,
)
from app.core.mcp_client import get_mcp_client
from app.core.runtime_state import feynman_state_key, load_json, store_json
from app.core.tracing import build_graph_run_config
from app.models.orm import KnowledgeNode
from app.models.schemas import (
    EndFeynmanRequest,
    EndFeynmanResponse,
    FeynmanMessageRequest,
    FeynmanMessageResponse,
    StartFeynmanRequest,
    StartFeynmanResponse,
)
from app.workers.tasks import execute_feynman_turn

router = APIRouter()


def _latest_agent_message(messages: list[dict[str, object]]) -> dict[str, object] | None:
    return next((message for message in reversed(messages) if message.get("speaker") != "user"), None)


@router.post("/start", response_model=StartFeynmanResponse, status_code=status.HTTP_201_CREATED)
async def start_feynman(
    payload: StartFeynmanRequest,
    current_user: CurrentUser,
    llm_config: RequestLLMConfig,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StartFeynmanResponse:
    node = await db.get(KnowledgeNode, UUID(payload.knowledge_node_id))
    if node is None or node.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到对应的知识节点。")

    thread_id = generate_thread_id(str(current_user.id), "feynman")
    effective_llm_config = resolve_llm_config(llm_config)
    initial_state = {
        "user_id": str(current_user.id),
        "thread_id": thread_id,
        "topic": node.title,
        "knowledge_node_id": str(node.id),
        "llm_config": serialize_llm_config(effective_llm_config),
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

    graph = build_feynman_graph(llm=get_llm(effective_llm_config), mcp_client=get_mcp_client())
    await graph.ainvoke(
        initial_state,
        config=build_graph_run_config(
            thread_id=thread_id,
            run_name="feynman-session-start",
            user_id=str(current_user.id),
            session_type="feynman",
        ),
    )

    latest_state = await load_json(feynman_state_key(thread_id)) or initial_state
    opening_message = _latest_agent_message(list(latest_state.get("messages", []))) or {
        "speaker": "student_agent",
        "content": f"我们先从“{node.title}”开始。请用你自己的话解释一下它是什么。",
    }

    return StartFeynmanResponse(
        thread_id=thread_id,
        topic=node.title,
        knowledge_node_id=str(node.id),
        opening_speaker=str(opening_message.get("speaker", "student_agent")),
        opening_message=str(opening_message.get("content", "")),
        dialog_depth=int(latest_state.get("dialog_depth", 0)),
    )


@router.post("/message", response_model=FeynmanMessageResponse)
async def send_feynman_message(
    payload: FeynmanMessageRequest,
    current_user: CurrentUser,
    llm_config: RequestLLMConfig,
) -> FeynmanMessageResponse:
    try:
        result = await execute_feynman_turn(
            payload.thread_id,
            payload.content,
            str(current_user.id),
            llm_config=llm_config,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    reply = result["reply"]
    return FeynmanMessageResponse(
        speaker=str(reply.get("speaker", "teacher_agent")),
        content=str(reply.get("content", "")),
        dialog_depth=int(result["dialog_depth"]),
    )


@router.post("/end", response_model=EndFeynmanResponse)
async def end_feynman_session(
    payload: EndFeynmanRequest,
    current_user: CurrentUser,
    llm_config: RequestLLMConfig,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> EndFeynmanResponse:
    state = await load_json(feynman_state_key(payload.thread_id))
    if not state or state.get("user_id") != str(current_user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到对应的费曼会话。")

    effective_llm_config = resolve_llm_config(
        deserialize_llm_config(state.get("llm_config")),
        llm_config,
    )
    state["session_complete"] = True
    state["llm_config"] = serialize_llm_config(effective_llm_config)
    await store_json(feynman_state_key(payload.thread_id), state)

    summary_graph = build_summary_graph(
        llm=get_llm(effective_llm_config),
        mcp_client=get_mcp_client(),
        db=db,
    )
    summary_result = await summary_graph.ainvoke(
        {
            "user_id": str(current_user.id),
            "thread_id": payload.thread_id,
            "topic": state["topic"],
            "knowledge_node_id": state["knowledge_node_id"],
            "messages": state["messages"],
            "key_insights": [],
            "teaching_note": "",
            "stored_vector_ids": [],
        },
        config=build_graph_run_config(
            thread_id=payload.thread_id,
            run_name="feynman-summary",
            user_id=str(current_user.id),
            session_type="summary",
        ),
    )

    last_user_explanation = next(
        (
            message.get("content", "")
            for message in reversed(state["messages"])
            if message.get("speaker") == "user"
        ),
        "",
    )
    eval_graph = build_eval_graph(llm=get_llm(effective_llm_config), mcp_client=get_mcp_client(), db=db)
    await eval_graph.ainvoke(
        {
            "user_id": str(current_user.id),
            "thread_id": payload.thread_id,
            "knowledge_node_id": state["knowledge_node_id"],
            "user_explanation": str(last_user_explanation),
            "reference_chunks": [],
            "scores": {},
            "aggregate_score": 0.0,
            "updated_bkt": {},
            "needs_review": False,
        },
        config=build_graph_run_config(
            thread_id=payload.thread_id,
            run_name="feynman-evaluation",
            user_id=str(current_user.id),
            session_type="evaluation",
        ),
    )

    state["session_summary"] = summary_result["teaching_note"]
    await store_json(feynman_state_key(payload.thread_id), state)
    summary_id = summary_result["stored_vector_ids"][0] if summary_result["stored_vector_ids"] else None
    return EndFeynmanResponse(
        thread_id=payload.thread_id,
        summary_id=summary_id,
        message="费曼练习已结束，系统已生成总结并更新掌握度。",
    )
