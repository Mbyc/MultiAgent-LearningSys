"""Research workflow routes."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.shared_state import generate_thread_id
from app.core.database import get_db
from app.core.dependencies import CurrentUser, RequestLLMConfig
from app.core.llm import resolve_llm_config, serialize_llm_config
from app.core.runtime_state import load_json, research_status_key, store_json
from app.models.orm import LearningSession
from app.models.schemas import (
    ResearchReportResponse,
    ResearchStatusResponse,
    StartResearchRequest,
    StartResearchResponse,
)
from app.services.vector_service import check_knowledge_empty
from app.workers.tasks import run_research_agent

router = APIRouter()


@router.post("/start", response_model=StartResearchResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_research(
    payload: StartResearchRequest,
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    llm_config: RequestLLMConfig,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StartResearchResponse:
    session = LearningSession(user_id=current_user.id, topic=payload.topic, status="pending")
    db.add(session)
    await db.commit()
    await db.refresh(session)

    session_id = str(session.id)
    thread_id = generate_thread_id(str(current_user.id), "research")
    is_cold_start = await check_knowledge_empty(str(current_user.id))
    await store_json(
        research_status_key(session_id),
        {
            "session_id": session_id,
            "thread_id": thread_id,
            "status": "pending",
            "progress_pct": 0,
            "current_node": "queued",
        },
    )

    serialized_llm_config = serialize_llm_config(resolve_llm_config(llm_config))
    try:
        run_research_agent.delay(
            str(current_user.id),
            payload.topic,
            session_id,
            thread_id,
            serialized_llm_config,
        )
    except Exception:
        background_tasks.add_task(
            run_research_agent.run,
            str(current_user.id),
            payload.topic,
            session_id,
            thread_id,
            serialized_llm_config,
        )

    return StartResearchResponse(
        session_id=session_id,
        thread_id=thread_id,
        is_cold_start=is_cold_start,
        message="研究任务已提交。",
    )


@router.get("/{session_id}/status", response_model=ResearchStatusResponse)
async def get_research_status(
    session_id: str,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ResearchStatusResponse:
    session = await db.get(LearningSession, UUID(session_id))
    if session is None or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到对应的研究会话。")

    payload = await load_json(research_status_key(session_id)) or {}
    return ResearchStatusResponse(
        session_id=session_id,
        status=str(payload.get("status", session.status)),
        progress_pct=int(payload.get("progress_pct", 100 if session.status == "completed" else 0)),
        current_node=payload.get("current_node"),
        thread_id=payload.get("thread_id"),
    )


@router.get("/{session_id}/report", response_model=ResearchReportResponse)
async def get_research_report(
    session_id: str,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ResearchReportResponse:
    session = await db.get(LearningSession, UUID(session_id))
    if session is None or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到对应的研究会话。")
    if not session.final_report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="研究报告尚未生成。")

    return ResearchReportResponse(
        session_id=session_id,
        topic=session.topic,
        final_report=session.final_report,
        completed_at=session.completed_at,
    )
