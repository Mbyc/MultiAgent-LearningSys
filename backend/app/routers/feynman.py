"""Feynman dialogue routes."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.feynman_agent import build_feynman_graph
from app.agents.shared_state import checkpoint_config, generate_thread_id
from app.agents.summary_agent import build_summary_graph
from app.agents.eval_agent import build_eval_graph
from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.core.llm import get_llm
from app.core.mcp_client import get_mcp_client
from app.core.runtime_state import feynman_state_key, load_json, store_json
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


@router.post("/start", response_model=StartFeynmanResponse, status_code=status.HTTP_201_CREATED)
async def start_feynman(
    payload: StartFeynmanRequest,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StartFeynmanResponse:
    node = await db.get(KnowledgeNode, UUID(payload.knowledge_node_id))
    if node is None or node.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge node not found")

    thread_id = generate_thread_id(str(current_user.id), "feynman")
    initial_state = {
        "user_id": str(current_user.id),
        "thread_id": thread_id,
        "topic": node.title,
        "knowledge_node_id": str(node.id),
        "knowledge_context": "",
        "messages": [],
        "current_speaker": "user",
        "dialog_depth": 0,
        "max_depth": 20,
        "last_user_explanation": "",
        "fact_check_triggered": False,
        "session_complete": False,
        "session_summary": None,
    }
    await store_json(feynman_state_key(thread_id), initial_state)

    graph = build_feynman_graph(llm=get_llm(), mcp_client=get_mcp_client())
    await graph.ainvoke(initial_state, config=checkpoint_config(thread_id))

    return StartFeynmanResponse(
        thread_id=thread_id,
        topic=node.title,
        knowledge_node_id=str(node.id),
    )


@router.post("/message", response_model=FeynmanMessageResponse)
async def send_feynman_message(
    payload: FeynmanMessageRequest,
    current_user: CurrentUser,
) -> FeynmanMessageResponse:
    try:
        result = await execute_feynman_turn(payload.thread_id, payload.content, str(current_user.id))
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    reply = result["reply"]
    return FeynmanMessageResponse(
        speaker=str(reply.get("speaker", "student_agent")),
        content=str(reply.get("content", "")),
        dialog_depth=int(result["dialog_depth"]),
    )


@router.post("/end", response_model=EndFeynmanResponse)
async def end_feynman_session(
    payload: EndFeynmanRequest,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> EndFeynmanResponse:
    state = await load_json(feynman_state_key(payload.thread_id))
    if not state or state.get("user_id") != str(current_user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feynman session not found")

    state["session_complete"] = True
    await store_json(feynman_state_key(payload.thread_id), state)

    summary_graph = build_summary_graph(llm=get_llm(), mcp_client=get_mcp_client(), db=db)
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
        }
    )

    last_user_explanation = next(
        (
            message.get("content", "")
            for message in reversed(state["messages"])
            if message.get("speaker") == "user"
        ),
        "",
    )
    eval_graph = build_eval_graph(llm=get_llm(), mcp_client=get_mcp_client(), db=db)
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
        }
    )

    state["session_summary"] = summary_result["teaching_note"]
    await store_json(feynman_state_key(payload.thread_id), state)
    summary_id = summary_result["stored_vector_ids"][0] if summary_result["stored_vector_ids"] else None
    return EndFeynmanResponse(
        thread_id=payload.thread_id,
        summary_id=summary_id,
        message="Feynman session ended successfully",
    )
